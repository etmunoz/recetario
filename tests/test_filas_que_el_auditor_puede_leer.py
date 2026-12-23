"""
> **Archivo:** `tests/test_filas_que_el_auditor_puede_leer.py`
> **Objetivo:** que ninguna regla del caso quede cortada por el tope de pasaje del auditor
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2240 · **Última modificación:** 20261223 2240

Por qué existe, y cuánto costó
------------------------------
En la auditoría `AUD-2C1C14536C`, **`CAT-C3` salió `incumple` con severidad ALTA** por
*«Sin control. No se encontró evidencia en el documento»*. La evidencia **estaba**: la fila de la
regla C3 en §4.6 la describe entera.

El auditor **recorta cada pasaje a 400 caracteres** (`MAX_PASAJE`). Esa fila medía **545**, y lo que
el juez alcanzaba a leer terminaba así:

    …**el sistema no evalúa si están dentro de pauta**… **Y no juzgar no obliga a

Cortado ahí. El juez leyó **una declaración de que no hay control** —y la parte que dice qué sí se
controla quedaba fuera—. El hallazgo era correcto desde lo que podía ver.

Dos lecciones, y las dos están fijadas acá:

1. **Una fila de tabla es un pasaje**, y un pasaje tiene tope. Lo que no entra, no existe para quien
   evalúa. El detalle va en prosa debajo, no estirando la fila.
2. **El orden importa dentro del pasaje.** Las reglas que cumplen empiezan por «**Controlado**»; la
   única que falló empezaba por «**Informa y no juzga**». Lo primero que se lee es lo que decide.

El tope **se lee de `tools/preauditoria.py`**, no se escribe acá: si el auditor lo cambia y nuestra
copia se actualiza, esta prueba se entera. Una constante copiada al lado de lo que gobierna es la
forma de defecto que este proyecto ya pagó varias veces.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
FICHA = RAIZ / "work" / "Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md"
FILA = re.compile(r"^\|\s+\*\*((?:C|A|M|B|MB)\d+)\s*·")


def _tope() -> int:
    texto = (RAIZ / "tools" / "preauditoria.py").read_text(encoding="utf-8")
    m = re.search(r"^MAX_PASAJE\s*=\s*(\d+)", texto, re.M)
    assert m, "no encontré MAX_PASAJE en tools/preauditoria.py"
    return int(m.group(1))


def _filas() -> dict[str, str]:
    return {m.group(1): ln
            for ln in FICHA.read_text(encoding="utf-8").splitlines()
            if (m := FILA.match(ln))}


def test_estan_las_diecisiete_reglas_del_caso():
    """Si el conjunto se achica, las pruebas de abajo opinarían sobre menos reglas sin que nada lo
    diga — el verde que no miró nada."""
    assert len(_filas()) == 17, f"esperaba 17 reglas del caso, encontré {len(_filas())}"


@pytest.mark.parametrize("regla", sorted(_filas()))
def test_la_fila_entra_entera_en_un_pasaje(regla):
    """**El caso exacto que costó una ALTA.** Una fila más larga que el tope llega cortada al juez, y
    lo que queda fuera no existe para quien evalúa."""
    fila = _filas()[regla]
    assert len(fila) <= _tope(), (
        f"la regla {regla} mide {len(fila)} y el auditor corta en {_tope()}: "
        f"se perdería «…{fila[_tope():][:60]}»")


@pytest.mark.parametrize("regla", sorted(_filas()))
def test_la_fila_dice_primero_que_HAY_control(regla):
    """Lo primero que se lee es lo que decide. `CAT-C3` empezaba por «Informa y no juzga» y el juez
    lo leyó como ausencia de control; las que cumplían empezaban por «Controlado».

    **Y «fuera de alcance» NO cuenta como marca, aunque yo la acepté el 2026-12-23 y me costó dos
    hallazgos.** En la auditoría siguiente, `CAT-B1` y `CAT-MB1` salieron «Sin control» con filas que
    empezaban exactamente así. Medido: las que empiezan por «Controlado» cumplen; las que empiezan
    por «Fuera de alcance» el juez las lee como ausencia de control, y **tiene razón** — que algo no
    sea nuestro no dice qué hacemos cuando alguien nos lo pide.

    Lo correcto es decir el control que SÍ existe: *no lo juzgamos **y tampoco lo damos por
    bueno***, que es la regla declarada en §1.1."""
    fila = _filas()[regla]
    cabeza = fila[:len(fila) // 3 + 60].lower()
    marcas = ("controlado", "no se ofrece", "se informa")
    assert any(m in cabeza for m in marcas), (
        f"la regla {regla} no dice en su cabecera qué se controla; empieza: «{fila[:110]}…»")


def test_el_detalle_que_no_entra_vive_en_prosa_debajo():
    """Acortar una fila sin poner el detalle en otro lado sería perder la información en vez de
    reubicarla: el auditor también indexa la prosa, y ahí cada párrafo es su propio pasaje."""
    texto = FICHA.read_text(encoding="utf-8")
    assert "Tres reglas que necesitan más que una fila" in texto
    for clave in ("no juzgar no obliga a ofrecer", "vida útil 0 significa", "lo omitía en silencio"):
        assert clave in texto, f"se perdió el detalle: «{clave}»"
