"""
> **Archivo:** `tools/partir_la_ficha.py`
> **Objetivo:** partir la ficha en N documentos para que el auditor la lea ENTERA, y comprobar que
>   al partirla no se perdió ni una línea
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 1030 · **Última modificación:** 20261223 1030

Por qué existe
--------------
El Agente Auditor reparte su presupuesto de lectura con un criterio **max-min** (`app/fuentes.py`,
función `repartir`): ordena las fuentes de menor a mayor y a cada una le da
`min(su largo, lo que queda / las que faltan)`. **Las fuentes chicas entran enteras; sólo las grandes
se reparten lo que sobra.**

De ahí sale el resultado contraintuitivo, medido con su propio código:

    1 documento + el repo   -> la ficha se lee al  78 %
    2 partes   + el repo    -> la ficha se lee al 100 %
    3 partes   + el repo    -> la ficha se lee al 100 %

Partir la ficha la vuelve «chica» y la protege. **No multiplica el presupuesto** —son 110.000
caracteres para el total, se suba como se suba— pero cambia cómo se reparte, y eso decide si la ficha
llega entera o recortada.

Y el corte **va en borde de sección**: el juez busca pasajes, así que una sección cortada al medio es
una sección que no se puede encontrar.

Lo que esta herramienta NO hace
-------------------------------
No edita la ficha. Lee, parte y escribe las partes; si la ficha cambia, se vuelve a correr. Las
partes son un **derivado**, igual que el PDF: `tests/test_partes_de_la_ficha.py` exige que no se
separen de su origen, que es el mismo control que ya frenó un push cuando el PDF quedó viejo.

Uso
---
    python tools/partir_la_ficha.py --partes 3
    python tools/partir_la_ficha.py --partes 3 --verificar   # no escribe: sólo comprueba
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FICHA = RAIZ / "work" / "Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md"
# **Las partes NO van al lado de la ficha, y el motivo se midió.** La primera versión las escribió en
# `work/` con el nombre de la ficha más `_parteN`, y **14 pruebas se pusieron en rojo**: el test que
# busca «la ficha vigente» hace `glob("work/Prueba_C_..._v*.md")` y se queda con la última por
# nombre — y `…v0.2.7_parte3.md` ordena DESPUÉS de `…v0.2.7.md`, porque `_` va después de `.`.
# Las partes se hicieron pasar por la ficha. Viven en su propia carpeta, con un nombre que dice qué
# son: así ninguna búsqueda las confunde con el documento, y queda claro qué hay que subir.
DESTINO = RAIZ / "work" / "entrega_al_auditor"

# Copiados del auditor (`agente3`), que es otro proyecto y no se modifica. `preauditoria.py
# --verificar-fuente` los contrasta contra el original para que una copia vieja no decida nada.
MAX_CARACTERES_JUEZ = 110_000          # app/documento.py:33
CABECERA_COMBINADA = "# Documentación combinada del agente\n\nFuentes:\n"
POR_FUENTE = 200                       # app/fuentes.py:275 — el canto de cada fuente

OK, NO, AVISO, FIN = "\033[32m", "\033[31m", "\033[33m", "\033[0m"


def repartir(largos: list[int], total: int) -> list[int]:
    """Copia TEXTUAL de `agente3/app/fuentes.py:254-261`. No se mejora ni se simplifica: su valor es
    reproducir exactamente lo que hace el auditor, incluida la división entera."""
    cupos, quedan = [0] * len(largos), max(0, total)
    orden = sorted(range(len(largos)), key=lambda i: largos[i])
    for k, i in enumerate(orden):
        cupos[i] = min(largos[i], quedan // (len(orden) - k))
        quedan -= cupos[i]
    return cupos


def _secciones(texto: str) -> list[tuple[str, str]]:
    """Objetivo: la ficha partida en (título, cuerpo) por cada `## `, con el frente aparte.

    El frente —la cabecera del grupo, el título `#` y la tabla de identificación— va en la parte 1 y
    **se repite en todas**: sin él, las partes 2 y 3 son texto suelto que no dice de qué agente
    hablan, y el juez las lee igual que cualquier otra fuente."""
    cortes = [m.start() for m in re.finditer(r"^## ", texto, re.MULTILINE)]
    if not cortes:
        raise SystemExit(f"{NO}NO SÉ cómo partir: la ficha no tiene ninguna sección `## `.{FIN}")
    partes = [("(frente)", texto[:cortes[0]])]
    for a, b in zip(cortes, cortes[1:] + [len(texto)]):
        trozo = texto[a:b]
        partes.append((trozo.split("\n", 1)[0].strip(), trozo))
    return partes


def _repartir_secciones(secciones: list[tuple[str, str]], n: int) -> list[list[tuple[str, str]]]:
    """Objetivo: agrupar las secciones en N partes lo más parejas posible, sin cortar ninguna.

    Se recorre en orden y se cierra una parte cuando pasar a la siguiente sección la alejaría más del
    tamaño ideal que dejarla acá. Es un reparto simple y bueno: lo que importa no es que las partes
    sean idénticas, sino que **ninguna supere su cupo**, y eso se comprueba después."""
    cuerpo = secciones[1:]                       # el frente se repite, no se reparte
    ideal = sum(len(c) for _, c in cuerpo) / n
    grupos: list[list[tuple[str, str]]] = [[]]
    acumulado = 0
    for titulo, texto in cuerpo:
        falta = len(grupos) < n
        if grupos[-1] and falta and abs(acumulado + len(texto) - ideal) > abs(acumulado - ideal):
            grupos.append([])
            acumulado = 0
        grupos[-1].append((titulo, texto))
        acumulado += len(texto)
    while len(grupos) < n:                       # una ficha con menos secciones que partes pedidas
        grupos.append([])
    return grupos


def _encabezado(i: int, n: int, titulos: list[str], nombre: str) -> str:
    """Objetivo: que cada parte diga qué es, de qué es parte y qué secciones trae.

    No es cortesía: el auditor concatena las fuentes en un solo texto y **el juez lee el encabezado
    como parte del documento**. Una parte que no dice «esto es 2 de 3 de la ficha de X» invita a
    leerla como un documento independiente e incompleto."""
    return (f"ESPECIFICACIÓN TÉCNICA · FICHA DEL AGENTE «COCINA CHILENA» · "
            f"**PARTE {i} DE {n}**\n\n"
            f"> Esta es la **parte {i} de {n}** de un único documento de diseño, partido sólo para que "
            f"quepa entero en el presupuesto de lectura del auditor. El documento completo es "
            f"`{nombre}`.\n>\n"
            f"> **Secciones en esta parte:** " + "; ".join(titulos.copy() or ["(ninguna)"]) + "\n\n")


def partir(n: int, escribir: bool) -> int:
    texto = FICHA.read_text(encoding="utf-8")
    secciones = _secciones(texto)
    frente = secciones[0][1]
    grupos = _repartir_secciones(secciones, n)

    piezas, nombres = [], []
    for i, grupo in enumerate(grupos, 1):
        titulos = [t.lstrip("# ").strip() for t, _ in grupo]
        cuerpo = _encabezado(i, n, titulos, FICHA.name) + frente + "".join(c for _, c in grupo)
        piezas.append(cuerpo)
        nombres.append(f"Ficha_del_agente_parte{i}_de_{n}.md")

    # **Lo primero que se comprueba: que no se perdió nada.** Partir un documento es la clase de
    # cambio que se da por correcto de un vistazo y pierde una sección sin que nadie lo note.
    rearmado = frente + "".join(c for g in grupos for _, c in g)
    if rearmado != texto:
        print(f"{NO}NO se escribió nada: al rearmar las partes NO se recupera la ficha.{FIN}")
        print(f"  original {len(texto):,} caracteres · rearmado {len(rearmado):,}")
        return 2

    cab = len(CABECERA_COMBINADA) + sum(len(f"- {x}") + 1 for x in nombres)
    cupos = repartir([len(p) for p in piezas], MAX_CARACTERES_JUEZ - cab - POR_FUENTE * len(piezas))
    print(f"La ficha mide {len(texto):,} caracteres y queda en {n} partes "
          f"(el frente se repite en cada una):\n")
    recortada = False
    for nombre, pieza, cupo in zip(nombres, piezas, cupos):
        entra = cupo >= len(pieza)
        recortada = recortada or not entra
        color = OK if entra else NO
        print(f"  {color}{nombre:<52} {len(pieza):>7,} caracteres · "
              f"cupo {cupo:>7,} · {'entra entera' if entra else 'SE RECORTA'}{FIN}")

    sobra = MAX_CARACTERES_JUEZ - cab - POR_FUENTE * len(piezas) - sum(len(p) for p in piezas)
    print(f"\n  Si además se sube el repositorio como fuente, le quedan ~{max(0, sobra):,} "
          f"caracteres.")
    if recortada:
        print(f"\n{NO}Con {n} partes alguna se recorta: probá con más partes.{FIN}")
        return 1

    if not escribir:
        print(f"\n{AVISO}--verificar: no se escribió ningún archivo.{FIN}")
        return 0

    for nombre, pieza in zip(nombres, piezas):
        DESTINO.mkdir(parents=True, exist_ok=True)
        destino = DESTINO / nombre
        destino.write_text(pieza, encoding="utf-8")
        print(f"  escrito: {destino.relative_to(RAIZ)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Parte la ficha para que el auditor la lea entera.")
    ap.add_argument("--partes", type=int, default=3)
    ap.add_argument("--verificar", action="store_true", help="no escribe: sólo comprueba y mide")
    args = ap.parse_args()
    if args.partes < 2:
        print(f"{NO}Con una sola parte no hay nada que partir: subí la ficha tal cual.{FIN}")
        return 2
    return partir(args.partes, escribir=not args.verificar)


if __name__ == "__main__":
    sys.exit(main())
