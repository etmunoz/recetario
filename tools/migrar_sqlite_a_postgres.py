# --8<-- encabezado-grupo
# Archivo: tools/migrar_sqlite_a_postgres.py
# Objetivo: Migración única de la data histórica en SQLite al PostgreSQL del recetario (esquema propio).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261129 1550
# Última modificación: 20261129 1609
# --8<-- fin-encabezado-grupo

"""Migración **única** de la data que vivía en SQLite hacia PostgreSQL.

El proyecto ya no usa SQLite para persistir: config, estado de la clave Gemini, usuarios del login,
catálogo de recetas y memoria conversacional son tablas de PostgreSQL (ver `src/memoria/almacen.py`).
Esta herramienta **no** re-siembra desde cero: lee los archivos `.sqlite` que existan y **traslada sus
filas** al esquema propio del recetario, preservando los valores tal cual (en particular **salt y hash
de las claves**, para que nadie tenga que volver a la `CLAVE_INICIAL`).

Fuentes (rutas por defecto; se pueden apuntar a las de otro proyecto, p. ej. las de `tarea_2_curso_2`):

    logs/usuarios.sqlite       usuarios                       -> tabla usuarios
    logs/config.sqlite         config, estado                 -> tablas config y estado
    data/recetas_cl.sqlite     recetas/ingredientes/items     -> catálogo (reemplazo completo)
    logs/memoria.sqlite        conversaciones, accesos, …     -> memoria  (OPT-IN con --memoria)

La **memoria conversacional no se migra por defecto**: suele ser el historial de OTRO producto y
ensuciaría las métricas del monitor y el contexto de los agentes. Se activa a propósito con `--memoria`.

SEGURIDAD — el PostgreSQL del VPS es **compartido y está en producción**:

- Por defecto hace **dry-run**: muestra lo que escribiría y no toca nada. Hay que pasar `--aplicar`.
- Escribe **solo** dentro del esquema propio (`PG_SCHEMA`, def. `recetario`), nunca en `public`.
- Antes de escribir imprime **base y esquema de destino** para que se pueda abortar a tiempo.
- Si no hay `PG_DSN` alcanzable, **se niega a correr** (migrar al fallback volátil sería un no-op que
  se perdería al reiniciar).
- Es **idempotente**: las filas con clave primaria se actualizan en vez de duplicarse.

Uso:

    .venv/bin/python tools/migrar_sqlite_a_postgres.py                      # dry-run de lo que hay
    .venv/bin/python tools/migrar_sqlite_a_postgres.py --aplicar            # migra de verdad
    .venv/bin/python tools/migrar_sqlite_a_postgres.py --memoria --aplicar  # además el historial
    .venv/bin/python tools/migrar_sqlite_a_postgres.py --desde ~/tarea_2_curso_2 --aplicar
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sqlite3
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv  # noqa: E402 - tras ajustar sys.path


def _filas(archivo: pathlib.Path, tabla: str) -> list[dict]:
    """Objetivo: leer una tabla de un SQLite si el archivo y la tabla existen.
    Entradas: archivo (Path), tabla (str). Salida: list[dict] (vacía si no hay nada que leer)."""
    if not archivo.exists():
        return []
    con = sqlite3.connect(f"file:{archivo}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        hay = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (tabla,)).fetchone()
        if not hay:
            return []
        return [dict(r) for r in con.execute(f"SELECT * FROM {tabla}").fetchall()]  # noqa: S608
    finally:
        con.close()


def _migrar_usuarios(raiz: pathlib.Path, aplicar: bool) -> tuple[str, int, int]:
    """Traslada los usuarios preservando salt/hash (nadie pierde su clave)."""
    from src.config import usuarios

    filas = _filas(raiz / "logs" / "usuarios.sqlite", "usuarios")
    if not filas or not aplicar:
        return "usuarios", len(filas), 0
    n = 0
    with usuarios._conn() as db:  # noqa: SLF001 - migración: escribe en el store del proyecto a propósito
        for f in filas:
            db.execute("INSERT INTO usuarios (usuario, salt, hash, debe_cambiar, rol, ts) "
                       "VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (usuario) DO UPDATE SET "
                       "salt=EXCLUDED.salt, hash=EXCLUDED.hash, debe_cambiar=EXCLUDED.debe_cambiar, "
                       "rol=EXCLUDED.rol, ts=EXCLUDED.ts",
                       (f["usuario"], f["salt"], f["hash"], f.get("debe_cambiar", 1),
                        f.get("rol", "user"), f.get("ts")))
            n += 1
    return "usuarios", len(filas), n


def _migrar_config(raiz: pathlib.Path, aplicar: bool) -> list[tuple[str, int, int]]:
    """Traslada el almacén de config y el estado de la clave Gemini."""
    from src.config import ajustes, estado as estado_mod

    archivo = raiz / "logs" / "config.sqlite"
    res = []

    filas = _filas(archivo, "config")
    n = 0
    if filas and aplicar:
        with ajustes._conn() as db:  # noqa: SLF001
            for f in filas:
                db.execute("INSERT INTO config (clave, valor, ts) VALUES (%s,%s,%s) "
                           "ON CONFLICT (clave) DO UPDATE SET valor=EXCLUDED.valor, ts=EXCLUDED.ts",
                           (f["clave"], f["valor"], f.get("ts")))
                n += 1
    res.append(("config", len(filas), n))

    filas = _filas(archivo, "estado")
    n = 0
    if filas and aplicar:
        with estado_mod._conn() as db:  # noqa: SLF001
            for f in filas:
                db.execute("INSERT INTO estado (clave, ok, detalle, ts) VALUES (%s,%s,%s,%s) "
                           "ON CONFLICT (clave) DO UPDATE SET ok=EXCLUDED.ok, "
                           "detalle=EXCLUDED.detalle, ts=EXCLUDED.ts",
                           (f["clave"], f.get("ok"), f.get("detalle"), f.get("ts")))
                n += 1
    res.append(("estado", len(filas), n))
    return res


def _migrar_catalogo(raiz: pathlib.Path, aplicar: bool) -> list[tuple[str, int, int]]:
    """Traslada el catálogo de recetas (reemplazo completo: es un catálogo, no data acumulada)."""
    from src.agente_cocinachilena import bd_recetas

    archivo = raiz / "data" / "recetas_cl.sqlite"
    ing = _filas(archivo, "ingredientes")
    rec = _filas(archivo, "recetas")
    items = _filas(archivo, "receta_items")
    if not (ing or rec or items) or not aplicar:
        return [("ingredientes", len(ing), 0), ("recetas", len(rec), 0), ("receta_items", len(items), 0)]
    with bd_recetas._conn() as db:  # noqa: SLF001
        for t in ("receta_items", "recetas", "ingredientes"):
            db.execute(f"DELETE FROM {t}")  # noqa: S608
        for f in ing:
            db.execute("INSERT INTO ingredientes (nombre, unidad, precio_clp) VALUES (%s,%s,%s)",
                       (f["nombre"], f["unidad"], f["precio_clp"]))
        for f in rec:
            db.execute("INSERT INTO recetas (nombre, porciones_base, descripcion) VALUES (%s,%s,%s)",
                       (f["nombre"], f["porciones_base"], f["descripcion"]))
        for f in items:
            db.execute("INSERT INTO receta_items (receta, ingrediente, cantidad) VALUES (%s,%s,%s)",
                       (f["receta"], f["ingrediente"], f["cantidad"]))
    # el catálogo ya viene de la fuente: que `asegurar_bd` no lo vuelva a sembrar en este proceso
    bd_recetas._SEMBRADO["pg"] = True  # noqa: SLF001
    return [("ingredientes", len(ing), len(ing)), ("recetas", len(rec), len(rec)),
            ("receta_items", len(items), len(items))]


def _migrar_memoria(raiz: pathlib.Path, aplicar: bool) -> list[tuple[str, int, int]]:
    """Traslada la memoria conversacional y las bitácoras (OPT-IN: puede ser de otro producto)."""
    from src.memoria import bd as memoria

    archivo = raiz / "logs" / "memoria.sqlite"
    res = []
    # tablas con id autoincremental: se insertan sin id para que PostgreSQL asigne el suyo
    simples = {
        "conversaciones": ("sesion", "rol", "contenido", "agente", "ts"),
        "despachos": ("destinatario", "asunto", "estado", "ts"),
        "accesos": ("ruta", "metodo", "status", "con_api_key", "ts"),
        "eventos": ("usuario", "evento", "ts"),
    }
    for tabla, cols in simples.items():
        filas = _filas(archivo, tabla)
        n = 0
        if filas and aplicar:
            with memoria._conn() as db:  # noqa: SLF001
                marcas = ",".join(["%s"] * len(cols))
                for f in filas:
                    db.execute(f"INSERT INTO {tabla} ({','.join(cols)}) VALUES ({marcas})",  # noqa: S608
                               tuple(f.get(c) for c in cols))
                    n += 1
        res.append((tabla, len(filas), n))

    filas = _filas(archivo, "destinatarios")
    n = 0
    if filas and aplicar:
        with memoria._conn() as db:  # noqa: SLF001
            for f in filas:
                db.execute("INSERT INTO destinatarios (correo, nombre, activo, alta_ts) VALUES (%s,%s,%s,%s) "
                           "ON CONFLICT (correo) DO UPDATE SET nombre=EXCLUDED.nombre, activo=EXCLUDED.activo",
                           (f["correo"], f.get("nombre"), f.get("activo", 1), f.get("alta_ts")))
                n += 1
    res.append(("destinatarios", len(filas), n))

    filas = _filas(archivo, "perfiles")
    n = 0
    if filas and aplicar:
        with memoria._conn() as db:  # noqa: SLF001
            for f in filas:
                db.execute("INSERT INTO perfiles (usuario, nombre, idioma, saludo, ts) VALUES (%s,%s,%s,%s,%s) "
                           "ON CONFLICT (usuario) DO UPDATE SET nombre=EXCLUDED.nombre, "
                           "idioma=EXCLUDED.idioma, saludo=EXCLUDED.saludo, ts=EXCLUDED.ts",
                           (f["usuario"], f.get("nombre"), f.get("idioma"), f.get("saludo"), f.get("ts")))
                n += 1
    res.append(("perfiles", len(filas), n))
    return res


def _destino() -> tuple[str, str]:
    """Objetivo: confirmar contra qué base y esquema se va a trabajar (sin exponer la clave).
    Entradas: ninguna. Salida: (base, esquema). Aborta si Postgres no está alcanzable."""
    from src.memoria.almacen import esquema

    dsn = os.environ.get("PG_DSN", "").strip()
    if not dsn:
        print("ABORTA: no hay PG_DSN. Migrar al fallback volátil sería un no-op (se pierde al reiniciar).")
        raise SystemExit(2)
    import psycopg

    try:
        with psycopg.connect(dsn, connect_timeout=5) as c:
            base = c.execute("SELECT current_database()").fetchone()[0]
    except Exception as error:  # noqa: BLE001
        print(f"ABORTA: PostgreSQL no responde ({type(error).__name__}: {str(error)[:90]}).")
        raise SystemExit(2) from error
    return base, esquema()


def main() -> None:
    ap = argparse.ArgumentParser(description="Migra la data histórica de SQLite a PostgreSQL.")
    ap.add_argument("--desde", default=".", help="Raíz donde están logs/ y data/ (def. el repo actual).")
    ap.add_argument("--aplicar", action="store_true", help="Escribe de verdad (sin esto: dry-run).")
    ap.add_argument("--memoria", action="store_true",
                    help="Además migra la memoria conversacional y bitácoras (historial de otro producto).")
    args = ap.parse_args()

    load_dotenv()  # PG_DSN/PG_SCHEMA del .env (el entorno ya definido tiene prioridad)
    raiz = pathlib.Path(args.desde).expanduser().resolve()
    base, esq = _destino()
    modo = "APLICANDO" if args.aplicar else "DRY-RUN"
    print(f"{modo} · origen SQLite: {raiz}")
    print(f"           destino PostgreSQL: base «{base}», esquema «{esq}» (nunca public)\n")

    bloques: list[tuple[str, int, int]] = [_migrar_usuarios(raiz, args.aplicar)]
    bloques += _migrar_config(raiz, args.aplicar)
    bloques += _migrar_catalogo(raiz, args.aplicar)
    if args.memoria:
        bloques += _migrar_memoria(raiz, args.aplicar)

    print(f"  {'tabla':18} {'en SQLite':>10} {'migradas':>10}")
    for tabla, leidas, escritas in bloques:
        marca = "·" if leidas == 0 else ("→" if not args.aplicar else "✓")
        print(f"  {marca} {tabla:16} {leidas:>10} {escritas:>10}")

    if not args.memoria:
        print("\n  (La memoria conversacional NO se migró: agrega --memoria si la quieres.)")
    if not args.aplicar:
        print("\n  Nada se escribió. Repite con --aplicar para migrar.")
    else:
        print("\n  Listo. Verifica en el monitor y con una consulta real.")


if __name__ == "__main__":
    main()
