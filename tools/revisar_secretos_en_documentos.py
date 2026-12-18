# --8<-- encabezado-grupo
# Archivo: tools/revisar_secretos_en_documentos.py
# Objetivo: Buscar secretos y datos personales DENTRO de los documentos versionados (PDF, PPTX, DOCX).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 0230
# Última modificación: 20261201 0230
# --8<-- fin-encabezado-grupo

"""Busca secretos y datos personales **dentro** de los documentos versionados.

Existe porque el hook de secretos trabaja **línea a línea sobre texto**, y eso deja un hueco medido:

    señuelo en un .md  -> el commit se frena
    el mismo en un .pdf -> el commit PASA

Importa desde que `work/` se versiona para pasar material entre equipos: es la carpeta por donde
entran documentos **de afuera** —informes del auditor, presentaciones, planes— y nadie los abre para
revisarlos línea por línea.

**No reimplementa la detección:** usa los patrones del propio proyecto (`guardrails._SECRETOS` y
`_PII`). Si allá se agrega uno, acá aparece solo.

Salida: 0 limpio · 1 hallazgos · 2 **NO SÉ** (algo no se pudo leer, y eso no es un verde).

Uso:
    .venv/bin/python tools/revisar_secretos_en_documentos.py
    .venv/bin/python tools/revisar_secretos_en_documentos.py --raiz work --raiz docs
"""
from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

# Extensiones que el hook de secretos NO mira porque no son texto plano.
DOCUMENTOS = (".pdf", ".pptx", ".docx", ".xlsx")

# Lo que estos documentos contienen A PROPÓSITO, cada cosa con su motivo. Sin esto la comprobación
# reporta diez hallazgos benignos en cada corrida, y una alarma que siempre suena es una alarma que
# se aprende a ignorar.
#
# **Son DOS listas y no una, a propósito.** Antes convivían en una sola llamada `FICTICIOS`, y ahí
# dentro estaba el buzón del servicio — que es **real**. Un valor real guardado bajo ese nombre hace
# que el próximo que lea la constante concluya que es inventado, y actúe en consecuencia: lo borre
# del documento, lo cambie en una prueba, lo dé por desechable. *Una constante que miente por cómo se
# llama es el mismo defecto que un documento que afirma una cifra vieja.*
#
# La diferencia es operativa, no estética: un valor inventado se puede tocar sin consecuencia; uno
# publicado, no — quitarlo de la ficha deja a una persona sin saber a quién escribir para ejercer un
# derecho.

# No existen. Se pueden cambiar o borrar sin consecuencia.
FICTICIOS: dict[str, str] = {
    "12.345.678-5": "RUT falso canónico (1-2-3-4-5-6-7-8); el template del taller lo usa de ejemplo",
    "12.345.678-0": "la misma secuencia, con otro dígito verificador",
    "+56 9 8765 4321": "teléfono obviamente ficticio, secuencia descendente",
    "4111 1111 1111 1111": "número de prueba publicado de Visa; no corresponde a ninguna tarjeta",
    "empresa-ejemplo.cl": "dominio de ejemplo del template del taller",
    "ejemplo.cl": "dominio de ejemplo",
}

# **Existen, son reales, y están en los documentos porque TIENEN que estar.** No son datos
# personales de un tercero: son las vías de contacto publicadas del servicio. Quitarlas rompe algo.
PUBLICADOS: dict[str, str] = {
    "recetario@etmk.cl": ("buzón REAL y publicado del servicio: es el canal de derivación a una "
                          "persona del equipo, y su razón de ser es estar a la vista"),
    "ezequiel@etmk.cl": ("correo REAL del Delegado de Protección de Datos. La ley pide que la vía "
                         "para ejercer derechos sobre datos personales esté publicada; ocultarla "
                         "sería el defecto, no la protección"),
}

# Coincidencias del patrón de credenciales que en español son otra cosa. «clave» significa también
# «principal»: «riesgos clave», «factor clave», «palabra clave». El patrón del guardrail busca
# `clave:` y no puede distinguirlo — y no se toca el guardrail por esto: allá, en la salida de un
# agente, el falso positivo cuesta una redacción de más, que es la dirección segura.
# Se mira el CONTEXTO ANTERIOR, no la coincidencia: el patrón captura desde «clave», así que el
# adjetivo que la vuelve inocente queda fuera del match.
ANTES_INOCENTE = re.compile(
    r"(?i)\b(riesgos?|factores?|puntos?|ideas?|palabras?|aspectos?|conceptos?|datos?|temas?|"
    r"hallazgos?|elementos?|indicadores?)\s*$")


def _texto_de(p: pathlib.Path) -> str | None:
    """Objetivo: el texto de un documento. Salida: str, o None si no se pudo leer.

    **None NO es cadena vacía.** Un documento ilegible se reporta como NO SÉ, no como limpio: los
    dos se verían igual desde acá, y confundirlos convierte la comprobación en un verde falso."""
    sufijo = p.suffix.lower()
    try:
        if sufijo == ".pdf":
            from pypdf import PdfReader  # noqa: PLC0415

            return "\n".join((pagina.extract_text() or "") for pagina in PdfReader(str(p)).pages)
        if sufijo in (".pptx", ".docx", ".xlsx"):
            with zipfile.ZipFile(p) as z:
                partes = [z.read(n).decode("utf-8", "replace") for n in z.namelist()
                          if n.endswith((".xml", ".rels"))]
            return re.sub(r"<[^>]+>", " ", "\n".join(partes))
    except Exception:  # noqa: BLE001
        return None
    return None


def _es_ficticio(valor: str) -> str | None:
    """El motivo por el que un hallazgo está declarado, o None si no lo está.

    Mira **las dos** listas: lo inventado y lo real-pero-publicado. El nombre se conserva porque es
    el que usan las pruebas y el mensaje del hook; lo que cambió es que ya no mete en el mismo saco
    un RUT falso y el correo del Delegado de Protección de Datos."""
    v = valor.strip()
    for tabla in (FICTICIOS, PUBLICADOS):
        for aguja, motivo in tabla.items():
            if aguja.lower() in v.lower():
                return motivo
    return None


def revisar(p: pathlib.Path) -> tuple[list[tuple[str, str]], bool]:
    """Objetivo: los hallazgos reales de un documento. Salida: (hallazgos, se_pudo_leer)."""
    from src.coordinador import guardrails  # noqa: PLC0415

    texto = _texto_de(p)
    if texto is None:
        return [], False
    hallazgos: list[tuple[str, str]] = []
    for nombre, patron in guardrails._SECRETOS:  # noqa: SLF001
        for m in patron.finditer(texto):
            bruto = m.group(0)
            previo = texto[max(0, m.start() - 40):m.start()]
            if _es_ficticio(bruto) or (nombre == "credencial" and ANTES_INOCENTE.search(previo)):
                continue
            hallazgos.append((nombre, bruto[:70]))
    for tipo, patron, _ in guardrails._PII:  # noqa: SLF001
        for m in patron.finditer(texto):
            if _es_ficticio(m.group(0)):
                continue
            hallazgos.append((f"dato personal:{tipo}", m.group(0)[:70]))
    return hallazgos, True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raiz", action="append", default=None,
                    help="Carpeta a revisar (repetible). Por omisión, todo el repositorio.")
    args = ap.parse_args()

    # -z y corte por NUL: hay documentos con espacios en el nombre, y partir por espacios los
    # rompe en dos rutas que no existen — el archivo se salta en silencio. Pasó al escribir esto.
    cmd = ["git", "ls-files", "-z"] + (args.raiz or [])
    salida = subprocess.run(cmd, capture_output=True, check=True).stdout
    todos = [pathlib.Path(n.decode()) for n in salida.split(b"\x00") if n]
    docs = [p for p in todos if p.suffix.lower() in DOCUMENTOS and p.exists()]

    # Un repositorio SIN archivos versionados no es un repositorio limpio: es una lista que no se
    # pudo armar. Sin esta guarda, la comprobación daba verde en un repositorio vacío —y también
    # si el listado se rompiera—, protegiendo sólo en apariencia. Es el mismo caso que `compileall`
    # sobre carpetas que no existen, que ya está declarado en .githooks/comprobaciones.
    if not todos:
        print("NO SÉ: `git ls-files` no devolvió ningún archivo versionado.")
        print("  No se revisó nada; esto no es un verde.")
        return 2

    print(f"Archivos versionados: {len(todos)} · documentos a revisar: {len(docs)}")
    if not docs:
        print("  Ninguno de los tipos que el hook de secretos no mira "
              f"({', '.join(DOCUMENTOS)}). Nada que revisar.")
        return 0

    con_hallazgos, ilegibles = 0, []
    for p in sorted(docs):
        hallazgos, se_leyo = revisar(p)
        if not se_leyo:
            ilegibles.append(p)
            continue
        if hallazgos:
            con_hallazgos += 1
            print(f"\n  ✗ {p}")
            for tipo, valor in hallazgos[:8]:
                print(f"      {tipo}: {valor}")

    print()
    if ilegibles:
        print(f"NO SÉ: {len(ilegibles)} documento(s) no se pudieron leer, así que NO fueron")
        print("revisados. Un documento ilegible no es un documento limpio.")
        for p in ilegibles:
            print(f"  · {p}")
        print("\n  Si falta `pypdf`, instalalo: .venv/bin/pip install pypdf")
        return 2
    if con_hallazgos:
        print(f"✗ {con_hallazgos} documento(s) con secretos o datos personales sin declarar.")
        print("  Si son INVENTADOS, declaralos en FICTICIOS con su motivo.")
        print("  Si son REALES y están publicados a propósito —un buzón del servicio, el correo")
        print("  del Delegado de Protección de Datos—, van en PUBLICADOS. No es lo mismo.")
        return 1
    print(f"✓ {len(docs)} documentos revisados, sin secretos ni datos personales reales.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
