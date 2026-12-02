# --8<-- encabezado-grupo
# Archivo: tools/verificar_recuento_de_riesgos.py
# Objetivo: Comprobar que el recuento del registro de riesgos coincide con los riesgos que declara.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1110
# Última modificación: 20261202 1110
# --8<-- fin-encabezado-grupo

"""Compara la tabla «Recuento» de `docs/manuales/manual_riesgos.md` con los riesgos que el propio
documento declara, en las dos direcciones.

**Por qué existe.** El recuento es una lista mantenida a mano al lado de lo que enumera, y eso no
falla: deja de ser verdad. El 2026-12-02, al mover **R-13** de *aceptado* a *mitigado*, la tabla
siguió diciendo «Mitigados 10» con once mitigados y «Aceptados» sin R-13 — dos afirmaciones falsas en
el documento que contesta *qué puede salir mal y qué sigue abierto*. Es el mismo defecto que ya tenía
el inventario de herramientas, y se arregla igual: derivando.

Lo que mide, y lo que no:

- **Mide** que cada riesgo con `Estado: X` aparezca en la fila de X, que no aparezca en otra, y que
  el número de cada fila sea la cantidad de identificadores que lista.
- **No mide** si el estado declarado es cierto. Que R-13 diga MITIGADO no prueba que esté mitigado;
  eso lo prueba la evidencia que el propio bloque cita. Acá sólo se cuenta.

Salidas: 0 el recuento coincide · 1 hay discrepancia · 2 **NO SÉ** (no se pudo leer el documento).
"""
from __future__ import annotations

import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
REGISTRO = RAIZ / "docs" / "manuales" / "manual_riesgos.md"

# Fila del recuento -> palabra que usa el bloque de cada riesgo en «Estado: ...».
FILAS = {"Abiertos": "ABIERTO", "Mitigados": "MITIGADO", "Aceptados": "ACEPTADO",
         "Cerrados": "CERRADO"}


def _declarados(texto: str) -> dict[str, str]:
    """Objetivo: el estado que declara cada riesgo, leído de su propio bloque.
    Entradas: texto del registro. Salida: {R-NN: ESTADO}."""
    estados: dict[str, str] = {}
    for bloque in texto.split("\n### R-")[1:]:
        rid = "R-" + bloque.split(" ", 1)[0].strip()
        m = re.search(r"Estado:\s*([A-ZÁÉÍÓÚ]+)", bloque)
        if m:
            estados[rid] = m.group(1)
    return estados


def _recuento(texto: str) -> dict[str, tuple[int, set[str]]]:
    """Objetivo: lo que afirma la tabla del recuento.
    Entradas: texto. Salida: {fila: (número afirmado, {identificadores listados})}."""
    filas: dict[str, tuple[int, set[str]]] = {}
    for fila in FILAS:
        m = re.search(rf"\|\s*\*\*{fila}\*\*\s*\|\s*(\d+)\s*\|([^|]*)\|", texto)
        if m:
            filas[fila] = (int(m.group(1)), set(re.findall(r"R-\d+", m.group(2))))
    return filas


def main() -> int:
    if not REGISTRO.exists():
        print(f"NO SÉ: no existe {REGISTRO.relative_to(RAIZ)}.")
        return 2
    texto = REGISTRO.read_text(encoding="utf-8")
    declarados = _declarados(texto)
    filas = _recuento(texto)
    if not declarados or not filas:
        print("NO SÉ: no encontré los bloques de riesgo o la tabla del recuento "
              f"({len(declarados)} riesgos, {len(filas)} filas).")
        return 2

    problemas: list[str] = []
    for fila, palabra in FILAS.items():
        reales = {r for r, e in declarados.items() if e == palabra}
        if fila not in filas:
            if reales:
                problemas.append(f"hay {len(reales)} riesgo(s) «{palabra}» y el recuento no tiene "
                                 f"fila «{fila}»: {', '.join(sorted(reales))}")
            continue
        afirmado, listados = filas[fila]
        for falta in sorted(reales - listados):
            problemas.append(f"{falta} dice «{palabra}» y no está en la fila «{fila}»")
        for sobra in sorted(listados - reales):
            estado = declarados.get(sobra, "no existe en el documento")
            problemas.append(f"la fila «{fila}» lista {sobra}, que dice «{estado}»")
        if afirmado != len(listados):
            problemas.append(f"la fila «{fila}» afirma {afirmado} y lista {len(listados)}")

    sin_estado = sorted(r for r in re.findall(r"\n### (R-\d+)", texto) if r not in declarados)
    for r in sin_estado:
        problemas.append(f"{r} no declara «Estado:» en su bloque")

    if problemas:
        print("El recuento no describe los riesgos que el documento declara:\n")
        for p in problemas:
            print(f"  ✗ {p}")
        print("\nSe corrige el documento: los bloques de cada riesgo son la fuente, el recuento los suma.")
        return 1

    print(f"El recuento coincide con los {len(declarados)} riesgos declarados "
          + " · ".join(f"{f}: {n}" for f, (n, _l) in sorted(filas.items())) + ".")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
