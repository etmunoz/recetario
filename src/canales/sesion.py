# --8<-- encabezado-grupo
# Archivo: src/canales/sesion.py
# Objetivo: Sesiones de los canales web: mismo login (usuarios.py) y mismas reglas en chat, monitor y administrador.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261129 1810
# Última modificación: 20261219 2305
# --8<-- fin-encabezado-grupo

"""Sesiones compartidas por los canales web del recetario.

Las tres aplicaciones —chat (`web.py`), monitor (`monitor.py`) y administrador (`admin.py`)— validan
contra el **mismo almacén de usuarios** (`src/config/usuarios.py`), así cada persona usa **un solo
usuario y una sola clave** para las tres. Antes el monitor usaba Basic Auth con una credencial
compartida que no distinguía quién entraba.

Este módulo concentra la mecánica para no tenerla triplicada: apertura y caducidad de la sesión,
lectura de la cookie, cierre, y el freno a la fuerza bruta. El HTML del login lo pone cada canal.

**No es single sign-on:** cada servicio es un proceso aparte con su propia memoria de sesiones, así que
hay que entrar una vez en cada sitio. Lo que se comparte son las credenciales, no la sesión.

Cada canal usa su propia cookie (`COOKIE_*`) para que cerrar sesión en uno no cierre los otros.
"""
from __future__ import annotations

import os
import secrets
import time
from urllib.parse import urlsplit

from src.canales import portal
from src.config import usuarios

TTL = 8 * 3600          # caducidad de la sesión
MAX_FALLOS = 6          # intentos fallidos...
VENTANA_FALLOS = 300    # ...dentro de esta ventana (segundos) antes de frenar al usuario

COOKIE_CHAT = "recsid"
COOKIE_MONITOR = "recmonsid"
COOKIE_ADMIN = "recadminsid"

_SESIONES: dict[str, dict] = {}
_INTENTOS: dict[str, list] = {}


# ── cabeceras de seguridad, UNA sola vez ────────────────────────────────────────────────────────
# Las tres aplicaciones web mandaban las MISMAS tres cabeceras, cada una con su copia. Es la forma
# exacta del defecto que ya costó caro en este proyecto —*una lista mantenida a mano al lado de lo
# que enumera*— y se vio: una auditoría externa (2026-12-17) marcó que falta `content-security-policy`,
# y agregarla habría obligado a acordarse de los tres archivos. Viven acá por el mismo motivo que la
# política de sesión, que se consolidó aquí al cerrar R-05.
#
# Sobre la CSP y por qué NO es estricta: las tres páginas son HTML servido con `<script>` y estilos
# EN LÍNEA, así que `'unsafe-inline'` es obligatorio mientras sigan siendo así. Lo que sí aporta, y
# es la mitad que importa, es que **ningún script, hoja de estilo ni conexión puede venir de otro
# origen**: una inyección que logre escribir una etiqueta no consigue traer código de afuera ni
# mandar nada hacia afuera. Quitar `'unsafe-inline'` exige mover el JS y el CSS a archivos propios,
# y eso es trabajo aparte.
# Los dos orígenes de Google Fonts están nombrados **uno por uno**, y es la diferencia entre una
# excepción y un agujero. El chat carga Inter y JetBrains Mono desde ahí; sin estas dos entradas la
# tipografía se cae a la del sistema **sin un solo error visible** —la página sigue funcionando y se
# ve peor—, que es el modo de falla más difícil de notar. Se descubrió al revisar la página real
# después de poner la cabecera, no leyéndola.
#
# Queda anotado lo que esto implica y no se decide acá: usar Google Fonts hace que el navegador de
# cada visitante contacte a Google. Alojar las dos tipografías en el propio servidor cerraría la
# excepción y el asunto de datos personales de una vez, y es trabajo aparte.
_FUENTES = "https://fonts.googleapis.com"
_ARCHIVOS_DE_FUENTE = "https://fonts.gstatic.com"

CSP = ("default-src 'self'; "
       "script-src 'self' 'unsafe-inline'; "
       f"style-src 'self' 'unsafe-inline' {_FUENTES}; "
       f"font-src 'self' {_ARCHIVOS_DE_FUENTE}; "
       "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; "
       "form-action 'self'")


def _destinos_de_formulario() -> str:
    """`form-action 'self'` NO gobierna solo a dónde se envía un formulario: Chrome y Safari la aplican
    también a la REDIRECCIÓN que sigue al envío. Salir manda al portal, que es otro sitio; sin su origen
    aquí, el navegador bloquea esa vuelta en silencio y la página se queda con la sesión ya cerrada.
    curl no aplica CSP: así se perdió una noche en presupuesto (20-12-2026). Solo el origen —esquema y
    host— y solo si hay portal configurado: un clon sin portal no abre nada."""
    destinos = "'self'"
    trozos = urlsplit(portal.web())
    if trozos.scheme and trozos.netloc:
        destinos += f" {trozos.scheme}://{trozos.netloc}"
    return destinos


CSP = CSP.replace("form-action 'self'", f"form-action {_destinos_de_formulario()}")

# HSTS la pone HOY el proxy inverso del servidor, y por eso faltaba acá. Se agrega igual, y el
# motivo es que **una protección que depende de la configuración de otra capa se pierde en silencio**
# cuando esa capa cambia: nadie vuelve a mirar las cabeceras de un sitio que funciona. Medido el
# 2026-12-23 contra producción, llegaban 4 de 4 — pero tres salían de acá y ésta no.
#
# Sobre HTTP plano el navegador la ignora, así que mandarla siempre no rompe el desarrollo local.
HSTS = "max-age=31536000; includeSubDomains"

CABECERAS_DE_SEGURIDAD = (
    ("X-Frame-Options", "DENY"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "same-origin"),
    ("Content-Security-Policy", CSP),
    ("Strict-Transport-Security", HSTS),
)


def poner_cabeceras_de_seguridad(handler) -> None:  # noqa: ANN001
    """Objetivo: aplicar a una respuesta las cabeceras de seguridad comunes a los tres canales.
    Entradas: handler (el BaseHTTPRequestHandler en curso). Salida: None.

    Se llama desde `end_headers`, que es el único punto por el que pasan TODAS las respuestas de un
    handler: ponerlas en cada `_html` dejaría fuera las que no pasan por ahí (redirecciones, 404)."""
    for nombre, valor in CABECERAS_DE_SEGURIDAD:
        handler.send_header(nombre, valor)


def throttled(usuario: str) -> bool:
    """Objetivo: True si el usuario acumuló demasiados intentos fallidos recientes."""
    rec = _INTENTOS.get(usuario)
    return bool(rec and rec[0] >= MAX_FALLOS and (time.time() - rec[1]) < VENTANA_FALLOS)


def fallo(usuario: str) -> None:
    """Registra un intento fallido (la ventana se reinicia sola al pasar VENTANA_FALLOS)."""
    rec = _INTENTOS.get(usuario, [0, 0.0])
    if time.time() - rec[1] > VENTANA_FALLOS:
        rec = [0, time.time()]
    _INTENTOS[usuario] = [rec[0] + 1, time.time()]


def abrir(usuario: str, admin: bool = False) -> str:
    """Objetivo: crear una sesión con su token CSRF propio.
    Entradas: usuario (str), admin (bool) — rol al momento de entrar.
    Salida: str — el id de sesión que va en la cookie."""
    tok = secrets.token_urlsafe(32)
    _SESIONES[tok] = {"usuario": usuario, "admin": admin, "ts": time.time(),
                      "csrf": secrets.token_urlsafe(24)}
    _INTENTOS.pop(usuario, None)
    return tok


def de_cookie(cabecera: str | None, nombre: str):
    """Objetivo: recuperar la sesión viva desde la cabecera Cookie.
    Entradas: cabecera (str|None) el header Cookie, nombre (str) el de la cookie del canal.
    Salida: dict de la sesión, o None si no hay o caducó (en cuyo caso se descarta)."""
    for parte in (cabecera or "").split(";"):
        if "=" not in parte:
            continue
        k, v = parte.strip().split("=", 1)
        if k == nombre:
            ses = _SESIONES.get(v)
            if ses and time.time() - ses["ts"] < TTL:
                return ses
            _SESIONES.pop(v, None)
    return None


def cerrar(cabecera: str | None, nombre: str) -> str:
    """Objetivo: cerrar la sesión de la cookie. Salida: la cookie de borrado para el Set-Cookie."""
    for parte in (cabecera or "").split(";"):
        if "=" in parte and parte.strip().split("=", 1)[0] == nombre:
            _SESIONES.pop(parte.strip().split("=", 1)[1], None)
    return f"{nombre}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax; Secure"


def cookie(nombre: str, token: str) -> str:
    """Objetivo: la cookie de sesión, siempre con las mismas protecciones.
    HttpOnly (no la lee el JavaScript), SameSite=Lax (no viaja en peticiones de otros sitios)
    y Secure (solo por HTTPS; los tres sitios van tras el proxy con SSL)."""
    return f"{nombre}={token}; Path=/; HttpOnly; SameSite=Lax; Secure"


# ── La segunda puerta: el portal de acceso ──────────────────────────────────────────────────────
# El portal da fe de quién es; la sesión que se abre es SIEMPRE la de la cuenta de aquí con ese nombre.
# Si no existe aquí, no se abre ninguna: el portal no reparte cuentas. Lo pidió Ezequiel el 19-12-2026.

COOKIE_ORIGEN = "recorigen"


def autenticar(canal: str, usuario: str, clave: str) -> bool:
    """Objetivo: True si la clave sirve aquí o, si no, si el portal dice que sí para una cuenta que SÍ
    existe aquí. Primero la puerta de siempre —al revés, una caída del portal le sumaría su espera a
    todos los ingresos locales— y el portal solo para cuentas locales. Un fallo por esta vía cuenta
    igual para el freno (lo cuenta quien llama, con `fallo()`)."""
    if usuarios.verificar(usuario, clave):
        return True
    return bool(usuario) and usuarios.existe(usuario) and portal.preguntar(canal, usuario, clave) is not None


def entrar_con_vale(canal: str, vale: str) -> str | None:
    """Objetivo: canjear el vale del portal y devolver el usuario si tiene cuenta aquí. Salida: str|None."""
    quien = portal.canjear(canal, vale)
    if quien is None:
        return None
    return quien["usuario"] if usuarios.existe(quien["usuario"]) else None


def cookie_origen() -> str:
    """La marca de que esta sesión vino del portal. Misma protección que la de sesión."""
    return f"{COOKIE_ORIGEN}=portal; Path=/; HttpOnly; SameSite=Lax; Secure"


def borrar_origen() -> str:
    return f"{COOKIE_ORIGEN}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax; Secure"


def vuelve_al_portal(cabecera: str | None) -> str | None:
    """Objetivo: a dónde mandar al salir. La dirección del portal si se vino de allá y hay PORTAL_WEB;
    None para que el canal use su destino de siempre. Sin PORTAL_WEB, salir es como siempre."""
    for parte in (cabecera or "").split(";"):
        if "=" in parte and parte.strip().split("=", 1)[0] == COOKIE_ORIGEN:
            return portal.web() or None
    return None
