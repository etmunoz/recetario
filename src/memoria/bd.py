# --8<-- encabezado-grupo
# Archivo: src/memoria/bd.py
# Objetivo: Memoria conversacional en PostgreSQL (durable) con fallback volátil InMem para tolerancia a fallos.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261117 1544
# Última modificación: 20261129 1609
# --8<-- fin-encabezado-grupo

"""Memoria de largo plazo. **Primario: PostgreSQL** (durable, compartido en la VPS con rol/base propios);
**fallback: InMem** (SQLite en memoria, volátil) cuando la CONEXIÓN a PostgreSQL falla, para tolerancia a
fallos (el sistema sigue operativo, aunque sin persistencia hasta que Postgres vuelva).

Tablas: `conversaciones` (historial por sesión), `destinatarios` (allowlist autogestionada, §7),
`despachos` (bitácora de correos), `accesos` (bitácora de llamadas al gateway FastAPI, para el monitor),
`eventos` (login/logout/…) y `perfiles` (nombre/idioma/saludo del usuario). Horas en America/Santiago.

Conexión: `PG_DSN` (p. ej. `postgresql://recetario:...@127.0.0.1:5432/recetario`). Si no está definida o
la conexión falla, se usa el fallback InMem. Las tablas se crean solas (`CREATE TABLE IF NOT EXISTS`).
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from src.memoria.almacen import Almacen, tablas_de_ddl

load_dotenv()

_TZ = ZoneInfo("America/Santiago")


def _ddl(idcol: str) -> list[str]:
    """DDL de las tablas, parametrizando solo la columna id (difiere entre PostgreSQL y SQLite)."""
    return [
        f"CREATE TABLE IF NOT EXISTS conversaciones (id {idcol}, sesion TEXT NOT NULL, rol TEXT NOT NULL, "
        "contenido TEXT NOT NULL, agente TEXT, ts TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS destinatarios (correo TEXT PRIMARY KEY, nombre TEXT, "
        "activo INTEGER NOT NULL DEFAULT 1, alta_ts TEXT NOT NULL)",
        f"CREATE TABLE IF NOT EXISTS despachos (id {idcol}, destinatario TEXT NOT NULL, asunto TEXT, "
        "estado TEXT NOT NULL, ts TEXT NOT NULL)",
        f"CREATE TABLE IF NOT EXISTS accesos (id {idcol}, ruta TEXT NOT NULL, metodo TEXT NOT NULL, "
        "status INTEGER NOT NULL, con_api_key INTEGER NOT NULL, ts TEXT NOT NULL)",
        f"CREATE TABLE IF NOT EXISTS eventos (id {idcol}, usuario TEXT, evento TEXT NOT NULL, ts TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS perfiles (usuario TEXT PRIMARY KEY, nombre TEXT, idioma TEXT, "
        "saludo TEXT, ts TEXT NOT NULL)",
    ]


# Almacén de este módulo: PostgreSQL primario + fallback volátil InMem (ver src/memoria/almacen.py).
# El store volátil pertenece a esta instancia: un importlib.reload(bd) lo deja vacío (tests herméticos).
_ALM = Almacen("memoria", _ddl)
_conn = _ALM.conn


def tablas() -> list[str]:
    """Objetivo: los nombres de las tablas de la memoria.
    Entradas: ninguna. Salida: lista ordenada de nombres.

    **Se leen del propio DDL**, no de una lista escrita al lado. Lo usa la política de retención
    (`src/memoria/retencion.py`) para detectar una tabla a la que nadie le asignó un plazo: con una
    lista a mano, una tabla nueva quedaría fuera de la política en silencio — que es exactamente cómo
    se pierde una política."""
    return tablas_de_ddl(_ddl("x"))


def _ahora() -> str:
    return datetime.now(_TZ).isoformat(timespec="seconds")


def estado() -> dict:
    """Objetivo: estado de la memoria (para el monitor/diagnóstico).
    Entradas: ninguna. Salida: dict — {almacen, backend: 'pg'|'mem', durable: bool}."""
    return _ALM.estado()


# --- Historial de conversación ---
def guardar_mensaje(sesion: str, rol: str, contenido: str, agente: str | None = None) -> None:
    """Objetivo: registrar un turno (rol 'usuario'|'asistente') de una sesión."""
    with _conn() as db:
        db.execute("INSERT INTO conversaciones (sesion, rol, contenido, agente, ts) VALUES (%s,%s,%s,%s,%s)",
                   (sesion, rol, contenido, agente, _ahora()))


def ultimo_agente(sesion: str) -> str | None:
    """Objetivo: agente del último turno 'asistente' de la sesión (memoria de corto plazo DURABLE,
    para que un seguimiento mantenga el agente aunque se reinicie el servicio). Salida: str | None."""
    with _conn() as db:
        r = db.execute("SELECT agente FROM conversaciones WHERE sesion=%s AND rol='asistente' "
                       "AND agente IS NOT NULL AND agente<>'' ORDER BY id DESC LIMIT 1", (sesion,)).fetchone()
    return r["agente"] if r else None


# --- Perfil del usuario (nombre/idioma/saludo; memoria DURABLE del administrador) ---
_CAMPOS_PERFIL = ("nombre", "idioma", "saludo")


def guardar_perfil(usuario: str, **campos) -> None:
    """Objetivo: recordar preferencias del usuario (login). Campos: nombre, idioma, saludo.
    Solo actualiza los campos provistos y no vacíos; crea la fila si no existe."""
    u = (usuario or "").strip()
    datos = {k: v.strip() for k, v in campos.items()
             if k in _CAMPOS_PERFIL and isinstance(v, str) and v.strip()}
    if not u or not datos:
        return
    with _conn() as db:
        db.execute("INSERT INTO perfiles (usuario, ts) VALUES (%s, %s) ON CONFLICT (usuario) DO NOTHING",
                   (u, _ahora()))
        sets = ", ".join(f"{k}=%s" for k in datos) + ", ts=%s"
        db.execute(f"UPDATE perfiles SET {sets} WHERE usuario=%s", (*datos.values(), _ahora(), u))


def obtener_perfil(usuario: str) -> dict:
    """Objetivo: preferencias del usuario (login). Salida: {nombre, idioma, saludo} (valores o None)."""
    u = (usuario or "").strip()
    if not u:
        return {k: None for k in _CAMPOS_PERFIL}
    with _conn() as db:
        r = db.execute("SELECT nombre, idioma, saludo FROM perfiles WHERE usuario=%s", (u,)).fetchone()
    return {k: (r[k] if r and r[k] else None) for k in _CAMPOS_PERFIL}


# Compatibilidad: helpers de nombre sobre el perfil.
def guardar_nombre(usuario: str, nombre: str) -> None:
    """Objetivo: recordar el nombre preferido (atajo de guardar_perfil)."""
    guardar_perfil(usuario, nombre=nombre)


def obtener_nombre(usuario: str) -> str | None:
    """Objetivo: nombre preferido guardado (atajo de obtener_perfil). Salida: str | None."""
    return obtener_perfil(usuario)["nombre"]


def historial(sesion: str, limite: int = 50) -> list[dict]:
    """Objetivo: últimos turnos de una sesión, en orden cronológico."""
    with _conn() as db:
        filas = db.execute("SELECT rol, contenido, agente, ts FROM conversaciones WHERE sesion=%s "
                           "ORDER BY id DESC LIMIT %s", (sesion, limite)).fetchall()
    return [dict(f) for f in reversed(filas)]


def historial_reciente(limite: int = 50) -> list[dict]:
    """Objetivo: últimos turnos de cualquier sesión (para el monitor)."""
    with _conn() as db:
        filas = db.execute("SELECT sesion, rol, contenido, agente, ts FROM conversaciones "
                           "ORDER BY id DESC LIMIT %s", (limite,)).fetchall()
    return [dict(f) for f in filas]


# --- Destinatarios (allowlist autogestionada, §7) ---
def _norm(correo: str) -> str:
    return (correo or "").strip().lower()


def registrar_destinatario(correo: str, nombre: str = "") -> dict:
    """Objetivo: alta idempotente de un destinatario (lo deja activo)."""
    c0 = _norm(correo)
    with _conn() as db:
        existe = db.execute("SELECT alta_ts FROM destinatarios WHERE correo=%s", (c0,)).fetchone()
        alta = existe["alta_ts"] if existe else _ahora()
        db.execute("INSERT INTO destinatarios (correo, nombre, activo, alta_ts) VALUES (%s,%s,1,%s) "
                   "ON CONFLICT (correo) DO UPDATE SET nombre=excluded.nombre, activo=1, alta_ts=excluded.alta_ts",
                   (c0, nombre, alta))
    return {"correo": c0, "nombre": nombre, "activo": 1, "alta_ts": alta}


def baja_destinatario(correo: str) -> bool:
    """Objetivo: baja lógica (activo=0). Salida: True si existía."""
    with _conn() as db:
        cur = db.execute("UPDATE destinatarios SET activo=0 WHERE correo=%s", (_norm(correo),))
        return cur.rowcount > 0


def listar_destinatarios(solo_activos: bool = True) -> list[dict]:
    """Objetivo: destinatarios registrados (por defecto solo los activos)."""
    q = "SELECT correo, nombre, activo, alta_ts FROM destinatarios"
    if solo_activos:
        q += " WHERE activo=1"
    with _conn() as db:
        return [dict(f) for f in db.execute(q + " ORDER BY correo").fetchall()]


def es_destinatario_permitido(correo: str) -> bool:
    """Objetivo: True si el correo está en la allowlist y activo."""
    with _conn() as db:
        r = db.execute("SELECT 1 FROM destinatarios WHERE correo=%s AND activo=1", (_norm(correo),)).fetchone()
    return r is not None


def correo_de_usuario(usuario: str):
    """Objetivo: el correo activo registrado por un usuario (guardado con nombre=usuario), o None."""
    with _conn() as db:
        r = db.execute("SELECT correo FROM destinatarios WHERE nombre=%s AND activo=1 "
                       "ORDER BY alta_ts DESC LIMIT 1", (usuario,)).fetchone()
    return r["correo"] if r else None


# --- Bitácora de despachos ---
def registrar_despacho(destinatario: str, asunto: str, estado: str) -> int:
    """Objetivo: registrar un intento/resultado de envío. Salida: id del despacho."""
    with _conn() as db:
        if db.backend == "pg":
            cur = db.execute("INSERT INTO despachos (destinatario, asunto, estado, ts) VALUES (%s,%s,%s,%s) "
                             "RETURNING id", (_norm(destinatario), asunto, estado, _ahora()))
            return cur.fetchone()["id"]
        cur = db.execute("INSERT INTO despachos (destinatario, asunto, estado, ts) VALUES (%s,%s,%s,%s)",
                         (_norm(destinatario), asunto, estado, _ahora()))
        return cur.lastrowid


def despachos(limite: int = 50) -> list[dict]:
    """Objetivo: últimos despachos registrados."""
    with _conn() as db:
        filas = db.execute("SELECT destinatario, asunto, estado, ts FROM despachos "
                           "ORDER BY id DESC LIMIT %s", (limite,)).fetchall()
    return [dict(f) for f in filas]


# --- Bitácora de accesos al gateway (para el monitor) ---
def registrar_acceso(ruta: str, metodo: str, status: int, con_api_key: bool) -> None:
    """Objetivo: registrar una llamada al gateway (sin guardar la clave; solo si venía o no)."""
    with _conn() as db:
        db.execute("INSERT INTO accesos (ruta, metodo, status, con_api_key, ts) VALUES (%s,%s,%s,%s,%s)",
                   (ruta, metodo, int(status), 1 if con_api_key else 0, _ahora()))


def accesos(limite: int = 50) -> list[dict]:
    """Objetivo: últimos accesos registrados."""
    with _conn() as db:
        filas = db.execute("SELECT ruta, metodo, status, con_api_key, ts FROM accesos "
                           "ORDER BY id DESC LIMIT %s", (limite,)).fetchall()
    return [dict(f) for f in filas]


def resumen_accesos() -> dict:
    """Objetivo: totales de accesos (permitidos vs rechazados) para el panel del monitor."""
    with _conn() as db:
        total = db.execute("SELECT COUNT(*) AS n FROM accesos").fetchone()["n"]
        permit = db.execute("SELECT COUNT(*) AS n FROM accesos WHERE status < 400").fetchone()["n"]
        rechaz = db.execute("SELECT COUNT(*) AS n FROM accesos WHERE status >= 400").fetchone()["n"]
        # Se desglosan los dos que significan cosas distintas: 401 es «sin clave» y 429 es «frenado
        # por ritmo». El panel decía «Rechazados (401)» contando TODO lo >= 400, así que al empezar a
        # haber 429 la etiqueta pasó a mentir sobre lo que sumaba.
        sin_clave = db.execute("SELECT COUNT(*) AS n FROM accesos WHERE status = 401").fetchone()["n"]
        por_ritmo = db.execute("SELECT COUNT(*) AS n FROM accesos WHERE status = 429").fetchone()["n"]
    return {"total": total, "permitido": permit, "rechazado": rechaz,
            "sin_clave": sin_clave, "por_ritmo": por_ritmo}


def registrar_evento(usuario: str, evento: str) -> None:
    """Objetivo: registrar un evento de sesion de usuario (login/logout/cambio_clave/reset_admin)."""
    with _conn() as db:
        db.execute("INSERT INTO eventos (usuario, evento, ts) VALUES (%s,%s,%s)",
                   (usuario or "", evento, _ahora()))


def eventos(limite: int = 50) -> list[dict]:
    """Objetivo: ultimos eventos de sesion de usuario."""
    with _conn() as db:
        filas = db.execute("SELECT usuario, evento, ts FROM eventos ORDER BY id DESC LIMIT %s",
                           (limite,)).fetchall()
    return [dict(f) for f in filas]
