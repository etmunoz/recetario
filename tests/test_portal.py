# --8<-- encabezado-grupo
# Archivo: tests/test_portal.py
# Objetivo: La segunda puerta: entrar con cuenta del portal, llegar con un vale, y volver al portal al salir.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261219 2305
# Última modificación: 20261219 2305
# --8<-- fin-encabezado-grupo

"""Se levanta un portal de mentira de verdad —un servidor HTTP en un puerto libre— porque la espera, el
403 y «no contestó» no se prueban parcheando la función que los implementa. El doble cuenta las
consultas: varias pruebas demuestran su tesis comprobando que NADIE preguntó."""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from src.canales import portal, sesion
from src.config import usuarios

CLAVE_LOCAL = "ClaveLocal123"


class PortalDeMentira:
    def __init__(self, *, entra=True, usuario="ezequiel", token="token-chat", demora=0.0):
        self.entra, self.usuario, self.token, self.demora = entra, usuario, token, demora
        self.consultas: list[str] = []
        doble = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                doble.consultas.append(self.path)
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                time.sleep(doble.demora)
                if self.headers.get("X-Aplicacion-Token") != doble.token:
                    self.send_response(403); self.end_headers(); return
                cuerpo = json.dumps({"entra": True, "usuario": doble.usuario, "rol": "admin"}
                                    if doble.entra else {"entra": False}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(cuerpo))); self.end_headers(); self.wfile.write(cuerpo)

            def log_message(self, *a):  # noqa: ANN002
                pass

        self.httpd = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def cerrar(self):
        self.httpd.shutdown(); self.httpd.server_close()


@pytest.fixture
def cuenta_local(monkeypatch):
    """ezequiel existe aquí con clave propia; sin portal configurado."""
    for v in ("PORTAL_URL", "PORTAL_TOKEN_CHAT", "PORTAL_TOKEN_ADMIN", "PORTAL_TOKEN_MONITOR", "PORTAL_WEB"):
        monkeypatch.delenv(v, raising=False)
    if not usuarios.existe("ezequiel"):
        usuarios.crear("ezequiel", CLAVE_LOCAL, rol="admin", debe_cambiar=0)
    else:
        usuarios.cambiar_clave("ezequiel", CLAVE_LOCAL)
    sesion._INTENTOS.clear()


@pytest.fixture
def doble(monkeypatch, cuenta_local):
    d = PortalDeMentira()
    monkeypatch.setenv("PORTAL_URL", d.url); monkeypatch.setenv("PORTAL_TOKEN_CHAT", d.token)
    yield d
    d.cerrar()


def test_si_la_local_acierta_no_se_consulta_al_portal(doble):
    assert sesion.autenticar("chat", "ezequiel", CLAVE_LOCAL) is True
    assert doble.consultas == []


def test_local_falla_y_el_portal_dice_que_si_entra(doble):
    assert sesion.autenticar("chat", "ezequiel", "la-del-portal") is True
    assert doble.consultas == ["/api/verificar"]


def test_el_portal_no_reparte_cuentas_que_no_existen_aqui(doble):
    doble.usuario = "gustavo"
    assert sesion.autenticar("chat", "gustavo", "lo-que-sea") is False
    assert doble.consultas == []


def test_sin_portal_configurado_no_se_intenta_ninguna_conexion(cuenta_local):
    assert portal.configurado("chat") is False
    assert sesion.autenticar("chat", "ezequiel", "mala") is False


def test_cada_canal_usa_su_token(doble, monkeypatch):
    """El token del chat no sirve para el monitor: para el portal son aplicaciones distintas."""
    monkeypatch.setenv("PORTAL_TOKEN_MONITOR", "otro-token")
    assert sesion.autenticar("monitor", "ezequiel", "la-del-portal") is False   # 403 → no entra
    assert doble.consultas == ["/api/verificar"]


def test_un_portal_colgado_no_rompe_el_ingreso_y_vuelve_en_menos_de_tres_segundos(cuenta_local, monkeypatch):
    d = PortalDeMentira(demora=6.0)
    monkeypatch.setenv("PORTAL_URL", d.url); monkeypatch.setenv("PORTAL_TOKEN_CHAT", d.token)
    try:
        t0 = time.perf_counter()
        assert sesion.autenticar("chat", "ezequiel", "mala") is False
        assert time.perf_counter() - t0 < 3.0
    finally:
        d.cerrar()


def test_el_vale_devuelve_la_cuenta_real_y_sin_cuenta_no_devuelve_nada(doble):
    assert sesion.entrar_con_vale("chat", "x" * 43) == "ezequiel"
    doble.usuario = "gustavo"
    assert sesion.entrar_con_vale("chat", "x" * 43) is None
    assert doble.consultas == ["/api/canjear", "/api/canjear"]


def test_un_vale_vacio_no_gasta_la_espera(doble):
    assert sesion.entrar_con_vale("chat", "") is None
    assert doble.consultas == []


def test_la_csp_abre_la_vuelta_al_portal_solo_si_hay_portal(monkeypatch):
    monkeypatch.setenv("PORTAL_WEB", "https://portal.etmk.cl/aplicaciones")
    assert sesion._destinos_de_formulario() == "'self' https://portal.etmk.cl"
    monkeypatch.delenv("PORTAL_WEB")
    assert sesion._destinos_de_formulario() == "'self'"


def test_salir_vuelve_al_portal_solo_si_se_vino_de_alla_y_hay_portal_web(monkeypatch):
    monkeypatch.setenv("PORTAL_WEB", "https://portal.etmk.cl/aplicaciones")
    assert sesion.vuelve_al_portal("recsid=abc; recorigen=portal") == "https://portal.etmk.cl/aplicaciones"
    assert sesion.vuelve_al_portal("recsid=abc") is None
    monkeypatch.delenv("PORTAL_WEB")
    assert sesion.vuelve_al_portal("recorigen=portal") is None
