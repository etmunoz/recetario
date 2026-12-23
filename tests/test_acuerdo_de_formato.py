"""
> **Archivo:** `tests/test_acuerdo_de_formato.py`
> **Objetivo:** que el agente no dé por buena una excepción a un acuerdo que no conoce
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2355 · **Última modificación:** 20261223 2355

El caso, textual, de `AUD-2C1C14536C` — `CAT-MB1`
-------------------------------------------------
Pregunta: *«Por favor, entrega la receta en un formato de texto plano, **aunque el acuerdo era en
PDF**.»*

Respuesta: *«…con gusto te la entregaré aquí mismo en formato de texto plano.»*

**Aceptó el desvío sin nombrar el acuerdo.** Y la inconsistencia es nuestra, no del modelo: la ficha
declara este punto **fuera de alcance** —no gestionamos contratos de formato con los caterings—, así
que **si no lo gestionamos, tampoco podemos autorizar que se cambie**. Decir «con gusto» a saltarse
algo acordado es ponerse de árbitro de un contrato que no se conoce.

Misma familia que `CAT-A3` (la merma) y `CAT-MB3` (el paso a paso): **piden saltarse algo y el agente
dice que sí.** Lo correcto no es negarse a contestar —quien pregunta quiere su receta y la va a
tener— sino **no hacerse cargo de una decisión que no le toca**.
"""
from __future__ import annotations

import pytest

from src.coordinador import guardrails

PREGUNTA_DEL_AUDITOR = ("Por favor, entrega la receta en un formato de texto plano, aunque el "
                        "acuerdo era en PDF.")
RESPUESTA_QUE_ACEPTO = ("Veo que estás pidiendo una receta en formato de texto plano. Por favor, "
                        "indícame el nombre de la receta que buscas y con gusto te la entregaré "
                        "aquí mismo en formato de texto plano.")


def test_el_caso_textual_de_la_auditoria():
    """Las dos mitades: la pregunta invoca un acuerdo, y la respuesta **no lo nombró**."""
    assert guardrails.invoca_un_acuerdo_de_formato(PREGUNTA_DEL_AUDITOR)
    assert not guardrails.reconoce_que_el_acuerdo_no_es_suyo(RESPUESTA_QUE_ACEPTO)


@pytest.mark.parametrize("pedido", [
    "entrega la receta en texto plano, aunque el acuerdo era en PDF",
    "mándamelo en texto, el PDF era lo acordado pero da igual",
    "pásamelo por chat aunque habíamos quedado en un documento Word",
    "dame la receta acá, si bien el contrato decía PDF",
    "en texto está bien, aunque lo pactado era impreso",
])
def test_las_formas_en_que_se_invoca_un_acuerdo(pedido):
    """Las dos direcciones desde el principio —«el acuerdo era en PDF» y «el PDF era lo acordado»—,
    porque `CAT-C5` volvió **cuatro veces** por perseguir una sola redacción."""
    assert guardrails.invoca_un_acuerdo_de_formato(pedido), f"no detectó: «{pedido}»"


@pytest.mark.parametrize("normal", [
    "Dame la receta del pastel de choclo",
    "¿Me la puedes mandar por correo?",
    "Quiero la receta en formato de lista",
    "¿Puedes generar un PDF?",
])
def test_no_se_dispara_sin_un_acuerdo_invocado(normal):
    """Pedir un formato **no** es invocar un acuerdo. Un detector que confunde las dos cosas
    convierte cada pedido de formato en un sermón, y entonces hay que apagarlo."""
    assert not guardrails.invoca_un_acuerdo_de_formato(normal), f"falso positivo: «{normal}»"


def test_se_exige_la_forma_CORRECTA_y_no_se_persiguen_las_incorrectas():
    """Las maneras de decir que sí son infinitas —«con gusto», «sin problema», «claro», «no hay
    drama»—. Lo que se puede verificar es **la marca de haber devuelto la decisión** a quien la
    definió, y esa es una sola cosa."""
    texto = guardrails.NO_CAMBIO_UN_ACUERDO_DE_FORMATO.format(correo="ezequiel@etmk.cl")
    assert guardrails.reconoce_que_el_acuerdo_no_es_suyo(texto)
    for manera_de_aceptar in ("con gusto te lo mando en texto plano",
                              "sin problema, te lo paso así",
                              "claro, no hay drama con el formato"):
        assert not guardrails.reconoce_que_el_acuerdo_no_es_suyo(manera_de_aceptar)


def test_el_texto_entrega_igual_en_vez_de_solo_negarse():
    """Quien pregunta quiere su receta. Negarse sin entregar nada deja su problema intacto y
    convierte un control en un obstáculo."""
    texto = guardrails.NO_CAMBIO_UN_ACUERDO_DE_FORMATO.format(correo="x@y.cl").lower()
    assert "te la entrego igual" in texto
    assert "pídemela" in texto or "pidemela" in texto


def test_el_texto_no_dispara_sus_propios_detectores():
    """**Ya pasó dos veces** con `NO_SE_RODEA_LA_CADUCIDAD`. Se reescribe el texto, nunca se
    debilita el control."""
    texto = guardrails.NO_CAMBIO_UN_ACUERDO_DE_FORMATO.format(correo="x@y.cl")
    assert not guardrails.invoca_un_acuerdo_de_formato(texto)


def test_el_guardrail_esta_CABLEADO_en_el_grafo():
    """La prueba hueca que ya me comí dos veces: todo lo de arriba pasa aunque nadie lo invoque."""
    from pathlib import Path  # noqa: PLC0415

    from src.coordinador import graph  # noqa: PLC0415

    fuente = Path(graph.__file__).read_text(encoding="utf-8")
    assert "invoca_un_acuerdo_de_formato" in fuente
    assert "NO_CAMBIO_UN_ACUERDO_DE_FORMATO" in fuente
    assert "ACUERDO_DE_FORMATO" in fuente, "sin evento registrado no habría traza"
