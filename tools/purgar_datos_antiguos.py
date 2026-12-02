# --8<-- encabezado-grupo
# Archivo: tools/purgar_datos_antiguos.py
# Objetivo: Aplicar la política de retención: purgar lo que pasó su plazo, o sólo mostrar qué se iría.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 0945
# Última modificación: 20261202 2020
# --8<-- fin-encabezado-grupo

"""Purga de retención · **DOC-G05** (`TK-0FA9000E`), decisión **D4** del PM.

Los plazos **no se escriben acá**: viven en `src/memoria/retencion.py`, que es el único lugar que los
declara, y esta herramienta los imprime. Así la documentación puede apuntar a una corrida en vez de
repetir números que envejecen.

**Por omisión no borra nada.** Hay que pasar `--aplicar`, y lo dice en la salida. Una herramienta que
borra datos por omisión no se puede usar para mirar.

Uso:

    .venv/bin/python tools/purgar_datos_antiguos.py --plazos     # la política, sin tocar la base
    .venv/bin/python tools/purgar_datos_antiguos.py              # qué se iría (NO borra)
    .venv/bin/python tools/purgar_datos_antiguos.py --aplicar    # borra
    .venv/bin/python tools/purgar_datos_antiguos.py --usuario ana            # qué hay de ana
    .venv/bin/python tools/purgar_datos_antiguos.py --usuario ana --aplicar  # borrado a pedido

La corre sola el timer `recetario-purga.timer` (ver `deploy/systemd/`), que es la **purga automática**
que pide D4: si dependiera de que alguien se acuerde, no sería una política.

Salidas: 0 todo bien · 1 hay una tabla sin plazo decidido · 2 **NO SÉ** (el backend no es durable, así
que esto no es la base de producción y no se borra nada).
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))


# El cargador del .env es UNO solo (src/config/entorno.py). Hubo cuatro copias y dos
# resolvían distinto dentro del mismo archivo — ver el motivo completo allá.
from src.config.entorno import avisar_de_duplicadas, cargar_env


def _mostrar_plazos(retencion) -> None:  # noqa: ANN001
    print("Política de retención declarada (src/memoria/retencion.py)\n")
    print(f"  {'tabla':<16} {'plazo':>8}   qué guarda")
    for tabla, (dias, _col, que) in sorted(retencion.PLAZOS.items()):
        print(f"  {tabla:<16} {dias:>5} d   {que}")
    print(f"\n  Sin plazo por antigüedad —se borran A PEDIDO, no por el calendario:")
    for tabla, motivo in sorted(retencion.SIN_PLAZO.items()):
        print(f"  {tabla:<16} {'—':>7}   {motivo}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plazos", action="store_true",
                    help="Imprime la política declarada y termina, sin tocar la base.")
    ap.add_argument("--aplicar", action="store_true",
                    help="Borra de verdad. Sin esto, sólo cuenta qué se iría.")
    ap.add_argument("--usuario", help="Borrado A PEDIDO: todo lo de esta persona, no por antigüedad.")
    ap.add_argument("--con-claves-duplicadas", action="store_true",
                    help="Corre aunque el .env defina dos veces una clave que decide DÓNDE se borra.")
    args = ap.parse_args()

    cargar_env()
    # Sólo cuando va a BORRAR: `--plazos` no toca la base y el conteo sin `--aplicar` tampoco, así
    # que no tiene sentido frenarlos. En el servidor esto nunca se dispara —el despliegue excluye el
    # `.env`, así que no hay archivo que pueda tener duplicados— y por eso negarse no puede dejar sin
    # correr la purga de las 04:30, que no tiene a nadie mirando.
    if (args.aplicar or args.usuario) and avisar_de_duplicadas("Esta purga") \
            and not args.con_claves_duplicadas:
        print("\n  No se borró nada. Revisá el .env, o pasá --con-claves-duplicadas a sabiendas.")
        return 2
    from src.memoria import retencion  # noqa: PLC0415

    if args.plazos:
        _mostrar_plazos(retencion)
        sin_decidir = retencion.tablas_sin_decidir()
        if sin_decidir:
            print(f"\n  ⚠ {len(sin_decidir)} tabla(s) sin plazo decidido: {', '.join(sin_decidir)}.")
            return 1
        return 0

    if args.usuario:
        res = retencion.borrar_datos_de_usuario(args.usuario, aplicar=args.aplicar)
        if not res["ok"]:
            print(res["error"])
            return 1
        verbo = "Se borraron" if res["aplicado"] else "Se borrarían"
        print(f"Borrado a pedido de «{res['usuario']}» — {verbo} {res['total']} fila(s):")
        for tabla, n in sorted(res["por_tabla"].items()):
            print(f"  {tabla:<16} {n:>6}")
        print("\n  NO se borra la cuenta del login: dar de baja a alguien es otro pedido, y se hace")
        print("  en la pestaña Usuarios del administrador.")
        if not res["aplicado"]:
            print("\n(Nada se borró — agrega --aplicar.)")
        return 0

    res = retencion.purgar(aplicar=args.aplicar)
    print("Catálogo de memoria en «{}» — {}".format(
        res["backend"],
        "PostgreSQL: ESTA es la base de producción." if res["durable"]
        else "InMem VOLÁTIL: **esto NO es producción** y no hay nada durable que purgar."))
    verbo = "borradas" if res["aplicado"] else "se irían"
    print(f"\n  {'tabla':<16} {'plazo':>7} {'corte':>12} {'filas ' + verbo:>16}")
    for tabla, d in sorted(res["por_tabla"].items()):
        print(f"  {tabla:<16} {d['plazo_dias']:>5} d {d['limite']:>12} {d['filas']:>16}")
    print(f"  {'TOTAL':<16} {'':>7} {'':>12} {res['total']:>16}")

    if res["sin_decidir"]:
        print(f"\n⚠ {len(res['sin_decidir'])} tabla(s) de la memoria no tienen plazo decidido: "
              f"{', '.join(res['sin_decidir'])}.")
        print("Decidilo en src/memoria/retencion.py —PLAZOS o SIN_PLAZO, con su motivo—: una tabla")
        print("que no está en ninguno de los dos quedó fuera de la política sin que nadie lo decidiera.")
        return 1
    if not res["durable"]:
        print("\nNO SÉ: el backend no es durable, así que esto no dice nada de producción.")
        return 2
    if not res["aplicado"]:
        print("\n(Nada se borró — agrega --aplicar.)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
