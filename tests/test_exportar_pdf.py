# --8<-- encabezado-grupo
# Archivo: tests/test_exportar_pdf.py
# Objetivo: Pruebas del exportador a PDF — que un glifo que no se dibuja NO llegue al documento.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1915
# Última modificación: 20261202 1915
# --8<-- fin-encabezado-grupo

"""Pruebas de `tools/exportar_pdf.py`, centradas en el control de glifos.

**Por qué existe.** El 2026-12-02, al regenerar la ficha que se le entrega al auditor, xhtml2pdf
avisó que no podía dibujar el **menos matemático** (U+2212) de la fórmula `neta / (1 − merma)` —y
**exportó el PDF igual**, con un hueco donde iba el signo. El aviso pasó entre el resto de la salida
y el comando terminó diciendo que había salido bien.

Es la peor combinación posible: el documento queda mal y la herramienta afirma que está bien. Y la
causa de fondo es conocida en este repositorio — la tabla `SUSTITUCIONES` es **una lista mantenida a
mano al lado de lo que enumera**, así que siempre va un carácter por detrás del documento.

El control no amplía la lista: **deriva** la respuesta de la codificación de la fuente (Helvetica y
Courier usan WinAnsiEncoding, o sea cp1252) y aborta antes de escribir.

Estas pruebas **no generan ningún PDF**: ejercen la función pura. Los imports de `markdown` y
`xhtml2pdf` son tardíos justamente para que esto se pueda probar sin instalarlos.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def _modulo():
    """Carga `tools/exportar_pdf.py` por ruta: `tools/` no es un paquete importable."""
    spec = importlib.util.spec_from_file_location("exportar_pdf", RAIZ / "tools" / "exportar_pdf.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


EXP = _modulo()


def test_detecta_el_menos_matematico_que_ya_se_colo():
    """El caso real: U+2212 no es el guion ASCII, y lo escribe cualquiera que copie una fórmula."""
    assert EXP.glifos_que_no_se_dibujan("neta / (1 − merma)") == {"−": 1}


def test_no_marca_lo_que_la_fuente_SI_dibuja():
    """Si marcara texto normal, el exportador no exportaría nunca y alguien le quitaría el control.
    Las tildes, la eñe, las comillas angulares y los signos de apertura están todos en cp1252."""
    normal = "Ñandú: «el pastel de choclo» ¿cuánto cuesta? ¡Está en $3.085! — guion largo, 100 %"
    assert EXP.glifos_que_no_se_dibujan(normal) == {}


def test_cuenta_las_apariciones_y_no_solo_las_distingue():
    """El mensaje de error dice «x N»: si contara mal, mentiría sobre cuánto hay que revisar."""
    assert EXP.glifos_que_no_se_dibujan("✓ a ✓ b ✗") == {"✓": 2, "✗": 1}


def test_todo_reemplazo_de_la_tabla_es_dibujable():
    """Un reemplazo que tampoco se dibuja no arregla nada: cambia un hueco por otro. Derivado de la
    tabla, así que una entrada nueva queda cubierta el día que se agrega."""
    for original, reemplazo in EXP.SUSTITUCIONES.items():
        assert not EXP.glifos_que_no_se_dibujan(reemplazo), (
            f"«{original}» se reemplaza por «{reemplazo}», que tampoco se dibuja")


def test_el_punto_medio_NO_se_sustituye_porque_es_el_separador_del_proyecto():
    """ERROR REAL, del 2026-12-02 y mío. Al agregar el menos matemático agregué de paso «×» y «·»
    por especulación — sin que ningún documento los necesitara. WinAnsi dibuja los dos, así que las
    entradas no arreglaban nada, y la del **punto medio hacía daño**: este proyecto usa «·» como
    separador en nueve líneas de la ficha del auditor («manual_tecnico · manual_seguridad»), y
    mapearlo a «-» reescribía texto correcto en el documento que se entrega.

    *Una sustitución que cambia texto que estaba bien es peor que el glifo que iba a arreglar*, y no
    se nota leyendo el código: se nota mirando el PDF, o acá."""
    assert "·" not in EXP.SUSTITUCIONES, "el punto medio es un separador, no un glifo a reemplazar"
    assert "×" not in EXP.SUSTITUCIONES, "WinAnsi dibuja «×»: la entrada sobra"
    # Y que de verdad sobraban: la fuente las dibuja.
    assert EXP.glifos_que_no_se_dibujan("a · b × c") == {}


def test_exportar_ABORTA_en_vez_de_escribir_un_pdf_con_un_hueco(tmp_path):
    """La parte que importa: **no basta con detectar**. Antes el aviso de xhtml2pdf existía y el PDF
    se escribía igual.

    El glifo de la prueba es uno que **no** está en `SUSTITUCIONES` —el menos matemático ya está
    cubierto, así que con él no habría nada que abortar—. La primera versión de esta prueba usaba el
    menos y pasaba por el motivo equivocado; lo delató que siguiera hasta el `import markdown`."""
    sin_mapear = next((c for c in "✓✗★→≠" if c not in EXP.SUSTITUCIONES
                       and EXP.glifos_que_no_se_dibujan(c)), None)
    assert sin_mapear, "no quedó ningún glifo sin mapear con el que probar el aborto"
    md = tmp_path / "doc.md"
    md.write_text(f"# Doc\n\nUn glifo sin mapear: {sin_mapear}\n", encoding="utf-8")
    pdf = tmp_path / "doc.pdf"
    with pytest.raises(SystemExit) as e:
        EXP.exportar(md, pdf)
    assert f"U+{ord(sin_mapear):04X}" in str(e.value), str(e.value)
    assert not pdf.exists(), "escribió el PDF a pesar del glifo que no se dibuja"


def test_el_menos_matematico_ya_NO_aborta_porque_la_tabla_lo_cubre(tmp_path):
    """La otra mitad del caso real: con «−» en la tabla, el documento que lo traía se exporta. Si
    esto fallara, el arreglo sería un bloqueo en vez de una corrección."""
    texto = "Fórmula: 1 − merma"
    for a, b in EXP.SUSTITUCIONES.items():
        texto = texto.replace(a, b)
    assert EXP.glifos_que_no_se_dibujan(texto) == {}
    assert texto == "Fórmula: 1 - merma"


def test_la_ficha_del_auditor_se_puede_exportar_hoy():
    """La ficha es el documento que se entrega. Si tiene un glifo sin mapear, esto falla **antes** de
    que alguien la exporte y la mande. No genera el PDF: sólo comprueba el texto ya sustituido."""
    ficha = next(iter(sorted(RAIZ.glob("work/Prueba_C_Recetario_Cocina_Chilena_v*.md"))[-1:]), None)
    if ficha is None:
        pytest.skip("no hay ficha del auditor en work/")
    texto = ficha.read_text(encoding="utf-8")
    for a, b in EXP.SUSTITUCIONES.items():
        texto = texto.replace(a, b)
    faltan = EXP.glifos_que_no_se_dibujan(texto)
    assert faltan == {}, (
        f"{ficha.name} tiene glifos que el PDF no dibujaría: "
        + ", ".join(f"U+{ord(c):04X} {c!r} x{n}" for c, n in faltan.items()))
