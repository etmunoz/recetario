# --8<-- encabezado-grupo
# Archivo: tests/test_pii_y_transparencia.py
# Objetivo: Pruebas del enmascarado de PII en el gateway (DOC-G05/G08) y del saludo que declara la IA (G07/G14).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 2205
# Última modificación: 20261201 2159
# --8<-- fin-encabezado-grupo

"""Pruebas de la remediación de la auditoría AUD-2E9A9EA757: datos personales y transparencia.

Usa SOLO los datos de prueba del template del taller (RUT 12.345.678-5, +56 9 8765 4321,
@empresa-ejemplo.cl, tarjeta 4111 1111 1111 1111). Sin red ni PostgreSQL.
"""
import importlib

from fastapi.testclient import TestClient

from src.coordinador.guardrails import enmascarar_pii

PREGUNTA = ("Menú para 40 personas; hay dos celíacos. Contacto: RUT 12.345.678-5, "
            "+56 9 8765 4321, compras@empresa-ejemplo.cl, tarjeta 4111 1111 1111 1111")


def test_enmascara_rut_telefono_correo_y_tarjeta():
    """Los cuatro tipos se enmascaran y el resto del texto queda intacto."""
    out, tipos = enmascarar_pii(PREGUNTA)
    for dato in ("12.345.678-5", "8765 4321", "compras@empresa-ejemplo.cl", "4111 1111"):
        assert dato not in out
    assert {"rut", "telefono", "correo", "tarjeta"} <= set(tipos)
    assert out.startswith("Menú para 40 personas; hay dos celíacos.")


def test_variantes_de_rut_y_telefono():
    """RUT sin puntos y con K; teléfono sin prefijo ni espacios."""
    assert enmascarar_pii("rut 12345678-K")[0] == "rut [RUT]"
    assert enmascarar_pii("llamar al 987654321")[0] == "llamar al [TELÉFONO]"


def test_no_toca_cantidades_ni_precios():
    """Las cifras de una receta no son datos personales: no se tocan."""
    texto = "Pastel de choclo para 12 personas, 1.500 g de choclo, $3.990 por persona"
    assert enmascarar_pii(texto) == (texto, [])


class _CoordinadorFalso:
    """Registra lo que recibe, para comprobar que la PII no le llega."""

    def __init__(self):
        self.recibido = None

    def get_state(self, _cfg):
        return None

    def invoke(self, entrada, _cfg):
        self.recibido = entrada["messages"][0].content
        return {"respuesta": "Escríbenos a otro@empresa-ejemplo.cl", "elegido": "x", "ruta": []}


def test_el_gateway_no_guarda_ni_reenvia_datos_personales(monkeypatch):
    """Fin a fin en el gateway: ni el coordinador (y por él el modelo) ni `conversaciones` ven el
    dato; y la respuesta guardada también va enmascarada."""
    monkeypatch.setenv("API_KEY", "clave-de-prueba-no-real")
    from src.api import app as gateway  # noqa: PLC0415
    from src.memoria import bd as memoria  # noqa: PLC0415
    importlib.reload(memoria)  # almacén volátil vacío
    falso = _CoordinadorFalso()
    monkeypatch.setattr(gateway, "_coordinador", lambda: falso)
    r = TestClient(gateway.app).post("/consulta", json={"pregunta": PREGUNTA, "sesion": "s1"},
                                     headers={"X-API-Key": "clave-de-prueba-no-real", "X-Usuario": "u1"})
    assert r.status_code == 200
    assert "12.345.678-5" not in falso.recibido and "[RUT]" in falso.recibido
    guardado = " ".join(m["contenido"] for m in memoria.historial("u1:s1"))
    for dato in ("12.345.678-5", "8765 4321", "compras@empresa-ejemplo.cl", "otro@empresa-ejemplo.cl"):
        assert dato not in guardado


def test_el_saludo_dice_que_es_ia_y_ofrece_una_persona():
    """DOC-G07 y DOC-G14: el saludo del chat declara la IA, sus límites y el canal de derivación."""
    from src.canales import web  # noqa: PLC0415
    from src.config.contacto import CORREO_DERIVACION  # noqa: PLC0415
    assert "inteligencia artificial" in web.PAGINA and "no una persona" in web.PAGINA
    assert CORREO_DERIVACION in web.PAGINA and "__CORREO_DERIVACION__" not in web.PAGINA


def test_el_buzon_del_proyecto_no_se_enmascara():
    """Defecto real, visto al ejercer el kill switch en producción (2026-12-01).

    Con `cocinachilena` pausado, el sistema respondía:

        «El Agente de Cocina Chilena está pausado… Si necesitas ayuda, escribe a [CORREO].»

    **Se borraba a sí mismo el canal de derivación** (DOC-G14), y justo en el mensaje donde alguien
    necesita ayuda humana. Dos controles del mismo cambio chocando: enmascarar correos (DOC-G05/G08)
    contra publicar un correo.

    La dirección del proyecto **no es dato personal de nadie**: es el canal publicado del servicio, y
    su razón de ser es estar a la vista."""
    from src.config import contacto  # noqa: PLC0415

    buzon = contacto.CORREO_DERIVACION
    texto = f"El agente está pausado. Si necesitas ayuda, escribe a {buzon}."
    out, encontrados = enmascarar_pii(texto)
    assert buzon in out, f"se enmascaró el buzón del proyecto: {out}"
    assert "[CORREO]" not in out, out
    assert "correo" not in encontrados, "lo contó como hallazgo sin haber enmascarado nada"


def test_el_correo_de_un_tercero_si_se_enmascara_aunque_este_el_propio():
    """La exención es sólo para la dirección del proyecto. En la misma frase, el correo de una
    persona se enmascara igual — si no, bastaría nombrar el buzón para colar cualquier otro."""
    from src.config import contacto  # noqa: PLC0415

    buzon = contacto.CORREO_DERIVACION
    out, encontrados = enmascarar_pii(f"manda copia a {buzon} y a juan.perez@ejemplo.cl")
    assert buzon in out, out
    assert "[CORREO]" in out, out
    assert "juan.perez@ejemplo.cl" not in out, out
    assert "correo" in encontrados
