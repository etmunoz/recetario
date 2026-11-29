# --8<-- encabezado-grupo
# Archivo: src/canales/sesion.py
# Objetivo: Sesiones de los canales web: mismo login (usuarios.py) y mismas reglas en chat, monitor y administrador.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261129 1810
# Última modificación: 20261129 1810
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

import secrets
import time

TTL = 8 * 3600          # caducidad de la sesión
MAX_FALLOS = 6          # intentos fallidos...
VENTANA_FALLOS = 300    # ...dentro de esta ventana (segundos) antes de frenar al usuario

COOKIE_CHAT = "recsid"
COOKIE_MONITOR = "recmonsid"
COOKIE_ADMIN = "recadminsid"

_SESIONES: dict[str, dict] = {}
_INTENTOS: dict[str, list] = {}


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
