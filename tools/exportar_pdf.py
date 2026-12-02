# --8<-- encabezado-grupo
# Archivo: tools/exportar_pdf.py
# Objetivo: Exporta entrega/documento-entrega.md a entrega/documento-entrega.pdf.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261110 2334
# Última modificación: 20261111 2049
# --8<-- fin-encabezado-grupo

"""Exporta entrega/documento-entrega.md a entrega/documento-entrega.pdf.

Reproducible y sin dependencias de sistema: markdown -> HTML -> PDF con xhtml2pdf
(reportlab, todo Python puro). Las dependencias van embebidas (PEP 723), así que
corre con `uv run` sin tocar el pyproject:

    uv run tools/exportar_pdf.py

Helvetica no tiene algunos glifos (→ ↔ ⟨ ⟩); se sustituyen a ASCII solo en el PDF.
"""
# /// script
# dependencies = ["markdown>=3.5", "xhtml2pdf>=0.2.11"]
# ///
from __future__ import annotations

import pathlib

import markdown
from xhtml2pdf import pisa

RAIZ = pathlib.Path(__file__).resolve().parent.parent
MD = RAIZ / "entrega" / "documento-entrega.md"
PDF = RAIZ / "entrega" / "documento-entrega.pdf"

# Glifos que Helvetica no dibuja -> equivalente ASCII (solo para el PDF).
SUSTITUCIONES = {"→": " -> ", "↔": " <-> ", "⟨": "<", "⟩": ">", "…": "...",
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
