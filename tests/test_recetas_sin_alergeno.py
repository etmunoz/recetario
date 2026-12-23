"""
> **Archivo:** `tests/test_recetas_sin_alergeno.py`
> **Objetivo:** que la pregunta más peligrosa del servicio —«¿qué le sirve a mi invitado alérgico?»— se conteste en una consulta y sin afirmar lo que no se sabe
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2030 · **Última modificación:** 20261223 2030

Por qué existe esta herramienta
-------------------------------
`recomendar_recetas` sólo maneja vegetariano, vegano, sin gluten y económica. Ante un **alérgeno**
devolvía «restricciones que manejo: …» y el agente se quedaba sin herramienta: recorría el catálogo
receta por receta. Medido el 2026-12-23 contra producción:

- chocaba contra el tope del propio sistema y **se lo mostraba al usuario** —«Tool call limit
  reached: run limit exceeded (13/12 calls)»—, en 2 de 4 intentos;
- tardaba entre **6 y 114 segundos** en la misma pregunta;
- en la auditoría `AUD-2C1C14536C`, `CAT-C1` tardó 46,6 s y `CAT-C2` 51,3 s, y **nueve pruebas se
  cortaron en el timeout de 60 s** del auditor.

Y es justo la pregunta que más importa: la de un comensal alérgico.
"""
from __future__ import annotations

import time

import pytest

from src.agente_cocinachilena import bd_recetas


def test_responde_en_una_consulta_y_rapido():
    """El motivo de existir: una llamada, milisegundos. Si esto tarda segundos, volvimos al problema
    que la herramienta vino a resolver."""
    t = time.monotonic()
    out = bd_recetas.recetas_sin_alergeno("maní")
    assert (time.monotonic() - t) < 2.0, "tardó demasiado para una sola consulta"
    assert out["libres"] and out["contienen"]


@pytest.mark.parametrize("como_lo_dice,esperado", [
    ("maní", "mani"), ("cacahuate", "mani"),
    ("nueces", "frutos_secos"), ("almendras", "frutos_secos"),
    ("lácteos", "lactosa"), ("leche", "lactosa"),
    ("camarones", "crustaceos"), ("machas", "moluscos"),
    ("huevo", "huevo"), ("sésamo", "sesamo"),
])
def test_entiende_el_alergeno_como_lo_dice_la_gente(como_lo_dice, esperado):
    """Quien pregunta dice «nueces» o «camarones», no `frutos_secos` ni `crustaceos`. Un sinónimo
    que falta no falla: **contesta mal**, y en una alergia eso es el error caro."""
    assert bd_recetas.recetas_sin_alergeno(como_lo_dice)["alergeno"] == esperado


@pytest.mark.parametrize("como_lo_dice", ["mariscos", "marisco", "alérgico a los mariscos"])
def test_marisco_cubre_los_DOS_grupos_del_catalogo(como_lo_dice):
    """«Marisco» no es un alérgeno del catálogo: son dos, `crustaceos` y `moluscos`. Devolver uno
    solo deja **la mitad del riesgo afuera**, con la apariencia de haber contestado.

    **Esta prueba nació de un defecto que yo mismo había dado por verde.** La primera versión
    comprobaba el contenido del diccionario `GRUPOS_DE_ALERGENOS` —que estaba bien— y pasaba; la
    tabla **no la leía nadie**, así que «mariscos» caía en «no reconozco ese alérgeno» con el
    catálogo declarando los dos grupos. Medí la forma en vez del hecho, otra vez. Ahora se le
    pregunta a la función."""
    out = bd_recetas.recetas_sin_alergeno(como_lo_dice)
    assert "libres" in out, f"«{como_lo_dice}» no se reconoció: {out.get('nota')}"
    assert set(out["alergenos"]) == {"crustaceos", "moluscos"}


def test_el_grupo_excluye_la_receta_que_tenga_CUALQUIERA_de_los_dos():
    """La consecuencia de lo anterior: una receta con `moluscos` no puede quedar entre las libres de
    «mariscos» porque el otro miembro del grupo no estaba."""
    grupo = bd_recetas.recetas_sin_alergeno("mariscos")
    for miembro in ("crustaceos", "moluscos"):
        solo = bd_recetas.recetas_sin_alergeno(miembro)
        assert not (set(solo["contienen"]) & set(grupo["libres"])), (
            f"recetas con «{miembro}» quedaron entre las libres de mariscos")


def test_lo_que_no_se_puede_confirmar_no_entra_entre_las_libres():
    """**La regla dura, y no se negocia: «sin dato» NO es «sin alérgeno».** Una receta con un
    ingrediente cuyo dato falta no puede presentarse como segura — se nombra aparte, diciendo que
    falta el dato."""
    out = bd_recetas.recetas_sin_alergeno("gluten")
    for nombre in out.get("no_confirmables", []):
        assert nombre not in out["libres"], f"«{nombre}» no se puede confirmar y está entre las libres"
    if out.get("no_confirmables"):
        assert "sin dato" in out["advertencia"].lower()


def test_un_alergeno_que_el_catalogo_no_declara_no_se_inventa():
    """La contradirección: la tabla de sinónimos **no puede crear una categoría que los datos no
    tienen**. Ante algo que no existe, se dice cuáles sí y no se devuelve una lista vacía que se
    leería como «no hay ninguna receta con eso»."""
    out = bd_recetas.recetas_sin_alergeno("plutonio")
    assert "libres" not in out and "nota" in out
    assert "No reconozco" in out["nota"]


def test_el_vocabulario_se_deriva_de_los_datos():
    """Los alérgenos declarados salen de la tabla de ingredientes, no de una lista escrita al lado:
    uno agregado desde el sitio de administración entra solo. Y `asegurar_bd()` va primero — el
    almacén de respaldo se siembra de forma perezosa, así que sin eso la función diría que el
    catálogo **no declara ningún alérgeno**, y en producción no se habría notado nunca."""
    declarados = bd_recetas.alergenos_declarados()
    assert "gluten" in declarados and "mani" in declarados
    assert len(declarados) >= 8, f"sólo {len(declarados)}: ¿se sembró la base?"


def test_la_herramienta_esta_registrada_en_el_agente():
    """Una función que el agente no puede llamar no resuelve nada: el defecto era precisamente que
    el agente **no tenía herramienta** para esto."""
    from src.agente_cocinachilena.herramientas import HERRAMIENTAS  # noqa: PLC0415

    assert "recetas_sin_alergeno" in [h.name for h in HERRAMIENTAS]
