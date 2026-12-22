#!/usr/bin/env bash
# --8<-- encabezado-grupo
# Archivo: tools/instalar_hooks.sh
# Objetivo: Dejar los hooks activos en ESTE clon. Hay que correrlo una vez por clon.
# Proyecto: Recetario para Servicios de Catering.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# --8<-- fin-encabezado-grupo
#
# POR QUE HACE FALTA CORRERLO A MANO
# `core.hooksPath` vive en .git/config, que NO se versiona: un clon recien hecho de esta
# repo no tiene NINGUN hook activo -- ni el revisor de secretos, ni el de rama protegida,
# ni la suite antes del push. Y git no ejecuta nada al clonar, por diseno (si lo hiciera,
# clonar una repo ajena seria ejecutar su codigo).
#
# No hay forma de automatizarlo. Lo que si se puede es que la falta NO pase inadvertida:
# deploy/deploy_local_a_vps.sh se niega a desplegar si los hooks no estan instalados.
#
# Uso:  bash tools/instalar_hooks.sh          (Linux, macOS, o Git Bash en Windows)
#       powershell -File tools\\instalar_hooks.ps1   (Windows, desde PowerShell)
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
echo "Instalando los hooks en este clon ($(pwd))"

git config core.hooksPath .githooks
echo "  ok  core.hooksPath = .githooks"

# Python: el revisor de secretos necesita >=3.10. En este proyecto es el del venv.
#
# SE BUSCAN LAS DOS DISPOSICIONES, y no es cosmetico. En Linux y macOS el interprete del
# entorno es .venv/bin/python; en Windows es .venv/Scripts/python.exe. Hasta el 2026-12-21
# este script solo miraba la primera, asi que en Windows imprimia el aviso y dejaba
# `ingenieria.python` SIN DECLARAR -- y ahi los alias de Python de la Microsoft Store estan
# antes en el PATH y FALLAN al ejecutarse: las comprobaciones devuelven NO SE, no frenan, y
# un push sin comprobar no se distingue de uno comprobado si nadie lee el aviso.
PY=""
for candidato in .venv/bin/python .venv/Scripts/python.exe; do
    if [ -x "$candidato" ]; then PY="$candidato"; break; fi
done
if [ -n "$PY" ]; then
    git config ingenieria.python "$(pwd)/$PY"
    echo "  ok  ingenieria.python = $PY ($("$PY" -V 2>&1))"
else
    echo "  !!  no encontre el interprete del entorno: ni .venv/bin/python (Linux/macOS) ni"
    echo "      .venv/Scripts/python.exe (Windows). Crea el entorno con 'uv sync' y vuelve a"
    echo "      correr esto, o el revisor de secretos quedara en NO SE y el commit se detendra."
fi

# Segundo motor del revisor de secretos: el del manual central (ruta de ESTA maquina).
REVISOR=$(ls -d "$HOME"/.claude/plugins/cache/etmunoz/ingenieria/*/herramientas/seguridad/revisar_secretos.py 2>/dev/null | sort -V | tail -1 || true)
if [ -n "$REVISOR" ]; then
    git config ingenieria.revisor "$REVISOR"
    echo "  ok  ingenieria.revisor = ${REVISOR##*/ingenieria/}"
else
    echo "  !!  no encontre revisar_secretos.py del manual central. Instala el plugin"
    echo "      'ingenieria@etmunoz' o declaralo: git config ingenieria.revisor <ruta>"
fi

# Verificador de cifras del manual central (ruta de ESTA maquina). Lo usa el post-commit y la
# comprobacion "cifras de la documentacion" del pre-push, via tools/verificar_cifras_vivas.sh.
# Sin esto, las dos dicen NO SE: encontro el README afirmando 23 archivos de prueba cuando habia 26.
CIFRAS=$(ls -d "$HOME"/.claude/plugins/cache/etmunoz/ingenieria/*/herramientas/documentacion/verificar_cifras.py 2>/dev/null | sort -V | tail -1 || true)
if [ -n "$CIFRAS" ]; then
    # Dos claves, y la distincion importa: `...-central` es la herramienta del manual, y
    # `...-cifras` es lo que el post-commit ejecuta -nuestro envoltorio, que la corre sobre los
    # documentos VIVOS-. Apuntar el post-commit a la herramienta cruda lo ponia en rojo en cada
    # commit por el ruido de la bitacora, con CERO discrepancias reales: un control que grita
    # siempre es uno que se aprende a ignorar.
    git config ingenieria.verificar-cifras-central "$CIFRAS"
    git config ingenieria.verificar-cifras "$(pwd)/tools/verificar_cifras_vivas.py"
    echo "  ok  ingenieria.verificar-cifras-central = ${CIFRAS##*/ingenieria/}"
    echo "  ok  ingenieria.verificar-cifras = tools/verificar_cifras_vivas.py (solo documentos vivos)"
else
    echo "  !!  no encontre verificar_cifras.py del manual central. Instala el plugin"
    echo "      'ingenieria@etmunoz' o declaralo: git config ingenieria.verificar-cifras <ruta>"
fi

# Rutas que este proyecto nunca versiona (el hook lo recuerda en cada commit si falta).
# Este es el valor que el proyecto declaro, no uno generico: credenciales/ tiene las
# claves, logs/ y data/ son salidas y datos locales. Si cambia, cambia ACA -- este script
# es la unica fuente de ese valor para un clon nuevo.
RUTAS="credenciales, logs, data"
git config ingenieria.rutas-prohibidas "$RUTAS"
echo "  ok  ingenieria.rutas-prohibidas = $RUTAS"

echo
echo "Comprobacion: los hooks estan donde git los va a buscar"
for h in pre-commit pre-push post-commit pre-commit-proyecto pre-push-proyecto; do
    if [ -x ".githooks/$h" ]; then echo "  ok     $h"
    elif [ -e ".githooks/$h" ]; then echo "  FALTA  $h sin bit de ejecucion (git lo omite EN SILENCIO)"
    else echo "  FALTA  $h"; fi
done
echo
echo "Listo. Lo que queda activo en este clon:"
echo "  - no entra un secreto al historial (pre-commit)"
echo "  - no se commitea ni se empuja a main: todo por PR (pre-commit-proyecto / pre-push-proyecto)"
echo "  - la suite corre antes de cada push (pre-push)"
