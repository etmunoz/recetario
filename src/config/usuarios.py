# --8<-- encabezado-grupo
# Archivo: src/config/usuarios.py
# Objetivo: Usuarios del frontend en PostgreSQL: claves PBKDF2, cambio obligatorio al primer ingreso y reset por admin.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261117 2055
# Última modificación: 20261219 2305
# --8<-- fin-encabezado-grupo

"""Almacén de usuarios del frontend web (login con sesión), en **PostgreSQL**.

Claves hasheadas con PBKDF2-HMAC-SHA256 (salt por usuario). Soporta: alta/seed con una clave inicial
única y `debe_cambiar=1`; verificación; cambio de clave por el propio usuario (quita el flag); reset por
un admin (vuelve a dejar `debe_cambiar=1`).

Persistencia: tabla `usuarios` en PostgreSQL (`PG_DSN`) — ver `src/memoria/almacen.py`. Antes vivía en
`usuarios.sqlite` (`USUARIOS_DB`), ya retirado.

**Tolerancia a fallos — y por qué este almacén es distinto.** El resto de los almacenes degrada a un
store volátil VACÍO cuando Postgres no responde. Con credenciales eso sería un downgrade de seguridad:
un store vacío haría que `seed()` repoblara a todos con la `CLAVE_INICIAL`, o sea que una caída de la
base reinstauraría la clave inicial. Aquí el fallback es una **caché volátil de solo lectura**, que se
llena DESDE PostgreSQL en cada lectura exitosa (salt+hash, solo en la RAM del proceso, nunca sale de él):

- **Sin `PG_DSN` configurado** (desarrollo local y tests): el store InMem es el almacén legítimo y
  funciona completo, lectura y escritura.
- **Con `PG_DSN` configurado pero Postgres caído:** se valida contra la caché —quien ya se autenticó
  sigue entrando— y se **rechaza toda escritura** (alta, cambio y reset de clave) hasta que Postgres
  vuelva, para no perder cambios de credenciales ni degradar ninguna clave.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from src.memoria.almacen import Almacen

load_dotenv()

_TZ = ZoneInfo("America/Santiago")

_CAMPOS = ("usuario", "salt", "hash", "debe_cambiar", "rol", "ts")


def _ddl(idcol: str) -> list[str]:  # noqa: ARG001 - esta tabla no lleva id autoincremental
    """DDL de la tabla de usuarios (idéntica en PostgreSQL y en el fallback InMem)."""
    return ["CREATE TABLE IF NOT EXISTS usuarios (usuario TEXT PRIMARY KEY, salt TEXT, hash TEXT, "
            "debe_cambiar INTEGER NOT NULL DEFAULT 1, rol TEXT NOT NULL DEFAULT 'user', ts TEXT)"]


_ALM = Almacen("usuarios", _ddl)
_conn = _ALM.conn

# Caché volátil de credenciales (solo lectura), poblada desde PostgreSQL. Ver el docstring del módulo.
_CACHE: dict[str, dict] = {}


def _ahora() -> str:
    return datetime.now(_TZ).isoformat(timespec="seconds")


def _hash(clave: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(salt), 120_000).hex()


def _recordar(usuario: str, fila) -> None:  # noqa: ANN001
    """Refresca (o limpia) la entrada de la caché volátil tras una lectura durable."""
    if fila is None:
        _CACHE.pop(usuario, None)
    else:
        _CACHE[usuario] = {k: fila[k] for k in _CAMPOS}


def _degradado(db) -> bool:  # noqa: ANN001
    """True si hay `PG_DSN` configurado pero la conexión activa NO es la durable (Postgres caído)."""
    return bool(_ALM.dsn) and not db.durable


def estado() -> dict:
    """Objetivo: backend activo del almacén de usuarios (para el monitor/diagnóstico).
    Entradas: ninguna. Salida: dict — {almacen, backend, durable} + `cacheados` si está degradado."""
    e = _ALM.estado()
    if not e["durable"] and bool(_ALM.dsn):
        e["cacheados"] = len(_CACHE)
    return e


def _leer(usuario: str):
    """Objetivo: leer la fila de un usuario. Durable → Postgres (y refresca caché); degradado → caché.
    Entradas: usuario (str). Salida: dict | sqlite3.Row | None."""
    with _conn() as db:
        if _degradado(db):
            return _CACHE.get(usuario)
        fila = db.execute("SELECT usuario, salt, hash, debe_cambiar, rol, ts FROM usuarios "
                          "WHERE usuario=%s", (usuario,)).fetchone()
        if db.durable:
            _recordar(usuario, fila)
        return fila


def crear(usuario: str, clave: str, rol: str = "user", debe_cambiar: int = 1) -> bool:
    """Objetivo: crear/reemplazar un usuario con su clave hasheada.
    Salida: True si se escribió; False si Postgres está caído (no se aceptan escrituras)."""
    salt = secrets.token_hex(16)
    with _conn() as db:
        if _degradado(db):
            return False
        db.execute("INSERT INTO usuarios (usuario, salt, hash, debe_cambiar, rol, ts) "
                   "VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (usuario) DO UPDATE SET "
                   "salt=EXCLUDED.salt, hash=EXCLUDED.hash, debe_cambiar=EXCLUDED.debe_cambiar, "
                   "rol=EXCLUDED.rol, ts=EXCLUDED.ts",
                   (usuario, salt, _hash(clave, salt), debe_cambiar, rol, _ahora()))
    return True


def hay_usuarios() -> bool:
    with _conn() as db:
        if _degradado(db):
            return bool(_CACHE)
        return db.execute("SELECT COUNT(*) AS n FROM usuarios").fetchone()["n"] > 0


def seed(usuarios: list[str], clave_inicial: str, admin: str = "") -> bool:
    """Objetivo: si la tabla está vacía, crear los usuarios con la clave inicial única y cambio
    obligatorio. El usuario `admin` queda con rol 'admin'. Salida: True si sembró.

    Si Postgres está caído NO siembra (devuelve False): sembrar sobre un store volátil reinstauraría la
    clave inicial de todos. Cuando sí hay usuarios, aprovecha de precalentar la caché volátil."""
    if not clave_inicial or not usuarios:
        return False
    if hay_usuarios():
        listar()  # precalienta la caché para que el fallback sirva si Postgres se cae después
        return False
    for u in usuarios:
        if not crear(u, clave_inicial, rol=("admin" if u == admin else "user"), debe_cambiar=1):
            return False
    listar()
    return True


def verificar(usuario: str, clave: str) -> bool:
    """Objetivo: True si la clave coincide (tiempo constante)."""
    r = _leer(usuario)
    if not r:
        return False
    return hmac.compare_digest(_hash(clave, r["salt"]), r["hash"])


def existe(usuario: str) -> bool:
    """Objetivo: True si hay una cuenta con ese usuario aquí. Lo necesita el portal: da fe de quién es,
    pero la sesión que se abre es la de ESTA cuenta, y si no existe no se abre ninguna."""
    return _leer(usuario) is not None


def debe_cambiar(usuario: str) -> bool:
    r = _leer(usuario)
    return bool(r and r["debe_cambiar"])


def es_admin(usuario: str) -> bool:
    r = _leer(usuario)
    return bool(r and r["rol"] == "admin")


def _actualizar_clave(usuario: str, nueva: str, debe: int) -> bool:
    """Objetivo: reescribir la clave de un usuario con un salt nuevo.
    Salida: True si se actualizó; False si la clave es corta, el usuario no existe o Postgres cayó."""
    if not nueva or len(nueva) < 6:
        return False
    salt = secrets.token_hex(16)
    with _conn() as db:
        if _degradado(db):
            return False  # Postgres caído: no se aceptan cambios de credenciales
        cur = db.execute("UPDATE usuarios SET salt=%s, hash=%s, debe_cambiar=%s, ts=%s WHERE usuario=%s",
                         (salt, _hash(nueva, salt), debe, _ahora(), usuario))
        ok = cur.rowcount > 0
        if ok and db.durable:
            _CACHE.pop(usuario, None)  # la caché se repuebla en la próxima lectura durable
    return ok


def cambiar_clave(usuario: str, nueva: str) -> bool:
    """Objetivo: el propio usuario cambia su clave (quita el flag de cambio obligatorio)."""
    return _actualizar_clave(usuario, nueva, 0)


def resetear_clave(usuario: str, nueva: str) -> bool:
    """Objetivo: un admin resetea la clave de un usuario (vuelve a exigir cambio al entrar)."""
    return _actualizar_clave(usuario, nueva, 1)


def cambiar_rol(usuario: str, rol: str) -> bool:
    """Objetivo: cambiar el rol de un usuario ('admin' o 'user').
    Entradas: usuario (str), rol (str). Salida: True si se actualizó; False si el rol no es válido,
    el usuario no existe o Postgres está caído (no se aceptan escrituras degradadas)."""
    if rol not in ("admin", "user"):
        return False
    with _conn() as db:
        if _degradado(db):
            return False
        cur = db.execute("UPDATE usuarios SET rol=%s, ts=%s WHERE usuario=%s", (rol, _ahora(), usuario))
        ok = cur.rowcount > 0
        if ok and db.durable:
            _CACHE.pop(usuario, None)
    return ok


def borrar(usuario: str) -> bool:
    """Objetivo: eliminar un usuario del login.
    Entradas: usuario (str). Salida: True si se borró; False si no existía o Postgres está caído.
    No toca su historial ni sus eventos: esos quedan como bitácora."""
    with _conn() as db:
        if _degradado(db):
            return False
        cur = db.execute("DELETE FROM usuarios WHERE usuario=%s", (usuario,))
        ok = cur.rowcount > 0
        if ok:
            _CACHE.pop(usuario, None)
    return ok


def listar() -> list[dict]:
    """Objetivo: listar los usuarios (sin salt ni hash). Degradado: lo que haya en la caché."""
    with _conn() as db:
        if _degradado(db):
            return [{k: c[k] for k in ("usuario", "rol", "debe_cambiar", "ts")}
                    for c in sorted(_CACHE.values(), key=lambda x: x["usuario"])]
        filas = db.execute("SELECT usuario, salt, hash, debe_cambiar, rol, ts FROM usuarios "
                           "ORDER BY usuario").fetchall()
        if db.durable:
            for f in filas:
                _recordar(f["usuario"], f)
        return [{k: f[k] for k in ("usuario", "rol", "debe_cambiar", "ts")} for f in filas]
