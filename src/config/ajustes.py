# --8<-- encabezado-grupo
# Archivo: src/config/ajustes.py
# Objetivo: Almacén de ajustes (clave/valor) en PostgreSQL para configurar secretos por la web (p. ej. GOOGLE_API_KEY).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261117 1845
# Última modificación: 20261129 1609
# --8<-- fin-encabezado-grupo

"""Almacén de ajustes (clave/valor) en **PostgreSQL**, como alternativa al .env para ciertos secretos.

Solo se admiten claves de una allowlist (PERMITIDAS). El `.env`/EnvironmentFile SIEMPRE tiene prioridad
(ver src/config/bootstrap.py): esto es un ingreso alternativo, no un reemplazo.

Persistencia: tabla `config` en PostgreSQL (`PG_DSN`) con **fallback volátil InMem** si la conexión
falla — ver `src/memoria/almacen.py`. Antes vivía en `config.sqlite` (`CONFIG_DB`), ya retirado: toda la
persistencia del proyecto está en PostgreSQL.
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from src.memoria.almacen import Almacen

load_dotenv()

_TZ = ZoneInfo("America/Santiago")

PERMITIDAS = ("GOOGLE_API_KEY", "API_KEY", "SMTP_PASS", "REDIS_URL", "RAG_BACKEND", "REDIS_INDEX",
              "CLAVE_API_EXTERNA")


def _ddl(idcol: str) -> list[str]:  # noqa: ARG001 - esta tabla no lleva id autoincremental
    """DDL de la tabla de ajustes (idéntica en PostgreSQL y en el fallback InMem)."""
    return ["CREATE TABLE IF NOT EXISTS config (clave TEXT PRIMARY KEY, valor TEXT, ts TEXT)"]


_ALM = Almacen("config", _ddl)
_conn = _ALM.conn


def _ahora() -> str:
    return datetime.now(_TZ).isoformat(timespec="seconds")


def estado() -> dict:
    """Objetivo: backend activo del almacén de config (para el monitor/diagnóstico).
    Entradas: ninguna. Salida: dict — {almacen, backend: 'pg'|'mem', durable: bool}."""
    return _ALM.estado()


def set(clave: str, valor: str) -> bool:
    """Objetivo: guardar un ajuste permitido. Salida: True si se guardó."""
    if clave not in PERMITIDAS or not valor:
        return False
    with _conn() as db:
        db.execute("INSERT INTO config (clave, valor, ts) VALUES (%s,%s,%s) "
                   "ON CONFLICT (clave) DO UPDATE SET valor=EXCLUDED.valor, ts=EXCLUDED.ts",
                   (clave, valor, _ahora()))
    return True


def get(clave: str, default=None):
    """Objetivo: leer un ajuste. Salida: su valor o default."""
    with _conn() as db:
        r = db.execute("SELECT valor FROM config WHERE clave=%s", (clave,)).fetchone()
    return r["valor"] if r else default


def todos() -> dict:
    """Objetivo: todos los ajustes (para el bootstrap)."""
    with _conn() as db:
        return {f["clave"]: f["valor"] for f in db.execute("SELECT clave, valor FROM config").fetchall()}


def estados() -> dict:
    """Objetivo: por cada clave permitida, si está definida (True/False) — sin exponer el valor."""
    t = todos()
    return {k: bool(t.get(k)) for k in PERMITIDAS}
