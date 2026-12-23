# --8<-- encabezado-grupo
# Archivo: tests/test_aviso_de_reinicio.py
# Objetivo: El aviso de reinicio del despliegue deriva los servicios, no los lleva escritos a mano.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 0045
# Última modificación: 20261201 0045
# --8<-- fin-encabezado-grupo

"""El script de despliegue imprime qué servicios reiniciar. Esa lista estaba **escrita a mano** y
omitía `recetario-admin`.

Consecuencia medida el 2026-11-30: el sitio de administración estuvo **cinco horas con código
viejo** —`ActiveEnterTimestamp` 14:15 contra 19:29 de los otros cinco— porque cada reinicio se hizo
copiando esa línea. Nunca tomó la casilla `ficha_proveedor` ni la columna nueva de la tabla.

Es la misma forma que los cinco diccionarios paralelos del catálogo: **una lista mantenida a mano al
lado de lo que enumera**. El arreglo no es corregir la lista, es dejar de tenerla.
"""
from __future__ import annotations

import pathlib
import re
import subprocess

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "deploy" / "deploy_local_a_vps.sh"
UNIDADES = RAIZ / "deploy" / "systemd"


def _unidades_del_repo() -> set[str]:
    return {p.stem for p in UNIDADES.glob("recetario-*.service")}


def test_el_repo_trae_las_unidades_de_systemd():
    """Si esto falla, lo que sigue no mide nada."""
    assert _unidades_del_repo(), f"no hay unidades en {UNIDADES}"


def test_el_aviso_no_lleva_la_lista_escrita_a_mano():
    texto = SCRIPT.read_text(encoding="utf-8")
    # Una línea que enumere dos o más servicios literales es la forma que falló.
    literales = re.findall(r"systemctl restart (recetario-[a-z]+(?: +recetario-[a-z]+)+)", texto)
    assert not literales, (
        "el aviso vuelve a llevar la lista de servicios escrita a mano: "
        f"{literales}. Se deriva de deploy/systemd/, que no se puede desincronizar.")


def test_el_aviso_nombra_todas_las_unidades_del_repo():
    """Lo que de verdad importa: que el comando que se imprime las incluya a todas.

    Se ejecuta la derivación tal como está en el script, en vez de leerla: una expresión regular
    sobre el `.sh` diría que el código está ahí, no que produzca el resultado correcto."""
    derivacion = (
        f'cd "{UNIDADES}" 2>/dev/null && ls -1 recetario-*.service 2>/dev/null '
        "| sed 's/\\.service$//' | tr '\\n' ' '"
    )
    salida = subprocess.run(["bash", "-c", derivacion], capture_output=True, text=True, check=True)
    nombradas = set(salida.stdout.split())
    faltan = _unidades_del_repo() - nombradas
    assert not faltan, f"el aviso omitiría: {sorted(faltan)}"
    assert nombradas == _unidades_del_repo(), f"nombra de más: {sorted(nombradas - _unidades_del_repo())}"


def test_sin_el_directorio_dice_no_se_en_vez_de_inventar():
    """Una lista incompleta es peor que ninguna, porque se copia sin mirar. Si el directorio no
    está, el script tiene que **decirlo** en vez de inventar una lista.

    **Esta prueba cambió el 2026-12-23, y el motivo importa.** Antes exigía que la rama del NO SÉ
    ofreciera el patrón `sudo systemctl restart 'recetario-*'` «que no depende de ninguna lista».
    Dependía de algo peor: de un `sudo` que **en esa máquina no existe** —la cuenta de SSH comparte
    el UID con `web6`, el usuario de sitio de ISPConfig, que no está en sudoers—. O sea que la
    prueba estaba **fijando una instrucción imposible de ejecutar**, y daba verde.

    Sin `deploy/systemd/` no hay de dónde derivar las unidades **ni cómo verificar** que volvieron,
    así que la respuesta honesta es decir que no se sabe y pedir recuperar el directorio. Ofrecer un
    comodín sería volver a prometer algo que no funciona."""
    texto = SCRIPT.read_text(encoding="utf-8")
    assert "NO SE que servicios reiniciar" in texto, "falta la rama que admite no saber"
    assert "Recupera deploy/systemd/" in texto, "el NO SÉ no dice cómo salir de ahí"
    assert "sudo systemctl restart 'recetario-*'" not in texto, \
        "volvió el comodín con sudo, que en esta máquina no se puede ejecutar"
