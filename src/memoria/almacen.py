# --8<-- encabezado-grupo
# Archivo: src/memoria/almacen.py
# Objetivo: Motor de almacenamiento reutilizable: PostgreSQL PRIMARIO (durable, esquema propio) + fallback volátil InMem.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261129 1550
# Última modificación: 20261203 1115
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
import atexit
import re
import sqlite3
import sys
import threading
import time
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


# ── el pool de conexiones ───────────────────────────────────────────────────────────────────────
# **Por qué existe, medido el 2026-12-03.** Antes, cada `conn()` abría una conexión TCP nueva a
# PostgreSQL, se autenticaba y la cerraba al salir. El listado de recetas del administrador hace
# `clasificar` y `costear_receta` por cada receta —2 conexiones cada una— así que dibujar una
# pantalla costaba **307 ciclos de conectar-autenticar-cerrar**. La consulta era lo barato: lo caro
# era el saludo. A 8 ms por ciclo son 2,5 segundos, y volver a la lista los pagaba otra vez.
#
# Un pool arregla la causa y no el síntoma: **sirve a todo el proyecto** —chat, monitor,
# administrador— y no sólo a la pantalla que lo hizo evidente.
#
# Lo que NO cambia, y es lo que hay que cuidar al leer esto: si no se puede OBTENER una conexión se
# sigue cayendo al InMem volátil, igual que antes; pero si falla una consulta YA abierta, el error
# se propaga. Confundir las dos cosas convertiría un error de SQL en un silencioso cambio de
# backend, y entonces el sistema «funcionaría» escribiendo en un almacén que se pierde al reiniciar.
_POOLS: dict[str, object] = {}
_POOLS_LOCK = threading.Lock()

#: Hasta cuándo NO volver a intentar abrir el pool de un DSN que acaba de fallar.
#:
#: **El defecto que lo pidió, medido el 2026-12-03 en la suite.** Al poner el pool, las pruebas que
#: simulan PostgreSQL caído pasaron de segundos a **110 segundos**: cada intento esperaba el timeout
#: completo, y ninguno recordaba que el anterior ya había fallado. En producción eso es peor que
#: lento — con la base caída, CADA petición colgaría el timeout entero antes de caer al fallback,
#: y el sistema se volvería inusable justo cuando el fallback existe para que no lo sea.
#:
#: Con esto, **la primera petición paga y las siguientes caen directo al InMem** durante unos
#: segundos. Es corto a propósito: si la base vuelve, se nota enseguida.
_FALLO_HASTA: dict[str, float] = {}
ESPERA_TRAS_FALLO_S = 20.0

#: Cuántas conexiones puede tener abiertas cada proceso. Bajo a propósito: la instancia de
#: PostgreSQL del VPS es **compartida con otros proyectos**, y un pool generoso en cuatro servicios
#: se convierte en un consumo que nadie pidió. Se sube con `PG_POOL_MAX` si hiciera falta.
POOL_MAX_DEF = 4

#: Cuánto se espera a abrir el pool o a sacar una conexión. Era el `connect_timeout=5` de antes, y
#: se conserva en ese orden de magnitud: subirlo hace que una base caída tarde más en notarse.
ESPERA_APERTURA_S = 5.0


def cerrar_pools() -> int:
    """Objetivo: cerrar los pools abiertos y detener sus hilos. Salida: cuántos se cerraron.

    **El defecto que lo pidió, medido en el servidor el 2026-12-03** —y que la suite local NO podía
    encontrar—. Al terminar un proceso que había usado el pool, `psycopg_pool` avisaba:

        couldn't stop thread 'recetario-worker-0' within 5.0 seconds
        hint: you can try to call 'close()' explicitly

    Son los hilos del pool, que nadie detenía. En una herramienta se traduce en segundos de más al
    salir; en un servicio, en un `systemctl restart` que se queda esperando a que el proceso muera.
    Se registra en `atexit` para que valga también cuando nadie se acuerda de llamarlo.

    **Por qué la suite no lo veía:** `tests/conftest.py` vacía `PG_DSN` para que ninguna prueba
    toque un PostgreSQL real, así que ahí **nunca se crea un pool**. La hermeticidad que protege la
    base de producción es la misma que esconde este defecto — y es un intercambio que vale la pena,
    siempre que se sepa que existe."""
    with _POOLS_LOCK:
        pools = list(_POOLS.values())
        _POOLS.clear()
    for pool in pools:
        try:
            pool.close()
        except Exception:  # noqa: BLE001 - cerrar es mejor esfuerzo: nadie espera el resultado
            pass
    return len(pools)


atexit.register(cerrar_pools)


def _configurar_conexion(c) -> None:  # noqa: ANN001
    """Deja una conexión nueva del pool apuntada al esquema del proyecto.

    Corre **una vez por conexión física**, no por consulta: es justamente lo que el pool permite
    dejar de pagar. El orden importa — el esquema debe existir ANTES de fijar el `search_path`, o el
    primer `CREATE TABLE` falla con «no schema has been selected to create in»."""
    esq = esquema()
    with c.cursor() as cur:
        cur.execute(f'CREATE SCHEMA IF NOT EXISTS "{esq}"')
        cur.execute(f'SET search_path TO "{esq}"')
    c.commit()


def _pool(dsn: str):
    """Objetivo: el pool de este DSN, creándolo la primera vez. Lanza si no se puede abrir.
    Entradas: dsn (str). Salida: ConnectionPool.

    Un pool por DSN y por proceso. **No se cachea un pool que no abrió**: si PostgreSQL está caído
    al arrancar, el siguiente intento vuelve a probar en vez de quedarse con el fallback para
    siempre."""
    global _DICT_ROW

    with _POOLS_LOCK:
        p = _POOLS.get(dsn)
        if p is not None:
            return p
        from psycopg.rows import dict_row  # noqa: PLC0415
        from psycopg_pool import ConnectionPool  # noqa: PLC0415

        if _DICT_ROW is None:
            _DICT_ROW = dict_row
        # Un DSN que falló hace poco no se reintenta: el que paga el timeout es el primero.
        if time.monotonic() < _FALLO_HASTA.get(dsn, 0.0):
            raise RuntimeError("PostgreSQL falló hace poco; no se reintenta todavía")
        maximo = max(1, int(os.environ.get("PG_POOL_MAX", POOL_MAX_DEF)))
        nuevo = ConnectionPool(
            dsn, min_size=1, max_size=maximo, timeout=ESPERA_APERTURA_S,
            kwargs={"connect_timeout": 5},
            configure=_configurar_conexion,
            # Una conexión del pool puede haber muerto —Postgres reiniciado, corte de red— y se vería
            # igual que una sana hasta que una consulta falla. `check_connection` la descarta antes
            # de entregarla, que es la diferencia entre un reinicio de la base invisible y una
            # ráfaga de errores.
            check=ConnectionPool.check_connection,
            open=False, name="recetario")
        try:
            nuevo.open(wait=True, timeout=ESPERA_APERTURA_S)
        except Exception:
            _FALLO_HASTA[dsn] = time.monotonic() + ESPERA_TRAS_FALLO_S
            try:
                nuevo.close()
            except Exception:  # noqa: BLE001
                pass
            raise
        _FALLO_HASTA.pop(dsn, None)
        _POOLS[dsn] = nuevo
        return nuevo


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
        # OBTENER la conexión es lo que puede caer al fallback. Lo que pase DESPUÉS, con la
        # conexión en la mano, se propaga: un error de SQL no puede convertirse en un cambio
        # silencioso de backend. Por eso la adquisición va en su propio `try`.
        gestor = c = None
        if self.dsn:
            try:
                gestor = _pool(self.dsn).connection()
                c = gestor.__enter__()
                self._ensure_pg_ddl(c)
            except Exception:  # noqa: BLE001 - no se pudo obtener/configurar -> fallback InMem
                if gestor is not None:
                    try:
                        gestor.__exit__(*sys.exc_info())
                    except Exception:  # noqa: BLE001
                        pass
                gestor = c = None
        if c is not None:
            # `pool.connection()` ya hace commit al salir bien y rollback si se propaga una
            # excepción, y devuelve la conexión al pool en vez de cerrarla. Es exactamente la
            # semántica que había, sin el saludo de cada vez.
            try:
                yield _Db(c, "pg")
            except BaseException:
                gestor.__exit__(*sys.exc_info())
                raise
            gestor.__exit__(None, None, None)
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
