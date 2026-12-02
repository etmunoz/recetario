#!/bin/sh
# --8<-- encabezado-grupo
# Archivo: tools/verificar_cifras_vivas.sh
# Objetivo: Correr el verificador de cifras del manual central sobre los documentos VIVOS del repo.
# Grupo del curso: Fabio Duran - Gustavo Reyes - Ezequiel Munoz
# Creacion: 20261202 1215
# Ultima modificacion: 20261202 1215
# --8<-- fin-encabezado-grupo
#
# Por que este envoltorio y no el comando suelto en el hook:
#
# 1. La ruta del verificador es de cada maquina (vive en el plugin del manual central), asi que se
#    declara una vez por clon:  git config ingenieria.verificar-cifras <ruta>
#    Sin eso sale con 2 (NO SE) y lo dice: no da un verde sobre algo que no corrio.
#
# 2. Se revisan SOLO los documentos vivos. La bitacora -resultados/, prompts_ejecutados/,
#    evidencias/- registra UN MOMENTO: "24 archivos en work/" era cierto el dia que se escribio y hoy
#    son 26. Un registro congelado no se edita (cap. 08 §2), asi que incluirlo pondria el control en
#    rojo para siempre por algo correcto, y 46 lineas de ruido es lo que ensena a ignorar un control.
#    Los documentos vivos SI afirman el presente, y esos son los que se verifican.
#
# 3. Las rutas van separadas por NUL (-z / xargs -0). Un nombre con espacios roto la cuenta antes en
#    este proyecto: "Agente_Auditor_v1.1 (1).pdf" se saltaba en silencio.
set -eu

VERIFICADOR=$(git config ingenieria.verificar-cifras || true)
if [ -z "$VERIFICADOR" ] || [ ! -f "$VERIFICADOR" ]; then
  echo "NO SE: no hay verificador de cifras declarado (o la ruta no existe)."
  echo "  Declaralo una vez por clon:"
  echo "    git config ingenieria.verificar-cifras <paquete>/herramientas/documentacion/verificar_cifras.py"
  exit 2
fi

PYTHON=$(git config ingenieria.python || true)
[ -n "$PYTHON" ] || PYTHON="python3"

# shellcheck disable=SC2086
git ls-files -z '*.md' \
  | grep -zvE '^(resultados|prompts_ejecutados|evidencias|work)/' \
  | grep -zv '/historicos/' \
  | xargs -0 $PYTHON "$VERIFICADOR"
