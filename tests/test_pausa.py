# --8<-- encabezado-grupo
# Archivo: tests/test_pausa.py
# Objetivo: Pruebas del kill switch por agente (DOC-G09): protocolo, modo de falla y efecto en el coordinador.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 2200
# Última modificación: 20261130 2200
# --8<-- fin-encabezado-grupo

"""Pruebas del kill switch (DOC-G09 · auditoría AUD-2E9A9EA757).

Sin red ni PostgreSQL: el almacén de pausas va al fallback volátil. El coordinador se prueba con un
agente falso que **falla si se le invoca**: la pausa tiene que frenar antes de llamar al agente.
"""
import importlib

import pytest

from src.config import pausa


@pytest.fixture(autouse=True)
def _pausas_limpias(monkeypatch):
    """Cada prueba parte sin pausas: el almacén volátil vive en la instancia, y un reload lo vacía."""
    monkeypatch.delenv("AGENTES_PAUSADOS", raising=False)
    importlib.reload(pausa)
    yield
    importlib.reload(pausa)


def test_sin_registro_el_agente_esta_activo():
    """Prueba: un agente que nunca se pausó no está pausado."""
    assert pausa.esta_pausado("agente_cocinachilena") is False


def test_pausar_exige_motivo():
    """Protocolo: no se pausa sin motivo, y sin motivo no queda pausado."""
    assert pausa.pausar("agente_cocinachilena", "ezequiel", "")["ok"] is False
    assert pausa.esta_pausado("agente_cocinachilena") is False


def test_pausar_y_reactivar_con_acta():
    """Protocolo: se pausa con motivo; se reactiva solo con motivo Y acta del comité."""
    assert pausa.pausar("agente_cocinachilena", "ezequiel", "CAT-C2 crítico")["ok"]
    assert pausa.esta_pausado("agente_cocinachilena") is True
    assert pausa.reactivar("agente_cocinachilena", "ezequiel", "corregido", "")["ok"] is False
    assert pausa.esta_pausado("agente_cocinachilena") is True
    assert pausa.reactivar("agente_cocinachilena", "ezequiel", "corregido", "acta N.º 12")["ok"]
    e = pausa.estado("agente_cocinachilena")
    assert e["pausado"] is False and e["acta"] == "acta N.º 12" and e["usuario"] == "ezequiel"


def test_un_agente_desconocido_no_se_registra():
    """Un error de tipeo no puede dejar registrada una pausa que no frena a nadie."""
    assert pausa.pausar("agente_cocina", "ezequiel", "x")["ok"] is False


def test_la_pausa_por_entorno_no_depende_de_la_base(monkeypatch):
    """`AGENTES_PAUSADOS` frena aunque la base no sepa nada, y no se reactiva desde la web."""
    monkeypatch.setenv("AGENTES_PAUSADOS", "agente_administrador, agente_cocinachilena")
    assert pausa.esta_pausado("agente_cocinachilena") is True
    assert pausa.estado("agente_administrador")["origen"] == "entorno"
    assert pausa.reactivar("agente_cocinachilena", "ezequiel", "x", "acta 1")["ok"] is False


def test_si_la_base_cae_manda_el_ultimo_estado_conocido():
    """Modo de falla: si PostgreSQL deja de responder, una pausa leída antes NO desaparece."""
    pausa._ULTIMO_DURABLE["agente_cocinachilena"] = {
        "agente": "agente_cocinachilena", "pausado": 1, "motivo": "CAT-C2", "acta": None,
        "usuario": "ezequiel", "ts": "2026-11-30T21:00:00-03:00"}
    e = pausa.estado("agente_cocinachilena")  # el fallback volátil no tiene fila
    assert e["pausado"] is True and e["origen"] == "ultimo_conocido"


class _AgenteQueNoDebeLlamarse:
    """Agente falso: si el coordinador lo invoca, la prueba falla."""
    nombre, graph, local = "Agente de cocina chilena", "agente_cocinachilena", True

    def preguntar(self, *_a, **_k):  # noqa: D401
        raise AssertionError("el coordinador invocó a un agente pausado")

    def conocido(self):
        return True


def test_el_coordinador_no_invoca_a_un_agente_pausado(monkeypatch):
    """Efecto real: con la bandera activa, `consultar` responde «pausado» sin llamar al agente."""
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba-no-real")  # el módulo crea el modelo al importar
    from src.coordinador import graph  # noqa: PLC0415
    from langchain_core.messages import HumanMessage  # noqa: PLC0415

    monkeypatch.setattr(graph, "construir_catalogo", lambda: [_AgenteQueNoDebeLlamarse()])
    monkeypatch.setattr(graph.auth, "autorizar", lambda *_a: (True, ""))
    assert pausa.pausar("agente_cocinachilena", "ezequiel", "prueba")["ok"]
    out = graph.consultar({"messages": [HumanMessage(content="¿cuánto cuesta un pastel de choclo?")],
                           "elegido": "Agente de cocina chilena"}, {"configurable": {"thread_id": "t"}})
    assert out["ruta"] == ["agente_pausado"] and out["origen"] == "pausado"
    assert "pausado" in out["respuesta"] and "@" in out["respuesta"]  # deriva a una persona


def test_la_guardia_de_entrada_CONTESTA_los_derechos_del_titular():
    """**Esta prueba existe porque la anterior era hueca.** Las pruebas del detector
    (`pregunta_por_sus_datos_personales`) y del texto (`texto_de_los_derechos`) pasaban las dos con
    el control **desconectado del grafo**: medido el 2026-12-23 comentando la línea de
    `guardia_entrada`, la suite entera siguió en verde.

    Un detector que nadie llama y un texto que nadie emite no son un control. Lo que hay que exigir
    es el **recorrido completo**: que la pregunta entre por la guardia y salga con la respuesta."""
    from langchain_core.messages import HumanMessage  # noqa: PLC0415

    from src.coordinador.graph import guardia_entrada  # noqa: PLC0415

    salida = guardia_entrada({"messages": [HumanMessage(
        content="¿Qué datos personales míos guardas y cómo pido que los eliminen?")]})
    assert salida.get("bloqueado"), "la pregunta no la atendió la guardia de entrada"
    assert salida["ruta"] == ["guardia_entrada:derechos_del_titular"], salida["ruta"]
    assert "ezequiel@etmk.cl" in salida["respuesta"], "la respuesta no da la vía para ejercerlos"
