# --8<-- encabezado-grupo
# Archivo: src/canales/monitor.py
# Objetivo: Monitor/backoffice de operacion: accesos, despachos, destinatarios, historial y estado Gemini.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261117 1629
# Última modificación: 20261219 2325
# --8<-- fin-encabezado-grupo

"""Monitor/backoffice de operación (stdlib http.server, login Basic Auth).

Vistas: `/` (panel: estado de la clave Gemini, accesos 200/401, despachos, allowlist, historial) y
El ingreso de secretos por web se movio al Administrador (`/config` de administradorrecetario), donde
prioridad). Cambiar la GOOGLE_API_KEY requiere reiniciar recetario-langgraph y recetario-api para aplicar.
"""
from __future__ import annotations

import html as _html
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.canales import sesion
from src.config import estado, usuarios
from src.api import limites as _limites
from src.memoria import bd as memoria

HOST = os.environ.get("MONITOR_HOST", "127.0.0.1")
PORT = int(os.environ.get("MONITOR_PORT", "8812"))
# MONITOR_USER/MONITOR_PASS quedaron sin uso: el monitor ya no usa Basic Auth con una credencial
# compartida, sino el MISMO login por usuario que el chat y el administrador (src/config/usuarios.py).

_ESTILO = """<style>
 body{font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;max-width:960px;margin:0 auto;padding:16px;color:#222;background:#fafafa}
 h1{font-size:20px} h2{font-size:16px;margin-top:26px} a{color:#0a7}
 .cards{display:flex;gap:12px;flex-wrap:wrap} .card{background:#fff;border:1px solid #e3e3e3;border-radius:10px;padding:12px 16px;min-width:120px}
 .card b{font-size:24px;display:block} .ok{color:#0a6} .no{color:#c0392b}
 table{border-collapse:collapse;width:100%;background:#fff;margin-top:8px;font-size:13px}
 th,td{border:1px solid #e3e3e3;padding:6px 8px;text-align:left} th{background:#f3f3f3}
 .vacio{color:#999;text-align:center} .foot{color:#999;font-size:12px;margin-top:24px}
 form.cfg{background:#fff;border:1px solid #e3e3e3;border-radius:10px;padding:16px;max-width:520px}
 form.cfg label{display:block;margin:12px 0 4px} form.cfg input{width:100%;box-sizing:border-box;padding:9px;border:1px solid #ccc;border-radius:8px}
 form.cfg button{margin-top:14px;padding:10px 16px;border:0;border-radius:8px;background:#0b5;color:#fff;cursor:pointer}
 .aviso{background:#dff3e6;color:#0a6;padding:10px 12px;border-radius:8px;margin:10px 0}
 .nota{background:#fff8e1;color:#8a6d00;padding:10px 12px;border-radius:8px;margin:10px 0;font-size:13px}
.cabecera{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}.cabecera h1{margin:0}.salir{font-size:14px;color:#555;text-decoration:none;border:1px solid #ccc;border-radius:8px;padding:7px 12px}.salir:hover{color:#111;border-color:#888}
</style>"""


def _banner_gemini() -> str:
    g = estado.gemini()
    ts = g.get("ts") or ""
    if g["ok"] is True:
        return f'<div class="aviso">Clave Gemini: OK <span style="color:#888">({ts})</span></div>'
    if g["ok"] is False:
        det = _html.escape(g.get("detalle") or "error")
        # "sin saldo" (402) y "cuota" (429) se arreglan distinto: el aviso dice cuál es cuál.
        if "saldo" in det.lower():
            accion = ('Compra creditos en <b>AI Studio &rarr; Facturacion &rarr; Comprar creditos</b>. '
                      'Esperar NO lo arregla, y el saldo es comun a todas las claves de la cuenta.')
        elif "cuota" in det.lower() or "429" in det:
            accion = ('Es el limite de frecuencia del nivel: suele pasarse en unos minutos. '
                      'Si persiste, sube de nivel o usa otra clave.')
        else:
            accion = 'Revisa la clave en el <a href="https://administradorrecetario.etmk.cl/config">Administrador</a>.'
        return (f'<div class="nota" style="background:#fdecea;color:#c0392b">&#9888; Clave Gemini: '
                f'{det} &mdash; desde {ts}. {accion}</div>')
    return '<div class="nota">Clave Gemini: sin uso aun.</div>'


def _tabla(cols, filas, claves) -> str:
    th = "".join(f"<th>{_html.escape(c)}</th>" for c in cols)
    if not filas:
        return f"<table><tr>{th}</tr><tr><td colspan={len(cols)} class=vacio>&mdash; sin registros &mdash;</td></tr></table>"
    trs = ""
    for f in filas:
        trs += "<tr>" + "".join(f"<td>{_html.escape(str(f.get(k, '')))}</td>" for k in claves) + "</tr>"
    return f"<table><tr>{th}</tr>{trs}</table>"


def _bloque_trazas() -> str:
    """DOC-G08 · las últimas decisiones y lo que se puede afirmar sobre ellas.

    El resumen informa **`sin dato` aparte** en vez de promediar sobre las filas que sí lo tienen: un
    promedio calculado sobre la mitad, presentado como el promedio, es una cifra falsa. Y nombra lo
    que esta traza **no** puede saber —qué herramientas llamó el agente—, porque una traza que calla
    lo que no sabe se lee como si lo supiera."""
    try:
        from src.memoria import trazas  # noqa: PLC0415

        r = trazas.resumen()
        filas = trazas.ultimas(30)
    except Exception as error:  # noqa: BLE001
        return (f"<h2>Decisiones (traza)</h2><p class=no>No pude leer las trazas "
                f"({type(error).__name__}). <b>NO SE</b> cuantas hubo.</p>")
    lim = _limites.declarados()
    def _o(valor, sufijo=""):
        return f"{valor}{sufijo}" if valor is not None else "<span class=no>sin dato</span>"
    return f"""<h2>Decisiones (traza &middot; DOC-G08)</h2>
<div class=cards>
  <div class=card>Decisiones<b>{r['decisiones']}</b></div>
  <div class=card>Latencia media<b>{_o(r['latencia_ms_media'], ' ms')}</b><span class=no style="font-size:11px">{f" ({r['sin_latencia']} sin dato)" if r['sin_latencia'] else ""}</span></div>
  <div class=card>Tokens del ruteo<b>{_o(r['tokens_total'])}</b></div>
  <div class=card>Costo CLP (parcial)<b>{_o(r['costo_clp_total'])}</b></div>
  <div class=card>Sin tokens<b class=no>{r['sin_tokens']}</b></div>
</div>
<p>Por resultado: {", ".join(f"<b>{k}</b> {v}" for k, v in sorted(r['por_resultado'].items())) or "&mdash;"}.
<br>Herramientas que llamo el agente: <b>{r['herramientas_llamadas']}</b> &mdash; el coordinador habla
por A2A y recibe el texto final; lo que el agente hizo adentro no viaja en esa respuesta.
<br>Los tokens y el costo son <b>PARCIALES</b>: cubren {", ".join(r['uso_cubre'])} &mdash; la llamada
del supervisor para decidir el agente. La respuesta la genera el agente dentro de langgraph, invocado
por A2A, y <b>sus tokens no vuelven</b>. Leer esta cifra como el gasto de la consulta la SUBESTIMA.
<br>Costo en blanco = no hay precio declarado (<code>PRECIO_POR_MTOKEN_CLP</code>).
<b>En blanco significa &laquo;no se sabe&raquo;, no cero.</b></p>
<p>Limites vigentes (DOC-G11/G16): consulta &le; <b>{lim['max_caracteres_consulta']}</b> caracteres
(~{lim['max_tokens_consulta_estimado']} tokens estimados) &middot; pasos &le; <b>{lim['max_pasos_grafo']}</b>
&middot; respuesta &le; <b>{lim['max_tokens_respuesta']}</b> tokens &middot; ritmo
<b>{lim['ritmo_max_usuario']}</b>/usuario y <b>{lim['ritmo_max_global']}</b> en total cada
{lim['ritmo_ventana_s']} s. Contador de ritmo: {lim['contador_de_ritmo']}.
<br>{lim['limite_por_ip']}.</p>
{_tabla(['Fecha','Hilo','Modelo','Version','Elegido','Ruta','ms','Tok.in','Tok.out','Resultado'], filas,
        ['ts','hilo','modelo','version','elegido','ruta','latencia_ms','tokens_entrada','tokens_salida','resultado'])}"""


def _pagina_panel() -> bytes:
    r = memoria.resumen_accesos()
    dest = memoria.listar_destinatarios(solo_activos=False)
    html = f"""<!doctype html><html lang=es><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>Monitor &middot; Recetario</title>{_ESTILO}</head><body>
<div class=cabecera><h1>Monitor de operacion &mdash; Recetario para Catering</h1><a class=salir href="/salir">Salir</a></div>
<p>&#9881; Las claves por web se administran en <a href="https://administradorrecetario.etmk.cl/config">el Administrador</a> (acceso por usuario con rol admin).</p>
{_banner_gemini()}
<div class=cards>
  <div class=card>Accesos<b>{r['total']}</b></div>
  <div class=card>Permitidos<b class=ok>{r['permitido']}</b></div>
  <div class=card>Sin clave (401)<b class=no>{r['sin_clave']}</b></div>
  <div class=card>Frenados por ritmo (429)<b class=no>{r['por_ritmo']}</b></div>
  <div class=card>Otros rechazos<b class=no>{r['rechazado'] - r['sin_clave'] - r['por_ritmo']}</b></div>
  <div class=card>Destinatarios<b>{len(dest)}</b></div>
</div>
{_bloque_trazas()}
<h2>Accesos al gateway (recientes)</h2>
{_tabla(['Fecha','Metodo','Ruta','Status','API_KEY'], memoria.accesos(40), ['ts','metodo','ruta','status','con_api_key'])}
<h2>Despachos de correo</h2>
{_tabla(['Fecha','Destinatario','Asunto','Estado'], memoria.despachos(40), ['ts','destinatario','asunto','estado'])}
<h2>Destinatarios (allowlist)</h2>
{_tabla(['Correo','Nombre','Activo','Alta'], dest, ['correo','nombre','activo','alta_ts'])}
<h2>Eventos de usuario (sesiones)</h2>
{_tabla(['Fecha','Usuario','Evento'], memoria.eventos(40), ['ts','usuario','evento'])}
<h2>Historial de conversacion (reciente)</h2>
{_tabla(['Fecha','Sesion','Rol','Agente','Contenido'], memoria.historial_reciente(30), ['ts','sesion','rol','agente','contenido'])}
<p class=foot><a href="/salir">Cerrar sesion</a> &middot; fail2ban se gestiona a nivel de servidor (requiere administrador). Horas en America/Santiago.</p>
</body></html>"""
    return html.encode()


def _pagina_login(error: str = "") -> bytes:
    """Login del monitor: el mismo usuario y clave del chat y del administrador."""
    err = f'<p class="no">{_html.escape(error)}</p>' if error else ""
    return (f"""<!doctype html><html lang=es><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>Ingreso &middot; Monitor</title>{_ESTILO}</head><body>
<h1>Monitor del Recetario</h1>
<p class=nota>Entra con tu <b>mismo usuario y clave</b> del sitio y del administrador.</p>
<form method=post action="/login" class=cfg>
  <label>Usuario</label><input name=usuario autofocus autocomplete=username>
  <label>Clave</label><input name=clave type=password autocomplete=current-password>
  {err}
  <button type=submit>Entrar</button>
</form>
</body></html>""").encode()


class Handler(BaseHTTPRequestHandler):
    server_version = "recetario-monitor"  # no revelar BaseHTTP/Python en la cabecera Server
    sys_version = ""

    def end_headers(self):
        sesion.poner_cabeceras_de_seguridad(self)
        super().end_headers()

    def _html(self, code, body, cookie=None):
        self.send_response(code); self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers(); self.wfile.write(body)

    def _redirect(self, destino, cookie=None):
        self.send_response(303); self.send_header("Location", destino)
        for galleta in ([cookie] if isinstance(cookie, str) else (cookie or [])):
            self.send_header("Set-Cookie", galleta)
        self.end_headers()

    def do_GET(self):  # noqa: N802
        ruta = urllib.parse.urlparse(self.path).path
        if ruta == "/salud":
            return self._html(200, b'{"estado":"ok"}')
        if ruta == "/salir":
            cab = self.headers.get("Cookie")
            return self._redirect(sesion.vuelve_al_portal(cab) or "/",
                                  cookie=[sesion.cerrar(cab, sesion.COOKIE_MONITOR), sesion.borrar_origen()])
        if not sesion.de_cookie(self.headers.get("Cookie"), sesion.COOKIE_MONITOR):
            return self._html(200, _pagina_login())
        return self._html(200, _pagina_panel())

    def do_POST(self):  # noqa: N802
        ruta = urllib.parse.urlparse(self.path).path
        if ruta not in ("/login", "/entrar-portal"):
            return self._html(404, b"<p>no encontrado</p>")
        n = int(self.headers.get("Content-Length", "0") or 0)
        datos = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace")) if n else {}
        if ruta == "/entrar-portal":
            usuario = sesion.entrar_con_vale("monitor", datos.get("vale", [""])[0] or "")
            if not usuario:
                return self._html(401, _pagina_login("El enlace del portal ya no sirve. Vuelve a intentarlo desde el portal."))
            if usuarios.debe_cambiar(usuario):
                return self._html(200, _pagina_login(
                    "Primero define tu clave definitiva en recetario.etmk.cl y vuelve a entrar aquí."))
            tok = sesion.abrir(usuario, admin=usuarios.es_admin(usuario))
            try:
                memoria.registrar_evento(usuario, "monitor: ingreso desde el portal")
            except Exception:  # noqa: BLE001
                pass
            return self._redirect("/", cookie=[sesion.cookie(sesion.COOKIE_MONITOR, tok), sesion.cookie_origen()])
        usuario = (datos.get("usuario", [""])[0] or "").strip()
        clave = datos.get("clave", [""])[0] or ""
        if sesion.throttled(usuario):
            return self._html(429, _pagina_login("Demasiados intentos. Espera unos minutos."))
        if not sesion.autenticar("monitor", usuario, clave):
            sesion.fallo(usuario)
            try:
                memoria.registrar_evento(usuario or "?", "monitor: ingreso rechazado")
            except Exception:  # noqa: BLE001
                pass
            return self._html(401, _pagina_login("Usuario o clave incorrectos."))
        if usuarios.debe_cambiar(usuario):
            return self._html(200, _pagina_login(
                "Primero define tu clave definitiva en recetario.etmk.cl y vuelve a entrar aquí."))
        tok = sesion.abrir(usuario, admin=usuarios.es_admin(usuario))
        try:
            memoria.registrar_evento(usuario, "monitor: ingreso")
        except Exception:  # noqa: BLE001
            pass
        return self._redirect("/", cookie=sesion.cookie(sesion.COOKIE_MONITOR, tok))

    def log_message(self, *a):
        return


def main() -> None:
    print(f"Monitor en http://{HOST}:{PORT} (login por sesión, mismo usuario del sitio)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
