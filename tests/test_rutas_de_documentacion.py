# --8<-- encabezado-grupo
# Archivo: tests/test_rutas_de_documentacion.py
# Objetivo: Que las rutas de documentación de API devuelvan 404 y no una redirección al login.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261218 1600
# Última modificación: 20261218 1600
# --8<-- fin-encabezado-grupo

"""**Por qué un 404 y no un 302.**

Este canal no publica documentación de API: no existe `/docs` ni `/openapi.json`. Pero el muro de
la sesión mandaba *todo* lo desconocido a `/login`, y un cliente que sigue redirecciones —el del
Agente Auditor lo hace— leía el **200 de la página de login** y lo contaba como «documentación
expuesta». El hallazgo era un artefacto de la redirección, no una fuga; y el 302 además afirmaba
algo falso: *«existe, pero autentícate»*.

Las dos cosas que estas pruebas sostienen, y que una línea movida rompe:

- que el 404 esté en `do_GET` y **no sólo** en `do_POST` — ese error ya ocurrió en este archivo
  (el ancla de reemplazo existía en las dos funciones) y lo encontró una prueba, no una lectura;
- que el 404 se devuelva **sin cookie**, es decir **antes** del muro de la sesión: si quedara
  después, volvería a redirigir y el hallazgo reaparecería.
"""
from __future__ import annotations

import threading
import urllib.error
import urllib.request

import pytest

from src.canales import web

# Las cinco que sondea el control API-007 del Agente Auditor (app/seguridad_api.py). Van escritas
# acá a propósito: es el contrato con un sistema externo, no un detalle interno que se pueda derivar.
RUTAS_QUE_SONDEA_EL_AUDITOR = ("/docs", "/openapi.json", "/redoc", "/swagger-ui.html", "/swagger.json")


def _servidor():  # noqa: ANN202
    from http.server import ThreadingHTTPServer  # noqa: PLC0415

    s = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def _get(servidor, ruta):  # noqa: ANN001, ANN202
    """Devuelve (código, url_final). `follow_redirects` queda activo a propósito: es lo que hace
    el cliente del auditor, y es justamente lo que convertía un 302 en un 200."""
    url = f"http://127.0.0.1:{servidor.server_address[1]}{ruta}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="GET"), timeout=10) as r:
            return r.status, r.url
    except urllib.error.HTTPError as e:
        return e.code, url


@pytest.mark.parametrize("ruta", RUTAS_QUE_SONDEA_EL_AUDITOR)
def test_la_ruta_de_documentacion_devuelve_404_sin_cookie(ruta):
    """**La prueba que cierra el hallazgo.** Sin cookie —como llega el auditor— y siguiendo
    redirecciones, ninguna de las cinco puede terminar en un 200."""
    s = _servidor()
    try:
        código, final = _get(s, ruta)
        assert código == 404, (
            f"{ruta} devolvió {código} y terminó en {final}. Si es 200 en /login, el 404 quedó "
            f"DESPUÉS del muro de la sesión: el auditor lo lee como documentación expuesta.")
        assert "login" not in final, f"{ruta} fue redirigida a {final} en vez de responder 404"
    finally:
        s.shutdown()


def test_el_404_esta_en_la_lista_del_canal():
    """Las cinco del auditor tienen que estar declaradas en el canal. Si alguien agrega una ruta a
    `RUTAS_SIN_DOCUMENTACION` está bien; si **saca** una de estas cinco, el hallazgo vuelve."""
    faltan = [r for r in RUTAS_QUE_SONDEA_EL_AUDITOR if r not in web.RUTAS_SIN_DOCUMENTACION]
    assert not faltan, f"el canal ya no responde 404 en: {faltan}"


def test_el_gateway_no_publica_su_esquema():
    """El gateway sólo escucha en 127.0.0.1, así que esto es defensa en profundidad — pero el
    esquema de OpenAPI *es* el mapa de la superficie y no hay motivo para servirlo."""
    from src.api.app import app  # noqa: PLC0415

    assert app.docs_url is None, "el gateway volvió a publicar /docs"
    assert app.redoc_url is None, "el gateway volvió a publicar /redoc"
    assert app.openapi_url is None, "el gateway volvió a publicar /openapi.json"


def test_una_ruta_cualquiera_sigue_yendo_al_login():
    """**El control de que el arreglo no se pasó de largo.** Sólo las rutas de documentación
    cambian: cualquier otra ruta desconocida tiene que seguir yendo al login, porque el muro de la
    sesión es lo que protege el canal. Si esto empieza a dar 404, se rompió el login."""
    s = _servidor()
    try:
        código, final = _get(s, "/una-ruta-que-no-existe")
        assert "login" in final or código in (401, 403), (
            f"/una-ruta-que-no-existe devolvió {código} y terminó en {final}: el muro de la sesión "
            f"dejó de actuar sobre las rutas normales")
    finally:
        s.shutdown()
