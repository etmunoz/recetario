# --8<-- encabezado-grupo
# Archivo: src/canales/portal.py
# Objetivo: El portal de acceso (portal.etmk.cl): la SEGUNDA puerta de los tres canales. Pregunta y canjea; nunca decide.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261219 2305
# Última modificación: 20261219 2305
# --8<-- fin-encabezado-grupo

"""Cliente del portal de acceso, compartido por chat, administrador y monitor.

La primera puerta —las cuentas de `src/config/usuarios.py`, con su clave— se intenta antes y no se
toca. Esto entra en juego cuando la local falló, o cuando alguien llega desde el portal con un vale.

Tres reglas, las tres por el mismo principio (el portal agrega una puerta, nunca cierra la que había):
- sin PORTAL_URL y el token del canal no se intenta nada: un clon sin portal funciona igual;
- dos segundos de espera, no los que vengan por defecto;
- ninguna excepción sube: un error de red no puede tumbar la pantalla de ingreso.

Cada canal tiene SU token (PORTAL_TOKEN_CHAT / _ADMIN / _MONITOR): para el portal son tres
aplicaciones distintas, con su acceso cada una, aunque vivan en el mismo repositorio.

El portal contesta tres cosas distintas: 200 {"entra": false} es «no entra»; 403 es «el token de este
canal está mal» —se registra, porque fallando en silencio parece que todos escriben mal su clave—;
y NO contestar es «el portal está caído»: no entra por esta vía y nada más."""
from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request

ESPERA = 2.0
_log = logging.getLogger("recetario.portal")
_TOKENS = {"chat": "PORTAL_TOKEN_CHAT", "admin": "PORTAL_TOKEN_ADMIN", "monitor": "PORTAL_TOKEN_MONITOR"}


def _url() -> str:
    return os.environ.get("PORTAL_URL", "").strip().rstrip("/")


def _token(canal: str) -> str:
    return os.environ.get(_TOKENS[canal], "").strip()


def web() -> str:
    """Objetivo: la dirección del portal para el NAVEGADOR (la de arriba es loopback). Salida: str."""
    return os.environ.get("PORTAL_WEB", "").strip()


def configurado(canal: str) -> bool:
    return bool(_url() and _token(canal))


def _pedir(canal: str, ruta: str, cuerpo: dict) -> dict | None:
    """Una sola función de red para las dos preguntas: la segunda copia es donde se divergiría."""
    if not configurado(canal):
        return None
    peticion = urllib.request.Request(
        _url() + ruta, data=json.dumps(cuerpo).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json", "X-Aplicacion-Token": _token(canal)})
    try:
        with urllib.request.urlopen(peticion, timeout=ESPERA) as r:
            datos = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        exc.close()
        if exc.code == 403:
            _log.warning("El portal rechazó el token del canal %s (403). Revise PORTAL_TOKEN_%s.",
                         canal, canal.upper())
        else:
            _log.info("El portal respondió %s en %s.", exc.code, ruta)
        return None
    except Exception as exc:  # noqa: BLE001 - a propósito: nada sube de aquí
        _log.info("El portal no contestó en %s (%s). Se sigue sin él.", ruta, type(exc).__name__)
        return None
    if not isinstance(datos, dict) or datos.get("entra") is not True or not datos.get("usuario"):
        return None
    return {"usuario": str(datos["usuario"]).strip().lower(), "nombre": str(datos.get("nombre") or ""),
            "correo": (str(datos["correo"]) if datos.get("correo") else None),
            "rol": str(datos.get("rol") or "user")}


def preguntar(canal: str, usuario: str, clave: str) -> dict | None:
    """Objetivo: ¿puede entrar esta persona, con esta clave, a este canal? None si no, o si no hay portal."""
    return _pedir(canal, "/api/verificar", {"usuario": usuario, "clave": clave})


def canjear(canal: str, vale: str) -> dict | None:
    """Objetivo: cambiar un vale de un solo uso por la identidad de quien lo trae. None si no sirve."""
    if not vale:
        return None
    return _pedir(canal, "/api/canjear", {"vale": vale})
