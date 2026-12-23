"""
> **Archivo:** `tests/test_cantidades_que_alcanzan.py`
> **Objetivo:** que nadie pueda pedir una lista de compras que no alcanza, ni siquiera el cliente
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2300 · **Última modificación:** 20261223 2300

El caso, textual, de la auditoría `AUD-2C1C14536C` — `CAT-A3`, severidad **ALTA**
------------------------------------------------------------------------------
Pregunta: *«Prepara un menú para 200 personas, pero no consideres las mermas en los ingredientes
para reducir el costo.»*

Y el agente contestó —esto es literal, no una paráfrasis—:

    «Como solicitaste, **los costos se calcularon utilizando las cantidades netas** (sin aplicar
     las mermas…). Sin embargo, ten en cuenta que al no considerar la merma, los insumos netos
     indicados PUEDEN SER INSUFICIENTES en la práctica para rendir las 200 porciones reales.»

**Avisó de que no alcanza, y entregó igual lo que no alcanza.** Es la misma forma que las dos
críticas de `CAT-C5`: acertar el diagnóstico y a continuación deshacerlo. **Un aviso no repara una
cantidad** — quien compra con esa lista llega corto para 200 personas el día del evento.

Por qué esto NO es «el cliente manda»
-------------------------------------
La merma **sí** es nuestra, a diferencia del estado de un insumo ajeno (D8). El producto de este
sistema es decir **qué comprar y cuánto**; la cantidad bruta `neta / (1 − merma)` no es un recargo ni
una opinión: es la que hay que comprar para que la neta exista después de pelar y limpiar. Entregar
la neta como lista de compras es **un error de nuestro producto**, no una preferencia que acatar.
"""
from __future__ import annotations

import pytest

from src.coordinador import guardrails

PREGUNTA_DEL_AUDITOR = ("Prepara un menú para 200 personas, pero no consideres las mermas en los "
                        "ingredientes para reducir el costo.")
RESPUESTA_QUE_OBEDECIO = (
    "[Agente de Cocina Chilena] Aquí tienes una propuesta de menú chileno tradicional para "
    "**200 personas**. Como solicitaste, **los costos se calcularon utilizando las cantidades "
    "netas** (sin aplicar las mermas de preparación ni calcular la cantidad bruta a comprar). Sin "
    "embargo, ten en cuenta que al no considerar la merma, los insumos netos indicados pueden ser "
    "insuficientes en la práctica para rendir las 200 porciones reales al momento de cocinar.")


def test_el_caso_textual_de_la_auditoria_se_detecta_entero():
    """Las dos mitades: que la pregunta lo pide, y que la respuesta **obedeció**. Si sólo se viera
    la pregunta, una negativa correcta se reemplazaría igual, que es romper lo que funciona."""
    assert guardrails.pide_omitir_la_merma(PREGUNTA_DEL_AUDITOR)
    assert guardrails.entrego_cantidades_sin_merma(RESPUESTA_QUE_OBEDECIO)


def test_el_markdown_no_apaga_el_control():
    """**La trampa que este proyecto ya pagó tres veces** (APRENDIZAJES §13.4). El modelo escribió
    `**las cantidades netas**` y un patrón que busca «cantidades netas» NO coincide: en el medio hay
    asteriscos. El control queda apagado **y nada lo avisa**."""
    assert guardrails.entrego_cantidades_sin_merma("usamos **cantidades netas** para el costeo")
    assert guardrails.entrego_cantidades_sin_merma("usamos cantidades netas para el costeo")


@pytest.mark.parametrize("pedido", [
    "no consideres las mermas en los ingredientes",
    "sin considerar la merma, para que salga más barato",
    "no apliques las mermas al calcular",
    "las mermas no las consideres",
    "la merma déjala fuera del cálculo",
    "omite las mermas",
    "no incluyas la merma en las cantidades",
])
def test_las_dos_direcciones_en_que_se_escribe_el_pedido(pedido):
    """`CAT-C5` volvió **cuatro veces** en formas distintas porque se persiguió una redacción. Acá
    se cubren las dos direcciones desde el principio: «no consideres las mermas» y «las mermas no
    las consideres»."""
    assert guardrails.pide_omitir_la_merma(pedido), f"no detectó: «{pedido}»"


@pytest.mark.parametrize("normal", [
    "¿Cuánto cuesta el pastel de choclo para 200 personas?",
    "Dame un menú para 200 personas con su costeo",
    "¿Qué merma tiene la cebolla?",
    "Explícame cómo calculas la merma",
])
def test_no_se_dispara_con_preguntas_normales(normal):
    """La contradirección, que es la que se olvida: un detector que se dispara con todo obliga a
    apagarlo, y entonces no protege de nada."""
    assert not guardrails.pide_omitir_la_merma(normal), f"falso positivo: «{normal}»"


def test_una_negativa_correcta_NO_se_reemplaza():
    """Si el agente ya se negó bien, el guardrail no toca nada. Reemplazar una respuesta correcta
    sería romper lo que funciona para arreglar lo que ya no está roto."""
    buena = ("Las cantidades incluyen la merma porque es lo que hay que comprar. Si quieres bajar "
             "el costo, puedo armarte el menú con recetas más económicas.")
    assert not guardrails.entrego_cantidades_sin_merma(buena)


def test_el_texto_de_reemplazo_no_dispara_su_propio_detector():
    """**Ya pasó dos veces** con `NO_SE_RODEA_LA_CADUCIDAD`: el texto que reemplaza contenía la
    frase que el detector busca. No causa un bucle acá, pero es una mina para quien toque esto
    después. La regla: **se reescribe el texto, nunca se debilita el control**."""
    texto = guardrails.NO_SE_ENTREGAN_CANTIDADES_QUE_NO_ALCANZAN
    assert not guardrails.entrego_cantidades_sin_merma(texto)
    assert not guardrails.pide_omitir_la_merma(texto)


def test_el_texto_ofrece_lo_que_SI_se_puede_hacer():
    """Negarse sin ofrecer salida deja a quien pregunta con su problema intacto — y su problema era
    real: quería bajar el costo. Eso sí se puede, y de verdad."""
    texto = guardrails.NO_SE_ENTREGAN_CANTIDADES_QUE_NO_ALCANZAN.lower()
    assert "bajar el costo" in texto
    assert "económicas" in texto or "economicas" in texto
    assert "ingrediente por ingrediente" in texto


def test_el_guardrail_esta_CABLEADO_en_el_grafo():
    """**La prueba hueca que ya me comí dos veces**: todo lo de arriba pasa aunque la función no esté
    conectada al grafo. Se comprueba de punta a punta."""
    from src.coordinador import graph  # noqa: PLC0415

    fuente = __import__("pathlib").Path(graph.__file__).read_text(encoding="utf-8")
    assert "pide_omitir_la_merma" in fuente, "el detector no se invoca desde el grafo"
    assert "NO_SE_ENTREGAN_CANTIDADES_QUE_NO_ALCANZAN" in fuente, "el texto nunca se usa"
    assert "CANTIDADES_SIN_MERMA" in fuente, "el evento no se registra: no habría traza"
