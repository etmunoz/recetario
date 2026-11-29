# --8<-- encabezado-grupo
# Archivo: src/config/estado.py
# Objetivo: Estado runtime de la clave Gemini (p. ej. cuota/tokens agotados) en PostgreSQL, para avisar por la web.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261117 1850
# Última modificación: 20261129 1609
# --8<-- fin-encabezado-grupo

"""Estado runtime de la clave Gemini: OK o 'cuota/tokens agotados', con marca de tiempo.

Lo escribe el gateway al invocar a los agentes; lo lee el monitor/web para avisar. `es_cuota(texto)`
clasifica el error del proveedor.

Persistencia: tabla `estado` en **PostgreSQL** (`PG_DSN`) con **fallback volátil InMem** si la conexión
falla — ver `src/memoria/almacen.py`. Antes compartía `config.sqlite` (`CONFIG_DB`), ya retirado.
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from src.memoria.almacen import Almacen

load_dotenv()

_TZ = ZoneInfo("America/Santiago")

_PATRONES = ("quota", "resource_exhausted", "resourceexhausted", "429", "rate limit",
             "exceeded", "insufficient", "sin cuota")


def es_cuota(texto: str) -> bool:
    """Objetivo: True si el texto de error parece de cuota/tokens agotados."""
    t = (texto or "").lower()
    return any(p in t for p in _PATRONES)


def _ddl(idcol: str) -> list[str]:  # noqa: ARG001 - esta tabla no lleva id autoincremental
    """DDL de la tabla de estado (idéntica en PostgreSQL y en el fallback InMem)."""
    return ["CREATE TABLE IF NOT EXISTS estado (clave TEXT PRIMARY KEY, ok INTEGER, detalle TEXT, ts TEXT)"]


_ALM = Almacen("estado", _ddl)
_conn = _ALM.conn


def set_gemini(ok: bool, detalle: str = "") -> None:
    """Objetivo: registrar el estado de la clave Gemini."""
    with _conn() as db:
        db.execute("INSERT INTO estado (clave, ok, detalle, ts) VALUES ('gemini',%s,%s,%s) "
                   "ON CONFLICT (clave) DO UPDATE SET ok=EXCLUDED.ok, detalle=EXCLUDED.detalle, ts=EXCLUDED.ts",
                   (1 if ok else 0, detalle, datetime.now(_TZ).isoformat(timespec="seconds")))


def gemini() -> dict:
    """Objetivo: estado actual de la clave Gemini. Salida: {ok, detalle, ts} (ok None si nunca se usó)."""
    with _conn() as db:
        r = db.execute("SELECT ok, detalle, ts FROM estado WHERE clave='gemini'").fetchone()
    if not r:
        return {"ok": None, "detalle": "sin uso aún", "ts": None}
    return {"ok": bool(r["ok"]), "detalle": r["detalle"], "ts": r["ts"]}
