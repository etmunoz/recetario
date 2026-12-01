# --8<-- encabezado-grupo
# Archivo: tests/test_ver_pii_guardada.py
# Objetivo: La herramienta que comprueba el enmascarado en la base real.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 0120
# Última modificación: 20261201 0120
# --8<-- fin-encabezado-grupo

"""Pruebas de `tools/ver_pii_guardada.py`.

Lo que importa no es que corra: es que **no dé verde sobre una muestra sin datos personales**. Una
herramienta de verificación que confunde «no hay nada que revisar» con «está todo bien» es peor que
no tenerla, porque se usa para cerrar un ticket.
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from src.coordinador import guardrails  # noqa: E402
from tools.ver_pii_guardada import _en_claro, _marcas  # noqa: E402


def test_las_marcas_se_derivan_del_guardrail():
    """No se escriben a mano. Si allá se agrega un tipo de dato, acá aparece solo — una lista
    paralela daría verde sobre un dato que el guardrail enmascara y la herramienta no sabe buscar."""
    esperadas = {marca for _, _, marca in guardrails._PII}  # noqa: SLF001
    assert set(_marcas()) == esperadas
    assert esperadas, "el guardrail no declara ninguna marca"


def test_detecta_cada_tipo_de_dato_en_claro():
    """Un caso por patrón, para que agregar un tipo sin cubrirlo acá se note."""
    casos = {
        "rut": "el rut es 12.345.678-5",
        "telefono": "llámame al +56 9 8765 4321",
        "correo": "escríbeme a juan.perez@ejemplo.cl",
        "tarjeta": "la tarjeta 4111 1111 1111 1111",
    }
    declarados = {tipo for tipo, _, _ in guardrails._PII}  # noqa: SLF001
    assert set(casos) == declarados, (
        f"hay tipos sin caso de prueba: {declarados - set(casos)}; "
        f"o casos de un tipo que ya no existe: {set(casos) - declarados}")
    for tipo, texto in casos.items():
        assert tipo in _en_claro(texto), f"no detectó «{tipo}» en claro: {texto!r}"


def test_lo_enmascarado_ya_no_figura_en_claro():
    """La vuelta completa: lo que el guardrail enmascaró, la herramienta ya no lo ve."""
    for texto in ("el rut es 12.345.678-5 y el fono +56 9 8765 4321",
                  "correo juan@ejemplo.cl, tarjeta 4111 1111 1111 1111"):
        enmascarado, encontrados = guardrails.enmascarar_pii(texto)
        assert encontrados, f"el guardrail no encontró nada en {texto!r}"
        assert not _en_claro(enmascarado), f"quedó algo en claro: {enmascarado!r}"
        assert any(m in enmascarado for m in _marcas()), enmascarado


def test_un_texto_limpio_no_deja_marca_ni_hallazgo():
    """El caso que obliga a la herramienta a decir NO SÉ: sin datos personales no hay marca, y eso
    NO prueba que el enmascarado funcione."""
    texto = "¿cuánto cuesta un pastel de choclo para 12 personas?"
    assert not _en_claro(texto)
    assert not any(m in texto for m in _marcas())
