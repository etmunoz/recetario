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
  # work/ se versiona (material del taller: casos, pautas, informes del auditor) pero NO se
  # despliega: no es codigo ni dato del servicio. Decision del PM, registro 0041.
  "work"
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

# Se sube SOLO lo VERSIONADO, filtrado por la misma lista de exclusiones.
#
# Motivo (2026-11-30): antes se subia el arbol de trabajo entero excluyendo una lista, y un
# archivo gitignorado que no estuviera en esa lista se subia igual. Paso: las seis salidas
# generadas de docs/referencias/ llegaron a la VPS y el aviso de huerfanos las encontro.
# Agregar "docs/referencias" a la lista NO lo arreglaba — se_excluye compara SEGMENTOS de la
# ruta y ese patron tiene una barra, asi que nunca coincide. Se probo antes de proponerlo.
#
# Con `git ls-files` la pregunta se invierte: ya no es "que ignorados podrian colarse" sino
# "cual de los versionados NO va", que es la bitacora y ya esta en EXCLUIR. Y el Control 1 de
# arriba garantiza que lo versionado esta commiteado.
LISTA=$(mktemp)
git ls-files | while IFS= read -r f; do se_excluye "$f" || printf '%s\n' "$f"; done > "$LISTA"
echo "  archivos a subir: $(wc -l < "$LISTA" | tr -d ' ') (de $(git ls-files | wc -l | tr -d ' ') versionados)"
rsync -az --files-from="$LISTA" -e "ssh -o BatchMode=yes" "$RAIZ/" "$DEST"
rm -f "$LISTA"

# Deja en la VPS QUE commit corre, para poder auditarlo despues sin adivinar.
SELLO="$SHA $(date '+%Y-%m-%d %H:%M') $RAMA"
[[ $PERMITIR_SUCIO -eq 1 && ${#SUCIOS[@]} -gt 0 ]] && SELLO="$SELLO SUCIO(${#SUCIOS[@]}-archivos-sin-commitear)"
ssh -o BatchMode=yes "${DEST%%:*}" "echo '$SELLO' > recetario/.desplegado" 2>/dev/null \
  || echo "Aviso: no pude escribir recetario/.desplegado en la VPS." >&2

# ---------- Aviso: diferencias entre la VPS y el repo, en LAS DOS direcciones ----------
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

# El filtro del lado de la VPS se GENERA desde EXCLUIR, no se escribe a mano.
#
# Motivo (2026-11-30): estaba escrito a mano y divergio. El find excluia '.env*' con glob y
# EXCLUIR declara '.env' y '.env.local' exactos, asi que .env.example aparecia como "falta en la
# VPS" cuando estaba ahi. Dos listas que divergen, DENTRO del control hecho para detectar
# divergencias — la tercera vez que este patron muerde en este proyecto.
#
# Se replica la semantica de se_excluye: un patron coincide si lo hace CUALQUIER segmento de la
# ruta, sea el nombre del archivo (-name) o una carpeta intermedia (-path).
FIND_EXCL=""
for pat in "${EXCLUIR[@]}"; do
  FIND_EXCL="$FIND_EXCL -not -name '$pat' -not -path '*/$pat/*' -not -path './$pat/*'"
done

ssh -o BatchMode=yes "${DEST%%:*}" \
  "cd ${DEST#*:} 2>/dev/null && find . -type f $FIND_EXCL -not -name '.desplegado' -print" 2>/dev/null \
  | sed 's|^\./||' | LC_ALL=C sort > "$TMP_VPS"
# Lo que DEBERIA estar alla: lo versionado menos lo excluido, por la MISMA funcion.
git ls-files | while IFS= read -r f; do se_excluye "$f" || printf '%s\n' "$f"; done \
  | LC_ALL=C sort > "$TMP_REPO"
HUERFANOS=$(comm -23 "$TMP_VPS" "$TMP_REPO")   # estan alla y no aca
FALTANTES=$(comm -13 "$TMP_VPS" "$TMP_REPO")   # deberian estar alla y no estan
rm -f "$TMP_VPS" "$TMP_REPO"
if [ -n "$HUERFANOS" ]; then
  echo
  echo "AVISO · estos archivos estan en la VPS y YA NO en el repo (rsync no borra):" >&2
  printf '  %s\n' $HUERFANOS >&2
  echo "  Si sobran, borralos a mano:  ssh ${DEST%%:*} 'cd ${DEST#*:} && rm <archivo>'" >&2
  echo "  (este aviso no borra nada a proposito: ver reglas §8.1)" >&2
fi

# La OTRA direccion, que es la que se olvida: impedir que la VPS tenga de mas no impide que le
# falte. Motivo (2026-11-30): al revisar las dos direcciones aparecio que .env.example estaba
# versionado, no excluido, y NO estaba en la VPS. El aviso de huerfanos no podia verlo porque
# solo miraba "esta alla y no aca".
if [ -n "$FALTANTES" ]; then
  echo
  echo "AVISO · estos archivos del repo NO llegaron a la VPS:" >&2
  printf '  %s\n' $FALTANTES >&2
  echo "  Si deberian estar, vuelve a desplegar; si no, agregalos a EXCLUIR con su motivo." >&2
fi

echo "OK · codigo desplegado a la VPS ($SHA)."

# La lista de servicios se DERIVA de las unidades que trae el repo. Estaba escrita a mano y omitia
# `recetario-admin`: el 2026-11-30 el sitio de administracion estuvo CINCO HORAS con codigo viejo,
# porque cada reinicio se hizo copiando esta linea. Es la misma forma de defecto que las listas
# paralelas del catalogo — una lista mantenida a mano al lado de lo que enumera.
# Se listan solo las unidades de ARRANQUE PERMANENTE, y se decide por el CONTENIDO (declaran
# WantedBy=, o sea las habilita el boot), no por el nombre. Una unidad oneshot que dispara un timer
# -como la purga de retencion- no se reinicia: "systemctl restart recetario-purga" la EJECUTARIA, y
# esta linea esta pensada para copiarse y pegarse. Filtrar por nombre habria incluido la purga el dia
# que se agrego, sin que nada lo avisara.
SERVICIOS=$(cd "$RAIZ/deploy/systemd" 2>/dev/null && grep -l '^WantedBy=' recetario-*.service 2>/dev/null | sed 's/\.service$//' | tr '\n' ' ')
OMITIDAS=$(cd "$RAIZ/deploy/systemd" 2>/dev/null && grep -L '^WantedBy=' recetario-*.service 2>/dev/null | sed 's/\.service$//' | tr '\n' ' ')
if [ -n "${SERVICIOS// /}" ]; then
  # NO se imprime `sudo systemctl restart`: en esta maquina ESO NO SE PUEDE EJECUTAR, y se
  # imprimio durante semanas. Medido el 2026-12-23: `web6` y el usuario de SSH comparten el uid
  # 5009 con claves separadas, sudo pide la de `web6` -el usuario de sitio de ISPConfig, con
  # shell=/bin/false y solo el grupo client1-, que no esta en sudoers y nunca va a estarlo.
  # Costo media hora buscando una clave que no existia. La herramienta pregunta si hay sudo y,
  # si no, manda la senal; y VERIFICA por cambio de PID que cada unidad haya vuelto.
  echo "Reinicia y verifica ($(echo $SERVICIOS | wc -w | tr -d ' ') unidades en deploy/systemd/):"
  echo "  bash tools/reiniciar_servicios.sh"
  if [ -n "${OMITIDAS// /}" ]; then
    echo "  (no se reinician, las dispara un timer: $OMITIDAS)"
  fi
else
  # Si el directorio no esta, se dice en vez de inventar una lista: una lista incompleta es peor
  # que ninguna, porque se copia sin mirar.
  echo "NO SE que servicios reiniciar: no encontre deploy/systemd/recetario-*.service." >&2
  echo "  Sin las unidades no hay de donde derivar ni que reiniciar ni como verificarlo." >&2
  echo "    Recupera deploy/systemd/ antes de seguir." >&2
fi
