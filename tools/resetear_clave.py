# --8<-- encabezado-grupo
# Archivo: tools/resetear_clave.py
# Objetivo: Resetear la clave de un usuario del sitio (o listarlos) sin exponer la clave en pantalla ni en el history.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261129 1550
# Última modificación: 20261129 1550
# --8<-- fin-encabezado-grupo
"""Reseteo de la clave de un usuario del login del sitio.

Para cuando alguien olvidó su clave y no puede entrar a cambiarla (incluido el admin, que es quien
normalmente resetea a los demás desde `/usuarios`). La clave se pide **oculta** por teclado: no se
muestra, no se pasa por argumento y no queda en el historial del shell.

Al resetear se marca `debe_cambiar`, así la persona define su propia clave en el primer ingreso.

Uso (en el servidor, como el usuario de la app):

    cd ~/recetario && set -a && . /etc/recetario.env && set +a
    .venv/bin/python tools/resetear_clave.py --listar
    .venv/bin/python tools/resetear_clave.py --usuario ezequiel

Se niega a correr si PostgreSQL no está alcanzable: el reseteo iría al almacén volátil y se perdería
al reiniciar (ver `docs/decisiones/ADR-0002`).
"""
from __future__ import annotations

import argparse
import getpass
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv  # noqa: E402 - tras ajustar sys.path


def main() -> None:
    ap = argparse.ArgumentParser(description="Resetea la clave de un usuario del sitio.")
    ap.add_argument("--usuario", help="Usuario a resetear.")
    ap.add_argument("--listar", action="store_true", help="Lista los usuarios y sale.")
    args = ap.parse_args()

    load_dotenv()
    from src.config import usuarios

    est = usuarios.estado()
    if not est["durable"]:
        print("ABORTA: PostgreSQL no está alcanzable (almacén activo: volátil).")
        print("        El reseteo se perdería al reiniciar. Revisa PG_DSN.")
        raise SystemExit(2)

    if args.listar or not args.usuario:
        print(f"usuarios en PostgreSQL (esquema {est.get('esquema', '?')}):\n")
        print(f"  {'usuario':14} {'rol':8} {'debe cambiar':13} última modificación")
        for u in usuarios.listar():
            print(f"  {u['usuario']:14} {u['rol']:8} {'sí' if u['debe_cambiar'] else 'no':13} {u['ts'] or '-'}")
        if not args.usuario:
            print("\n(usa --usuario <nombre> para resetear una clave)")
            return

    if not any(u["usuario"] == args.usuario for u in usuarios.listar()):
        print(f"ABORTA: el usuario «{args.usuario}» no existe.")
        raise SystemExit(2)

    print(f"\nReseteando la clave de «{args.usuario}» (mínimo 6 caracteres; no se mostrará).")
    clave = getpass.getpass("  Clave nueva: ")
    if clave != getpass.getpass("  Repítela:    "):
        print("ABORTA: las claves no coinciden.")
        raise SystemExit(2)
    if len(clave) < 6:
        print("ABORTA: la clave debe tener al menos 6 caracteres.")
        raise SystemExit(2)

    if usuarios.resetear_clave(args.usuario, clave):
        print(f"\nOK · «{args.usuario}» puede entrar con esa clave; el sitio le pedirá cambiarla al ingresar.")
    else:
        print("\nFALLÓ el reseteo (¿PostgreSQL se cayó entremedio?).")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
