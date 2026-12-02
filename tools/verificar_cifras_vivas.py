# --8<-- encabezado-grupo
# Archivo: tools/verificar_cifras_vivas.py
# Objetivo: Correr el verificador de cifras del manual central sobre los documentos VIVOS del repo.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1400
# Última modificación: 20261202 2310
# --8<-- fin-encabezado-grupo

"""Envoltorio del verificador de cifras del manual central, acotado a los documentos **vivos**.

**Por qué existe.** La herramienta central recorre todo el repositorio y lee cualquier celda con un
comando al lado como una cifra que debe coincidir **hoy**. En este proyecto eso produce 46 líneas de
«mal formada», **todas de la bitácora** —que afirma *un momento*, no el presente, y por eso no se
edita (cap. 08 §2)—. Con ese ruido el reporte no se lee, y la única discrepancia real quedó enterrada:
el `README.md` afirmaba 23 archivos de prueba cuando había 27.

Acotado a los vivos: **6 cifras, 6 verificadas, 0 ruido**.

**Por qué en Python y no en shell.** El `post-commit` del manual central invoca al verificador con el
intérprete de Python y **sin argumentos**, sobre un `git worktree` temporal del commit. Un envoltorio
en `sh` se lo come el intérprete y sale con un `SyntaxError` que el hook reporta como «el commit no
coincide con lo que afirma» — que fue exactamente lo que pasó al primer intento.

**Las dos claves de config, y por qué son dos:**

- `ingenieria.verificar-cifras-central` → la herramienta del manual.
- `ingenieria.verificar-cifras` → **este archivo**, que es lo que el `post-commit` ejecuta.

Leer la segunda desde acá sería llamarse a sí mismo; se lee la primera, y si apunta a este archivo se
rechaza explícitamente. `tools/instalar_hooks.sh` declara las dos en un clon nuevo.

Salidas: las del verificador central (0 coincide · 1 discrepa) · 2 **NO SÉ** si no se encontró la
herramienta o no se pudo listar el repositorio.
"""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys

# Directorios de REGISTRO: su contenido describe el instante en que se escribió, así que sus cifras
# no son afirmaciones sobre el presente. Van con su motivo porque una exclusión sin motivo es un
# agujero que nadie puede auditar después.
EXCLUIDOS = {
    "resultados": "bitácora: el reporte de un prompt ejecutado, fechado",
    "prompts_ejecutados": "bitácora: la instrucción tal como llegó, fechada",
    "evidencias": "bitácora: la salida de una corrida, fechada",
    "work": "carpeta de intercambio entre equipos, no documentación del sistema",
    "historicos": "planes y revisiones archivados (cap. 08 §2: no se editan)",
}


# La excepción a `work/`: la ficha del agente **afirma el presente** y se le entrega a un auditor.
# El resto de esa carpeta son informes congelados y pautas recibidas, que registran un momento. Sin
# esta excepción, las cifras del único documento que alguien va a auditar serían las únicas del
# proyecto sin mecanismo que las sostenga.
#
# **Cuál ficha es la vigente se DERIVA: la de versión más alta.** Antes era una ruta escrita a mano,
# y el 2026-12-02 quedó apuntando al documento equivocado en el peor momento posible: al recuperar la
# `v0.2.0` —que es la que leyó el auditor y **no se edita más**— y abrir la `v0.2.1`, la lista seguía
# nombrando a la vieja. O sea verificaba las cifras del documento congelado, donde discrepar es lo
# correcto, y dejaba sin verificar el que de verdad se entrega. *Una lista mantenida a mano al lado
# de lo que enumera*, otra vez.
FICHA_DEL_AGENTE = re.compile(r"^work/Prueba_C_Recetario_Cocina_Chilena_v[0-9.]+\.md$")


def _version(ruta: str) -> tuple[int, ...]:
    """La versión de una ficha como tupla de enteros, para ordenar bien.
    `v0.10.0` es MAYOR que `v0.9.0`, y comparando como texto saldría al revés."""
    crudo = ruta.rsplit("_v", 1)[-1].removesuffix(".md")
    return tuple(int(x) for x in crudo.split(".") if x.isdigit())


def _config(clave: str) -> str:
    try:
        return subprocess.run(["git", "config", clave], capture_output=True, text=True,
                              timeout=20).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def _verificador_central() -> pathlib.Path | None:
    declarado = _config("ingenieria.verificar-cifras-central")
    if declarado and pathlib.Path(declarado).is_file():
        return pathlib.Path(declarado)
    plugins = pathlib.Path.home() / ".claude/plugins/cache/etmunoz/ingenieria"
    candidatos = sorted(plugins.glob("*/herramientas/documentacion/verificar_cifras.py"))
    return candidatos[-1] if candidatos else None


def _documentos_vivos() -> list[str] | None:
    """Los .md versionados que NO son registro. Se piden a git con -z: un nombre con espacios ya se
    saltó en silencio una vez en este proyecto."""
    try:
        salida = subprocess.run(["git", "ls-files", "-z", "*.md"],
                                capture_output=True, timeout=60, check=True).stdout
    except Exception:  # noqa: BLE001
        return None
    vivos, fichas = [], []
    for ruta in salida.decode("utf-8").split("\0"):
        if not ruta:
            continue
        if FICHA_DEL_AGENTE.match(ruta):
            fichas.append(ruta)
            continue
        if any(parte in EXCLUIDOS for parte in pathlib.PurePosixPath(ruta).parts[:-1]):
            continue
        vivos.append(ruta)
    # Sólo la ficha VIGENTE —la de versión más alta—. Las anteriores son el documento al que
    # corresponde un resultado de auditoría: sus cifras describen el día en que se subieron.
    if fichas:
        vivos.append(max(fichas, key=_version))
    return vivos


def main() -> int:
    central = _verificador_central()
    if central is None:
        print("NO SÉ: no encontré el verificador de cifras del manual central.")
        print("  Instala el plugin 'ingenieria@etmunoz' o declaralo:")
        print("    git config ingenieria.verificar-cifras-central "
              "<paquete>/herramientas/documentacion/verificar_cifras.py")
        return 2
    if central.name == pathlib.Path(__file__).name:
        print("NO SÉ: ingenieria.verificar-cifras-central apunta a este mismo archivo.")
        return 2

    vivos = _documentos_vivos()
    if vivos is None:
        print("NO SÉ: no pude listar los documentos del repositorio (¿no es un repo git?).")
        return 2
    if not vivos:
        print("NO SÉ: no hay ningún documento vivo que revisar.")
        return 2

    print(f"Cifras de los {len(vivos)} documentos vivos "
          f"(fuera: {', '.join(sorted(EXCLUIDOS))} — registran un momento, no el presente)\n")
    return subprocess.run([sys.executable, str(central), *vivos], timeout=900).returncode


if __name__ == "__main__":
    raise SystemExit(main())
