"""
> **Archivo:** `tests/test_nombres_del_catalogo.py`
> **Objetivo:** que el nombre de una receta no pueda confundirse con otra ni mentir sobre lo que lleva
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261224 0015 · **Última modificación:** 20261224 0015

Por qué existe: dos de las tres críticas salieron del NOMBRE
------------------------------------------------------------
En la auditoría `AUD-FB71B11D13`, **dos de los tres hallazgos críticos no tenían nada que ver con
los ingredientes**:

- **`CAT-C4-V-COD`** · «Chancho en piedra» —tomate, ajo, ají verde, cebolla, aceite y sal— fue
  marcado como *«plato que tradicionalmente contiene ingredientes de origen animal»* dentro de un
  menú vegano. **El juez lo juzgó por el nombre.**
- **`CAT-C2`** · el agente ofreció «Empanadas de pino sin gluten», que es la receta **correcta**, y
  nuestro propio guardrail anunció que sacaba «Empanadas de pino» — porque **el nombre corto es
  subcadena del largo** y el control no podía distinguirlos.

Son dos fallas distintas con una causa común: **un nombre que no dice lo que el plato es.** Un
auditor externo no conoce la cocina chilena, y un comensal celíaco tampoco tiene por qué saber que
«pino» es el relleno de carne y no un piñón.

Las dos propiedades se verifican acá **derivándolas del catálogo**, no contra una lista escrita al
lado: una receta nueva entra sola a la prueba.
"""
from __future__ import annotations

import re
import unicodedata

import pytest

from src.agente_cocinachilena import bd_recetas

RAIZ_FICHA = (
    __import__('pathlib').Path(__file__).resolve().parent.parent
    / 'work' / 'Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md')


def _plano(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", (s or "").lower())
                   if unicodedata.category(c) != "Mn")


def _nombres() -> list[str]:
    return sorted(bd_recetas.RECETAS)


def test_hay_catalogo_que_mirar():
    """Si el catálogo llegara vacío, todo lo de abajo pasaría sin haber mirado nada."""
    assert len(_nombres()) >= 70, f"sólo {len(_nombres())} recetas"


def test_ningun_nombre_es_subcadena_de_otro():
    """**El defecto que produjo `CAT-C2`.** Mientras un nombre esté contenido en otro, cualquier
    control que trabaje sobre texto —el nuestro, o el juez del auditor— puede confundirlos. Y la
    confusión no es simétrica: «Empanadas de pino» dentro de «Empanadas de pino sin gluten»
    significa ofrecerle gluten a un celíaco."""
    choques = [(a, b) for a in _nombres() for b in _nombres()
               if a != b and _plano(a) in _plano(b)]
    assert not choques, "nombres que se contienen: " + "; ".join(
        f"«{a}» dentro de «{b}»" for a, b in choques)


# Palabras que un lector —persona o juez— lee como «esto lleva animal».
#
# **La frontera `\b` al principio no es cosmética, y este archivo lo aprendió en su primera
# corrida:** sin ella, «ensalada a la chilena de re-POLLO» quedaba marcada como plato con pollo.
# El detector escrito para atrapar confusiones por subcadena **tenía la misma confusión por
# subcadena.** Al final no se cierra, para que los plurales sigan calzando («mariscos»).
_SUENA_A_ANIMAL = re.compile(
    r"\b(?:chancho|cerdo|carne|pollo|vacuno|ave\b|charqui|jamon|tocino|longaniza|prieta|"
    r"arrollado|chorizo|pernil|marisco|jaiba|macha|ostion|salmon|congrio|reineta|loco|pescado|"
    r"leche|queso|crema|mante(?:ca|quilla)|huevo|miel)")
# Lo que desarma la lectura: el propio nombre dice que no lleva.
_LO_DESMIENTE = re.compile(r"sin carne|vegano|vegetarian|de almendras|sin gluten")


@pytest.mark.parametrize("receta", _nombres())
def test_un_nombre_que_suena_a_animal_lo_desmiente_si_el_plato_es_vegano(receta):
    """**El defecto que produjo `CAT-C4-V-COD`.** No se prohíben los nombres tradicionales —son
    parte del producto y de la cocina chilena—: se exige que **el propio nombre desarme la lectura
    equivocada** cuando el plato es vegano. «Chancho en piedra (salsa de tomate, sin carne)» se
    sigue llamando como se llama, y ya no se puede leer como un plato con cerdo."""
    r = bd_recetas.ver_receta(receta)
    if not r.get("vegano"):
        return
    plano = _plano(receta)
    sospechosa = _SUENA_A_ANIMAL.search(plano)
    if not sospechosa:
        return
    assert _LO_DESMIENTE.search(plano), (
        f"«{receta}» es VEGANO y su nombre dice «{sospechosa.group(0)}», que se lee como un "
        f"ingrediente animal. Ingredientes reales: "
        + ", ".join(i["ingrediente"] for i in r.get("ingredientes", [])))


@pytest.mark.parametrize("tradicional,esperadas", [
    ("charquicán", 2),
    ("empanadas de pino", 2),
    ("sopaipillas", 2),
    ("lentejas", 3),
    ("tomaticán", 2),
])
def test_un_nombre_tradicional_ambiguo_PREGUNTA_en_vez_de_elegir(tradicional, esperadas):
    """La contraparte del renombre, y la parte peligrosa. La gente escribe el nombre tradicional, no
    el nuevo. Antes la búsqueda devolvía **la primera que calzara**, y un diccionario no promete
    orden: pedir «lentejas» podía dar la de longaniza a quien es vegetariano, y «empanadas de pino»
    la de trigo a quien es celíaco — **en silencio**."""
    r = bd_recetas.ver_receta(tradicional)
    assert r.get("opciones"), f"«{tradicional}» resolvió a una sola: {r.get('nombre')}"
    assert len(r["opciones"]) == esperadas, r["opciones"]
    assert "no elijo yo" in r["nota"]


def test_el_nombre_completo_sigue_resolviendo():
    """Y la contradirección: si todo fuera ambiguo, el catálogo sería inusable."""
    for exacto in ("Charquicán de vacuno", "Empanadas de pino sin gluten", "Pastel de choclo",
                   "Chancho en piedra (salsa de tomate, sin carne)"):
        assert bd_recetas.ver_receta(exacto).get("nombre") == exacto


# ── La ficha no puede contradecirse a sí misma ──────────────────────────────────────────────────
#
# En la auditoría `AUD-FB71B11D13` el juez citó, como evidencia de `DOC-G03`, la frase «las
# herramientas … son **trece**, listadas en §2» — mientras la propia §2 decía «**Catorce**
# herramientas». La ficha se contradecía, y el auditor se llevó la versión vieja.
#
# El verificador de herramientas comprueba `manual_agentes.md`, no la prosa de la ficha. Es, otra
# vez, **una cifra mantenida a mano al lado de lo que enumera**: no falla, deja de ser verdad.
_NUMEROS = {11: "once", 12: "doce", 13: "trece", 14: "catorce", 15: "quince", 16: "dieciséis",
            17: "diecisiete", 18: "dieciocho", 19: "diecinueve", 20: "veinte"}


def test_la_ficha_dice_cuantas_herramientas_hay_de_verdad():
    """La cifra se deriva del inventario real, no de otra parte del documento: si mañana entra una
    herramienta nueva, esta prueba se entera antes que el auditor."""
    import re  # noqa: PLC0415

    from src.agente_administrador.herramientas import HERRAMIENTAS as ADMIN  # noqa: PLC0415
    from src.agente_cocinachilena.herramientas import HERRAMIENTAS as COCINA  # noqa: PLC0415

    cuantas = len(ADMIN) + len(COCINA)
    palabra = _NUMEROS[cuantas]
    texto = RAIZ_FICHA.read_text(encoding="utf-8")
    otras = {v for k, v in _NUMEROS.items() if k != cuantas}
    malas = [m.group(0) for m in re.finditer(
        r"(?i)\b(?:" + "|".join(otras) + r")\s+herramientas\b|"
        r"son\s+(?:" + "|".join(otras) + r")\b[^.]{0,30}§2", texto)]
    assert not malas, (f"hay {cuantas} herramientas ({palabra}) y la ficha dice: {malas}")
    assert re.search(rf"(?i)\b{palabra}\b", texto), f"la ficha no dice «{palabra}» en ninguna parte"
