# --8<-- encabezado-grupo
# Archivo: tests/test_tarea2.py
# Objetivo: Pruebas de las piezas base del sistema sin secretos ni red (API_KEY, memoria, fichas, admin, correo).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Proyecto: Recetario para Servicios de Catering (derivado de tarea_2_curso_2; 2 agentes: cocina + administrador).
# Creación: 20261117 1811
# Última modificación: 20261127
# --8<-- fin-encabezado-grupo

"""Pruebas rápidas y deterministas (sin GOOGLE_API_KEY ni red) de la base del sistema.

Cubre: validación de API_KEY, memoria (allowlist/despachos/accesos/historial) — con `PG_DSN` vacío
se ejerce el **fallback InMem** (SQLite :memory:), hermético y sin tocar Postgres —, fichas (2 agentes),
herramientas del administrador y composición/allowlist del correo. No llama a Gemini ni a servicios de red.
"""
import importlib


def _bd_inmem(monkeypatch):
    """Carga `src.memoria.bd` forzando el fallback InMem (PG_DSN vacío) y una BD volátil fresca."""
    monkeypatch.setenv("PG_DSN", "")  # fuerza el fallback volátil (hermético, sin Postgres)
    from src.memoria import bd
    importlib.reload(bd)  # reinicia el singleton InMem -> store vacío por test
    return bd


def test_api_key_clave_valida():
    from src.api import claves
    assert claves.clave_valida("abc123", "abc123") is True
    assert claves.clave_valida("abc123", "otra") is False
    assert claves.clave_valida(None, "abc123") is False
    assert claves.clave_valida("abc123", "") is False


def test_memoria(monkeypatch):
    bd = _bd_inmem(monkeypatch)
    # allowlist
    bd.registrar_destinatario("  Uno@Example.com ", "Uno")
    assert bd.es_destinatario_permitido("uno@example.com") is True
    assert bd.es_destinatario_permitido("no@example.com") is False
    assert bd.baja_destinatario("uno@example.com") is True
    assert bd.es_destinatario_permitido("uno@example.com") is False
    # despachos
    did = bd.registrar_despacho("uno@example.com", "Asunto", "enviado")
    assert isinstance(did, int) and did > 0
    assert bd.despachos()[0]["estado"] == "enviado"
    # historial
    bd.guardar_mensaje("s1", "usuario", "hola")
    assert bd.historial("s1")[0]["contenido"] == "hola"
    # accesos + resumen
    bd.registrar_acceso("/agentes", "GET", 401, False)
    bd.registrar_acceso("/agentes", "GET", 200, True)
    r = bd.resumen_accesos()
    assert r["total"] == 2 and r["permitido"] == 1 and r["rechazado"] == 1


def test_memoria_fallback_volatil(monkeypatch):
    # sin PG_DSN, el backend activo es el fallback volátil InMem y NO es durable
    bd = _bd_inmem(monkeypatch)
    est = bd.estado()
    assert est["backend"] == "mem" and est["durable"] is False


def test_perfil_usuario(monkeypatch):
    bd = _bd_inmem(monkeypatch)
    bd.guardar_perfil("ezequiel", nombre="Eze", idioma="es")
    p = bd.obtener_perfil("ezequiel")
    assert p["nombre"] == "Eze" and p["idioma"] == "es" and p["saludo"] is None
    bd.guardar_perfil("ezequiel", saludo="hola")  # actualiza solo saludo
    p2 = bd.obtener_perfil("ezequiel")
    assert p2["nombre"] == "Eze" and p2["saludo"] == "hola"
    assert bd.obtener_nombre("ezequiel") == "Eze"


def test_fichas_dos_agentes():
    from src.fichas import FICHAS
    assert len(FICHAS) == 2
    for g in ("agente_cocinachilena", "agente_administrador"):
        assert g in FICHAS and FICHAS[g]["name"] and FICHAS[g]["description"]


def test_administrador_tools():
    from src.agente_administrador import herramientas as h
    lista = h.listar_agentes.invoke({})
    ids = {a["agente"] for a in lista}
    assert "agente_administrador" not in ids  # no se lista a sí mismo
    assert ids == {"agente_cocinachilena"} and len(lista) == 1
    d = h.describir_agente.invoke({"nombre": "agente_cocinachilena"})
    assert d["agente"] == "agente_cocinachilena"
    assert "error" in h.describir_agente.invoke({"nombre": "agente_inexistente"})


def test_correo(monkeypatch):
    bd = _bd_inmem(monkeypatch)
    monkeypatch.setenv("SMTP_USER", "")  # hermetico: sin credenciales SMTP (ignora un .env local)
    monkeypatch.setenv("SMTP_PASS", "")
    from src.canales import correo, grafo_imagen
    importlib.reload(correo)  # re-lee SMTP_* (ahora vacios) -> ruta "no configurado"
    # composición: HTML con ruta + grafo
    html, texto = correo.componer("receta de pastel de choclo?", "Cuesta $X por persona",
                                   ["supervisor", "agente_local"], "agente_cocinachilena")
    assert "Ruta de los agentes" in html and "Grafo del coordinador" in html
    assert "supervisor" in texto
    # allowlist: a un no registrado -> rechazado (no toca SMTP ni red)
    res = correo.enviar("nadie@x.com", "A", "q", "r", ["supervisor"], "agente_cocinachilena")
    assert res["ok"] is False and "allowlist" in res["error"]
    # registrado pero sin SMTP (evitamos red del grafo con monkeypatch) -> no_configurado
    monkeypatch.setattr(grafo_imagen, "png_coordinador", lambda: None)
    bd.registrar_destinatario("dest@etmk.cl", "Dest")
    res2 = correo.enviar("dest@etmk.cl", "A", "q", "r", ["supervisor"], "agente_cocinachilena")
    assert res2["ok"] is False and "no configurado" in res2["error"]


def test_consulta_rechaza_pregunta_vacia():
    # una pregunta vacía no debe llegar al coordinador
    import pytest
    from pydantic import ValidationError
    from src.api.app import Consulta
    for vacia in ("", "   "):
        with pytest.raises(ValidationError):
            Consulta(pregunta=vacia)
    assert Consulta(pregunta="  hola ").pregunta == "hola"


def test_web_cabeceras_seguridad(tmp_path, monkeypatch):
    # X-Frame-Options/nosniff presentes y sin exponer la versión de Python
    import threading
    import urllib.request
    from http.server import ThreadingHTTPServer
    monkeypatch.setenv("USUARIOS_DB", str(tmp_path / "u.sqlite"))
    monkeypatch.setenv("PG_DSN", "")
    from src.canales import web
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}/login") as r:
            h = r.headers
        assert h["X-Frame-Options"] == "DENY"
        assert h["X-Content-Type-Options"] == "nosniff"
        assert "Python" not in h["Server"]
    finally:
        srv.shutdown()


def test_ultimo_agente_memoria_durable(monkeypatch):
    # memoria de corto plazo: el seguimiento lee el agente del último turno del store
    bd = _bd_inmem(monkeypatch)
    hilo = "ezequiel:sesionX"
    bd.guardar_mensaje(hilo, "usuario", "receta del pastel de choclo?")
    bd.guardar_mensaje(hilo, "asistente", "[Agente de Cocina Chilena] …", agente="Agente de Cocina Chilena")
    bd.guardar_mensaje(hilo, "usuario", "y el costo?")
    assert bd.ultimo_agente(hilo) == "Agente de Cocina Chilena"
    assert bd.ultimo_agente("hilo:inexistente") is None
