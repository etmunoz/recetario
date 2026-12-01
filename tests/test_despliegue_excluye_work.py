# --8<-- encabezado-grupo
# Archivo: tests/test_despliegue_excluye_work.py
# Objetivo: work/ se versiona pero no se despliega: el filtro del script la excluye entera.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 2300
# Última modificación: 20261130 2300
# --8<-- fin-encabezado-grupo

"""`work/` va a GitHub y NO a la VPS (decisión del PM, registro 0041).

El despliegue sube **solo lo versionado** (`git ls-files`) filtrado por `EXCLUIR`. Hasta ahora
`work/` estaba gitignorada y por eso nunca viajaba; al versionarla, la única barrera es `EXCLUIR`.

Se **ejecuta** el filtro tal como está en el script —el arreglo `EXCLUIR` y la función
`se_excluye`, recortados del propio `.sh`— en vez de buscar la palabra con una expresión regular:
eso diría que el texto está ahí, no que el filtro deje fuera lo que debe. Ya pasó una vez que un
patrón con barra (`docs/referencias`) parecía excluir y no excluía nada.
"""
from __future__ import annotations

import pathlib
import subprocess

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "deploy" / "deploy_local_a_vps.sh"


def _filtro() -> str:
    """Objetivo: el bloque `EXCLUIR=( … )` y la función `se_excluye` del script, tal cual.
    Salida: str con código bash listo para `source`."""
    lineas = SCRIPT.read_text(encoding="utf-8").splitlines()
    ini = next(i for i, l in enumerate(lineas) if l.startswith("EXCLUIR=("))
    fin_arr = next(i for i in range(ini, len(lineas)) if lineas[i].strip() == ")")
    f_ini = next(i for i, l in enumerate(lineas) if l.startswith("se_excluye()"))
    f_fin = next(i for i in range(f_ini, len(lineas)) if lineas[i] == "}")
    return "\n".join(lineas[ini:fin_arr + 1] + lineas[f_ini:f_fin + 1])


def _subiria(rutas: list[str]) -> list[str]:
    """Objetivo: cuáles de `rutas` subiría el despliegue. Salida: list[str]."""
    codigo = _filtro() + '\nwhile IFS= read -r f; do se_excluye "$f" || printf "%s\\n" "$f"; done\n'
    salida = subprocess.run(["bash", "-c", codigo], input="\n".join(rutas) + "\n",
                            capture_output=True, text=True, check=True)
    return [l for l in salida.stdout.splitlines() if l]


def test_el_filtro_deja_fuera_work_y_sube_el_codigo():
    """El filtro excluye work/ —con espacios y paréntesis en el nombre— y sigue subiendo el código."""
    rutas = ["work/Informe_Auditoria_g1_prueba03.pdf", "work/Agente_Auditor_Arquitectura_v1.1 (1).pdf",
             "src/api/app.py", "deploy/systemd/recetario-api.service"]
    assert _subiria(rutas) == ["src/api/app.py", "deploy/systemd/recetario-api.service"]


def test_ningun_archivo_versionado_de_work_subiria():
    """Sobre lo que de verdad está versionado: ni un archivo de work/ en la lista de subida."""
    versionados = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True,
                                 check=True).stdout.splitlines()
    subirian = _subiria(versionados)
    assert subirian, "la lista de subida quedó vacía: el filtro no mide nada"
    assert not [f for f in subirian if f.split("/")[0] == "work"]


def test_los_binarios_versionados_no_se_tratan_como_texto():
    """Con `* text=auto` git adivina, y tomó por texto tres PDF del auditor (registro 0041): en un
    checkout de Windows les habría cambiado los finales de línea. Todo PDF o PPTX versionado tiene
    que tener `text` desactivado por `.gitattributes`."""
    binarios = subprocess.run(["git", "ls-files", "*.pdf", "*.pptx", "*.docx", "*.xlsx"], cwd=RAIZ,
                              capture_output=True, text=True, check=True).stdout.splitlines()
    assert binarios, "no hay binarios versionados: la prueba no mide nada"
    attrs = subprocess.run(["git", "check-attr", "text", "--", *binarios], cwd=RAIZ,
                           capture_output=True, text=True, check=True).stdout.splitlines()
    como_texto = [a for a in attrs if not a.endswith(": unset")]
    assert not como_texto, f"binarios tratados como texto: {como_texto}"
