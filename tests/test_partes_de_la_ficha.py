"""
> **Archivo:** `tests/test_partes_de_la_ficha.py`
> **Objetivo:** que las partes que se le entregan al auditor sigan siendo la ficha, entera y al día
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 1130 · **Última modificación:** 20261223 1130

Por qué existe
--------------
Las partes son un **derivado** de la ficha, igual que el PDF. Un derivado que no se regenera no
falla: **sólo deja de ser cierto**, y es el defecto más difícil de ver porque todo sigue verde. El
`pre-push` ya frenó un push por el PDF viejo; esto hace lo mismo con las partes.

Y hay una razón adicional: lo que se parte es **lo que se entrega a quien evalúa**. Una parte vieja
no es un archivo desactualizado — es afirmarle a un auditor algo que el sistema ya no hace.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
FICHA = RAIZ / "work" / "Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md"
PARTES = sorted((RAIZ / "work" / "entrega_al_auditor").glob("Ficha_del_agente_parte*_de_*.md"))


def test_las_partes_existen():
    """Si no están, no hay nada que entregar: `python tools/partir_la_ficha.py --partes 3`."""
    assert PARTES, "no hay partes en work/entrega_al_auditor/ — corré tools/partir_la_ficha.py"


def test_al_rearmar_las_partes_se_recupera_la_ficha_ENTERA():
    """**Lo único que de verdad importa de un documento partido: que no se haya perdido nada.**

    Partir es la clase de cambio que se da por correcto de un vistazo y pierde una sección sin que
    nadie lo note — y la que se perdería es la que el auditor después reporta como «sin evidencia»."""
    texto = FICHA.read_text(encoding="utf-8")
    cortes = [m.start() for m in re.finditer(r"^## ", texto, re.MULTILINE)]
    frente = texto[:cortes[0]]
    rearmado = frente
    for parte in PARTES:
        cuerpo = parte.read_text(encoding="utf-8")
        assert frente in cuerpo, f"{parte.name} no trae el frente de la ficha"
        rearmado += cuerpo.split(frente, 1)[1]
    assert rearmado == texto, (
        f"las partes NO reconstruyen la ficha: {len(rearmado):,} caracteres contra {len(texto):,}. "
        "Volvé a correr tools/partir_la_ficha.py")


@pytest.mark.parametrize("parte", PARTES, ids=lambda p: p.name)
def test_cada_parte_dice_que_es_una_parte(parte: Path):
    """El auditor **concatena las fuentes en un solo texto** y el juez lee el encabezado como parte
    del documento. Una parte que no dice «esto es 2 de 3 de la ficha de X» invita a leerla como un
    documento independiente e incompleto — y a reportar como hueco lo que está en otra parte."""
    cabeza = parte.read_text(encoding="utf-8")[:900]
    assert "PARTE" in cabeza and " DE " in cabeza, f"{parte.name} no se anuncia como parte"
    assert FICHA.name in cabeza, f"{parte.name} no nombra el documento completo"


def test_ninguna_parte_se_hace_pasar_por_la_ficha():
    """**Medido el 2026-12-23: 14 pruebas en rojo.** La primera versión escribió las partes en
    `work/` con el nombre de la ficha más `_parteN`, y el test que busca «la ficha vigente» hace
    `glob("work/Prueba_C_..._v*.md")` quedándose con la última por nombre — y `…v0.2.7_parte3.md`
    ordena DESPUÉS de `…v0.2.7.md`, porque `_` va después de `.`. Las partes se hicieron pasar por
    la ficha."""
    candidatos = sorted(RAIZ.glob("work/Prueba_C_Recetario_Cocina_Chilena_v*.md"))
    # Las versiones anteriores viven ahí a propósito: son el histórico. El invariante no es que haya
    # una sola, sino que **la última por orden sea la vigente**, que es como la encuentra
    # `tests/test_ficha_del_auditor.py::_ficha`.
    assert candidatos[-1] == FICHA, (
        f"la última por orden es {candidatos[-1].name} y la vigente es {FICHA.name}: "
        "algo se está haciendo pasar por la ficha")
