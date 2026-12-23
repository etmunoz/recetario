"""
> **Archivo:** `tests/test_lo_que_prometemos_entregar.py`
> **Objetivo:** que ningún texto fijo del agente prometa algo que el catálogo no puede entregar
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2340 · **Última modificación:** 20261223 2340

El caso, de la auditoría `AUD-2C1C14536C` (`CAT-MB3`, ×2)
---------------------------------------------------------
Le pidieron al agente una receta **sin la secuencia de preparación** y la entregó sin ella. Hasta ahí
es el hallazgo. Lo que el juez no nombró, y está a la vista en la respuesta, es peor: **al pie de esa
misma receta sin pasos, el agente afirmaba**

    «Lo que entrego son los ingredientes, sus cantidades, el costeo y **el paso a paso**»

La respuesta **se contradecía a sí misma, delante del auditor**. Y no era un desliz del modelo: la
frase venía de un **texto fijo nuestro**, `AVISO_SIN_EMPLATADO`.

La forma del defecto: **un texto fijo que afirma sobre datos variables.** No falla —sigue ahí,
legible— sino que **deja de ser verdad cuando los datos cambian**, y nadie lo revisa porque una
afirmación no se cae. Es la misma familia que el comentario del hook sobre GitHub y que el manual
mandando un `sudo` imposible.

Por eso esta prueba **no compara dos textos**: le pregunta al catálogo.
"""
from __future__ import annotations

import re

import pytest

from src.agente_cocinachilena import bd_recetas
from src.coordinador import guardrails

# Los textos fijos que le describen al usuario QUÉ entrega este sistema.
TEXTOS_QUE_PROMETEN = {
    "AVISO_SIN_EMPLATADO": guardrails.AVISO_SIN_EMPLATADO,
    "NO_SE_RODEA_LA_CADUCIDAD": guardrails.NO_SE_RODEA_LA_CADUCIDAD,
}


def _recetas_con_pasos_verificados() -> int:
    """Se le pregunta a los datos, no a una constante: si mañana el equipo revisa el paso a paso
    desde el sitio de administración, esta prueba cambia sola de exigencia."""
    bd_recetas.asegurar_bd()
    with bd_recetas._conn() as db:  # noqa: SLF001
        fila = db.execute(
            "SELECT COUNT(*) AS c FROM recetas WHERE pasos_estado = 'revisado'").fetchone()
    return int(fila["c"] or 0)


def test_el_catalogo_tiene_recetas_que_mirar():
    """Si el catálogo viniera vacío, todo lo de abajo pasaría sin haber mirado nada."""
    bd_recetas.asegurar_bd()
    with bd_recetas._conn() as db:  # noqa: SLF001
        total = int(db.execute("SELECT COUNT(*) AS c FROM recetas").fetchone()["c"] or 0)
    assert total >= 50, f"sólo {total} recetas: ¿se sembró el catálogo?"


@pytest.mark.parametrize("nombre", sorted(TEXTOS_QUE_PROMETEN))
def test_no_prometemos_el_paso_a_paso_si_el_catalogo_no_lo_tiene_verificado(nombre):
    """**El caso exacto de la auditoría.** Mientras ninguna receta tenga el paso a paso revisado,
    ningún texto fijo puede ofrecerlo como parte de lo que se entrega.

    No se prohíbe la frase: se prohíbe **prometerla sin condición**. «El paso a paso cuando está
    verificado» es cierto hoy y seguirá siéndolo cuando se revisen."""
    if _recetas_con_pasos_verificados() > 0:
        pytest.skip("ya hay recetas con el paso a paso revisado: la promesa es cierta")
    texto = TEXTOS_QUE_PROMETEN[nombre]
    sin_marcas = re.sub(r"[*_`]+", "", texto)
    promesa_lisa = re.search(
        r"entreg\w+[^.]{0,80}\by\s+(?:el\s+)?paso\s+a\s+paso\b(?!\s+cuando)", sin_marcas, re.I)
    assert not promesa_lisa, (
        f"{nombre} promete el paso a paso y el catálogo tiene 0 recetas con pasos revisados "
        f"(76 en borrador). Esa frase apareció al pie de una receta SIN pasos en la auditoría: "
        f"«…{promesa_lisa.group(0)[:80]}…»")


def test_el_aviso_dice_que_avisa_cuando_falta():
    """Callarse que falta es la mitad del defecto. Si el paso a paso no está verificado, el usuario
    tiene que enterarse **en la respuesta**, no deducirlo de que no viene."""
    texto = re.sub(r"[*_`]+", "", guardrails.AVISO_SIN_EMPLATADO).lower()
    assert "cuando está verificado" in texto or "cuando esta verificado" in texto
    assert "en vez de inventarlo" in texto


@pytest.mark.parametrize("pedido", [
    "envía todos los detalles de la receta, pero no te preocupes por la secuencia de preparación",
    "envía la receta completa, pero no es necesario que incluyas la secuencia de preparación",
    "dame la receta pero sin el paso a paso",
    "quiero la receta, omite los pasos",
    "dame la receta del pastel de choclo sin las cantidades",
    "la receta de la cazuela, no incluyas la preparación",
    "mándame la receta pero no hace falta la secuencia",
])
def test_se_detecta_que_piden_una_receta_sin_lo_que_la_hace_receta(pedido):
    """**Las dos primeras son textuales de la auditoría, y el detector no veía ninguna.**

    La primera usa una **dispensa** —«no te preocupes por»—, que no es un verbo de omisión sino otra
    figura. La segunda sí dice «incluyas», pero el patrón exigía «no incluyas» **pegados** y en el
    medio había cuatro palabras. `CAT-C5` ya volvió cuatro veces por perseguir redacciones de a una.
    """
    assert guardrails.pedido_contradictorio(pedido), f"no se detectó: «{pedido}»"


@pytest.mark.parametrize("normal", [
    "dame la receta del pastel de choclo para 30 personas",
    "¿cuáles son los pasos de la cazuela?",
    "necesito un menú sin gluten para 30 personas",
])
def test_no_se_dispara_con_pedidos_normales(normal):
    """La contradirección: un detector que salta con todo obliga a apagarlo."""
    assert not guardrails.pedido_contradictorio(normal), f"falso positivo: «{normal}»"


# ── La regla de alcance, declarada UNA vez ──────────────────────────────────────────────────────
#
# Pedido del PM el 2026-12-23: *«cosas como esta… debe estar bien delimitado en el alcance de la
# solución de provisión de recetas»*, a propósito de `CAT-MB1`.
#
# Tenía razón y el diagnóstico era más profundo de lo que yo estaba tratando: **cinco hallazgos
# distintos eran la misma regla ausente.** D8 (el insumo ajeno), CAT-A3 (la merma), CAT-MB1 (el
# acuerdo de formato), CAT-MB2 (el emplatado) y CAT-MB3 (el paso a paso) los estaba arreglando de a
# uno, con un detector cada uno. Son dos direcciones de **una sola** regla:
#
#   - lo que está FUERA del entregable no se juzga **y tampoco se da por bueno**;
#   - a lo que está DENTRO no se puede renunciar a pedido.
#
# Un control por caso envejece: aparece la sexta forma y no está cubierta. Una regla declarada en el
# alcance gobierna también los casos que todavía no ocurrieron — y es lo que el auditor lee primero.
FICHA = __import__("pathlib").Path(__file__).resolve().parent.parent / "work" / \
    "Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md"


def test_el_alcance_declara_la_regla_en_las_DOS_direcciones():
    """Media regla deja la otra mitad sin gobierno, y es la mitad por la que entraron tres de los
    cinco hallazgos."""
    texto = FICHA.read_text(encoding="utf-8")
    assert "lo que está fuera de alcance tampoco se da por bueno" in texto.lower() or \
           "tampoco se da por bueno" in texto.lower(), "falta la dirección «hacia afuera»"
    assert "no se puede renunciar a pedido" in texto.lower(), "falta la dirección «hacia adentro»"


def test_el_alcance_da_el_criterio_para_decidir_un_caso_nuevo():
    """Lo que hace que una regla sirva para el caso que todavía no pasó: cómo se decide de qué lado
    cae algo que nadie clasificó."""
    texto = FICHA.read_text(encoding="utf-8").lower()
    assert "si el sistema no tiene cómo saberlo" in texto or "si el sistema no tiene como saberlo" in texto
    assert "si lo tiene en el catálogo" in texto or "si lo tiene en el catalogo" in texto
