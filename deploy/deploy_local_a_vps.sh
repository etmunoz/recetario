#!/usr/bin/env bash
# --8<-- encabezado-grupo
# Archivo: deploy/deploy_local_a_vps.sh
# Objetivo: Desplegar el codigo LOCAL del repo a la VPS (web6), sin secretos ni bitacora,
#           y SOLO si lo que se sube esta commiteado y pusheado.
# Proyecto: Recetario para Servicios de Catering (aislado de t2c2-*).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# --8<-- fin-encabezado-grupo
# Despliega el codigo del repo local a la VPS (web6). NO sube secretos (.env ni credenciales/),
# BD ni la bitacora (prompts_ejecutados/, resultados/, evidencias/).
#
# SE NIEGA A DESPLEGAR si hay cambios sin commitear entre los archivos que subiria, o si el
# commit actual no esta en origin. Motivo (2026-11-29): en una sesion se encadeno
# `commit; push; deploy`; el commit lo freno un hook, la cadena siguio igual y la VPS quedo con
# codigo que no existia en ningun commit. Un control que depende de que el operador escriba `&&`
# no es un control. Este si: vive en la herramienta y no se puede olvidar.
#
# Uso:  bash deploy/deploy_local_a_vps.sh
#       bash deploy/deploy_local_a_vps.sh --permitir-sucio   # emergencia, deliberado y ruidoso
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
DEST="etmkuseretmk2@etmk.cl:recetario/"

# UNA sola lista de exclusiones: la usan el rsync Y el control de limpieza. Separarlas es como
# se cuela un archivo que no deberia subir (ya paso con credenciales/: el rsync excluia el
# nombre viejo 'respuestas' y nadie reviso que la lista siguiera completa).
EXCLUIR=(
  ".git" ".venv" "logs" "__pycache__" "*.pyc"
  "*.sqlite" ".env" ".env.local" ".DS_Store"
  "prompts_ejecutados" "resultados" "evidencias"
  "credenciales"
  ".langgraph_api" ".pytest_cache"
)

# ¿La ruta la excluye el rsync? Replica la semantica de patron sin anclar: coincide si CUALQUIER
# segmento de la ruta coincide con el patron.
se_excluye() {
  local ruta="$1" seg pat
  local IFS='/'
  for seg in $ruta; do
    for pat in "${EXCLUIR[@]}"; do
      # shellcheck disable=SC2053 - el glob del patron es intencional
      [[ $seg == $pat ]] && return 0
    done
  done
  return 1
}

cd "$RAIZ"
PERMITIR_SUCIO=0
[[ "${1:-}" == "--permitir-sucio" ]] && PERMITIR_SUCIO=1

# ---------- Control 0: los hooks de este clon tienen que estar activos ----------
# core.hooksPath vive en .git/config, que no se versiona: un clon nuevo no tiene NINGUN
# hook. Sin esto, un clon recien hecho podria desplegar codigo que nunca paso por el
# revisor de secretos ni por la suite. Git no ejecuta nada al clonar, asi que la unica
# forma de que la falta no pase inadvertida es frenarla en la puerta que si se usa.
if [ "$(git config core.hooksPath || true)" != ".githooks" ]; then
  echo "DESPLIEGUE FRENADO -- este clon no tiene los hooks activos." >&2
  echo "  core.hooksPath = '$(git config core.hooksPath || echo "(sin definir)")', y tiene que ser '.githooks'." >&2
  echo "  Sin ellos no corre el revisor de secretos, ni la suite antes del push, ni el" >&2
  echo "  control de rama protegida. Instalalos una vez en este clon:" >&2
  echo >&2
  echo "      bash tools/instalar_hooks.sh" >&2
  echo >&2
  [ $PERMITIR_SUCIO -eq 1 ] || exit 1
  echo "!!! --permitir-sucio: despliego desde un clon SIN hooks." >&2
fi

# ---------- Control 1: nada sin commitear entre lo que se sube ----------
SUCIOS=()
while IFS= read -r linea; do
  [[ -z "$linea" ]] && continue
  ruta="${linea:3}"
  ruta="${ruta##* -> }"          # renombres: 'R  viejo -> nuevo'
  ruta="${ruta%\"}"; ruta="${ruta#\"}"
  se_excluye "$ruta" || SUCIOS+=("${linea:0:2} $ruta")
done < <(git status --porcelain)

if [[ ${#SUCIOS[@]} -gt 0 ]]; then
  echo "DESPLIEGUE FRENADO -- hay cambios SIN COMMITEAR que este deploy subiria:" >&2
  printf '  %s\n' "${SUCIOS[@]}" >&2
  echo >&2
  if [[ $PERMITIR_SUCIO -eq 0 ]]; then
    echo "Commitea (o descarta) antes de desplegar. La VPS no debe tener codigo que no" >&2
    echo "exista en un commit: si se rompe algo, no hay nada contra lo que comparar." >&2
    echo "Si de verdad hace falta subir el arbol sucio: --permitir-sucio" >&2
    exit 1
  fi
  echo "!!! --permitir-sucio: subo el arbol SUCIO a proposito. Lo de arriba NO esta en ningun commit." >&2
fi

# ---------- Control 2: el commit que se despliega tiene que estar en origin ----------
RAMA="$(git rev-parse --abbrev-ref HEAD)"
SHA="$(git rev-parse --short HEAD)"
git fetch --quiet origin "$RAMA" 2>/dev/null || echo "Aviso: no pude consultar origin (sin red?); comparo con la copia local." >&2
if ARRIBA="$(git rev-parse --verify --quiet "origin/$RAMA")"; then
  if ! git merge-base --is-ancestor HEAD "$ARRIBA"; then
    echo "DESPLIEGUE FRENADO -- el commit $SHA todavia no esta en origin/$RAMA." >&2
    echo "Pushea primero: lo que corre en la VPS tiene que poder reconstruirse desde la repo." >&2
    [[ $PERMITIR_SUCIO -eq 1 ]] || exit 1
    echo "!!! --permitir-sucio: despliego un commit que no esta pusheado." >&2
  fi
else
  echo "Aviso: no existe origin/$RAMA; no puedo comprobar que el commit este publicado." >&2
fi

# ---------- Despliegue ----------
echo "Desplegando $RAMA @ $SHA ($(git log -1 --format=%s | cut -c1-60))"
ARGS=()
for pat in "${EXCLUIR[@]}"; do ARGS+=(--exclude "$pat"); done
rsync -az "${ARGS[@]}" -e "ssh -o BatchMode=yes" "$RAIZ/" "$DEST"

# Deja en la VPS QUE commit corre, para poder auditarlo despues sin adivinar.
SELLO="$SHA $(date '+%Y-%m-%d %H:%M') $RAMA"
[[ $PERMITIR_SUCIO -eq 1 && ${#SUCIOS[@]} -gt 0 ]] && SELLO="$SELLO SUCIO(${#SUCIOS[@]}-archivos-sin-commitear)"
ssh -o BatchMode=yes "${DEST%%:*}" "echo '$SELLO' > recetario/.desplegado" 2>/dev/null \
  || echo "Aviso: no pude escribir recetario/.desplegado en la VPS." >&2

# ---------- Aviso: archivos que quedaron en la VPS y ya no estan en el repo ----------
# rsync NO borra: un archivo que se renombro o se elimino sigue alla para siempre. Paso dos
# veces en dos dias (PLAN.md, CONVENCIONES.md, MEJORAS_FUTURAS.md en el paso 4; ARQUITECTURA.txt
# en el paso 5) y las dos veces se encontro por acordarse de mirar, que es justo lo que este
# proyecto decidio no dejar en manos de la memoria.
#
# Solo AVISA. No borra: `--delete` limpiaria esto solo, pero si una exclusion esta mal escrita
# borra datos del servidor, y esa decision es del PM, no un efecto colateral del despliegue.
# Sin sustitucion de procesos: el shebang de este archivo esta en la linea 7 (despues del
# encabezado del grupo), asi que al correrlo con `sh` no hay shebang que lo corrija y `<(...)`
# fallaria. Dos archivos temporales y `comm` funcionan en cualquier shell POSIX.
TMP_VPS=$(mktemp); TMP_REPO=$(mktemp)
ssh -o BatchMode=yes "${DEST%%:*}" "cd ${DEST#*:} 2>/dev/null && find . -type f \
    -not -path './.git/*' -not -path './.venv/*' -not -path './logs/*' \
    -not -path '*/__pycache__/*' -not -name '*.pyc' -not -name '*.sqlite' \
    -not -name '.env*' -not -path './credenciales/*' -not -path './.langgraph_api/*' \
    -not -path './.pytest_cache/*' -not -name '.desplegado' -print" 2>/dev/null \
  | sed 's|^\./||' | LC_ALL=C sort > "$TMP_VPS"
git ls-files | LC_ALL=C sort > "$TMP_REPO"
HUERFANOS=$(comm -23 "$TMP_VPS" "$TMP_REPO")
rm -f "$TMP_VPS" "$TMP_REPO"
if [ -n "$HUERFANOS" ]; then
  echo
  echo "AVISO · estos archivos estan en la VPS y YA NO en el repo (rsync no borra):" >&2
  printf '  %s\n' $HUERFANOS >&2
  echo "  Si sobran, borralos a mano:  ssh ${DEST%%:*} 'cd ${DEST#*:} && rm <archivo>'" >&2
  echo "  (este aviso no borra nada a proposito: ver reglas §8.1)" >&2
fi

echo "OK · codigo desplegado a la VPS ($SHA)."
echo "Reinicia los servicios afectados, por ejemplo:"
echo "  sudo systemctl restart recetario-web recetario-api recetario-monitor recetario-langgraph recetario-fichas"
