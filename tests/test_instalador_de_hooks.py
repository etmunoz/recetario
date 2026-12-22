# --8<-- encabezado-grupo
# Archivo: tests/test_instalador_de_hooks.py
# Objetivo: Que haya UN instalador de hooks, que cubra las dos disposiciones de venv, y que el lanzador de Windows no lo duplique.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261221 1800
# Última modificación: 20261221 1800
# --8<-- fin-encabezado-grupo

"""**Lo que estas pruebas protegen no es que el instalador funcione: es que siga siendo uno.**

`instalar_hooks.ps1` existe para que alguien en PowerShell no quede afuera, y es un **lanzador**:
encuentra el `bash.exe` de Git para Windows y corre `instalar_hooks.sh`. Toda la lógica —qué claves
de git se declaran y con qué valores— vive en el `.sh` y **no se repite** en el `.ps1`.

El riesgo no es teórico y este proyecto ya lo pagó: dos listas de exclusiones del despliegue que se
desincronizaron, y por eso el CI hoy **lee** `.githooks/comprobaciones` en vez de copiarlo. Si
alguien empieza a portar la lógica al `.ps1` —cosa que parece inofensiva y es como empieza—, la
prueba de abajo falla y dice por qué.

Que el instalador *funcione* en Windows no se prueba acá: se prueba **ejecutándolo**, en el trabajo
`instalador-en-windows` del CI. Un instalador de PowerShell que nadie corrió no es un instalador.
"""
from __future__ import annotations

import pathlib
import re

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SH = RAIZ / "tools" / "instalar_hooks.sh"
PS1 = RAIZ / "tools" / "instalar_hooks.ps1"


def test_existen_los_dos():
    assert SH.is_file(), "falta tools/instalar_hooks.sh"
    assert PS1.is_file(), "falta tools/instalar_hooks.ps1 (quien use PowerShell queda sin instalador)"


def test_el_lanzador_de_windows_no_duplica_la_logica():
    """**La prueba que sostiene la decisión de diseño.**

    El `.ps1` no puede declarar claves de git por su cuenta: si lo hace, hay dos instaladores que
    dicen cosas distintas y se corrige uno solo. Tiene que delegar en el `.sh`."""
    texto = PS1.read_text(encoding="utf-8")
    declara = re.findall(r"git\s+config\s+(?:--\w+\s+)*(ingenieria\.[\w-]+|core\.hooksPath)", texto)
    # `git config --get` es LECTURA y está permitido; lo que no se permite es declarar.
    escribe = [c for c in declara if "--get" not in texto[max(0, texto.find(c) - 40):texto.find(c)]]
    assert not escribe, (
        f"instalar_hooks.ps1 declara {escribe} por su cuenta. Toda la lógica va en "
        f"instalar_hooks.sh y el .ps1 sólo la invoca: dos instaladores divergen, se corrige uno "
        f"y el otro sigue declarando lo anterior.")


def test_el_lanzador_invoca_al_instalador_real():
    """Si alguien renombra el `.sh`, esto falla en vez de dejar un lanzador que apunta al vacío."""
    assert "tools/instalar_hooks.sh" in PS1.read_text(encoding="utf-8"), (
        "instalar_hooks.ps1 ya no nombra a tools/instalar_hooks.sh")


@pytest.mark.parametrize("ruta", [".venv/bin/python", ".venv/Scripts/python.exe"])
def test_el_instalador_busca_las_dos_disposiciones_de_venv(ruta):
    """**El bug que esto cierra, medido el 2026-12-21.**

    El instalador sólo miraba `.venv/bin/python`. En Windows el intérprete está en
    `.venv/Scripts/python.exe`, así que dejaba `ingenieria.python` sin declarar — y ahí los alias
    de Python de la Microsoft Store están antes en el PATH y **fallan al ejecutarse**: las
    comprobaciones devuelven NO SÉ, no frenan, y un push sin comprobar no se distingue de uno
    comprobado."""
    assert ruta in SH.read_text(encoding="utf-8"), (
        f"instalar_hooks.sh ya no busca {ruta}: en esa plataforma ingenieria.python queda sin "
        f"declarar y los hooks dejan de proteger EN SILENCIO")


def test_el_instalador_declara_las_rutas_prohibidas_del_proyecto():
    """El valor es del proyecto, no genérico, y el `.sh` es su única fuente para un clon nuevo.
    Si cambia, tiene que cambiar ahí — y esta prueba obliga a que siga estando."""
    texto = SH.read_text(encoding="utf-8")
    assert "ingenieria.rutas-prohibidas" in texto
    for carpeta in ("credenciales", "logs", "data"):
        assert carpeta in texto, f"el instalador ya no declara «{carpeta}» como ruta prohibida"


def test_el_ci_corre_el_instalador_de_windows():
    """Un instalador de PowerShell que nadie ejecutó no es un instalador. Nadie del grupo
    desarrolla en Windows, así que la única ejecución real es la del CI: si ese trabajo
    desaparece, el `.ps1` vuelve a ser código no probado."""
    flujo = (RAIZ / ".github" / "workflows" / "comprobaciones.yml").read_text(encoding="utf-8")
    assert "instalador-en-windows" in flujo, "se borró el trabajo que ejecuta el instalador en Windows"
    assert "windows-latest" in flujo, "el trabajo ya no corre en un runner de Windows"
    assert "instalar_hooks.ps1" in flujo, "el CI ya no ejecuta el lanzador de PowerShell"
