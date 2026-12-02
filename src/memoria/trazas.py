# --8<-- encabezado-grupo
# Archivo: src/memoria/trazas.py
# Objetivo: Traza por decisión del coordinador (DOC-G08): modelo, versión, latencia, tokens y ruta.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1500
# Última modificación: 20261202 1500
# --8<-- fin-encabezado-grupo

"""Traza por decisión · **DOC-G08** de la auditoría AUD-2E9A9EA757.

Una fila por consulta resuelta: **qué decidió el sistema, con qué modelo, cuánto tardó y cuánto
gastó**. Es lo que permite responder después *«¿por qué este agente respondió esto?»* sin tener que
reproducir la consulta.

## Lo que NO guarda, y es la decisión más importante del módulo

**No guarda el texto de la pregunta ni de la respuesta.** Eso ya vive en `conversaciones`, con su
plazo de retención y su enmascarado de datos personales; duplicarlo acá sería un segundo lugar donde
un dato personal puede quedarse, con otro plazo y otro olvido. De la pregunta se guardan **su largo y
un hash corto**: alcanzan para agrupar consultas repetidas y para cruzar con `conversaciones`, y no
reconstruyen nada.

El hash lleva **sal por instalación** (`TRAZA_SAL`, o la `API_KEY` como respaldo): sin sal, un hash de
un texto corto y previsible —«hola», un RUT— se rompe con un diccionario en segundos, y entonces no
sería una medida de minimización sino la apariencia de una.

## Lo que se mide y lo que NO se sabe

| Campo | De dónde sale |
|---|---|
| `modelo` | la variable `MODELO` del entorno, que es la que se le pasa al proveedor |
| `version` | el commit desplegado (`.desplegado`), o la versión del paquete; `no_se` si ninguno |
| `latencia_ms` | medida alrededor de la invocación del grafo |
| `tokens_entrada` / `tokens_salida` | `usage_metadata` de la llamada del **supervisor**, pedida con `include_raw=True` |
| `uso_cubre` | **qué parte del gasto cubren esos tokens**: `ruteo`, o `nada` si no hubo dato |
| `costo_clp` | **sólo si hay un precio declarado** (`PRECIO_POR_MTOKEN_CLP`). Sin precio queda `NULL` |

**`NULL` acá significa «no se sabe», no «cero»**, y es la misma disciplina que en el catálogo de
alérgenos: un costo de 0 sería una cifra inventada con apariencia de medición. `resumen()` lo informa
aparte.

**Y los tokens son PARCIALES, lo que es distinto de ser inciertos.** Cubren la llamada del
supervisor —decidir a qué agente va la consulta—, no el gasto total: la respuesta la genera el agente
dentro de `langgraph dev`, invocado por A2A, y sus tokens no vuelven. Por eso cada fila dice
`uso_cubre`, y `resumen()` nombra el costo como parcial. *Reportar el gasto del ruteo como «el gasto
de la consulta» daría una cifra con forma de medición que **subestima**, y eso es peor que un `NULL`.*

*El 2026-12-02 estos campos salían siempre en `NULL` y la conclusión fue que el proveedor no mandaba
`usage_metadata`. **Los mandaba**: `with_structured_output` devuelve el objeto parseado y descarta el
mensaje que los lleva. **El síntoma de un dato descartado es idéntico al de un dato que no existe**, y
sólo se distinguen leyendo quién lo descarta.*

**Lo que esta traza NO puede decir, y hay que saberlo antes de confiar en ella:** qué **herramientas**
llamó el agente. El coordinador habla con los agentes por A2A y recibe el texto final; lo que el
agente hizo adentro —qué `@tool` invocó, cuántas veces— no viaja en esa respuesta. Registrarlo exige
instrumentar cada agente y propagarlo por el protocolo, y eso es un trabajo aparte: está anotado en
[`docs/roadmap.md`](../../docs/roadmap.md). Decirlo es parte de la traza: una traza que calla lo que no
sabe se lee como si lo supiera.
"""
from __future__ import annotations

import hashlib
import os
import pathlib
from datetime import datetime
from zoneinfo import ZoneInfo

from src.memoria.almacen import Almacen, tablas_de_ddl

_TZ = ZoneInfo("America/Santiago")
_RAIZ = pathlib.Path(__file__).resolve().parent.parent.parent


def _ddl(idcol: str) -> list[str]:
    """DDL de la tabla de trazas (idéntica en PostgreSQL y en el fallback InMem)."""
    return [
        f"CREATE TABLE IF NOT EXISTS trazas (id {idcol}, ts TEXT NOT NULL, hilo TEXT NOT NULL, "
        "usuario TEXT, modelo TEXT NOT NULL, version TEXT NOT NULL, elegido TEXT, ruta TEXT, "
        "origen TEXT, latencia_ms INTEGER, tokens_entrada INTEGER, tokens_salida INTEGER, "
        "costo_clp REAL, pregunta_largo INTEGER, pregunta_hash TEXT, resultado TEXT NOT NULL, "
        # QUÉ cubren los tokens de la fila. Sin esta columna, 'tokens_entrada: 820' se leía como el
        # gasto de la consulta cuando es el del RUTEO: la respuesta la genera el agente por A2A y su
        # gasto no vuelve. Una cifra parcial presentada como total subestima, y eso es peor que un
        # NULL honesto.
        "uso_cubre TEXT NOT NULL DEFAULT 'nada')",
    ]


_ALM = Almacen("trazas", _ddl)
_conn = _ALM.conn

# Columnas agregadas DESPUÉS de que la tabla existiera en producción. `CREATE TABLE IF NOT EXISTS` no
# las agrega a una tabla que ya está, así que sin este paso la columna nueva no llega y `registrar()`
# falla —en silencio, porque está hecho para no tumbar la consulta que venía a observar—: la traza
# dejaría de grabar y nadie se enteraría. Es el mismo defecto que el catálogo pagó el 2026-12-01, y se
# arregla igual. Medido antes de desplegar, no después.
_COLS_AGREGADAS = (("uso_cubre", "TEXT NOT NULL DEFAULT 'nada'"),)
_ESQUEMA_AL_DIA: set[str] = set()


def _asegurar_columnas(db) -> None:  # noqa: ANN001
    """Agrega las columnas que falten, una vez por backend y por proceso.

    No usa `ADD COLUMN IF NOT EXISTS` porque el fallback InMem es SQLite y no lo soporta: se intenta
    y se ignora el error de «ya existe». Intentarlo es idempotente; suponerlo no."""
    if db.backend in _ESQUEMA_AL_DIA:
        return
    for col, tipo in _COLS_AGREGADAS:
        try:
            db.execute(f"ALTER TABLE trazas ADD COLUMN {col} {tipo}")
        except Exception:  # noqa: BLE001 - ya existe, que es el caso normal
            pass
    _ESQUEMA_AL_DIA.add(db.backend)


def tablas() -> list[str]:
    """Las tablas de este almacén, leídas del propio DDL (lo usa la política de retención)."""
    return tablas_de_ddl(_ddl("x"))


def estado() -> dict:
    """Backend activo del almacén de trazas (para el monitor/diagnóstico)."""
    return _ALM.estado()


def version_del_sistema() -> str:
    """Objetivo: qué versión del sistema produjo esta decisión.
    Entradas: ninguna. Salida: str — el commit desplegado, la versión del paquete, o 'no_se'.

    Se prefiere el **sello del despliegue** (`.desplegado`, que escribe el script) porque es lo que de
    verdad está corriendo; la versión de `pyproject.toml` cambia cuando alguien la sube, que no es lo
    mismo. Si no hay ninguno de los dos se dice `no_se` en vez de inventar un '0.0.0': una traza que
    atribuye una decisión a una versión equivocada es peor que una que no la atribuye."""
    sello = _RAIZ / ".desplegado"
    if sello.exists():
        primera = sello.read_text(encoding="utf-8").strip().split()
        if primera:
            return primera[0]
    pyproject = _RAIZ / "pyproject.toml"
    if pyproject.exists():
        for linea in pyproject.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith("version"):
                return linea.split("=", 1)[1].strip().strip('"').strip("'") or "no_se"
    return "no_se"


def _sal() -> str:
    """La sal del hash: propia de la instalación. Sin sal, hashear «hola» no protege nada."""
    return (os.environ.get("TRAZA_SAL") or os.environ.get("API_KEY") or "").strip()


def huella(texto: str) -> str:
    """Objetivo: identificar una pregunta sin poder reconstruirla.
    Entradas: texto (str). Salida: str — 16 hex, o 'sin_sal' si no hay sal declarada.

    **Sin sal no se devuelve un hash**: devolver uno daría la apariencia de minimización sobre algo
    que un diccionario rompe en segundos. Es preferible que la traza diga que no pudo."""
    sal = _sal()
    if not sal:
        return "sin_sal"
    return hashlib.sha256((sal + "\x00" + (texto or "")).encode("utf-8")).hexdigest()[:16]


def _costo(tokens_entrada: int | None, tokens_salida: int | None) -> float | None:
    """El costo en CLP, **sólo** si hay un precio declarado y tokens que multiplicar."""
    precio = (os.environ.get("PRECIO_POR_MTOKEN_CLP") or "").strip()
    if not precio or tokens_entrada is None and tokens_salida is None:
        return None
    try:
        por_mtoken = float(precio)
    except ValueError:
        return None
    total = (tokens_entrada or 0) + (tokens_salida or 0)
    return round(total * por_mtoken / 1_000_000, 4)


def registrar(hilo: str, usuario: str, pregunta: str, resultado: str, elegido: str = "",
              ruta: list[str] | None = None, origen: str = "", latencia_ms: int | None = None,
              tokens_entrada: int | None = None, tokens_salida: int | None = None,
              uso_cubre: str = "nada") -> dict:
    """Objetivo: dejar la traza de una decisión. Nunca levanta: una traza que rompe la consulta que
    venía a observar es peor que no tenerla.
    Entradas: hilo, usuario, pregunta (sólo para medir largo y huella), resultado
    ('ok'|'bloqueado'|'limite_tokens'|'limite_ritmo'|'error_'...), y lo medido.
    Salida: dict con lo que se guardó (o {'ok': False, 'error': ...})."""
    fila = {
        "ts": datetime.now(_TZ).isoformat(timespec="seconds"),
        "hilo": (hilo or "")[:120],
        "usuario": (usuario or "")[:60],
        "modelo": (os.environ.get("MODELO") or "gemini-3.5-flash-lite").strip(),
        "version": version_del_sistema(),
        "elegido": (elegido or "")[:60],
        "ruta": ",".join(ruta or [])[:200],
        "origen": (origen or "")[:30],
        "latencia_ms": latencia_ms,
        "tokens_entrada": tokens_entrada,
        "tokens_salida": tokens_salida,
        "costo_clp": _costo(tokens_entrada, tokens_salida),
        "pregunta_largo": len(pregunta or ""),
        "pregunta_hash": huella(pregunta),
        "resultado": resultado,
        "uso_cubre": uso_cubre,
    }
    try:
        cols = ", ".join(fila)
        marcas = ",".join(["%s"] * len(fila))
        with _conn() as db:
            _asegurar_columnas(db)
            db.execute(f"INSERT INTO trazas ({cols}) VALUES ({marcas})", tuple(fila.values()))
    except Exception as error:  # noqa: BLE001
        return {"ok": False, "error": f"{type(error).__name__}: {error}"}
    return {"ok": True, **fila}


def ultimas(limite: int = 50) -> list[dict]:
    """Las trazas más recientes, para el monitor."""
    with _conn() as db:
        return [dict(f) for f in db.execute(
            "SELECT * FROM trazas ORDER BY id DESC LIMIT %s", (int(limite),)).fetchall()]


def resumen(limite: int = 500) -> dict:
    """Objetivo: lo que se puede afirmar sobre las últimas N decisiones, **y lo que no**.
    Entradas: limite (int). Salida: dict — conteos, latencia media, tokens y **cuántas sin dato**.

    Informa `sin_tokens` y `sin_costo` aparte en vez de promediar sobre los que sí tienen: un
    promedio calculado sobre la mitad de las filas, presentado como el promedio, es una cifra falsa."""
    filas = ultimas(limite)
    con_latencia = [f["latencia_ms"] for f in filas if f.get("latencia_ms") is not None]
    con_tokens = [f for f in filas
                  if f.get("tokens_entrada") is not None or f.get("tokens_salida") is not None]
    con_costo = [f["costo_clp"] for f in filas if f.get("costo_clp") is not None]
    por_resultado: dict[str, int] = {}
    for f in filas:
        por_resultado[f.get("resultado") or "?"] = por_resultado.get(f.get("resultado") or "?", 0) + 1
    return {
        "decisiones": len(filas),
        "por_resultado": por_resultado,
        "latencia_ms_media": round(sum(con_latencia) / len(con_latencia)) if con_latencia else None,
        "tokens_total": sum((f.get("tokens_entrada") or 0) + (f.get("tokens_salida") or 0)
                            for f in con_tokens) or None,
        "costo_clp_total": round(sum(con_costo), 2) if con_costo else None,
        # Qué parte del gasto cubre lo sumado arriba. Sin esto, «costo total» se lee como el costo.
        "uso_cubre": sorted({f.get("uso_cubre") or "nada" for f in filas}) or ["nada"],
        "costo_es_parcial": True,
        # `sin_latencia` se informa igual que `sin_tokens`. Faltaba, y el panel mostraba «latencia
        # media 842 ms» sobre dos decisiones de las que sólo una la tenía: el mismo defecto que este
        # resumen existe para evitar, en el campo de al lado.
        "sin_latencia": len(filas) - len(con_latencia),
        "sin_tokens": len(filas) - len(con_tokens),
        "sin_costo": len(filas) - len(con_costo),
        "herramientas_llamadas": "no_se",   # el coordinador no lo ve: ver el docstring del módulo
    }
