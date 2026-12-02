# --8<-- encabezado-grupo
# Archivo: tools/exportar_pdf.py
# Objetivo: Exporta entrega/documento-entrega.md a entrega/documento-entrega.pdf.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261110 2334
# Última modificación: 20261202 2340
# --8<-- fin-encabezado-grupo

"""Exporta entrega/documento-entrega.md a entrega/documento-entrega.pdf.

Reproducible y sin dependencias de sistema: markdown -> HTML -> PDF con xhtml2pdf
(reportlab, todo Python puro). Las dependencias van embebidas (PEP 723), así que
corre con `uv run` sin tocar el pyproject:

    uv run tools/exportar_pdf.py

Helvetica no tiene algunos glifos (→ ↔ ⟨ ⟩); se sustituyen a ASCII solo en el PDF.

**Y lo que falte en esa tabla se detecta, no se confía.** Helvetica y Courier en reportlab usan
**WinAnsiEncoding (cp1252)**: lo que no entra ahí no se dibuja y sale en blanco o como una caja.
Antes eso salía como un aviso de xhtml2pdf entre el resto de la salida y el PDF se generaba igual —
que es la peor combinación, porque el documento queda mal y el comando dice que terminó bien.
Ahora se comprueba **después** de las sustituciones y se **aborta** nombrando el carácter.

> **El caso que lo motivó, medido el 2026-12-02.** La ficha que se le entrega al auditor decía
> `neta / (1 − merma)` con un **menos matemático** (U+2212), que no está en cp1252 y la tabla no
> cubría. El PDF se exportó «bien» con la fórmula partida por un hueco. Lo delató un aviso que pasó
> entre la salida; la tabla de sustituciones es *una lista mantenida a mano al lado de lo que
> enumera*, y esto es lo que la cubre.
"""
# /// script
# dependencies = ["markdown>=3.5", "xhtml2pdf>=0.2.11"]
# ///
from __future__ import annotations

import pathlib

# `markdown` y `xhtml2pdf` se importan DENTRO de `exportar`: vienen por PEP 723 y no están en el
# venv del proyecto, así que al nivel del módulo impedían que la suite importara este archivo —y por
# tanto que probara `glifos_que_no_se_dibujan`, que es pura y no necesita ninguna de las dos. Un
# control que no se puede probar sin instalar un conversor de PDF no se iba a probar.
RAIZ = pathlib.Path(__file__).resolve().parent.parent
MD = RAIZ / "entrega" / "documento-entrega.md"
PDF = RAIZ / "entrega" / "documento-entrega.pdf"

# Glifos que Helvetica no dibuja -> equivalente ASCII (solo para el PDF).
SUSTITUCIONES = {"→": " -> ", "←": " <- ", "↔": " <-> ", "⟨": "<", "⟩": ">", "…": "...",
                 # Menos matemático (U+2212), que NO es el guion ASCII. Lo escribe cualquiera que
                 # copie una fórmula desde un editor o una página web. Los tres de al lado son los
                 # otros signos matemáticos que WinAnsi no cubre.
                 "−": "-", "≤": "<=", "≥": ">=", "≈": "~",
                 # OJO: acá NO van «×» (U+00D7) ni «·» (U+00B7). WinAnsi los dibuja, así que la
                 # entrada no arregla nada — y la del punto medio hacía daño: este proyecto usa «·»
                 # como SEPARADOR («manual_tecnico · manual_seguridad»), y mapearlo a «-» reescribía
                 # texto correcto en el documento que se entrega. Lo agregué por especulación el
                 # 2026-12-02 y lo encontró la prueba, no la lectura.
                 # Glifos de caja (diagramas ASCII) que Helvetica/Courier no dibujan:
                 "─": "-", "│": "|", "└": "+", "┘": "+", "┌": "+", "┐": "+",
                 "├": "+", "┤": "+", "┬": "+", "┴": "+", "┼": "+"}

CSS = """
body { font-family: Helvetica; font-size: 11px; color: #222; }
h1 { font-size: 19px; } h2 { font-size: 13px; color: #1a1a1a; }
table { border: 1px solid #999; } td, th { border: 1px solid #999; padding: 4px; font-size: 10px; }
code, pre { font-family: Courier; background: #f4f4f4; }
blockquote { color: #555; border-left: 3px solid #ccc; padding-left: 8px; }
"""


def glifos_que_no_se_dibujan(texto: str) -> dict[str, int]:
    """Objetivo: los caracteres que la fuente del PDF no puede dibujar, con cuántas veces aparecen.
    Entradas: texto (str) YA sustituido. Salida: dict {carácter: veces}.

    Se **deriva de la codificación de la fuente** —Helvetica y Courier usan WinAnsiEncoding, o sea
    cp1252— en vez de mantener a mano una lista de glifos sospechosos: una lista así siempre va un
    carácter por detrás del documento."""
    faltan: dict[str, int] = {}
    for c in texto:
        try:
            c.encode("cp1252")
        except UnicodeEncodeError:
            faltan[c] = faltan.get(c, 0) + 1
    return faltan


def exportar(md: pathlib.Path | None = None, pdf: pathlib.Path | None = None) -> pathlib.Path:
    """Objetivo: convertir un documento .md a .pdf.
    Entradas: md y pdf (Path, opcionales). Por omisión, el documento de entrega.
    Salida: Path del PDF creado.

    Se parametrizó el 2026-12-02 para exportar también la ficha del agente que se le entrega al
    auditor. Antes las rutas estaban fijas; copiar el script para cambiar dos líneas habría dejado
    dos conversores que se desincronizan —y el que menos se usa es el que se rompe sin avisar."""
    md = md or MD
    pdf = pdf or PDF
    if not md.exists():
        # La ruta por omisión viene del proyecto de origen y aquí no existe. Decirlo es mejor que una
        # traza de `read_text`: el mensaje nombra el archivo y recuerda que se puede pasar otro.
        raise SystemExit(f"NO SÉ qué exportar: no existe {md}.\n"
                         f"  Pasá el documento como argumento: "
                         f"uv run tools/exportar_pdf.py <archivo.md> [salida.pdf]")
    texto = md.read_text(encoding="utf-8")
    for a, b in SUSTITUCIONES.items():
        texto = texto.replace(a, b)

    # Se aborta ANTES de escribir: un PDF con un hueco donde iba un signo es peor que no tenerlo,
    # porque se entrega igual. El mensaje dice qué agregar y dónde apareció.
    faltan = glifos_que_no_se_dibujan(texto)
    if faltan:
        detalle = []
        for c, n in sorted(faltan.items(), key=lambda kv: -kv[1]):
            i = texto.index(c)
            contexto = texto[max(0, i - 40):i + 20].replace("\n", " ")
            detalle.append(f"  U+{ord(c):04X} {c!r} x{n}  …{contexto}…")
        raise SystemExit(
            f"✗ NO se exportó {md.name}: {len(faltan)} carácter(es) que la fuente del PDF no puede "
            "dibujar.\n" + "\n".join(detalle)
            + "\n\n  Saldrían en blanco o como una caja. Agregalos a SUSTITUCIONES en "
              f"{pathlib.Path(__file__).name} con su equivalente ASCII y volvé a exportar.")

    import markdown  # noqa: PLC0415
    from xhtml2pdf import pisa  # noqa: PLC0415

    cuerpo = markdown.markdown(texto, extensions=["tables", "fenced_code"])
    html = f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{cuerpo}</body></html>'
    with open(pdf, "wb") as f:
        estado = pisa.CreatePDF(html, dest=f)
    if estado.err:
        raise SystemExit(f"✗ xhtml2pdf devolvió {estado.err} errores")
    # Se muestra relativa si está dentro del repo y absoluta si no: `relative_to` revienta con una
    # ruta de afuera, y el conversor tiene que poder escribir donde se le pida.
    donde = pdf.relative_to(RAIZ) if pdf.is_relative_to(RAIZ) else pdf
    print(f"✓ PDF creado: {donde}  ({pdf.stat().st_size} bytes)")
    return pdf


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("entrada", nargs="?", help="documento .md (por omisión, el de entrega)")
    ap.add_argument("salida", nargs="?", help="PDF de salida (por omisión, junto al .md)")
    a = ap.parse_args()
    _md = pathlib.Path(a.entrada) if a.entrada else None
    _pdf = pathlib.Path(a.salida) if a.salida else (_md.with_suffix(".pdf") if _md else None)
    exportar(_md, _pdf)
