# --8<-- encabezado-grupo
# Archivo: src/memoria/almacen.py
# Objetivo: Motor de almacenamiento reutilizable: PostgreSQL PRIMARIO (durable, esquema propio) + fallback volátil InMem.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261129 1550
# Última modificación: 20261129 1609
# --8<-- fin-encabezado-grupo

"""Motor de almacenamiento con **PostgreSQL primario** y **fallback volátil InMem**.

TODA la persistencia del proyecto usa este motor (memoria conversacional, almacén de config, estado de
la clave Gemini, usuarios del login y catálogo de recetas): los datos viven en **PostgreSQL** (`PG_DSN`)
y, si la CONEXIÓN falla, se degrada a **SQLite `:memory:`** (volátil) para que el sistema siga operando
—sin persistir— hasta que Postgres vuelva. Es la *tolerancia total* de `plan_scaffold_20261127_1135.md` §3.5.

Uso:

    def _ddl(idcol: str) -> list[str]:
        return [f"CREATE TABLE IF NOT EXISTS config (clave TEXT PRIMARY KEY, valor TEXT, ts TEXT)"]

    _ALM = Almacen("config", _ddl)
    with _ALM.conn() as db:
        fila = db.execute("SELECT valor FROM config WHERE clave=%s", (clave,)).fetchone()

Reglas:

- El SQL se escribe SIEMPRE con placeholders `%s` (estilo psycopg); para el fallback se traducen a `?`.
- Las columnas se leen por nombre (`fila["col"]`, `dict(fila)`): válido en ambos backends.
- `_ddl(idcol)` recibe la definición de la columna id, que difiere entre PostgreSQL y SQLite; si la
  tabla no lleva id autoincremental, el parámetro simplemente se ignora.
- El DDL se aplica solo (`CREATE TABLE IF NOT EXISTS`) la primera vez en cada backend.

**Aislamiento (el PostgreSQL del VPS es compartido y está en producción).** Todas las tablas viven en
un **esquema propio** —`PG_SCHEMA`, por defecto `recetario`— que se crea solo y se fija por conexión con
`SET search_path`. Nunca se escribe en `public`: así ni un error de configuración ni un test mal
apuntado pueden tocar las tablas de otro proyecto. Combinado con el rol/base dedicados, son dos capas.

El store volátil es un atributo de la **instancia**: un `importlib.reload` del módulo que crea el
`Almacen` lo deja vacío otra vez, que es lo que usan los tests para ser herméticos.
"""
from __future__ import annotations

import os
import re
import sqlite3
from collections.abc import Callable
from contextlib import contextmanager

_DICT_ROW = None  # psycopg.rows.dict_row, importado perezosamente

ID_PG = "BIGSERIAL PRIMARY KEY"
ID_SQLITE = "INTEGER PRIMARY KEY AUTOINCREMENT"

# Esquema propio: el PostgreSQL del VPS es COMPARTIDO y está EN PRODUCCIÓN. Todas las tablas del
# recetario viven dentro de este esquema, nunca en `public`, para que ninguna escritura —ni un test
# mal apuntado— pueda aterrizar sobre las tablas de otro proyecto.
ESQUEMA_DEF = "recetario"
_RE_IDENT = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")


def esquema() -> str:
    """Objetivo: nombre del esquema PostgreSQL del proyecto (`PG_SCHEMA`, def. 'recetario').
    Entradas: ninguna. Salida: str validado como identificador seguro (minúsculas, sin comillas)."""
    s = (os.environ.get("PG_SCHEMA", "") or ESQUEMA_DEF).strip().lower()
    if not _RE_IDENT.match(s):
        raise ValueError(f"PG_SCHEMA inválido: {s!r} (se espera [a-z_][a-z0-9_]*)")
    return s


def _pg_connect(dsn: str):
    """Objetivo: abrir una conexión a PostgreSQL ya apuntada al esquema del proyecto.
    Entradas: dsn (str) — el `PG_DSN`. Salida: conexión psycopg con `search_path` fijado al esquema
    propio (lo crea si no existe). Lanza si no se puede conectar."""
    global _DICT_ROW
    import psycopg  # import perezoso: el módulo es importable sin psycopg si solo se usa InMem

    if _DICT_ROW is None:
        from psycopg.rows import dict_row

        _DICT_ROW = dict_row
    esq = esquema()
    c = psycopg.connect(dsn, connect_timeout=5)
    try:
        with c.cursor() as cur:
            # Orden importante: el esquema debe existir ANTES de fijar el search_path, o el primer
            # CREATE TABLE fallaría con "no schema has been selected to create in".
            cur.execute(f'CREATE SCHEMA IF NOT EXISTS "{esq}"')
            cur.execute(f'SET search_path TO "{esq}"')
        c.commit()
    except Exception:
        c.close()
        raise
    return c


class _Db:
    """Fachada mínima sobre la conexión activa: unifica placeholders y acceso a filas por nombre.

    SQL siempre con placeholders `%s` (psycopg); para el fallback InMem se traducen a `?`.
    Accede a las columnas por nombre (`fila["col"]`) y usa `dict(fila)` — válido en ambos backends.
    """

    def __init__(self, conn, backend: str):
        self.conn = conn
        self.backend = backend

    @property
    def durable(self) -> bool:
        """True si la conexión activa es la durable (PostgreSQL)."""
        return self.backend == "pg"

    def execute(self, sql: str, params: tuple = ()):  # noqa: ANN001
        if self.backend == "pg":
            cur = self.conn.cursor(row_factory=_DICT_ROW)
            cur.execute(sql, params)
            return cur
        return self.conn.execute(sql.replace("%s", "?"), params)


def tablas_de_ddl(ddl: list[str]) -> list[str]:
    """Objetivo: los nombres de tabla que crea un DDL.
    Entradas: ddl (list[str]) — las sentencias de un almacén. Salida: lista ordenada de nombres.

    Vive acá y no en cada módulo porque lo usan tres: `bd`, `trazas` y la política de retención. Tres
    copias del mismo parser se desincronizan, y el sintoma seria que una tabla existe para uno y no
    para otro — justo lo que la politica no puede permitirse."""
    marca = "CREATE TABLE IF NOT EXISTS "
    return sorted({s.split(marca, 1)[1].split("(", 1)[0].strip() for s in ddl if marca in s})


class Almacen:
    """Un almacén con PostgreSQL primario y fallback volátil InMem.

    Entradas del constructor: `nombre` (etiqueta para diagnóstico) y `ddl` — función que recibe la
    definición de la columna id y devuelve la lista de sentencias `CREATE TABLE IF NOT EXISTS`.
    """

    def __init__(self, nombre: str, ddl: Callable[[str], list[str]]):
        self.nombre = nombre
        self._ddl_pg = ddl(ID_PG)
        self._ddl_sqlite = ddl(ID_SQLITE)
        self._mem_conn: sqlite3.Connection | None = None
        self._pg_ddl_done = False

    @property
    def dsn(self) -> str:
        """`PG_DSN` leído del entorno en cada uso (así un cambio de entorno surte efecto sin reimportar)."""
        return os.environ.get("PG_DSN", "").strip()

    def _mem(self) -> sqlite3.Connection:
        """Conexión InMem (SQLite `:memory:`) de esta instancia. Volátil: se pierde al reiniciar."""
        if self._mem_conn is None:
            c = sqlite3.connect(":memory:", check_same_thread=False)
            c.row_factory = sqlite3.Row
            c.executescript(";\n".join(self._ddl_sqlite))
            self._mem_conn = c
        return self._mem_conn

    def _ensure_pg_ddl(self, c) -> None:  # noqa: ANN001
        """Crea las tablas en Postgres una vez por instancia/proceso (idempotente)."""
        if self._pg_ddl_done:
            return
        with c.cursor() as cur:
            for stmt in self._ddl_pg:
                cur.execute(stmt)
        c.commit()
        self._pg_ddl_done = True

    @contextmanager
    def conn(self):
        """Objetivo: entregar la conexión activa. Prefiere PostgreSQL (durable); ante fallo de CONEXIÓN
        cae a InMem (volátil). Hace commit al cerrar; en Postgres hace rollback y propaga si la
        operación falla.
        Entradas: ninguna. Salida (context manager): `_Db` — fachada con `execute()` y `backend`."""
        c = None
        if self.dsn:
            try:
                c = _pg_connect(self.dsn)
                self._ensure_pg_ddl(c)
            except Exception:  # noqa: BLE001 - conexión/DDL caída -> fallback InMem
                if c is not None:
                    try:
                        c.close()
                    except Exception:  # noqa: BLE001
                        pass
                c = None
        if c is not None:
            try:
                yield _Db(c, "pg")
                c.commit()
            except Exception:
                try:
                    c.rollback()
                except Exception:  # noqa: BLE001
                    pass
                raise
            finally:
                try:
                    c.close()
                except Exception:  # noqa: BLE001
                    pass
        else:
            mc = self._mem()
            yield _Db(mc, "mem")
            mc.commit()

    def estado(self) -> dict:
        """Objetivo: backend activo de este almacén (para el monitor/diagnóstico).
        Entradas: ninguna. Salida: dict — {almacen, backend: 'pg'|'mem', durable, esquema (si pg)}."""
        try:
            with self.conn() as db:
                e = {"almacen": self.nombre, "backend": db.backend, "durable": db.durable}
                if db.durable:
                    e["esquema"] = esquema()
                return e
        except Exception:  # noqa: BLE001
            return {"almacen": self.nombre, "backend": "mem", "durable": False}
