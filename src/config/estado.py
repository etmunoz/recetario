# --8<-- encabezado-grupo
# Archivo: src/config/estado.py
# Objetivo: Estado runtime de la clave Gemini (sin saldo 402 / cuota 429) en PostgreSQL, para avisar por la web.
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

# Dos fallas distintas de la clave, que se arreglan de maneras distintas y no hay que confundir:
#
#   SALDO  -> la cuenta de facturación se quedó sin créditos prepagados. Gemini responde
#             **402 Payment Required** y NO se arregla esperando: hay que comprar créditos.
#             El saldo no se puede consultar por API (solo se ve en AI Studio -> Facturación);
#             este 402 es la única señal programática de que llegó a cero.
#   CUOTA  -> se excedió el límite de frecuencia del nivel (429 / RESOURCE_EXHAUSTED). Se pasa solo
#             al rato, o se sube de nivel.
_PATRONES_SALDO = ("payment required", "402 payment", "prepay", "prepaid", "billing account",
                   "insufficient credit", "out of credit", "sin saldo", "billing_not_active",
                   "billing is not enabled")
_PATRONES_CUOTA = ("quota", "resource_exhausted", "resourceexhausted", "429", "rate limit",
                   "exceeded", "insufficient", "sin cuota")
_PISTAS_402 = ("payment", "billing", "credit", "saldo")


def motivo(texto: str) -> str:
    """Objetivo: clasificar el error del proveedor.
    Entradas: texto (str) — la excepción en texto.
    Salida: 'saldo' si la cuenta se quedó sin créditos (402), 'cuota' si es límite de frecuencia,
    '' si no parece ninguno de los dos."""
    t = (texto or "").lower()
    if any(p in t for p in _PATRONES_SALDO):
        return "saldo"
    # "402" suelto es ambiguo (podría ser un número cualquiera): se exige contexto de pago.
    if "402" in t and any(p in t for p in _PISTAS_402):
        return "saldo"
    if any(p in t for p in _PATRONES_CUOTA):
        return "cuota"
    return ""


def es_cuota(texto: str) -> bool:
    """Objetivo: True si el error es de la clave (sin saldo o sin cuota), no del código.
    Para distinguir cuál de los dos, usar `motivo()`."""
    return motivo(texto) != ""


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
