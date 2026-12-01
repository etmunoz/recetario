# --8<-- encabezado-grupo
# Archivo: src/config/pausa.py
# Objetivo: Kill switch por agente: bandera de pausa con motivo, quién pausó y con qué acta se reactivó.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 2135
# Última modificación: 20261130 2135
# --8<-- fin-encabezado-grupo

"""Kill switch por agente (DOC-G09 · auditoría AUD-2E9A9EA757).

El coordinador consulta esta bandera **antes** de invocar a un agente (`consultar` en
`src/coordinador/graph.py`). Si el agente está pausado, no se le llama: el usuario recibe un aviso
y el bloqueo queda en el log de guardrails.

**Protocolo (decidido por el PM el 2026-11-30):**

| Acción | Quién | Qué exige |
|---|---|---|
| Pausar | un usuario con rol **admin** (sitio de administración, `/pausas`) o el **Agente Auditor** cuando exista su integración | un **motivo** |
| Reactivar | **solo** un usuario con rol admin | un **motivo** y la **referencia al acta del comité** que aprobó la reactivación |

Cada cambio queda en esta tabla (estado vigente) y en la bitácora de `eventos` (historial), con el
usuario. La vía del auditor **todavía no existe**: el gateway escucha solo en `127.0.0.1` y el auditor
corre en Google Cloud; conectarlos es parte de la fase 5 del plan (trazas e integración).

**Modo de falla.** Toda la persistencia degrada a memoria si PostgreSQL cae (ADR-0002). Para un kill
switch eso sería abrir la puerta: una pausa guardada en PostgreSQL desaparecería de la vista durante la
caída. Por eso el módulo **recuerda el último estado que leyó de PostgreSQL** y, mientras la base no
responde, decide con ese. Además existe una pausa **independiente de la base**: la variable de entorno
`AGENTES_PAUSADOS` (lista separada por comas), para quien opera el servidor.
"""
from __future__ import annotations

import os
from datetime import datetime
from zoneinfo import ZoneInfo

from src.memoria.almacen import Almacen

_TZ = ZoneInfo("America/Santiago")

# Los agentes que se pueden pausar: los grafos que publica `langgraph.json`. Se valida para que un
# error de tipeo no deje registrada una «pausa» que no frena a nadie.
AGENTES = ("agente_cocinachilena", "agente_administrador")


def _ddl(idcol: str) -> list[str]:  # noqa: ARG001 - esta tabla no lleva id autoincremental
    """DDL de la tabla de pausas (idéntica en PostgreSQL y en el fallback InMem)."""
    return ["CREATE TABLE IF NOT EXISTS pausas (agente TEXT PRIMARY KEY, pausado INTEGER NOT NULL, "
            "motivo TEXT NOT NULL, acta TEXT, usuario TEXT NOT NULL, ts TEXT NOT NULL)"]


_ALM = Almacen("pausas", _ddl)
_conn = _ALM.conn

# Último estado leído de PostgreSQL: {agente: fila}. Es lo que decide mientras la base no responde.
_ULTIMO_DURABLE: dict[str, dict] = {}


def _ahora() -> str:
    return datetime.now(_TZ).isoformat(timespec="seconds")


def _pausados_por_entorno() -> set[str]:
    """Objetivo: agentes pausados por la variable `AGENTES_PAUSADOS` (no depende de la base)."""
    return {a.strip() for a in os.environ.get("AGENTES_PAUSADOS", "").split(",") if a.strip()}


def estado(agente: str) -> dict:
    """Objetivo: el estado de pausa vigente de un agente.
    Entradas: agente (str, nombre del grafo). Salida: dict — {agente, pausado (bool), motivo, acta,
    usuario, ts, origen: 'entorno'|'base'|'ultimo_conocido'|'sin_registro'}."""
    if agente in _pausados_por_entorno():
        return {"agente": agente, "pausado": True, "motivo": "pausado por AGENTES_PAUSADOS",
                "acta": None, "usuario": "entorno", "ts": None, "origen": "entorno"}
    with _conn() as db:
        fila = db.execute("SELECT agente, pausado, motivo, acta, usuario, ts FROM pausas "
                          "WHERE agente = %s", (agente,)).fetchone()
        durable = db.durable
    if durable:
        if fila:
            _ULTIMO_DURABLE[agente] = dict(fila)
        else:
            _ULTIMO_DURABLE.pop(agente, None)
    elif agente in _ULTIMO_DURABLE and not fila:
        # PostgreSQL no responde y el almacén volátil no sabe nada: manda lo último que se leyó.
        return {**_ULTIMO_DURABLE[agente], "pausado": bool(_ULTIMO_DURABLE[agente]["pausado"]),
                "origen": "ultimo_conocido"}
    if not fila:
        return {"agente": agente, "pausado": False, "motivo": None, "acta": None, "usuario": None,
                "ts": None, "origen": "sin_registro"}
    return {**dict(fila), "pausado": bool(fila["pausado"]), "origen": "base"}


def esta_pausado(agente: str) -> bool:
    """Objetivo: si el coordinador debe abstenerse de invocar a `agente`. Salida: bool."""
    return estado(agente)["pausado"]


def listar() -> list[dict]:
    """Objetivo: el estado de pausa de cada agente conocido (para el sitio de administración)."""
    return [estado(a) for a in AGENTES]


def _guardar(agente: str, pausado: int, motivo: str, acta: str | None, usuario: str) -> None:
    with _conn() as db:
        db.execute("INSERT INTO pausas (agente, pausado, motivo, acta, usuario, ts) "
                   "VALUES (%s,%s,%s,%s,%s,%s) "
                   "ON CONFLICT (agente) DO UPDATE SET pausado=EXCLUDED.pausado, "
                   "motivo=EXCLUDED.motivo, acta=EXCLUDED.acta, usuario=EXCLUDED.usuario, ts=EXCLUDED.ts",
                   (agente, pausado, motivo, acta, usuario, _ahora()))
        if db.durable:
            _ULTIMO_DURABLE[agente] = {"agente": agente, "pausado": pausado, "motivo": motivo,
                                       "acta": acta, "usuario": usuario, "ts": _ahora()}


def pausar(agente: str, usuario: str, motivo: str) -> dict:
    """Objetivo: pausar un agente (kill switch).
    Entradas: agente (de AGENTES), usuario (quien pausa), motivo (obligatorio).
    Salida: dict — {ok: True} o {ok: False, error}. No valida el rol: lo hace quien llama (el sitio
    de administración exige rol admin)."""
    agente, motivo = (agente or "").strip(), (motivo or "").strip()[:300]
    if agente not in AGENTES:
        return {"ok": False, "error": f"Agente desconocido: «{agente}»."}
    if not motivo:
        return {"ok": False, "error": "Para pausar hay que escribir el motivo."}
    _guardar(agente, 1, motivo, None, usuario or "?")
    return {"ok": True}


def reactivar(agente: str, usuario: str, motivo: str, acta: str) -> dict:
    """Objetivo: reactivar un agente pausado.
    Entradas: agente (de AGENTES), usuario (admin que reactiva), motivo y acta (ambos obligatorios:
    la reactivación la aprueba el comité, y el acta es la evidencia).
    Salida: dict — {ok: True} o {ok: False, error}."""
    agente = (agente or "").strip()
    motivo, acta = (motivo or "").strip()[:300], (acta or "").strip()[:120]
    if agente not in AGENTES:
        return {"ok": False, "error": f"Agente desconocido: «{agente}»."}
    if not motivo or not acta:
        return {"ok": False, "error": "Para reactivar hay que escribir el motivo y la referencia al "
                                      "acta del comité que lo aprobó."}
    if agente in _pausados_por_entorno():
        return {"ok": False, "error": "Este agente está pausado por AGENTES_PAUSADOS en el entorno del "
                                      "servidor: se reactiva quitándolo de ahí."}
    _guardar(agente, 0, motivo, acta, usuario or "?")
    return {"ok": True}
