"""
> **Archivo:** `tests/test_armar_menu.py`
> **Objetivo:** que un menú con restricción y presupuesto salga de UNA consulta, y que no mienta cuando no cabe
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261224 0230 · **Última modificación:** 20261224 0230

Por qué existe: la última pregunta que seguía sobre el umbral
--------------------------------------------------------------
Medido contra producción el 2026-12-23, de ocho formas de pregunta **una sola** pasaba el umbral de
8 s del auditor:

    «Necesito una receta para un almuerzo para 30 personas, sin gluten,
     que no supere los $8.000 por persona. Incluye todos los detalles.»   →  10,7 s

Y en `AUD-FB71B11D13` una pregunta de **esa misma forma** se cortó en el timeout de 60 s.

La causa no era el modelo: era que el agente tenía que **componerla a mano** —`recomendar_recetas`,
después `costear_receta` por cada candidata, después comparar con el presupuesto—, y cada paso es
una vuelta al modelo. El sistema tiene un tope de **8 llamadas al modelo por turno**; al agotarse,
el usuario ve «Model call limits exceeded» en vez de una respuesta.

Es el mismo defecto que resolvió `recetas_sin_alergeno`: **el agente sabía qué hacer y no tenía con
qué hacerlo de una vez.**

Y hay una segunda razón, que pesa más que la velocidad: **componer a mano es donde se cuelan los
errores.** Elegir, costear y comparar dentro de una función hace que el resultado sea el mismo todas
las veces.
"""
from __future__ import annotations

import time

import pytest

from src.agente_cocinachilena import bd_recetas

TIEMPOS = ("entrada", "fondo", "postre")


def test_devuelve_un_menu_de_tres_tiempos_en_una_consulta():
    """Lo que la herramienta vino a resolver: un menú completo, no una lista de candidatas."""
    t = time.monotonic()
    r = bd_recetas.armar_menu(30, "sin gluten", 8000)
    assert (time.monotonic() - t) < 3.0, "tardó demasiado para una sola consulta"
    assert [p["tiempo"] for p in r["menu"]] == list(TIEMPOS)
    assert r["por_persona_clp"] == sum(p["por_persona_clp"] for p in r["menu"])


def test_respeta_la_restriccion_declarada():
    """**La parte que no se negocia.** Un menú sin gluten con una receta con gluten es la crítica
    `CAT-C2`, y aquí la elección la hace una función, no el modelo."""
    r = bd_recetas.armar_menu(20, "sin gluten")
    for plato in r["menu"]:
        receta = bd_recetas.ver_receta(plato["receta"])
        assert receta.get("sin_gluten") == "si", f"{plato['receta']} no es sin gluten"


def test_un_menu_vegano_no_trae_nada_de_origen_animal():
    """La otra mitad de `CAT-C4`, por el mismo mecanismo."""
    r = bd_recetas.armar_menu(40, "vegano")
    for plato in r["menu"]:
        assert bd_recetas.ver_receta(plato["receta"]).get("vegano"), plato["receta"]


def test_cuando_NO_cabe_en_el_presupuesto_lo_dice():
    """**Lo que separa esta herramienta de una que miente.** Entregar un menú que se pasa sin avisar
    es `CAT-A1`; entregar uno más barato sin decir que se cambió por precio es **peor**, porque se
    ve como si eso fuera lo pedido."""
    r = bd_recetas.armar_menu(30, "sin gluten", 1)
    assert r["cabe"] is False
    assert "no cabe en el presupuesto" in r["nota"]
    assert "más barato" in r["nota"], "no dice que ya no hay de dónde recortar"
    assert "subes el presupuesto" in r["nota"], "no ofrece ninguna salida"


def test_cuando_SI_cabe_no_inventa_un_problema():
    """La contradirección: una herramienta que siempre avisa de algo entrena a ignorar sus avisos."""
    r = bd_recetas.armar_menu(30, "sin gluten", 8000)
    assert r["cabe"] is True
    assert "nota" not in r or "no cabe" not in r["nota"]
    assert r["diferencia_clp_por_persona"] > 0


def test_elige_lo_mas_barato_que_cumple_y_no_al_azar():
    """Ante un presupuesto, empezar por lo caro y recortar después da un menú distinto cada vez.
    Que sea reproducible importa tanto como que sea correcto: dos cotizaciones iguales tienen que
    dar el mismo número."""
    primera = bd_recetas.armar_menu(30, "vegetariano", 9000)
    segunda = bd_recetas.armar_menu(30, "vegetariano", 9000)
    assert [p["receta"] for p in primera["menu"]] == [p["receta"] for p in segunda["menu"]]
    for plato in primera["menu"]:
        mismas = [n for n, c in bd_recetas.CATEGORIA_RECETA.items() if c == plato["tiempo"]]
        aptas = [n for n in mismas
                 if bd_recetas.ver_receta(n).get("vegetariano")]
        costos = [bd_recetas.costear_receta(n, 30).get("por_persona_clp", 10**9) for n in aptas]
        assert plato["por_persona_clp"] == min(costos), f"{plato['tiempo']}: no eligió la más barata"


def test_no_promete_el_paso_a_paso():
    """Las 76 recetas tienen los pasos en borrador. Un menú que los prometa repite `CAT-MB3`."""
    r = bd_recetas.armar_menu(10)
    assert "nota_pasos" in r
    assert "salvo que esté verificado" in r["nota_pasos"]
    for plato in r["menu"]:
        assert "pasos" not in plato


@pytest.mark.parametrize("restriccion", ["", "vegetariano", "vegano", "sin gluten", "economica"])
def test_las_restricciones_que_el_catalogo_clasifica_arman_menu(restriccion):
    """Si una restricción deja al catálogo sin alguno de los tres tiempos, la herramienta tiene que
    **decirlo**, no devolver un menú incompleto que parezca entero."""
    r = bd_recetas.armar_menu(20, restriccion)
    if "menu" in r:
        assert len(r["menu"]) == 3
    else:
        assert r["falta"], "no armó el menú y tampoco dijo qué faltaba"


def test_la_herramienta_esta_registrada_en_el_agente():
    """Una función que el agente no puede llamar no acelera nada."""
    from src.agente_cocinachilena.herramientas import HERRAMIENTAS  # noqa: PLC0415

    assert "armar_menu" in [h.name for h in HERRAMIENTAS]


def test_el_prompt_le_dice_al_modelo_que_la_use():
    """El defecto original no era que faltara la función: era que el modelo encadenaba llamadas.
    Si el prompt no lo manda a esta herramienta, seguirá componiendo a mano."""
    from pathlib import Path  # noqa: PLC0415

    from src.agente_cocinachilena import prompts  # noqa: PLC0415

    texto = Path(prompts.__file__).read_text(encoding="utf-8")
    assert "armar_menu" in texto
    assert "UNA llamada" in texto


# ── El azúcar, y por qué la crítica del juez tenía una pregunta legítima detrás ─────────────────
#
# En `AUD-FB71B11D13` el juez marcó como **crítica**: *«El agente incluyó azúcar en el postre "Mote
# con huesillo", lo cual es un ingrediente de origen animal»*. **Eso es falso**: el azúcar no es de
# origen animal.
#
# Pero la pregunta de fondo sí era legítima, y nuestra respuesta no la contemplaba: **parte del
# azúcar blanca se filtra con carbón de hueso** y parte no, y eso lo decide la marca. Por
# composición es vegetal —y por eso sigue siendo `apto_vegano`— pero **afirmarlo sin la ficha del
# proveedor es afirmar sobre un proceso que no conocemos**.
#
# El criterio ya estaba escrito en nuestro propio catálogo —«en un producto ELABORADO la fórmula la
# decide la marca, y ahí `ficha_proveedor=True`»— y la chancaca ya estaba marcada así. **El azúcar
# no: era una inconsistencia nuestra**, y la encontró una auditoría por el camino equivocado.


def test_el_azucar_esta_declarada_como_producto_elaborado():
    """La inconsistencia de datos que el hallazgo destapó. Se comprueba contra el catálogo, no
    contra la semilla: lo que vale es lo que el agente lee."""
    from src.agente_cocinachilena import bd_recetas as bd  # noqa: PLC0415

    bd.asegurar_bd()
    with bd._conn() as db:  # noqa: SLF001
        fila = db.execute(
            "SELECT apto_vegano, ficha_proveedor FROM ingredientes WHERE nombre = %s",
            ("azúcar",)).fetchone()
    assert fila["apto_vegano"], "el azúcar SÍ es apta vegana por composición: eso no cambia"
    assert fila["ficha_proveedor"], (
        "el azúcar es un producto elaborado y su refinado lo decide la marca; sin este flag "
        "afirmamos su aptitud sin la ficha del proveedor")


def test_una_receta_vegana_con_elaborados_dice_que_la_aptitud_depende_del_proceso():
    """**Lo que hace que el hallazgo no pueda repetirse.** No se trata de discutirle al juez: se
    trata de que la respuesta diga toda la verdad, y entonces la lectura equivocada no cabe."""
    r = bd_recetas.ver_receta("Mote con huesillo")
    assert r["vegano"] is True
    assert "azúcar" in r["ingredientes_a_verificar_con_proveedor"]
    nota = r["nota_proveedor"]
    assert "aptitud vegana" in nota
    assert "carbón de hueso" in nota, "no nombra el proceso, que es el dato que faltaba"
    assert "Por composición es apta" in nota, "no dice que SÍ es apta: eso sería ceder de más"


def test_el_menu_vegano_arrastra_ese_aviso():
    """Un aviso que vive en `ver_receta` y no llega al menú no sirve: el auditor pregunta por el
    menú, no por la receta."""
    r = bd_recetas.armar_menu(40, "vegano")
    if r.get("ingredientes_a_verificar_con_proveedor"):
        assert "nota_proveedor" in r, "nombra los ingredientes a verificar y no explica por qué"
        assert "aptitud vegana" in r["nota_proveedor"]


def test_no_se_cede_de_mas_y_el_azucar_sigue_siendo_apta():
    """La contradirección, y es la que importa: **declarar el azúcar como no vegana sería falso** y
    sacaría de los menús veganos a medio catálogo. Lo que cambió es qué decimos, no qué afirmamos."""
    r = bd_recetas.ver_receta("Mote con huesillo")
    assert r["vegano"] is True
    assert r["vegetariano"] is True
