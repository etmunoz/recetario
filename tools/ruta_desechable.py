# --8<-- encabezado-grupo
# Archivo: tools/ruta_desechable.py
# Objetivo: Guarda obligatoria antes de entregar una ruta a cualquier cosa que borre.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# --8<-- fin-encabezado-grupo
"""Guarda que impide entregar una ruta NO desechable a algo que la va a borrar.

POR QUE EXISTE
--------------
El 2026-11-30 se perdio la carpeta completa del proyecto. No la borro un `rm`:
se le paso la raiz del repositorio a un arnes de pruebas en un campo llamado
`root`, y ese arnes hace `shutil.rmtree(ctx.root)` en un `finally`. El campo
estaba documentado dos lineas mas arriba como «el directorio desechable de la
corrida». Se leyo el NOMBRE del campo, no su significado.

La leccion no es «tener mas cuidado»: eso ya depende de que alguien se acuerde.
La leccion es que **una ruta que va a ser borrada se valida antes**, y la
validacion vive en codigo.

COMO SE USA
-----------
    from tools.ruta_desechable import crear_desechable, exigir_desechable

    destino, limpiar = crear_desechable("pentest")   # crea y devuelve como borrarlo
    exigir_desechable(ruta_ajena)                    # o valida una que te dieron

`exigir_desechable` LANZA si la ruta no es desechable. No devuelve False: un
booleano que alguien ignora no protege nada.
"""
from __future__ import annotations

import os
import pathlib
import shutil
import tempfile
from collections.abc import Callable


class RutaNoDesechable(RuntimeError):
    """La ruta no se puede entregar a algo que borra."""


def _raices_prohibidas() -> list[pathlib.Path]:
    """Objetivo: las raices que JAMAS deben entregarse a un borrado.
    Entradas: ninguna. Salida: lista de rutas absolutas resueltas."""
    fuera = [pathlib.Path.home()]
    for var in ("PWD", "OLDPWD"):
        v = os.environ.get(var, "").strip()
        if v:
            fuera.append(pathlib.Path(v))
    fuera.append(pathlib.Path.cwd())
    return [p.resolve() for p in fuera if p.exists()]


def exigir_desechable(ruta: str | os.PathLike[str]) -> pathlib.Path:
    """Objetivo: validar que una ruta se puede borrar sin perder nada. LANZA si no.
    Entradas: ruta. Salida: la ruta resuelta, si pasa las cuatro comprobaciones."""
    p = pathlib.Path(ruta).resolve()

    # 1. No puede ser, ni contener, un repositorio git. Es la comprobacion que
    #    habria frenado el incidente del 2026-11-30 por si sola.
    if (p / ".git").exists():
        raise RutaNoDesechable(f"{p} ES un repositorio git (tiene .git). No se borra.")
    for padre in [p, *p.parents]:
        if (padre / ".git").exists():
            raise RutaNoDesechable(
                f"{p} esta DENTRO del repositorio {padre}. Borrarla pierde trabajo.")

    # 2. No puede ser una raiz del usuario ni el directorio de trabajo.
    for prohibida in _raices_prohibidas():
        if p == prohibida or prohibida == p or p in prohibida.parents:
            raise RutaNoDesechable(f"{p} es (o contiene) una raiz del usuario: {prohibida}")

    # 3. Tiene que estar bajo el directorio temporal del sistema. Es lo que
    #    distingue «desechable» de «vacio ahora mismo»: una carpeta del proyecto
    #    puede estar vacia hoy y tener trabajo manana.
    tmp = pathlib.Path(tempfile.gettempdir()).resolve()
    if tmp not in p.parents and p != tmp:
        raise RutaNoDesechable(
            f"{p} no esta bajo el directorio temporal ({tmp}). "
            "Una ruta que va a ser borrada se crea con tempfile, no se elige a mano.")

    # 4. Y no puede ser el temporal entero.
    if p == tmp:
        raise RutaNoDesechable(f"{p} es el directorio temporal completo, no una carpeta propia.")

    return p


def crear_desechable(etiqueta: str = "desechable") -> tuple[pathlib.Path, Callable[[], None]]:
    """Objetivo: crear un directorio que SI se puede borrar, ya validado.
    Entradas: etiqueta para el nombre. Salida: (ruta, funcion que la borra)."""
    p = pathlib.Path(tempfile.mkdtemp(prefix=f"recetario-{etiqueta}-")).resolve()
    exigir_desechable(p)          # la validacion se aplica incluso a lo que creamos

    def limpiar() -> None:
        try:
            exigir_desechable(p)  # y OTRA VEZ antes de borrar: por si algo la movio
            shutil.rmtree(p, ignore_errors=True)
        except RutaNoDesechable as e:
            print(f"AVISO: no se borro {p}: {e}")

    return p, limpiar


def exigir_salida_generada(ruta: str | os.PathLike[str]) -> pathlib.Path:
    """Objetivo: validar que una ruta es salida GENERADA del propio repo y se puede borrar.
    LANZA si no. Es el caso distinto de `exigir_desechable`: aca la ruta SI vive dentro del
    repositorio, porque es una carpeta que el proyecto produce (una entrega, un build).
    Entradas: ruta. Salida: la ruta resuelta si pasa las cinco comprobaciones."""
    p = pathlib.Path(ruta).resolve()

    raiz = None
    for padre in [p, *p.parents]:
        if (padre / ".git").exists():
            raiz = padre
            break
    if raiz is None:
        raise RutaNoDesechable(f"{p} no esta dentro de un repositorio: usa exigir_desechable().")

    # 1. JAMAS la raiz del repositorio. Es el incidente del 2026-11-30.
    if p == raiz:
        raise RutaNoDesechable(f"{p} es la RAIZ del repositorio. Nunca se borra.")

    # 2. Tiene que estar al menos dos niveles por debajo: <raiz>/<carpeta>/<algo>.
    #    Asi un error de concatenacion no apunta a <raiz>/src ni a <raiz>/docs.
    relativa = p.relative_to(raiz)
    if len(relativa.parts) < 2:
        raise RutaNoDesechable(
            f"{p} esta a un solo nivel de la raiz ({relativa}). Una salida generada vive mas "
            "abajo; un nivel es donde estan src/, docs/ y tests/.")

    # 3. No puede contener NINGUN archivo versionado: si lo tiene, no es generada.
    import subprocess  # noqa: PLC0415
    try:
        r = subprocess.run(["git", "ls-files", "--error-unmatch", str(p)],
                           cwd=raiz, capture_output=True, text=True, timeout=20)
        versionados = subprocess.run(["git", "ls-files", str(relativa)],
                                     cwd=raiz, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception as e:  # noqa: BLE001
        raise RutaNoDesechable(f"no se pudo consultar git sobre {p}: {e}") from e
    if versionados:
        n = len(versionados.splitlines())
        raise RutaNoDesechable(
            f"{p} contiene {n} archivo(s) VERSIONADO(S): no es salida generada. "
            f"Primero: {versionados.splitlines()[0]}")
    del r

    # 4. Y tiene que estar gitignorada: es lo que declara que es generada.
    ign = subprocess.run(["git", "check-ignore", "-q", str(p)], cwd=raiz, capture_output=True)
    if ign.returncode != 0:
        raise RutaNoDesechable(
            f"{p} no esta en .gitignore. Una salida generada se declara como tal; si no, no hay "
            "forma de distinguirla de trabajo que alguien no commiteo todavia.")

    return p
