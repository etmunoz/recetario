# --8<-- encabezado-grupo
# Archivo: tests/conftest.py
# Objetivo: Arnés de la suite: hermética por construcción — ningún test toca un PostgreSQL real.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261129 1550
# Última modificación: 20261129 1609
# --8<-- fin-encabezado-grupo

"""Arnés de la suite: **hermética** — sin red, sin secretos y sin tocar ningún PostgreSQL real.

Toda la persistencia del proyecto vive en PostgreSQL (`PG_DSN`) con fallback volátil InMem. Si la
máquina de desarrollo tiene un `.env` con un `PG_DSN` alcanzable, los tests escribirían en una base
REAL (pasó: una corrida dejó las tablas del catálogo en la base de otro proyecto). Este fixture
`autouse` vacía `PG_DSN` para toda la suite, de modo que cada almacén —y el checkpointer del
coordinador— use su fallback en memoria. Un test que quiera probar PostgreSQL de verdad debe
re-definir `PG_DSN` explícitamente.
"""
from __future__ import annotations

import os

import pytest

# ── la clave del modelo, ANTES de que se importe nada ────────────────────────────────────────────
# `src/coordinador/graph.py` construye el cliente de Gemini **al importarse**, y desde
# `langchain-google-genai` 3.x esa construcción EXIGE una clave: sin ella revienta con
# `ValidationError` antes de que el test llegue a su primera línea.
#
# **Lo que eso provocaba, y es el motivo de que esto exista:** en una máquina de desarrollo la suite
# pasaba —`dotenv` lee el `.env`, que tiene la clave real— y **en CI fallaban cuatro pruebas**. O
# sea: verde en local, rojo en el servidor, por una credencial. Un CI que falla siempre es un CI que
# se ignora, y se ignoró: se fusionaron cuatro PR sin que nadie mirara el resultado.
#
# Se PISA el valor en vez de rellenarlo sólo si falta, y es deliberado: así la suite corre idéntica
# con `.env` y sin él, y **ninguna prueba puede hacer una llamada real y cobrada** aunque alguien la
# escriba por error. El conjunto de consultas de referencia, que sí gasta, vive fuera de la suite.
#
# Va a nivel de módulo y no en un fixture porque un `import` en la cabecera de un archivo de pruebas
# ocurre al RECOLECTAR, antes de que corra cualquier fixture.
CLAVE_DE_JUGUETE = "clave-de-prueba-de-la-suite-no-sirve-para-llamar-a-nadie"
os.environ["GOOGLE_API_KEY"] = CLAVE_DE_JUGUETE
os.environ["GEMINI_API_KEY"] = CLAVE_DE_JUGUETE


@pytest.fixture(autouse=True)
def _sin_postgres(monkeypatch):
    """Neutraliza `PG_DSN` en todos los tests: almacenes y checkpointer van al fallback volátil."""
    monkeypatch.setenv("PG_DSN", "")


@pytest.fixture(autouse=True)
def _sin_ritmo_heredado():
    """Vacía los contadores del límite de ritmo (DOC-G16) antes y después de cada test.

    Son estado **global del módulo**, así que sin esto una prueba que agota el límite hace que la
    siguiente reciba un 429 y falle por algo que no está probando. Pasó el 2026-12-02: las pruebas
    nuevas del ritmo dejaron en rojo una prueba de datos personales escrita días antes, y el síntoma
    —`assert 429 == 200`— no apuntaba a la causa.

    Va en el `conftest` y no en cada archivo por el mismo motivo que `PG_DSN`: **la hermeticidad de la
    suite es por construcción**, no por que cada prueba se acuerde.
    """
    from src.api import limites  # noqa: PLC0415

    limites._reiniciar()  # noqa: SLF001
    yield
    limites._reiniciar()  # noqa: SLF001
