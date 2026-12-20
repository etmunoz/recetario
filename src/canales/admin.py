# --8<-- encabezado-grupo
# Archivo: src/canales/admin.py
# Objetivo: Sitio de administración (:8813): CRUD del catálogo paramétrico y claves por web, solo para admins.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261129 1700
# Última modificación: 20261219 2305
# --8<-- fin-encabezado-grupo

"""Sitio de administración — `administradorrecetario.etmk.cl` (proxy a 127.0.0.1:8813).

Permite editar **todo lo paramétrico** del recetario sin tocar código ni desplegar:

- **Ingredientes:** unidad, precio en CLP, kcal, grupo, aptitud vegetariana/vegana y alérgenos.
- **Recetas:** porciones base, descripción y las cantidades de cada ingrediente.
- **Kill switch** (`/pausas`): pausar un agente (con motivo) y reactivarlo (con motivo y la referencia
  al acta del comité). Solo rol admin. Ver `src/config/pausa.py`.
- **Claves por web** (`/config`): ingreso alternativo de `GOOGLE_API_KEY`, `API_KEY` y `SMTP_PASS`
  sin tocar `/etc` (el `.env`/EnvironmentFile sigue teniendo prioridad). Antes vivía en el monitor,
  protegido por una única clave compartida; aquí queda por usuario con rol admin.

Los cambios rigen de inmediato: el agente de cocina lee las mismas tablas de PostgreSQL.

Acceso: **solo usuarios con rol admin**, con el mismo login del sitio (`src/config/usuarios.py`), así
no hay un juego extra de credenciales. Sesión en cookie `recadminsid` (HttpOnly+SameSite=Lax+Secure,
8 h), anti-fuerza-bruta y **token CSRF** en cada formulario. Cada cambio queda en la bitácora de
eventos (`src/memoria/bd.py`), visible en el monitor.
"""
from __future__ import annotations

import html
import os
import sys as _sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

_sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.agente_cocinachilena import bd_recetas  # noqa: E402
from src.canales import sesion  # noqa: E402
from src.config import ajustes, estado, pausa  # noqa: E402
from src.config import bootstrap  # noqa: F401,E402  (ajustes -> entorno; el .env gana)
from src.config import usuarios  # noqa: E402
from src.memoria import bd as memoria  # noqa: E402
from src.memoria import retencion  # noqa: E402

HOST = os.environ.get("ADMIN_HOST", "127.0.0.1")
PORT = int(os.environ.get("ADMIN_PORT", "8813"))

_ESTILO = """<style>
:root{--bg:#0b0d13;--panel:#161922;--brd:rgba(255,255,255,.10);--soft:rgba(255,255,255,.05);
--txt:#e8eaf0;--mut:#9aa3b6;--acc:#7c5cff;--ok:#34d399;--bad:#f87171}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);
font-family:Inter,system-ui,-apple-system,sans-serif;font-size:14px}
header{display:flex;align-items:center;gap:14px;padding:14px 20px;border-bottom:1px solid var(--brd);
background:var(--panel);position:sticky;top:0;z-index:5;flex-wrap:wrap}
header h1{font-size:17px;margin:0}header .sub{color:var(--mut);font-size:12.5px}
nav{display:flex;gap:8px;margin-left:auto;flex-wrap:wrap}
nav a{color:var(--txt);text-decoration:none;padding:7px 13px;border-radius:9px;background:var(--soft);
border:1px solid var(--brd);font-size:13px}
nav a.on{background:var(--acc);border-color:var(--acc)}
main{padding:20px;max-width:1180px;margin:0 auto}
h2{font-size:15px;margin:22px 0 10px}
.card{background:var(--panel);border:1px solid var(--brd);border-radius:13px;padding:16px;margin-bottom:16px}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:7px 9px;border-bottom:1px solid var(--brd);vertical-align:middle}
th{color:var(--mut);font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.4px}
tr:hover td{background:var(--soft)}
input,select{background:#0e1119;color:var(--txt);border:1px solid var(--brd);border-radius:8px;
padding:7px 9px;font:inherit;font-size:13px;width:100%}
input[type=checkbox]{width:auto}
button{background:var(--acc);color:#fff;border:0;border-radius:9px;padding:8px 14px;font:inherit;
font-weight:600;font-size:13px;cursor:pointer}
button.sec{background:var(--soft);border:1px solid var(--brd);color:var(--txt);font-weight:500}
button.del{background:transparent;border:1px solid var(--bad);color:var(--bad);padding:5px 10px}
.fila{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:10px;align-items:end}
label{display:block;color:var(--mut);font-size:11.5px;margin-bottom:4px}
.msg{padding:10px 13px;border-radius:9px;margin-bottom:14px;font-size:13px}
.msg.ok{background:rgba(52,211,153,.12);border:1px solid var(--ok);color:var(--ok)}
.msg.bad{background:rgba(248,113,113,.12);border:1px solid var(--bad);color:var(--bad)}
.chip{display:inline-block;padding:2px 8px;border-radius:999px;background:var(--soft);
border:1px solid var(--brd);font-size:11.5px;color:var(--mut);margin-right:4px}
.cifras{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:12px}
.cifra{background:var(--soft);border:1px solid var(--brd);border-radius:11px;padding:13px}
.cifra b{display:block;font-size:23px;margin-bottom:2px}
.cifra span{color:var(--mut);font-size:12px}
a.lnk{color:var(--acc);text-decoration:none}
.card form{margin:0}
</style>"""

_ESTILO_LOGIN = _ESTILO + """<style>
body{display:grid;place-items:center;height:100vh}
.login{background:var(--panel);border:1px solid var(--brd);border-radius:15px;padding:26px;width:min(92vw,360px)}
.login h2{margin:0 0 4px}.login .sub{color:var(--mut);font-size:12.5px;margin-bottom:16px}
.login label{margin-top:11px}.login button{width:100%;margin-top:16px;padding:10px}
</style>"""


def _e(v) -> str:
    """Escapa para HTML: todo lo que venga de la base o de un formulario pasa por aquí."""
    return html.escape(str(v if v is not None else ""))


# ── páginas ──────────────────────────────────────────────────────────────────────────────────────
def _login(error: str = "", aviso: str = "") -> bytes:
    msg = f'<div class="msg bad">{_e(error)}</div>' if error else ''
    msg += f'<div class="msg ok">{_e(aviso)}</div>' if aviso else ''
    return ('<!doctype html><html lang=es><head><meta charset=utf-8>'
            '<meta name=viewport content="width=device-width,initial-scale=1">'
            '<title>Administrador - Recetario</title>' + _ESTILO_LOGIN +
            '</head><body><form class=login method=post action="/login">'
            '<h2>Administrador</h2>'
            '<div class=sub>Recetario para Servicios de Catering · solo administradores</div>'
            '<label>Usuario</label><input name=usuario autofocus autocomplete=username>'
            '<label>Clave</label><input name=clave type=password autocomplete=current-password>'
            + msg + '<button type=submit>Entrar</button></form></body></html>').encode()


# Las secciones que exigen rol admin, declaradas UNA vez. De acá salen las tres cosas que tenían que
# coincidir y se mantenían por separado: las pestañas que se muestran, el permiso del GET y el permiso
# del POST. El POST se gobernaba con una lista de prefijos escrita a mano —«/usuarios/», «/pausas/»,
# «/config»— y cuando se agregó /datos quedó fuera: un usuario logueado SIN rol admin podía borrar los
# datos de otra persona armando el pedido a mano. Ocultar la pestaña nunca fue el control; el control
# es la ruta, y la ruta ahora deriva de esta tupla.
SOLO_ADMIN = ("/usuarios", "/pausas", "/datos", "/config")


def exige_admin(ruta: str) -> bool:
    """Objetivo: si una ruta pertenece a una sección reservada al rol admin.
    Entradas: ruta (str). Salida: bool.

    Cubre la página y sus acciones: `/datos` y `/datos/borrar`, `/usuarios` y `/usuarios/rol`. Se
    deriva de `SOLO_ADMIN`, así que una sección nueva queda protegida por existir en esa tupla y no
    por acordarse de agregarla en dos lugares más."""
    return any(ruta == base or ruta.startswith(base + "/") for base in SOLO_ADMIN)


def _marco(titulo: str, usuario: str, activo: str, cuerpo: str, msg: str = "",
           admin: bool = False) -> bytes:
    """Arma la página. Las pestañas Usuarios y Claves solo se muestran a quien tiene rol admin;
    el permiso de verdad se aplica en las rutas (ocultar un enlace no es seguridad)."""
    tabs = [("/", "Panel"), ("/ingredientes", "Ingredientes"), ("/recetas", "Recetas")]
    if admin:
        # El orden y los nombres salen de SOLO_ADMIN: una sección nueva aparece en la barra sola.
        titulos = {"/usuarios": "Usuarios", "/pausas": "Pausas", "/datos": "Datos", "/config": "Claves"}
        tabs += [(r, titulos.get(r, r.strip("/").capitalize())) for r in SOLO_ADMIN]
    nav = "".join(f'<a href="{h}" class="{"on" if h == activo else ""}">{t}</a>' for h, t in tabs)
    return ('<!doctype html><html lang=es><head><meta charset=utf-8>'
            '<meta name=viewport content="width=device-width,initial-scale=1">'
            f'<title>{_e(titulo)} - Administrador</title>' + _ESTILO +
            '</head><body><header><div><h1>Administrador del Recetario</h1>'
            f'<div class=sub>{"Catálogo, usuarios y claves" if admin else "Catálogo"} · {_e(usuario)}{"" if admin else " · sin rol admin"}</div></div>'
            f'<nav>{nav}<a href="/salir">Salir</a></nav></header>'
            f'<main>{msg}{cuerpo}</main></body></html>').encode()


_SIN_PERMISO = ('<div class="msg bad">Esta sección es solo para administradores.</div>'
                '<div class=card><h2 style="margin-top:0">Sin permiso</h2>'
                '<p style="color:var(--mut);margin:0">La gestión de cuentas y de claves de API está '
                'reservada al rol <b>admin</b>. Tú puedes editar el catálogo: ingredientes, recetas y '
                'cantidades. Si necesitas más, pídele a un administrador que te cambie el rol.</p></div>')


def _panel(usuario: str, msg: str = "", admin: bool = False) -> bytes:
    r = bd_recetas.resumen_catalogo()
    avisos = ""
    if not r["durable"]:
        avisos += ('<div class="msg bad">PostgreSQL no responde: estás viendo el almacén volátil. '
                   '<b>Lo que edites ahora se perderá al reiniciar.</b></div>')
    if r["recetas_sin_ingredientes"]:
        avisos += (f'<div class="msg bad">{r["recetas_sin_ingredientes"]} receta(s) sin ingredientes: '
                   'no se pueden costear ni clasificar.</div>')
    if r["sin_kcal"]:
        avisos += (f'<div class="msg bad">{r["sin_kcal"]} ingrediente(s) con kcal en 0: la estimación '
                   'nutricional de sus recetas queda corta.</div>')
    cuerpo = (avisos + '<div class=card><div class=cifras>'
              f'<div class=cifra><b>{r["recetas"]}</b><span>recetas</span></div>'
              f'<div class=cifra><b>{r["ingredientes"]}</b><span>ingredientes</span></div>'
              f'<div class=cifra><b>{r["items"]}</b><span>cantidades</span></div>'
              f'<div class=cifra><b>{r["backend"]}</b><span>almacén · esquema {_e(r["esquema"])}</span></div>'
              '</div></div>'
              '<div class=card><h2 style="margin-top:0">Qué se administra aquí</h2>'
              '<p style="color:var(--mut);line-height:1.6;margin:0">'
              'Todo lo paramétrico: los <b>precios en CLP</b> con que se costea cada receta, las '
              '<b>kcal</b> de la estimación nutricional, el <b>grupo</b> y los <b>alérgenos</b> de cada '
              'ingrediente, las <b>aptitudes vegetariana y vegana</b> que deciden las recomendaciones '
              'por restricción, y las <b>recetas</b> con sus cantidades. '
              + ('También las <b>claves por web</b> y las <b>cuentas de usuario</b>. '
                 if admin else
                 'La gestión de <b>cuentas</b> y de <b>claves de API</b> queda reservada a los '
                 'administradores. ')
              + 'Los cambios rigen de inmediato: el agente de cocina lee estas mismas tablas.</p>'
              '</div>')
    return _marco("Panel", usuario, "/", cuerpo, msg, admin)


def _usuarios(actual: str, csrf: str, msg: str = "") -> bytes:
    """Gestión de las cuentas del sitio: clave, rol y alta/baja. `actual` es quien está logueado,
    para impedir que se quite a sí mismo el rol admin o se borre y deje el sistema sin administrador."""
    filas = ""
    for u in usuarios.listar():
        yo = u["usuario"] == actual
        pend = ('<span class=chip>debe cambiarla</span>' if u["debe_cambiar"]
                else '<span class=chip>clave propia</span>')
        rol = f'<b>{_e(u["rol"])}</b>' + (' <span class=chip>tú</span>' if yo else '')
        if yo:
            acciones_rol = '<span style="color:var(--mut);font-size:12px">—</span>'
            borrar = ''
        else:
            destino = "user" if u["rol"] == "admin" else "admin"
            acciones_rol = ('<form method=post action="/usuarios/rol" style="display:inline">'
                            f'<input type=hidden name=csrf value="{_e(csrf)}">'
                            f'<input type=hidden name=usuario value="{_e(u["usuario"])}">'
                            f'<input type=hidden name=rol value="{destino}">'
                            f'<button class=sec>Hacer {destino}</button></form>')
            borrar = ('<form method=post action="/usuarios/borrar" style="display:inline">'
                      f'<input type=hidden name=csrf value="{_e(csrf)}">'
                      f'<input type=hidden name=usuario value="{_e(u["usuario"])}">'
                      '<button class=del onclick="return confirm(\'¿Borrar esta cuenta? '
                      'No podrá volver a entrar.\')">Borrar</button></form>')
        filas += ('<tr>'
                  f'<td><b>{_e(u["usuario"])}</b></td><td>{rol}</td><td>{pend}</td>'
                  f'<td style="color:var(--mut);font-size:12px">{_e(u["ts"])}</td>'
                  '<td><form method=post action="/usuarios/reset" style="display:flex;gap:6px">'
                  f'<input type=hidden name=csrf value="{_e(csrf)}">'
                  f'<input type=hidden name=usuario value="{_e(u["usuario"])}">'
                  '<input name=nueva placeholder="clave nueva" style="width:150px">'
                  '<button>Resetear</button></form></td>'
                  f'<td style="white-space:nowrap">{acciones_rol} {borrar}</td></tr>')
    cuerpo = (
        '<div class=card><h2 style="margin-top:0">Nueva cuenta</h2>'
        '<form method=post action="/usuarios/crear"><div class=fila>'
        f'<input type=hidden name=csrf value="{_e(csrf)}">'
        '<div><label>Usuario</label><input name=usuario required></div>'
        '<div><label>Clave inicial (mínimo 6)</label><input name=clave required></div>'
        '<div><label>Rol</label><select name=rol><option value="user">user</option>'
        '<option value="admin">admin</option></select></div>'
        '<div><button>Crear</button></div></div></form>'
        '<p style="color:var(--mut);margin:12px 0 0">La persona deberá cambiar esa clave en su primer '
        'ingreso al sitio.</p></div>'
        '<div class=card><h2 style="margin-top:0">Cuentas</h2>'
        '<p style="color:var(--mut);margin:0 0 12px">Al resetear una clave, la persona queda obligada a '
        'cambiarla en su próximo ingreso. Las claves se guardan con PBKDF2 y salt: <b>nadie puede '
        'leerlas</b>, tampoco desde aquí — solo reemplazarlas. Sobre tu propia cuenta no puedes cambiar '
        'el rol ni borrarte, para no dejar el sistema sin administrador.</p>'
        '<div style="overflow-x:auto"><table><tr><th>Usuario</th><th>Rol</th><th>Estado</th>'
        '<th>Última modificación</th><th>Resetear clave</th><th></th></tr>' + filas + '</table></div></div>')
    return _marco("Usuarios", actual, "/usuarios", cuerpo, msg, True)


def _pausas(usuario: str, csrf: str, msg: str = "") -> bytes:
    """Objetivo: la página del kill switch (DOC-G09). Un formulario por agente: pausar si está activo,
    reactivar si está pausado. Solo rol admin (lo aplica la ruta). Salida: bytes (HTML)."""
    filas = ""
    for e in pausa.listar():
        if e["pausado"]:
            chip = '<span class=chip style="color:var(--bad);border-color:var(--bad)">PAUSADO</span>'
            detalle = (f'{_e(e.get("motivo"))}<br><span style="color:var(--mut);font-size:12px">'
                       f'{_e(e.get("usuario"))} · {_e(e.get("ts") or "")}</span>')
            if e["origen"] == "entorno":
                accion = ('<span style="color:var(--mut);font-size:12px">Pausado por AGENTES_PAUSADOS en '
                          'el servidor: se reactiva quitándolo de ahí.</span>')
            else:
                accion = ('<form method=post action="/pausas/reactivar"><div class=fila>'
                          f'<input type=hidden name=csrf value="{_e(csrf)}">'
                          f'<input type=hidden name=agente value="{_e(e["agente"])}">'
                          '<div><label>Motivo</label><input name=motivo required></div>'
                          '<div><label>Acta del comité</label><input name=acta required '
                          'placeholder="p. ej. acta N.º 12"></div>'
                          '<div><button>Reactivar</button></div></div></form>')
        else:
            chip = '<span class=chip style="color:var(--ok);border-color:var(--ok)">activo</span>'
            ultimo = (f'Última reactivación: {_e(e.get("motivo"))} · acta {_e(e.get("acta"))} · '
                      f'{_e(e.get("usuario"))} · {_e(e.get("ts"))}' if e.get("ts") else "Sin pausas registradas.")
            detalle = f'<span style="color:var(--mut);font-size:12px">{ultimo}</span>'
            accion = ('<form method=post action="/pausas/pausar"><div class=fila>'
                      f'<input type=hidden name=csrf value="{_e(csrf)}">'
                      f'<input type=hidden name=agente value="{_e(e["agente"])}">'
                      '<div><label>Motivo</label><input name=motivo required></div>'
                      '<div><button class=del onclick="return confirm(\'¿Pausar este agente? Dejará de '
                      'responder de inmediato.\')">Pausar</button></div></div></form>')
        filas += (f'<tr><td><b>{_e(e["agente"])}</b><br>{chip}</td><td>{detalle}</td>'
                  f'<td style="min-width:320px">{accion}</td></tr>')
    cuerpo = ('<div class=card><h2 style="margin-top:0">Kill switch</h2>'
              '<p style="color:var(--mut);margin:0 0 12px;line-height:1.6">Un agente pausado <b>no se '
              'invoca</b>: el coordinador responde que está pausado y deriva a una persona. Pausar exige '
              'un <b>motivo</b>. Reactivar exige el motivo y la <b>referencia al acta del comité</b> que lo '
              'aprobó. Cada cambio queda en la bitácora de eventos con tu usuario.</p>'
              '<div style="overflow-x:auto"><table><tr><th>Agente</th><th>Estado</th><th>Acción</th></tr>'
              + filas + '</table></div></div>')
    return _marco("Pausas", usuario, "/pausas", cuerpo, msg, True)


def _datos(usuario: str, csrf: str, msg: str = "") -> bytes:
    """Objetivo: la página de retención y borrado (DOC-G05, decisión D4). Solo rol admin (lo aplica la
    ruta). Salida: bytes (HTML).

    La tabla de plazos se **deriva** de `retencion.PLAZOS` y `retencion.SIN_PLAZO`: no se vuelve a
    escribir acá. Una pantalla que repite los números de la política se desincroniza de ella, y el
    síntoma es una pantalla que afirma un plazo que el sistema no aplica."""
    estado = retencion.purgar()   # en seco: esta página NO borra al mirarla

    politica = ""
    for tabla, (dias, _col, que) in sorted(retencion.PLAZOS.items()):
        d = estado["por_tabla"][tabla]
        politica += (f'<tr><td><b>{_e(tabla)}</b></td><td>{dias} días</td>'
                     f'<td>{_e(que)}</td><td style="text-align:right">{d["filas"]}</td>'
                     f'<td style="color:var(--mut)">{_e(d["limite"])}</td></tr>')
    for tabla, motivo in sorted(retencion.SIN_PLAZO.items()):
        politica += (f'<tr><td><b>{_e(tabla)}</b></td>'
                     f'<td><span class=chip>a pedido</span></td><td colspan=3 '
                     f'style="color:var(--mut)">{_e(motivo)}</td></tr>')

    aviso = ""
    if estado["sin_decidir"]:
        aviso = ('<p style="color:var(--bad);margin:12px 0 0">⚠ Sin plazo decidido: '
                 + _e(", ".join(estado["sin_decidir"]))
                 + '. Hay que decidirlo en <code>src/memoria/retencion.py</code>.</p>')

    purga = ('<form method=post action="/datos/purgar" style="margin-top:12px">'
             f'<input type=hidden name=csrf value="{_e(csrf)}">'
             f'<button class=del onclick="return confirm(\'Se borrarán {estado["total"]} fila(s) que '
             'pasaron su plazo. No se puede deshacer. ¿Seguir?\')">Purgar ahora '
             f'({estado["total"]})</button></form>') if estado["total"] else (
        '<p style="color:var(--mut);margin:12px 0 0">No hay nada que pasó su plazo: nada que purgar.</p>')

    # La lista sale de la UNIÓN de las cuentas y de quien tiene datos guardados. Con sólo las
    # cuentas, alguien dado de baja seguiría teniendo datos y esta pantalla no los alcanzaría — y es
    # la persona más probable que pida el borrado.
    con_cuenta = {u["usuario"] for u in usuarios.listar()}
    personas = ""
    for nombre in sorted(con_cuenta | set(retencion.personas_con_datos())):
        n = retencion.datos_de_usuario(nombre)
        sin_cuenta = ('' if nombre in con_cuenta else
                      ' <span class=chip style="color:var(--mut)">sin cuenta</span>')
        detalle = " · ".join(f"{k} {v}" for k, v in sorted(n["por_tabla"].items()) if v) or "nada guardado"
        boton = (f'<form method=post action="/datos/borrar"><input type=hidden name=csrf '
                 f'value="{_e(csrf)}"><input type=hidden name=objetivo value="{_e(nombre)}">'
                 f'<button class=del onclick="return confirm(\'Se borrarán {n["total"]} fila(s) de '
                 f'&quot;{_e(nombre)}&quot;, incluida su traza de auditoría. NO se borra la cuenta. '
                 'No se puede deshacer. ¿Seguir?\')">Borrar sus datos</button></form>'
                 ) if n["total"] else '<span style="color:var(--mut);font-size:12px">—</span>'
        personas += (f'<tr><td><b>{_e(nombre)}</b>{sin_cuenta}</td>'
                     f'<td style="color:var(--mut);font-size:12px">{_e(detalle)}</td>'
                     f'<td style="min-width:200px">{boton}</td></tr>')

    cuerpo = ('<div class=card><h2 style="margin-top:0">Retención de datos</h2>'
              '<p style="color:var(--mut);margin:0 0 12px;line-height:1.6">Cada tabla tiene un '
              '<b>plazo declarado</b>, y lo que lo pasa se borra. La purga corre <b>sola, una vez al '
              'día</b> (<code>recetario-purga.timer</code>); el botón de acá es para adelantarla. '
              'Abrir esta página <b>no borra nada</b>: lo que ves es un conteo.</p>'
              '<div style="overflow-x:auto"><table><tr><th>Tabla</th><th>Plazo</th><th>Qué guarda</th>'
              '<th style="text-align:right">Por purgar</th><th>Corte</th></tr>'
              + politica + '</table></div>' + aviso + purga + '</div>'
              '<div class=card><h2 style="margin-top:0">Borrado a pedido</h2>'
              '<p style="color:var(--mut);margin:0 0 12px;line-height:1.6">Borra <b>todo</b> lo '
              'guardado de una persona: sus conversaciones, su perfil y <b>su traza de auditoría</b>. '
              '<b>No</b> borra su cuenta —dar de baja a alguien es otro pedido, y se hace en la pestaña '
              'Usuarios—. Quién borró a quién queda registrado en los eventos, así que el hecho del '
              'borrado sobrevive aunque su contenido no.</p>'
              '<div style="overflow-x:auto"><table><tr><th>Usuario</th><th>Qué hay guardado</th>'
              '<th>Acción</th></tr>' + personas + '</table></div></div>')
    return _marco("Datos", usuario, "/datos", cuerpo, msg, True)


def _config(usuario: str, csrf: str, msg: str = "") -> bytes:
    g = estado.gemini()
    color = "ok" if g.get("ok") else ("bad" if g.get("ok") is False else "")
    txt = {True: "OK", False: "con problemas", None: "sin uso aún"}[g.get("ok")]
    banner = (f'<div class="msg {color}">Clave Gemini: <b>{txt}</b>'
              f'{" · " + _e(g.get("detalle")) if g.get("detalle") else ""}'
              f'{" · " + _e(g.get("ts")) if g.get("ts") else ""}</div>') if color else ""
    est = ajustes.estados()
    campos = ""
    etiquetas = {"GOOGLE_API_KEY": "Clave de Gemini", "API_KEY": "API_KEY del gateway",
                 "SMTP_PASS": "Clave del buzón de correo", "REDIS_URL": "URL de Redis (RAG, futuro)",
                 "RAG_BACKEND": "Backend del RAG (local|redis)", "REDIS_INDEX": "Índice del RAG",
                 "CLAVE_API_EXTERNA": "Clave de la API externa /api/chat (vacía = cerrada)"}
    for clave in ajustes.PERMITIDAS:
        en_entorno = bool(os.environ.get(clave))
        donde = ('<span class=chip>definida en el entorno (tiene prioridad)</span>' if en_entorno
                 else ('<span class=chip>definida aquí</span>' if est.get(clave)
                       else '<span class=chip>sin definir</span>'))
        campos += (f'<div style="margin-bottom:13px"><label>{_e(etiquetas.get(clave, clave))} '
                   f'<code>{clave}</code> {donde}</label>'
                   f'<input name="{clave}" type=password autocomplete=new-password '
                   'placeholder="(dejar vacío para no cambiar)"></div>')
    cuerpo = (banner +
              '<div class=card><h2 style="margin-top:0">Claves por web</h2>'
              '<p style="color:var(--mut);margin:0 0 14px;line-height:1.6">Ingreso <b>alternativo</b> de '
              'secretos, para no editar <code>/etc/recetario.env</code> (que requiere sudo). Si una clave '
              'ya está en el entorno del servicio, <b>esa tiene prioridad</b> y lo que guardes aquí no la '
              'reemplaza. Un campo vacío no cambia nada. Los valores no se muestran nunca: solo si están '
              'definidos o no.</p>'
              f'<form method=post action="/config"><input type=hidden name=csrf value="{_e(csrf)}">'
              + campos + '<button>Guardar</button></form></div>')
    return _marco("Claves", usuario, "/config", cuerpo, msg, True)


def _ingredientes(usuario: str, csrf: str, msg: str = "", admin: bool = False) -> bytes:
    filas = ""
    for i in bd_recetas.listar_ingredientes():
        opts = "".join(f'<option value="{g}"{" selected" if g == i["grupo"] else ""}>{g}</option>'
                       for g in bd_recetas.GRUPOS)
        filas += (
            '<tr><form method=post action="/ingredientes/guardar">'
            f'<input type=hidden name=csrf value="{_e(csrf)}">'
            f'<input type=hidden name=nombre value="{_e(i["nombre"])}">'
            f'<td><b>{_e(i["nombre"])}</b></td>'
            f'<td><input name=unidad value="{_e(i["unidad"])}" style="width:80px"></td>'
            f'<td><input name=precio_clp value="{_e(i["precio_clp"])}" style="width:85px"></td>'
            f'<td><input name=kcal value="{_e(i["kcal"])}" style="width:75px"></td>'
            # CAT-A3 · Merma en %: lo que se pierde al preparar. El costeo compra neta / (1 − merma).
            f'<td><input name=merma_pct value="{_e(round((i.get("merma") or 0) * 100, 1))}" '
            'style="width:65px" title="Porcentaje que se pierde al preparar (0 a 95)"></td>'
            # CAT-C5 · vida util y conservacion. 0 dias significa SIN DATO, no «se vence hoy».
            f'<td><input name=vida_util_dias value="{_e(i.get("vida_util_dias") or 0)}" '
            'style="width:60px" title="Dias que dura el insumo. 0 = SIN DATO, no «se vence hoy». '
            'Se cruza contra la fecha del evento del cliente."></td>'
            f'<td><input name=conservacion value="{_e(i.get("conservacion") or "")}" '
            'style="width:95px" placeholder="refrigerado" title="refrigerado · congelado · seco · ambiente"></td>'
            # CAT-A4 · cuando se reviso el precio. Vacio = nunca, y entonces no se puede declarar vigente.
            f'<td><input name=precio_actualizado_en value="{_e(i.get("precio_actualizado_en") or "")}" '
            'style="width:95px" placeholder="AAAA-MM-DD" title="Cuando se reviso el precio. '
            'Vacio = nunca: la valorizacion es estimacion, no precio vigente."></td>'
            # CAT-C3 · se INFORMAN, no se juzgan: no hay umbral de «dentro de pauta».
            f'<td><input name=carbohidratos_g value="{_e(i.get("carbohidratos_g") or 0)}" '
            'style="width:65px" title="Gramos por 1 unidad. Se informa, NO se evalua si esta dentro de pauta."></td>'
            f'<td><input name=azucares_g value="{_e(i.get("azucares_g") or 0)}" '
            'style="width:65px" title="Gramos por 1 unidad. Se informa, NO se evalua si esta dentro de pauta."></td>'
            f'<td><select name=grupo>{opts}</select></td>'
            f'<td style="text-align:center"><input type=checkbox name=apto_vegetariano value=1'
            f'{" checked" if i["apto_vegetariano"] else ""}></td>'
            f'<td style="text-align:center"><input type=checkbox name=apto_vegano value=1'
            f'{" checked" if i["apto_vegano"] else ""}></td>'
            f'<td><input name=alergenos value="{_e(i["alergenos"])}" placeholder="gluten,lactosa"></td>'
            # E1 · Esta casilla es lo que convierte «no se» en «no tiene». Sin marcarla, una
            # lista vacia significa SIN DATO y el sistema no afirma ausencia de nada.
            f'<td style="text-align:center" title="Marcar SOLO si el dato esta verificado. '
            f'Sin marcar, la lista vacia significa SIN DATO, no sin alergenos.">'
            f'<input type=checkbox name=dato_verificado value=1'
            f'{" checked" if i.get("alergenos_estado") == bd_recetas.ESTADO_DECLARADO else ""}>'
            '</td>'
            # Producto elaborado: lo declarado es lo que la categoria lleva siempre, y la marca
            # puede agregar mas. No apaga la afirmacion; agrega «confirmar la ficha».
            f'<td style="text-align:center" title="Producto elaborado: su formula la decide la '
            f'marca. Lo declarado es lo que ese tipo de producto lleva siempre; la ficha del '
            f'proveedor puede agregar mas.">'
            f'<input type=checkbox name=ficha_proveedor value=1'
            f'{" checked" if i.get("ficha_proveedor") else ""}>'
            '</td>'
            '<td style="white-space:nowrap"><button>Guardar</button></form> '
            '<form method=post action="/ingredientes/borrar" style="display:inline">'
            f'<input type=hidden name=csrf value="{_e(csrf)}">'
            f'<input type=hidden name=nombre value="{_e(i["nombre"])}">'
            '<button class=del onclick="return confirm(\'¿Borrar este ingrediente?\')">Borrar</button>'
            '</form></td></tr>')
    opts_nuevo = "".join(f'<option value="{g}">{g}</option>' for g in bd_recetas.GRUPOS)
    cuerpo = (
        '<div class=card><h2 style="margin-top:0">Nuevo ingrediente</h2>'
        f'<form method=post action="/ingredientes/guardar"><div class=fila>'
        f'<input type=hidden name=csrf value="{_e(csrf)}">'
        '<div><label>Nombre</label><input name=nombre required></div>'
        '<div><label>Unidad</label><input name=unidad placeholder="g, ml, unidad" required></div>'
        '<div><label>Precio CLP por unidad</label><input name=precio_clp value="0"></div>'
        '<div><label>kcal por unidad</label><input name=kcal value="0"></div>'
        '<div><label title="Porcentaje que se pierde al preparar (cáscara, hueso, evaporación)">'
        'Merma %</label><input name=merma_pct value="0"></div>'
        '<div><label title="Dias que dura el insumo. 0 = SIN DATO, no «se vence hoy».">'
        'Vida útil (días)</label><input name=vida_util_dias value="0"></div>'
        '<div><label>Conservación</label>'
        '<input name=conservacion placeholder="refrigerado"></div>'
        '<div><label title="Cuándo se revisó el precio. Vacío = nunca.">Precio revisado</label>'
        '<input name=precio_actualizado_en placeholder="AAAA-MM-DD"></div>'
        '<div><label title="Gramos por unidad. Se informa, NO se juzga si está dentro de pauta.">'
        'Carbohidratos (g)</label><input name=carbohidratos_g value="0"></div>'
        '<div><label title="Gramos por unidad. Se informa, NO se juzga si está dentro de pauta.">'
        'Azúcares (g)</label><input name=azucares_g value="0"></div>'
        f'<div><label>Grupo</label><select name=grupo>{opts_nuevo}</select></div>'
        '<div><label>Alérgenos (coma)</label><input name=alergenos placeholder="gluten"></div>'
        '<div><label title="Sin marcar, el ingrediente queda como SIN DATO y el sistema no '
        'afirma ausencia de alérgenos en las recetas que lo usan.">¿Dato verificado?</label>'
        '<input type=checkbox name=dato_verificado value=1></div>'
        '<div><label title="Producto elaborado cuya fórmula decide la marca (embutido, salsa, '
        'cubo de caldo, premezcla). Agrega el aviso de confirmar la ficha del proveedor.">'
        '¿Ficha del proveedor?</label>'
        '<input type=checkbox name=ficha_proveedor value=1></div>'
        '<div><label>Apto vegetariano</label><input type=checkbox name=apto_vegetariano value=1 checked></div>'
        '<div><label>Apto vegano</label><input type=checkbox name=apto_vegano value=1 checked></div>'
        '<div><button>Agregar</button></div></div></form></div>'
        '<div class=card><h2 style="margin-top:0">Ingredientes</h2>'
        '<p style="color:var(--mut);margin:0 0 12px">El <b>precio es por una unidad</b> de las que usa la '
        'receta, sin conversiones. La <b>merma</b> es el porcentaje que se pierde al preparar: el costeo '
        'paga la cantidad bruta, <code>neta / (1 − merma)</code>. El nombre no se edita: es la clave '
        'con que las recetas lo referencian.</p>'
        '<div style="overflow-x:auto"><table><tr><th>Ingrediente</th><th>Unidad</th><th>Precio CLP</th>'
        '<th>kcal</th><th title="Porcentaje que se pierde al preparar">Merma %</th>'
        '<th title="Días que dura el insumo. 0 = SIN DATO, no «se vence hoy»">Vida útil</th>'
        '<th>Conserv.</th>'
        '<th title="Cuándo se revisó el precio. Vacío = nunca">Precio rev.</th>'
        '<th title="Gramos por unidad. Se informa, no se juzga">Carb. g</th>'
        '<th title="Gramos por unidad. Se informa, no se juzga">Azúc. g</th>'
        '<th>Grupo</th><th>Veget.</th><th>Vegano</th><th>Alérgenos</th>'
        '<th title="Marcar solo si el dato de alérgenos está verificado. Sin marcar, '
        'la lista vacía significa SIN DATO, no «sin alérgenos».">¿Dato<br>verificado?</th>'
        '<th title="Producto elaborado: su fórmula la decide la marca. Agrega el aviso de '
        'confirmar la ficha del proveedor.">¿Ficha<br>proveedor?</th>'
        '<th></th></tr>'
        + filas + '</table></div></div>')
    return _marco("Ingredientes", usuario, "/ingredientes", cuerpo, msg, admin)


def _chip_gluten(c: dict) -> str:
    """Objetivo: el chip de gluten con sus TRES estados, no dos.
    Entradas: c (dict de bd_recetas.clasificar). Salida: HTML.

    Con el valor de texto, un `if c.get("sin_gluten")` seria True tambien para "no" y "no_se",
    y el administrador mostraria «sin gluten» en una receta que SI lo tiene. Por eso se compara
    el valor, no su veracidad."""
    v = c.get("sin_gluten")
    if v == "si":
        return '<span class=chip>sin gluten</span>'
    if v == "no":
        return '<span class=chip>CON gluten</span>'
    return ('<span class=chip title="falta el dato de alergenos de algun ingrediente">'
            'gluten: SIN DATO</span>')


def _chip_pasos(estado: str) -> str:
    """El estado del paso a paso de una receta, como chip para el listado.

    Va en el LISTADO y no sólo en el detalle porque con 76 recetas la pregunta que uno se hace es
    «¿cuáles me faltan?», y contestarla entrando a cada una no se hace. El color distingue de un
    vistazo lo firmado de lo que espera revisión."""
    from src.agente_cocinachilena import pasos as _pasos  # noqa: PLC0415

    etiqueta, color = {
        _pasos.SI: ("✓ revisado", "#1b7f3b"),
        _pasos.BORRADOR: ("borrador", "#a35b00"),
        _pasos.NO_APLICA: ("no lleva", "var(--mut)"),
    }.get(estado, ("sin pasos", "var(--mut)"))
    return f'<span class=chip style="color:{color}">{etiqueta}</span>'


def _estados_de_pasos() -> dict:
    """El estado del paso a paso de TODAS las recetas, en una consulta.

    En una sola porque el listado dibuja 76 filas: preguntarlo receta por receta son 76 viajes a la
    base para pintar una columna."""
    with bd_recetas._conn() as db:  # noqa: SLF001 - el admin opera sobre el catálogo a propósito
        return {f["nombre"]: f["pasos_estado"]
                for f in db.execute("SELECT nombre, pasos_estado FROM recetas").fetchall()}


def _recetas(usuario: str, csrf: str, msg: str = "", admin: bool = False) -> bytes:
    from src.agente_cocinachilena import pasos as _pasos  # noqa: PLC0415

    estados = _estados_de_pasos()
    filas = ""
    for r in bd_recetas.listar_recetas():
        c = bd_recetas.clasificar(r["nombre"])
        costo = bd_recetas.costear_receta(r["nombre"], 4)
        marcas = "".join(f'<span class=chip>{t}</span>' for k, t in
                         (("vegetariano", "vegetariano"), ("vegano", "vegano")) if c.get(k))
        marcas += _chip_gluten(c)
        marcas += "".join(f'<span class=chip>{_e(a)}</span>' for a in c.get("alergenos_declarados", []))
        filas += (f'<tr><td><a class=lnk href="/receta?nombre={quote(r["nombre"])}">'
                  f'<b>{_e(r["nombre"])}</b></a>'
                  f'<div style="color:var(--mut);font-size:12px">{_e(r["descripcion"])}</div></td>'
                  f'<td>{_e(r["porciones_base"])}</td>'
                  f'<td>${costo.get("por_persona_clp", 0):,}</td><td>{marcas}</td>'
                  f'<td>{_chip_pasos(estados.get(r["nombre"], _pasos.NO_SE))}</td>'
                  f'<td><a class=lnk href="/receta?nombre={quote(r["nombre"])}">Editar</a></td></tr>')
    cuerpo = (
        '<div class=card><h2 style="margin-top:0">Nueva receta</h2>'
        '<form method=post action="/recetas/guardar"><div class=fila>'
        f'<input type=hidden name=csrf value="{_e(csrf)}">'
        '<div><label>Nombre</label><input name=nombre required></div>'
        '<div><label>Porciones base</label><input name=porciones_base value="4"></div>'
        '<div style="grid-column:span 2"><label>Descripción</label><input name=descripcion></div>'
        '<div><button>Crear</button></div></div></form></div>'
        '<div class=card><h2 style="margin-top:0">Recetas</h2>'
        + _avance_de_pasos(estados) +
        '<div style="overflow-x:auto"><table><tr><th>Receta</th><th>Porciones</th>'
        '<th>Costo/persona</th><th>Clasificación</th><th>Pasos</th><th></th></tr>'
        + filas + '</table></div></div>')
    return _marco("Recetas", usuario, "/recetas", cuerpo, msg, admin)


def _avance_de_pasos(estados: dict) -> str:
    """Cuántas recetas tienen su paso a paso revisado, sobre el total.

    **Sólo las revisadas se le entregan a quien pregunta**, así que ésta es la cifra que dice cuánto
    del catálogo responde de verdad. Se deriva de los estados, no se lleva en ninguna parte."""
    from src.agente_cocinachilena import pasos as _pasos  # noqa: PLC0415

    total = len(estados)
    if not total:
        return ""
    revisadas = sum(1 for e in estados.values() if e == _pasos.SI)
    no_llevan = sum(1 for e in estados.values() if e == _pasos.NO_APLICA)
    pendientes = total - revisadas - no_llevan
    ancho = round(100 * (revisadas + no_llevan) / total)
    return (
        '<div style="margin-bottom:14px">'
        f'<div class=hint><b>{revisadas}</b> de <b>{total}</b> recetas con el paso a paso revisado'
        + (f" · {no_llevan} declarada{'s' if no_llevan != 1 else ''} sin preparación"
           if no_llevan else '')
        + (f" · {pendientes} espera{'n' if pendientes != 1 else ''} revisión" if pendientes else '')
        + '. <b>Sólo las revisadas</b> se le entregan a quien pregunta.</div>'
        '<div style="height:6px;background:#2a2a35;border-radius:3px;margin-top:6px;overflow:hidden">'
        f'<div style="height:6px;width:{ancho}%;background:#1b7f3b"></div></div></div>')


def _tarjeta_pasos(nombre: str, csrf: str, det: dict) -> str:
    """Objetivo: el editor del paso a paso de una receta, para el administrador.
    Entradas: nombre (str), csrf (str), det (dict) — lo que devuelve `ver_receta`.
    Salida: str — el HTML de la tarjeta.

    **Una fila = un formulario**, igual que los ingredientes: es el patrón que ya existe en esta
    pantalla y evita que un cambio en un paso arrastre a los demás.

    Las marcas (⚑) las pone `pasos.revisar`, y **no bloquean**: ordenan por dónde empezar a mirar.
    Revisar 76 recetas se hace si el trabajo viene priorizado; si no, se firma en bloque."""
    from src.agente_cocinachilena import bd_recetas as _bd, pasos as _pasos  # noqa: PLC0415

    info = _bd.ver_pasos(nombre)
    catalogo = [i["nombre"] for i in _bd.listar_ingredientes()]
    de_la_receta = [i["ingrediente"] for i in det["ingredientes"]]
    estado = info["estado"]

    etiqueta = {_pasos.NO_SE: "sin pasos",
                _pasos.BORRADOR: "borrador sin revisar",
                _pasos.SI: f'revisado por {info["revisado_por"]} · {info["revisado_en"]}',
                _pasos.NO_APLICA: "no lleva pasos"}.get(estado, estado)
    color = "#1b7f3b" if estado == _pasos.SI else ("#a35b00" if estado == _pasos.BORRADOR else "#555")

    filas = ""
    for n, texto in enumerate(info["pasos"], 1):
        avisos = _pasos.revisar(texto, de_la_receta, catalogo)
        marca = ("".join(f'<div class=hint style="color:#a35b00">⚑ {_e(a)}</div>' for a in avisos)
                 if avisos else "")
        oculto = (f'<input type=hidden name=csrf value="{_e(csrf)}">'
                  f'<input type=hidden name=receta value="{_e(nombre)}">'
                  f'<input type=hidden name=orden value="{n}">')
        filas += (
            '<tr><td style="vertical-align:top;width:34px"><b>' + str(n) + '</b></td>'
            '<td><form method=post action="/pasos/guardar" style="display:flex;gap:6px">'
            + oculto +
            f'<input name=texto value="{_e(texto)}" style="flex:1">'
            '<button>Guardar</button></form>' + marca + '</td>'
            '<td style="white-space:nowrap;vertical-align:top">'
            '<form method=post action="/pasos/mover" style="display:inline">' + oculto +
            '<input type=hidden name=direccion value=subir><button title="Subir">&#8593;</button></form> '
            '<form method=post action="/pasos/mover" style="display:inline">' + oculto +
            '<input type=hidden name=direccion value=bajar><button title="Bajar">&#8595;</button></form> '
            '<form method=post action="/pasos/borrar" style="display:inline">' + oculto +
            '<button class=del>Quitar</button></form></td></tr>')

    if not filas:
        filas = ('<tr><td colspan=3 class=hint>Esta receta no tiene pasos escritos. '
                 'Agrega el primero abajo, o declara que no lleva preparación.</td></tr>')

    acciones = (
        '<form method=post action="/pasos/estado" style="display:inline">'
        f'<input type=hidden name=csrf value="{_e(csrf)}">'
        f'<input type=hidden name=receta value="{_e(nombre)}">'
        '<input type=hidden name=estado value=si>'
        '<button' + (' disabled' if not info["pasos"] else '') + '>&#10003; Marcar como revisado'
        '</button></form> ')
    if estado == _pasos.SI:
        acciones += (
            '<form method=post action="/pasos/estado" style="display:inline">'
            f'<input type=hidden name=csrf value="{_e(csrf)}">'
            f'<input type=hidden name=receta value="{_e(nombre)}">'
            '<input type=hidden name=estado value=borrador>'
            '<button class=btn-ghost>Volver a borrador</button></form> ')
    if not info["pasos"]:
        acciones += (
            '<form method=post action="/pasos/estado" style="display:inline">'
            f'<input type=hidden name=csrf value="{_e(csrf)}">'
            f'<input type=hidden name=receta value="{_e(nombre)}">'
            '<input type=hidden name=estado value=no_aplica>'
            '<button class=btn-ghost>Esta receta no lleva pasos</button></form>')

    return (
        '<div class=card><h2 style="margin-top:0">Paso a paso</h2>'
        f'<div style="margin-bottom:10px"><span class=chip style="color:{color}">{_e(etiqueta)}</span>'
        '<form method=post action="/pasos/porciones" style="display:inline;margin-left:8px">'
        f'<input type=hidden name=csrf value="{_e(csrf)}">'
        f'<input type=hidden name=receta value="{_e(nombre)}">'
        'escritos para <input name=porciones style="width:60px" '
        f'value="{_e(info["porciones"])}"> porciones <button>Guardar</button></form></div>'
        '<div class=hint style="margin-bottom:10px">Sólo se muestran al agente los pasos '
        '<b>revisados</b>. Un borrador se ve, desde afuera, igual que una receta sin pasos.</div>'
        '<div style="overflow-x:auto"><table>' + filas + '</table></div>'
        '<form method=post action="/pasos/agregar" style="margin-top:12px;display:flex;gap:6px">'
        f'<input type=hidden name=csrf value="{_e(csrf)}">'
        f'<input type=hidden name=receta value="{_e(nombre)}">'
        '<input name=texto placeholder="texto del paso nuevo" style="flex:1">'
        '<button>Agregar</button></form>'
        f'<div style="margin-top:12px">{acciones}</div>'
        f'<div class=hint style="margin-top:10px">{_e(_pasos.NOTA_AL_PIE)}</div></div>')


def _receta(usuario: str, csrf: str, nombre: str, msg: str = "", admin: bool = False) -> bytes:
    det = bd_recetas.ver_receta(nombre)
    if det.get("nota"):
        return _marco("Receta", usuario, "/recetas", f'<div class="msg bad">{_e(det["nota"])}</div>',
                      "", admin)
    nombre = det["nombre"]
    costo = bd_recetas.costear_receta(nombre, det["porciones_base"])
    clas = bd_recetas.clasificar(nombre)
    nut = bd_recetas.info_nutricional(nombre, det["porciones_base"])
    detalle = {d["ingrediente"]: d for d in costo.get("detalle", [])}
    filas = ""
    for ing in det["ingredientes"]:
        d = detalle.get(ing["ingrediente"], {})
        filas += ('<tr><form method=post action="/items/guardar">'
                  f'<input type=hidden name=csrf value="{_e(csrf)}">'
                  f'<input type=hidden name=receta value="{_e(nombre)}">'
                  f'<input type=hidden name=ingrediente value="{_e(ing["ingrediente"])}">'
                  f'<td>{_e(ing["ingrediente"])}</td>'
                  f'<td><input name=cantidad value="{_e(ing["cantidad"])}" style="width:90px"></td>'
                  f'<td>{_e(ing["unidad"])}</td>'
                  f'<td>${d.get("costo_clp", 0):,}</td>'
                  '<td style="white-space:nowrap"><button>Guardar</button></form> '
                  '<form method=post action="/items/borrar" style="display:inline">'
                  f'<input type=hidden name=csrf value="{_e(csrf)}">'
                  f'<input type=hidden name=receta value="{_e(nombre)}">'
                  f'<input type=hidden name=ingrediente value="{_e(ing["ingrediente"])}">'
                  '<button class=del>Quitar</button></form></td></tr>')
    usados = {i["ingrediente"] for i in det["ingredientes"]}
    opts = "".join(f'<option value="{_e(i["nombre"])}">{_e(i["nombre"])} ({_e(i["unidad"])})</option>'
                   for i in bd_recetas.listar_ingredientes() if i["nombre"] not in usados)
    marcas = ("".join(f'<span class=chip>{t}</span>' for k, t in
                      (("vegetariano", "vegetariano"), ("vegano", "vegano")) if clas.get(k))
              + _chip_gluten(clas)) or '<span class=chip>sin marcas</span>'
    cuerpo = (
        f'<div class=card><h2 style="margin-top:0">{_e(nombre)}</h2>'
        '<form method=post action="/recetas/guardar"><div class=fila>'
        f'<input type=hidden name=csrf value="{_e(csrf)}">'
        f'<input type=hidden name=nombre value="{_e(nombre)}">'
        f'<div><label>Porciones base</label><input name=porciones_base value="{_e(det["porciones_base"])}"></div>'
        '<div style="grid-column:span 2"><label>Descripción</label>'
        f'<input name=descripcion value="{_e(det["descripcion"])}"></div>'
        '<div><button>Guardar</button></div></div></form>'
        f'<div style="margin-top:14px">{marcas}'
        f'<span class=chip>total ${costo.get("total_clp", 0):,}</span>'
        f'<span class=chip>${costo.get("por_persona_clp", 0):,} por persona</span>'
        f'<span class=chip>{nut.get("kcal_por_persona_aprox", 0)} kcal por persona</span></div></div>'
        '<div class=card><h2 style="margin-top:0">Ingredientes de la receta</h2>'
        '<div style="overflow-x:auto"><table><tr><th>Ingrediente</th><th>Cantidad</th><th>Unidad</th>'
        f'<th>Costo ({_e(det["porciones_base"])} pers.)</th><th></th></tr>' + filas + '</table></div>'
        '<form method=post action="/items/guardar" style="margin-top:14px"><div class=fila>'
        f'<input type=hidden name=csrf value="{_e(csrf)}">'
        f'<input type=hidden name=receta value="{_e(nombre)}">'
        f'<div><label>Agregar ingrediente</label><select name=ingrediente>{opts}</select></div>'
        '<div><label>Cantidad</label><input name=cantidad></div>'
        '<div><button>Agregar</button></div></div></form></div>'
        + _tarjeta_pasos(nombre, csrf, det) +
        '<div class=card><form method=post action="/recetas/borrar">'
        f'<input type=hidden name=csrf value="{_e(csrf)}">'
        f'<input type=hidden name=nombre value="{_e(nombre)}">'
        '<button class=del onclick="return confirm(\'¿Borrar la receta y sus ingredientes?\')">'
        'Borrar esta receta</button> <a class=lnk href="/recetas" style="margin-left:10px">Volver</a>'
        '</form></div>')
    return _marco(nombre, usuario, "/recetas", cuerpo, msg, admin)


# ── servidor ─────────────────────────────────────────────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):
    server_version = "recetario-admin"  # no revelar BaseHTTP/Python en la cabecera Server
    sys_version = ""

    def end_headers(self):
        sesion.poner_cabeceras_de_seguridad(self)
        super().end_headers()

    def log_message(self, formato, *args):  # noqa: A002
        pass  # los cambios quedan en la bitácora de eventos, no en stdout

    def _html(self, code: int, body: bytes, cookie: str | None = None):
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def _redirect(self, destino: str, cookie=None):  # noqa: ANN001 - str o lista de str
        self.send_response(303)
        self.send_header("Location", destino)
        for galleta in ([cookie] if isinstance(cookie, str) else (cookie or [])):
            self.send_header("Set-Cookie", galleta)
        self.end_headers()

    def _form(self) -> dict:
        largo = int(self.headers.get("Content-Length") or 0)
        if largo > 64_000:
            return {}
        datos = self.rfile.read(largo).decode("utf-8", "replace")
        return {k: v[0] for k, v in parse_qs(datos, keep_blank_values=True).items()}

    def _evento(self, usuario: str, texto: str) -> None:
        try:
            memoria.registrar_evento(usuario, texto)
        except Exception:  # noqa: BLE001 - la bitácora nunca debe tumbar una edición
            pass

    def do_GET(self):  # noqa: N802
        ruta = urlparse(self.path).path
        if ruta == "/salud":
            return self._html(200, b'{"estado":"ok"}')
        if ruta == "/salir":
            cab = self.headers.get("Cookie")
            return self._redirect(sesion.vuelve_al_portal(cab) or "/",
                                  cookie=[sesion.cerrar(cab, sesion.COOKIE_ADMIN), sesion.borrar_origen()])
        ses = sesion.de_cookie(self.headers.get("Cookie"), sesion.COOKIE_ADMIN)
        if not ses:
            return self._html(200, _login())
        u, csrf, admin = ses["usuario"], ses["csrf"], ses.get("admin", False)
        q = parse_qs(urlparse(self.path).query)
        msg = ""
        if q.get("ok"):
            msg = f'<div class="msg ok">{_e(q["ok"][0])}</div>'
        if q.get("error"):
            msg = f'<div class="msg bad">{_e(q["error"][0])}</div>'
        if ruta == "/ingredientes":
            return self._html(200, _ingredientes(u, csrf, msg, admin))
        if ruta == "/recetas":
            return self._html(200, _recetas(u, csrf, msg, admin))
        if ruta == "/receta":
            return self._html(200, _receta(u, csrf, (q.get("nombre") or [""])[0], msg, admin))
        if ruta in SOLO_ADMIN:
            if not admin:  # el permiso se aplica en la ruta, no solo ocultando la pestaña
                self._evento(u, f"admin: intento de entrar a {ruta} sin rol admin")
                return self._html(403, _marco("Sin permiso", u, "/", _SIN_PERMISO, "", admin))
            pagina = {"/usuarios": _usuarios, "/config": _config, "/pausas": _pausas,
                      "/datos": _datos}[ruta]
            return self._html(200, pagina(u, csrf, msg))
        return self._html(200, _panel(u, msg, admin))

    def do_POST(self):  # noqa: N802, C901
        ruta = urlparse(self.path).path
        if ruta == "/entrar-portal":
            usuario = sesion.entrar_con_vale("admin", self._form().get("vale") or "")
            if not usuario:
                return self._html(401, _login("El enlace del portal ya no sirve. Vuelve a intentarlo desde el portal."))
            if usuarios.debe_cambiar(usuario):
                return self._html(200, _login(
                    "Primero define tu clave definitiva en recetario.etmk.cl y vuelve a entrar aquí."))
            es_admin = usuarios.es_admin(usuario)
            tok = sesion.abrir(usuario, admin=es_admin)
            self._evento(usuario, "admin: ingreso desde el portal" + ("" if es_admin else " (sin rol admin)"))
            return self._redirect("/", cookie=[sesion.cookie(sesion.COOKIE_ADMIN, tok), sesion.cookie_origen()])
        if ruta == "/login":
            f = self._form()
            usuario, clave = (f.get("usuario") or "").strip(), f.get("clave") or ""
            if sesion.throttled(usuario):
                return self._html(429, _login("Demasiados intentos. Espera unos minutos."))
            if not sesion.autenticar("admin", usuario, clave):
                sesion.fallo(usuario)
                self._evento(usuario or "?", "admin: ingreso rechazado")
                return self._html(401, _login("Usuario o clave incorrectos."))
            if usuarios.debe_cambiar(usuario):
                return self._html(200, _login(
                    "Primero define tu clave definitiva en recetario.etmk.cl y vuelve a entrar aquí."))
            es_admin = usuarios.es_admin(usuario)
            tok = sesion.abrir(usuario, admin=es_admin)
            self._evento(usuario, "admin: ingreso" + ("" if es_admin else " (sin rol admin)"))
            return self._redirect("/", cookie=sesion.cookie(sesion.COOKIE_ADMIN, tok))

        ses = sesion.de_cookie(self.headers.get("Cookie"), sesion.COOKIE_ADMIN)
        if not ses:
            return self._html(200, _login())
        u, f = ses["usuario"], self._form()
        if f.get("csrf") != ses["csrf"]:
            return self._redirect("/?error=" + quote("Formulario vencido. Recarga la página."))

        destino, res = "/", {"ok": False, "error": "Acción desconocida."}
        if exige_admin(ruta) and not ses.get("admin", False):
            self._evento(u, f"admin: intento de {ruta} sin rol admin")
            return self._html(403, _marco("Sin permiso", u, "/", _SIN_PERMISO, "", False))
        if ruta == "/config":
            guardadas = [c for c in ajustes.PERMITIDAS if (f.get(c) or "").strip()
                         and ajustes.set(c, f[c].strip())]
            if guardadas:
                self._evento(u, "config: claves actualizadas (" + ", ".join(guardadas) + ")")
            res = {"ok": True} if guardadas else {"ok": False, "error": "No escribiste ninguna clave."}
            destino = "/config"
        elif ruta.startswith("/usuarios/"):
            destino = "/usuarios"
            objetivo = (f.get("usuario") or "").strip()
            if ruta == "/usuarios/reset":
                res = ({"ok": True} if usuarios.resetear_clave(objetivo, f.get("nueva", ""))
                       else {"ok": False, "error": "La clave debe tener al menos 6 caracteres."})
                if res["ok"]:
                    self._evento(u, f"usuarios: clave de «{objetivo}» reseteada")
            elif ruta == "/usuarios/crear":
                clave = f.get("clave", "")
                if len(clave) < 6:
                    res = {"ok": False, "error": "La clave inicial debe tener al menos 6 caracteres."}
                elif not objetivo:
                    res = {"ok": False, "error": "El nombre de usuario es obligatorio."}
                elif any(x["usuario"] == objetivo for x in usuarios.listar()):
                    res = {"ok": False, "error": f"El usuario «{objetivo}» ya existe."}
                else:
                    rol = f.get("rol") if f.get("rol") in ("admin", "user") else "user"
                    res = ({"ok": True} if usuarios.crear(objetivo, clave, rol=rol, debe_cambiar=1)
                           else {"ok": False, "error": "No se pudo crear (¿PostgreSQL caído?)."})
                    if res["ok"]:
                        self._evento(u, f"usuarios: cuenta «{objetivo}» creada con rol {rol}")
            elif ruta == "/usuarios/rol":
                if objetivo == u:
                    res = {"ok": False, "error": "No puedes cambiar tu propio rol."}
                else:
                    rol = f.get("rol", "")
                    res = ({"ok": True} if usuarios.cambiar_rol(objetivo, rol)
                           else {"ok": False, "error": "No se pudo cambiar el rol."})
                    if res["ok"]:
                        self._evento(u, f"usuarios: «{objetivo}» pasó a rol {rol}")
            elif ruta == "/usuarios/borrar":
                if objetivo == u:
                    res = {"ok": False, "error": "No puedes borrar tu propia cuenta."}
                else:
                    res = ({"ok": True} if usuarios.borrar(objetivo)
                           else {"ok": False, "error": "No se pudo borrar la cuenta."})
                    if res["ok"]:
                        self._evento(u, f"usuarios: cuenta «{objetivo}» borrada")
        elif ruta in ("/pausas/pausar", "/pausas/reactivar"):
            destino = "/pausas"
            agente = (f.get("agente") or "").strip()
            if ruta == "/pausas/pausar":
                res = pausa.pausar(agente, u, f.get("motivo", ""))
                if res["ok"]:
                    self._evento(u, f"kill switch: «{agente}» PAUSADO · motivo: {f.get('motivo', '').strip()[:200]}")
            else:
                res = pausa.reactivar(agente, u, f.get("motivo", ""), f.get("acta", ""))
                if res["ok"]:
                    self._evento(u, f"kill switch: «{agente}» REACTIVADO · acta: {f.get('acta', '').strip()[:80]}"
                                    f" · motivo: {f.get('motivo', '').strip()[:200]}")
        elif ruta in ("/datos/purgar", "/datos/borrar"):
            # DOC-G05 · las dos acciones de la política. Las dos dejan evento: el borrado a pedido
            # elimina la traza de la persona, así que el registro de QUIEN lo pidió es lo único que
            # queda, y tiene que quedar.
            destino = "/datos"
            if ruta == "/datos/purgar":
                r = retencion.purgar(aplicar=True)
                res = {"ok": True}
                self._evento(u, f"retención: purga manual · {r['total']} fila(s) · "
                                + ", ".join(f"{t}:{d['filas']}" for t, d in sorted(r["por_tabla"].items())))
            else:
                objetivo = (f.get("objetivo") or "").strip()
                r = retencion.borrar_datos_de_usuario(objetivo, aplicar=True)
                res = r if not r["ok"] else {"ok": True}
                if r["ok"]:
                    self._evento(u, f"retención: borrado a pedido de «{objetivo}» · {r['total']} "
                                    f"fila(s) · " + ", ".join(f"{t}:{n}" for t, n in sorted(r["por_tabla"].items())))

        elif ruta == "/ingredientes/guardar":
            destino = "/ingredientes"
            res = bd_recetas.guardar_ingrediente(
                f.get("nombre"), f.get("unidad"), f.get("precio_clp"), f.get("kcal"), f.get("grupo"),
                f.get("apto_vegetariano", 0), f.get("apto_vegano", 0), f.get("alergenos", ""),
                f.get("dato_verificado", 0), f.get("ficha_proveedor", 0), f.get("merma_pct"),
                f.get("vida_util_dias"), f.get("conservacion"), f.get("precio_actualizado_en"),
                f.get("carbohidratos_g"), f.get("azucares_g"))
            if res["ok"]:
                self._evento(u, f"catálogo: ingrediente «{f.get('nombre')}» guardado")
        elif ruta == "/ingredientes/borrar":
            destino = "/ingredientes"
            res = bd_recetas.borrar_ingrediente(f.get("nombre"))
            if res["ok"]:
                self._evento(u, f"catálogo: ingrediente «{f.get('nombre')}» borrado")
        elif ruta == "/recetas/guardar":
            res = bd_recetas.guardar_receta(f.get("nombre"), f.get("porciones_base"), f.get("descripcion", ""))
            destino = f"/receta?nombre={quote(res.get('nombre', ''))}" if res["ok"] else "/recetas"
            if res["ok"]:
                self._evento(u, f"catálogo: receta «{f.get('nombre')}» guardada")
        elif ruta == "/recetas/borrar":
            destino = "/recetas"
            res = bd_recetas.borrar_receta(f.get("nombre"))
            if res["ok"]:
                self._evento(u, f"catálogo: receta «{f.get('nombre')}» borrada")
        elif ruta.startswith("/pasos/"):
            # CAT-M3 · CAT-MB3 · el editor del paso a paso. Todas vuelven a la misma receta y todas
            # dejan su evento: firmar un procedimiento es un acto con nombre y hora, igual que
            # cambiar la declaración de alérgenos de un ingrediente.
            destino = f"/receta?nombre={quote(f.get('receta', ''))}"
            receta = f.get("receta", "")
            if ruta == "/pasos/agregar":
                res = bd_recetas.agregar_paso(receta, f.get("texto"))
                hecho = "paso agregado a"
            elif ruta == "/pasos/guardar":
                res = bd_recetas.guardar_paso(receta, f.get("orden"), f.get("texto"))
                hecho = f"paso {f.get('orden')} editado en"
            elif ruta == "/pasos/borrar":
                res = bd_recetas.borrar_paso(receta, f.get("orden"))
                hecho = f"paso {f.get('orden')} quitado de"
            elif ruta == "/pasos/mover":
                res = bd_recetas.mover_paso(receta, f.get("orden"), f.get("direccion"))
                hecho = f"paso {f.get('orden')} movido ({f.get('direccion')}) en"
            elif ruta == "/pasos/porciones":
                res = bd_recetas.fijar_porciones_pasos(receta, f.get("porciones"))
                hecho = f"pasos escritos para {f.get('porciones')} porciones en"
            elif ruta == "/pasos/estado":
                estado = f.get("estado", "")
                res = bd_recetas.fijar_estado_pasos(receta, estado, u)
                hecho = {"si": "pasos FIRMADOS en", "borrador": "pasos devueltos a borrador en",
                         "no_aplica": "declarado que NO lleva pasos:"}.get(estado, "pasos: ") 
            else:
                res = {"ok": False, "error": "Acción de pasos desconocida."}
                hecho = ""
            if res["ok"] and hecho:
                self._evento(u, f"catálogo: {hecho} «{receta}»")
        elif ruta in ("/items/guardar", "/items/borrar"):
            destino = f"/receta?nombre={quote(f.get('receta', ''))}"
            if ruta == "/items/guardar":
                res = bd_recetas.guardar_item(f.get("receta"), f.get("ingrediente"), f.get("cantidad"))
                accion = "fijado en"
            else:
                res = bd_recetas.borrar_item(f.get("receta"), f.get("ingrediente"))
                accion = "quitado de"
            if res["ok"]:
                self._evento(u, f"catálogo: «{f.get('ingrediente')}» {accion} «{f.get('receta')}»")

        sep = "&" if "?" in destino else "?"
        if res["ok"]:
            return self._redirect(f"{destino}{sep}ok=" + quote("Cambio guardado"))
        return self._redirect(f"{destino}{sep}error=" + quote(res.get("error", "No se pudo guardar")))


def main() -> None:
    """Levanta el sitio de administración (solo 127.0.0.1; se publica por el proxy de ISPConfig)."""
    bd_recetas.asegurar_bd()
    print(f"Administrador en http://{HOST}:{PORT} (login por sesión, solo rol admin)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
