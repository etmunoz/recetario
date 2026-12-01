# --8<-- encabezado-grupo
# Archivo: tools/verificar_herramientas_documentadas.py
# Objetivo: Comprobar que el inventario de herramientas que declara la documentación es el real.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 1540
# Última modificación: 20261201 1540
# --8<-- fin-encabezado-grupo

"""Compara las herramientas que **declara** `docs/manuales/manual_agentes.md` con las que el sistema
**tiene**, en las dos direcciones, y además comprueba los números que la documentación afirma.

Por qué existe. `manual_agentes.md` contesta *«qué puede disparar el modelo»*: es el inventario de
seguridad del proyecto, y la regla 9 de `AGENTS.md` obliga a actualizarlo en el mismo cambio que
agrega una herramienta. Las fases 1 y 2 del plan de remediación agregaron tres herramientas de
cliente y el manual siguió diciendo **diez**. Nadie lo notó porque **una lista mantenida a mano al
lado de lo que enumera no falla: solo deja de ser verdad**.

Lo que esta comprobación mide, y lo que no:

- **Mide** que los nombres coincidan en los dos sentidos (falta en el manual · sobra en el manual) y
  que cada número afirmado —«diez herramientas», «cinco por agente»— sea el de hoy.
- **No mide** que la descripción de cada herramienta sea correcta, ni que la columna «Efecto» diga la
  verdad. Eso se lee; acá solo se cuenta. Un manual puede pasar esta comprobación y describir mal lo
  que hace una herramienta.

El borde que conviene conocer antes de escribir: **lee toda frase de la forma «N herramientas»** y la
entiende como una afirmación sobre el inventario completo, o sobre el del agente en cuya sección está.
Una frase sobre un subconjunto —«las tres herramientas de cliente»— la hace fallar sin que nada esté
mal; se escribe sin el sustantivo («las tres de cliente»). Se eligió fallar de ese lado a propósito:
el error barato es reescribir una frase, y el caro es una cifra que dejó de ser verdad.

Salidas: 0 todo coincide · 1 hay discrepancia · 2 **NO SÉ** (no se pudo importar o leer algo).

Uso:  uv run --no-sync python tools/verificar_herramientas_documentadas.py
"""
from __future__ import annotations

import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

MANUAL = RAIZ / "docs" / "manuales" / "manual_agentes.md"
# Los documentos de bitácora y el registro de adopción NO se revisan: son registros congelados de un
# momento, y sus cifras describen ese momento, no el presente (convenciones §2, cap. 08 §2).
TAMBIEN = (RAIZ / "AGENTS.md",)

NUMEROS = {n: i for i, n in enumerate(
    "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince "
    "dieciseis diecisiete dieciocho diecinueve veinte".split())}
NUMEROS["dieciséis"] = 16


def _reales() -> dict[str, set[str]]:
    """Objetivo: el inventario real, preguntándoselo a cada paquete de agente.
    Entradas: ninguna. Salida: {agente: {nombre de herramienta}}."""
    from src.agente_administrador import herramientas as adm  # noqa: PLC0415
    from src.agente_cocinachilena import herramientas as coc  # noqa: PLC0415

    def nombres(modulo) -> set[str]:
        # Se leen del objeto que el agente expone, no de los `def` del archivo: un helper privado no
        # es una herramienta, y una herramienta puede venir de otro módulo.
        return {t.name for t in modulo.HERRAMIENTAS}

    return {"cocinachilena": nombres(coc), "administrador": nombres(adm)}


def _declaradas(texto: str) -> dict[str, set[str]]:
    """Objetivo: las herramientas que el manual lista, por agente.
    Entradas: texto del manual. Salida: {agente: {nombre}} — el agente lo da el último `### `backtick``."""
    por_agente: dict[str, set[str]] = {}
    agente = None
    for linea in texto.splitlines():
        if linea.startswith("### "):
            titulo = re.search(r"`([a-z_]+)`", linea)
            agente = titulo.group(1) if titulo else None
        fila = re.match(r"\|\s*`([a-z_]+)\(", linea)
        if fila and agente:
            por_agente.setdefault(agente, set()).add(fila.group(1))
    return por_agente


def _cifras(texto: str) -> list[tuple[str, int, str | None]]:
    """Objetivo: cada cantidad de herramientas que el texto afirma, y **de quién la afirma**.
    Entradas: texto. Salida: [(frase, cantidad, agente o None si habla del conjunto)].

    El agente importa: «cocinachilena — cinco herramientas» es falso hoy, y una comprobación que
    solo mirara el número lo dejaría pasar, porque cinco sí es el número del OTRO agente."""
    halladas = []
    agente = None
    for linea in texto.splitlines():
        if linea.startswith("#"):
            titulo = re.search(r"`([a-z_]+)`", linea)
            agente = titulo.group(1) if titulo else None
        for m in re.finditer(r"\*{0,2}(\d+|[a-záé]+)\*{0,2}\s+herramientas", linea, re.IGNORECASE):
            crudo = m.group(1).lower()
            n = int(crudo) if crudo.isdigit() else NUMEROS.get(crudo)
            if n is not None:
                halladas.append((m.group(0).replace("*", ""), n, agente))
    return halladas


def main() -> int:
    try:
        reales = _reales()
    except Exception as error:  # noqa: BLE001
        print(f"NO SÉ: no se pudo importar el inventario real ({type(error).__name__}: {error}).")
        return 2
    if not MANUAL.exists():
        print(f"NO SÉ: no existe {MANUAL.relative_to(RAIZ)}.")
        return 2

    texto = MANUAL.read_text(encoding="utf-8")
    declaradas = _declaradas(texto)
    problemas: list[str] = []

    for agente, tiene in sorted(reales.items()):
        dice = declaradas.get(agente, set())
        for falta in sorted(tiene - dice):
            problemas.append(f"{MANUAL.name}: `{agente}` tiene «{falta}» y el manual no la lista.")
        for sobra in sorted(dice - tiene):
            problemas.append(f"{MANUAL.name}: el manual lista «{sobra}» en `{agente}` y no existe.")
    for agente in sorted(set(declaradas) - set(reales)):
        problemas.append(f"{MANUAL.name}: el manual declara el agente `{agente}`, que no existe.")

    total = sum(len(v) for v in reales.values())
    por_agente = {a: len(v) for a, v in reales.items()}
    detalle = ", ".join(f"{a}: {c}" for a, c in sorted(por_agente.items()))
    for archivo in (MANUAL, *TAMBIEN):
        if not archivo.exists():
            print(f"NO SÉ: no existe {archivo.relative_to(RAIZ)}.")
            return 2
        for frase, n, agente in _cifras(archivo.read_text(encoding="utf-8")):
            # Dentro de la sección de un agente, la cifra es la de ESE agente; fuera, la del total.
            if agente in por_agente:
                if n != por_agente[agente]:
                    problemas.append(f"{archivo.name}: afirma «{frase}» de `{agente}`, "
                                     f"que hoy tiene {por_agente[agente]}.")
            elif n != total:
                problemas.append(f"{archivo.name}: afirma «{frase}»; hoy son {total} ({detalle}).")

    if problemas:
        print("La documentación no describe el inventario de herramientas de hoy:\n")
        for p in problemas:
            print(f"  ✗ {p}")
        print("\nSe corrige el documento, no esta comprobación: el inventario real es el del código.")
        return 1

    print(f"Las {total} herramientas que declara la documentación son las que existen ({detalle}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
