#!/usr/bin/env python3
# --8<-- encabezado-grupo
# Archivo: tools/renombrar_recetas.py
# Objetivo: Renombrar recetas cuyo nombre confunde, en el codigo y en la base, sin romper las vecinas.
# Proyecto: Recetario para Servicios de Catering.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# --8<-- fin-encabezado-grupo
"""Renombra recetas del catalogo.

POR QUE EXISTE  (2026-12-23)
En la auditoria AUD-FB71B11D13 **dos de las tres criticas salieron del NOMBRE de un plato**, no de
sus ingredientes:

  - «Chancho en piedra» -tomate, ajo, aji verde, cebolla, aceite y sal- fue marcado como
    «plato que tradicionalmente contiene ingredientes de origen animal» en un menu vegano.
  - «Empanadas de pino sin gluten», que es la receta CORRECTA, se confundio con «Empanadas de pino»
    porque **el nombre corto es subcadena del largo**, y nuestro propio guardrail de correccion
    anuncio que sacaba «Empanadas de pino» de una lista donde estaba la version sin gluten.

Son dos problemas distintos con la misma consecuencia: **un nombre que no dice lo que el plato es**.

EL ORDEN DE REEMPLAZO NO ES UN DETALLE
Reemplazar «Charquican» antes que «Charquican de cochayuyo» convierte el segundo en
«Charquican de vacuno de cochayuyo». Por eso NO se reemplaza clave por clave: se arma UNA
expresion con los 76 nombres ordenados de mas largo a mas corto, y gana siempre el mas largo. Asi
«Arroz con leche de almendras» se reconoce entero y no lo toca la regla de «Arroz con leche».
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

# Cada renombre dice QUE arregla. Un renombre sin motivo es un cambio de gusto.
RENOMBRES = {
    # (a) El nombre sugiere un ingrediente animal que el plato NO tiene.
    "Chancho en piedra": "Chancho en piedra (salsa de tomate, sin carne)",
    "Charquicán de cochayuyo": "Charquicán de cochayuyo (sin carne)",
    # (b) El nombre corto es subcadena del largo, y el guardrail no puede distinguirlos.
    "Charquicán": "Charquicán de vacuno",
    "Tomaticán": "Tomaticán de vacuno",
    "Lentejas": "Lentejas con longaniza",
    "Empanadas de pino": "Empanadas de pino con masa de trigo",
    "Arroz con leche": "Arroz con leche de vaca",
    "Alfajores": "Alfajores de hojarasca",
    "Sopaipillas": "Sopaipillas fritas",
}

# Lo que NO se toca: la bitacora y las fichas congeladas registran un momento, y corregirlas
# borraria el dato de que entonces se llamaban asi.
EXCLUIDOS = ("evidencias/", "prompts_ejecutados/", "resultados/", "docs/planes/historicos/",
             "docs/revisiones/historicos/")
VERSION_VIVA = "v0.2.7"


def _plano(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")


def nombres_del_catalogo() -> list[str]:
    from src.agente_cocinachilena import bd_recetas  # noqa: PLC0415
    return sorted(bd_recetas.RECETAS, key=len, reverse=True)


def patron(nombres: list[str]) -> re.Pattern:
    """UNA expresion con TODOS los nombres, del mas largo al mas corto. El alternador de Python
    prueba en orden, asi que el nombre largo gana y el corto no lo parte."""
    return re.compile("|".join(re.escape(n) for n in nombres))


def renombrar_texto(texto: str, pat: re.Pattern) -> tuple[str, int]:
    cambios = 0

    def cambiar(m: re.Match) -> str:
        nonlocal cambios
        nuevo = RENOMBRES.get(m.group(0))
        if nuevo:
            cambios += 1
            return nuevo
        return m.group(0)

    return pat.sub(cambiar, texto), cambios


def archivos() -> list[Path]:
    salida = []
    for p in list(RAIZ.rglob("*.py")) + list(RAIZ.rglob("*.md")):
        rel = p.relative_to(RAIZ).as_posix()
        if rel.startswith(EXCLUIDOS) or "/.venv/" in f"/{rel}" or rel.startswith(".venv/"):
            continue
        # Las fichas congeladas de versiones anteriores NO se tocan.
        if rel.startswith("work/Prueba_C_") and VERSION_VIVA not in rel:
            continue
        if p.name == Path(__file__).name:
            continue
        salida.append(p)
    return salida


def main() -> int:
    seco = "--aplicar" not in sys.argv
    nombres = nombres_del_catalogo()
    # IDEMPOTENTE A PROPOSITO. Correrla dos veces no es un error: la segunda vez los nombres viejos
    # ya no estan y los nuevos si. Fallar ahi convertiria la herramienta en una trampa para quien la
    # corra despues -o para el propio despliegue, que la puede encadenar-.
    ya = [n for n, nuevo_n in RENOMBRES.items() if n not in nombres and nuevo_n in nombres]
    faltan = [n for n in RENOMBRES if n not in nombres and n not in ya]
    if ya:
        print(f"Ya aplicados: {len(ya)} de {len(RENOMBRES)}.")
    if faltan:
        print(f"ERROR: estas recetas no estan en el catalogo ni con su nombre nuevo: {faltan}",
              file=sys.stderr)
        return 2
    if len(ya) == len(RENOMBRES):
        print("Nada que hacer en el codigo: el catalogo ya tiene los nombres nuevos.\n")
    pat = patron(nombres)

    print(f"{'EN SECO' if seco else 'APLICANDO'} · {len(RENOMBRES)} renombres sobre {len(nombres)} recetas\n")
    total, tocados = 0, 0
    for p in archivos():
        try:
            texto = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        nuevo, n = renombrar_texto(texto, pat)
        if n:
            total += n
            tocados += 1
            print(f"  {p.relative_to(RAIZ)}: {n}")
            if not seco:
                p.write_text(nuevo, encoding="utf-8")
    print(f"\n{total} reemplazo(s) en {tocados} archivo(s)")

    # La contraprueba: despues del cambio NINGUN nombre puede ser subcadena de otro.
    finales = [RENOMBRES.get(n, n) for n in nombres]
    quedan = [(a, b) for a in finales for b in finales if a != b and _plano(a) in _plano(b)]
    if quedan:
        print("\nCOLISIONES QUE QUEDAN:")
        for a, b in quedan:
            print(f"  «{a}» dentro de «{b}»")
        return 1
    print("0 colisiones por subcadena entre los nombres finales.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
