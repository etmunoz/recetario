#!/usr/bin/env python3
# --8<-- encabezado-grupo
# Archivo: tools/migrar_catalogo_20261223.py
# Objetivo: Aplicar en la base de PRODUCCION los cambios de catalogo del 2026-12-23.
# Proyecto: Recetario para Servicios de Catering.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# --8<-- fin-encabezado-grupo
"""Aplica en la base los cambios de catalogo del 2026-12-23: los renombres y el azucar.

POR QUE HACE FALTA, Y POR QUE ES URGENTE
`asegurar_bd()` **siembra lo que falta, no corrige lo que hay**. Si se despliega el codigo con los
nombres nuevos sin correr esto, la base queda con **las 9 viejas Y las 9 nuevas**: 85 recetas, con
los duplicados y —lo peor— **las colisiones por subcadena de vuelta**, que es justamente el defecto
que produjo la critica CAT-C2.

QUE TOCA
El nombre de una receta es su clave y viaja a dos tablas mas: `receta_items` y `receta_pasos`. Si se
renombra solo en `recetas`, los ingredientes y los pasos **quedan colgando de un nombre que ya no
existe** y la receta aparece vacia. Las tres se actualizan en la MISMA transaccion.

COMO SE CORRE
    python tools/migrar_nombres_de_recetas.py            # en seco, no escribe nada
    python tools/migrar_nombres_de_recetas.py --aplicar  # escribe
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from tools.renombrar_recetas import RENOMBRES  # noqa: E402


def main() -> int:
    from src.agente_cocinachilena import bd_recetas  # noqa: PLC0415

    seco = "--aplicar" not in sys.argv
    bd_recetas.asegurar_bd()
    hechos, ausentes, ya = 0, [], []
    with bd_recetas._conn() as db:  # noqa: SLF001
        actuales = {f["nombre"] for f in db.execute("SELECT nombre FROM recetas").fetchall()}
        print(f"{'EN SECO' if seco else 'APLICANDO'} · {len(actuales)} recetas en la base\n")
        for viejo, nuevo in RENOMBRES.items():
            if nuevo in actuales and viejo not in actuales:
                ya.append(nuevo)
                continue
            if viejo not in actuales:
                ausentes.append(viejo)
                continue
            if nuevo in actuales:
                print(f"  CHOQUE: «{viejo}» -> «{nuevo}», pero «{nuevo}» YA existe. No se toca.",
                      file=sys.stderr)
                return 1
            print(f"  «{viejo}»  ->  «{nuevo}»")
            if not seco:
                # El orden no importa dentro de la transaccion, pero las TRES van juntas: una
                # receta renombrada sin sus items es una receta vacia.
                db.execute("UPDATE recetas SET nombre = %s WHERE nombre = %s", (nuevo, viejo))
                db.execute("UPDATE receta_items SET receta = %s WHERE receta = %s", (nuevo, viejo))
                db.execute("UPDATE receta_pasos SET receta = %s WHERE receta = %s", (nuevo, viejo))
            hechos += 1

    if ya:
        print(f"\n  ya estaban con el nombre nuevo: {len(ya)}")
    if ausentes:
        print(f"\n  AVISO: no estaban en la base: {ausentes}", file=sys.stderr)
    print(f"\n{hechos} renombre(s) {'por aplicar' if seco else 'aplicados'}.")

    # ── Paso 2 · el azucar es un producto ELABORADO ──────────────────────────────────────────
    # Su refinado lo decide la marca —parte se filtra con carbon de hueso y parte no—, asi que
    # afirmar su aptitud vegana sin la ficha del proveedor es afirmar sobre un proceso que no
    # conocemos. La chancaca ya estaba marcada asi; el azucar no. Va aca y no en la semilla porque
    # `asegurar_bd()` siembra lo que falta y NO corrige lo que hay.
    with bd_recetas._conn() as db:  # noqa: SLF001
        fila = db.execute("SELECT ficha_proveedor FROM ingredientes WHERE nombre = %s",
                          ("azúcar",)).fetchone()
        if fila is None:
            print("\n  AVISO: no hay ingrediente «azúcar» en la base.", file=sys.stderr)
        elif fila["ficha_proveedor"]:
            print("\n  el azúcar ya está marcada como elaborada.")
        else:
            print("\n  «azúcar» -> ficha_proveedor = 1 (producto elaborado)")
            if not seco:
                db.execute("UPDATE ingredientes SET ficha_proveedor = 1 WHERE nombre = %s",
                           ("azúcar",))

    if not seco:
        # Verificar es un paso: se comprueba contra la BASE, no contra lo que creemos haber escrito.
        with bd_recetas._conn() as db:  # noqa: SLF001
            final = {f["nombre"] for f in db.execute("SELECT nombre FROM recetas").fetchall()}
            huerfanos = db.execute(
                "SELECT COUNT(*) AS c FROM receta_items i "
                "WHERE NOT EXISTS (SELECT 1 FROM recetas r WHERE r.nombre = i.receta)").fetchone()
        quedan = [v for v in RENOMBRES if v in final]
        print(f"  recetas en la base: {len(final)}")
        print(f"  nombres viejos que quedan: {quedan or 'ninguno'}")
        print(f"  ingredientes huerfanos: {huerfanos['c']}")
        if quedan or huerfanos["c"]:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
