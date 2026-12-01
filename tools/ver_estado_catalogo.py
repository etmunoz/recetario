# --8<-- encabezado-grupo
# Archivo: tools/ver_estado_catalogo.py
# Objetivo: Mirar, sin escribir nada, en qué estado está el catálogo del backend activo.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 1820
# Última modificación: 20261201 1820
# --8<-- fin-encabezado-grupo

"""Informa el estado del catálogo **leyendo la base**, sin escribir una sola fila.

**Por qué existe.** Para verificar que las columnas opcionales llegaron pobladas a producción se
buscaba en el journal una línea que imprime el arranque. Eso falló por dos motivos a la vez: la línea
la imprime el servicio que llama a `asegurar_bd()` —el administrador, no el gateway— y **ninguna
unidad systemd declaraba `PYTHONUNBUFFERED`**, así que el `stdout` de Python iba a buffer de bloque y
la línea podía no aparecer nunca. Las dos cosas están arregladas, pero la lección es otra:
**verificar el estado de los datos preguntándole a los datos, no a un mensaje de log.** Un log que no
salió y un dato que no se escribió se ven idénticos.

No imprime ningún secreto: ni el DSN, ni usuarios, ni claves. Sólo cuenta filas y muestra ejemplos
del catálogo, que es dato de negocio.

Uso (en el servidor, con el entorno del servicio cargado):

    .venv/bin/python tools/ver_estado_catalogo.py
    .venv/bin/python tools/ver_estado_catalogo.py --ingrediente papa

Salidas: 0 el catálogo está poblado · 1 hay columnas opcionales enteras en su valor por defecto
· 2 **NO SÉ** (el backend activo no es durable, así que esto no es el catálogo de producción).
"""
from __future__ import annotations

import argparse
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))


def _cargar_env() -> None:
    """Carga el .env del proyecto sin pisar lo que ya esté en el entorno (el servicio manda)."""
    env = RAIZ / ".env"
    if not env.exists():
        return
    import os  # noqa: PLC0415

    for linea in env.read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.strip().startswith("#"):
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ingrediente", action="append", default=[],
                    help="Muestra la fila completa de este ingrediente (repetible).")
    args = ap.parse_args()

    _cargar_env()
    from src.agente_cocinachilena import bd_recetas as bd  # noqa: PLC0415

    backend = bd.asegurar_bd()
    durable = backend == "pg"
    print(f"Catálogo en «{backend}» — "
          + ("PostgreSQL, esquema propio: ESTE es el de producción." if durable
             else "InMem VOLÁTIL: sin PG_DSN o Postgres caído. **Esto NO es producción.**"))

    ingredientes = bd.listar_ingredientes()
    recetas = bd.listar_recetas()
    print(f"\n  {len(ingredientes)} ingredientes · {len(recetas)} recetas")

    if not ingredientes:
        print("\n  El catálogo está vacío: no hay nada que informar.")
        return 2 if not durable else 1

    print("\n  Columnas opcionales — cuántas filas tienen un valor propio:")
    print(f"  {'columna':<24} {'con dato':>10} {'por defecto':>12}   estado")
    vacias = []
    for col, tipo in bd._COLS_NUEVAS:  # noqa: SLF001 - la tool informa sobre el esquema a propósito
        defecto = bd._valor_por_defecto(tipo)  # noqa: SLF001
        if defecto is None:
            continue
        propios = sum(1 for i in ingredientes if i.get(col) != defecto)
        en_defecto = len(ingredientes) - propios
        if propios == 0:
            vacias.append(col)
            estado = "← ENTERA en su valor por defecto"
        elif en_defecto == 0:
            estado = "completa"
        else:
            estado = "parcial (lo normal: no todo aplica)"
        print(f"  {col:<24} {propios:>10} {en_defecto:>12}   {estado}")

    for nombre in args.ingrediente:
        fila = next((i for i in ingredientes if bd._comparable(i["nombre"]) == bd._comparable(nombre)), None)  # noqa: SLF001
        print(f"\n  «{nombre}»: " + ("no está en el catálogo." if fila is None else ""))
        if fila:
            for k, v in sorted(fila.items()):
                print(f"      {k:<24} {v!r}")

    if not durable:
        print("\nNO SÉ: el backend activo no es durable, así que esto no dice nada de producción.")
        return 2
    if vacias:
        print(f"\n{len(vacias)} columna(s) opcional(es) están enteras en su valor por defecto: "
              f"{', '.join(vacias)}.")
        print("Si son columnas recién creadas, el arranque del servicio debía poblarlas: revisa que el")
        print("servicio haya reiniciado DESPUÉS del despliegue. Si es a propósito, no hay nada que hacer.")
        return 1
    print("\nTodas las columnas opcionales tienen dato propio en al menos una fila.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
