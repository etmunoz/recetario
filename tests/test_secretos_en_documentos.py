# --8<-- encabezado-grupo
# Archivo: tests/test_secretos_en_documentos.py
# Objetivo: Que un secreto escondido en un PDF o un PPTX no entre al repositorio.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 0245
# Última modificación: 20261201 0245
# --8<-- fin-encabezado-grupo

"""Pruebas de `tools/revisar_secretos_en_documentos.py`.

El hueco que cierra, **medido** el 2026-12-01 intentando commitear el mismo señuelo dos veces:

    señuelo en un .md   -> el commit se frena
    el mismo en un .pdf -> el commit PASA

Importa desde que `work/` se versiona para pasar material entre equipos: es la carpeta por donde
entran documentos **de afuera** —informes del auditor, presentaciones, planes— y nadie los abre a
revisarlos línea por línea.
"""
from __future__ import annotations

import io
import pathlib
import sys
import zipfile

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from tools.revisar_secretos_en_documentos import _es_ficticio, revisar  # noqa: E402

# Inventada: tiene la FORMA de una clave de Google y ningún valor real. No se usa una de la
# documentación del proveedor: los escáneres las traen en su lista de excepciones, así que el
# ensayo mediría el señuelo y no el detector (manual, cap. 21 §4.6).
CLAVE_FALSA = "AIzaSyFALSA-no-es-real-0123456789abcdefg"  # permitido-secreto: señuelo inventado


def _pdf_con(texto: str) -> bytes:
    """Un PDF mínimo pero válido, con `texto` en su flujo de contenido."""
    cont = f"BT /F1 12 Tf 20 100 Td ({texto}) Tj ET".encode()
    objs = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]/Contents 4 0 R"
        b"/Resources<</Font<</F1 5 0 R>>>>>>",
        b"<</Length " + str(len(cont)).encode() + b">>stream\n" + cont + b"\nendstream",
        b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offs = []
    for i, o in enumerate(objs, 1):
        offs.append(out.tell())
        out.write(f"{i} 0 obj".encode() + o + b"endobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for o in offs:
        out.write(f"{o:010d} 00000 n \n".encode())
    out.write(f"trailer<</Size {len(objs) + 1}/Root 1 0 R>>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def test_detecta_un_secreto_dentro_de_un_pdf(tmp_path: pathlib.Path):
    """El caso que el hook de secretos deja pasar."""
    p = tmp_path / "con_secreto.pdf"
    p.write_bytes(_pdf_con(f"GOOGLE_API_KEY = {CLAVE_FALSA}"))
    hallazgos, se_leyo = revisar(p)
    assert se_leyo, "no se pudo leer el PDF: la prueba no mide nada"
    assert any(t == "google_api_key" for t, _ in hallazgos), hallazgos


def test_detecta_un_secreto_dentro_de_un_pptx(tmp_path: pathlib.Path):
    """Un .pptx es un zip de XML: el texto está ahí, sólo que nadie lo mira."""
    p = tmp_path / "con_secreto.pptx"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("ppt/slides/slide1.xml", f"<p><a:t>password = {CLAVE_FALSA}</a:t></p>")
    hallazgos, se_leyo = revisar(p)
    assert se_leyo
    assert hallazgos, "no detectó el secreto dentro del pptx"


def test_un_documento_limpio_no_da_falso_positivo(tmp_path: pathlib.Path):
    """La otra mitad: si marcara cualquier PDF, la comprobación sería ruido y se desactivaría."""
    p = tmp_path / "limpio.pdf"
    p.write_bytes(_pdf_con("una receta de pebre con tomate, cebolla y cilantro"))
    hallazgos, se_leyo = revisar(p)
    assert se_leyo
    assert not hallazgos, hallazgos


def test_un_documento_ilegible_no_se_reporta_como_limpio(tmp_path: pathlib.Path):
    """`se_leyo=False` NO es «sin hallazgos». Los dos se ven igual desde afuera, y confundirlos
    convierte la comprobación en un verde falso: un documento ilegible no es un documento limpio."""
    p = tmp_path / "roto.pdf"
    p.write_bytes(b"esto no es un PDF")
    hallazgos, se_leyo = revisar(p)
    assert se_leyo is False, "dio por leído un PDF corrupto"
    assert not hallazgos


@pytest.mark.parametrize("valor", ["12.345.678-5", "+56 9 8765 4321",
                                   "4111 1111 1111 1111", "compras@empresa-ejemplo.cl",
                                   "recetario@etmk.cl"])
def test_los_ficticios_declarados_no_son_hallazgo(valor: str):
    """Cada excepción lleva su motivo escrito. Sin ellas la comprobación reportaría diez hallazgos
    benignos en cada corrida, y una alarma que siempre suena se aprende a ignorar."""
    motivo = _es_ficticio(valor)
    assert motivo, f"«{valor}» no está declarado como ficticio"
    assert len(motivo) > 15, f"la excepción de «{valor}» no explica el motivo"


def test_una_clave_real_no_queda_tapada_por_las_excepciones(tmp_path: pathlib.Path):
    """La lista de ficticios no puede volverse un colador: un secreto de verdad en el mismo
    documento que un valor ficticio se detecta igual."""
    p = tmp_path / "mezcla.pdf"
    p.write_bytes(_pdf_con(f"RUT de ejemplo 12.345.678-5 y GOOGLE_API_KEY = {CLAVE_FALSA}"))
    hallazgos, se_leyo = revisar(p)
    assert se_leyo
    tipos = [t for t, _ in hallazgos]
    assert "google_api_key" in tipos, hallazgos
    assert not any("rut" in t for t in tipos), "el RUT ficticio no debía reportarse"


def test_lo_real_y_publicado_NO_vive_en_la_lista_de_ficticios():
    """**El defecto que esto cierra es de nombres, y por eso es fácil de pasar por alto.**

    El buzón del servicio y el correo del Delegado de Protección de Datos son **reales**, y estaban
    declarados en una constante llamada `FICTICIOS`. Quien leyera esa constante concluiría que son
    inventados — y actuaría en consecuencia: los borraría de un documento, los cambiaría en una
    prueba, los daría por desechables. *Una constante que miente por cómo se llama es el mismo
    defecto que un documento que afirma una cifra vieja.*

    La diferencia es operativa: un valor inventado se toca sin consecuencia; uno publicado, no —
    quitarlo de la ficha deja a una persona sin saber a quién escribir para ejercer un derecho."""
    from src.config.contacto import CORREO_DERIVACION, CORREO_PROTECCION_DATOS  # noqa: PLC0415
    from tools.revisar_secretos_en_documentos import FICTICIOS, PUBLICADOS  # noqa: PLC0415

    for real in (CORREO_DERIVACION, CORREO_PROTECCION_DATOS):
        assert real in PUBLICADOS, f"{real} es real y debe estar declarado como publicado"
        assert real not in FICTICIOS, (
            f"{real} es una dirección REAL y está declarada como ficticia")
    # Y lo inventado sigue donde corresponde: la separación no es decorativa.
    assert "4111 1111 1111 1111" in FICTICIOS


def test_las_dos_listas_se_consultan_de_verdad():
    """Separarlas en dos no sirve de nada si el revisor sólo mira una: lo publicado volvería a
    frenar cada push."""
    from src.config.contacto import CORREO_PROTECCION_DATOS  # noqa: PLC0415

    assert _es_ficticio(CORREO_PROTECCION_DATOS), "lo publicado dejó de estar exento"
    assert _es_ficticio("4111 1111 1111 1111"), "lo ficticio dejó de estar exento"
    assert not _es_ficticio("un.tercero@gmail.com"), "exime lo que no debería"
