#!/usr/bin/env bash
# --8<-- encabezado-grupo
# Archivo: tools/reiniciar_servicios.sh
# Objetivo: Reiniciar los servicios del Recetario en la VPS y VERIFICAR que volvieron.
# Proyecto: Recetario para Servicios de Catering.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# --8<-- fin-encabezado-grupo
#
# POR QUE EXISTE  (2026-12-23)
# El manual de despliegue decia "sudo systemctl restart recetario-*", y en esta maquina ESO NO SE
# PUEDE EJECUTAR. Medido hoy, despues de perder media hora buscando una clave que no existia:
#
#   web6           uid=5009  shell=/bin/false   <- usuario de sitio de ISPConfig
#   etmkuseretmk2  uid=5009  shell=/bin/bash    <- por donde entramos
#
# Son DOS entradas con el MISMO UID y claves separadas. sudo resuelve el uid 5009 al primer
# nombre del /etc/passwd -web6- y pide LA CLAVE DE WEB6, que no es la del usuario de SSH. Y
# web6 es el usuario de sitio: shell=/bin/false, solo el grupo client1, jamas en sudoers. O sea
# que sudo en esta cuenta no funciona con NINGUNA clave.
#
# La pregunta correcta no era "cual es la clave" sino "DE QUIEN SON ESTOS PROCESOS". Son del uid
# 5009, que es quien somos al entrar: se les puede mandar una senal sin ninguna clave, y las seis
# unidades declaran Restart=always con RestartSec=3, asi que systemd las vuelve a levantar.
#
# POR QUE IGUAL INTENTA systemctl PRIMERO
# Porque "aca no hay sudo" es un dato sobre OTRO sistema, y los datos sobre otros sistemas
# envejecen sin avisar -es exactamente lo que nos costo el viaje con el hook de rama protegida el
# mismo dia-. Si manana el operador tiene sudo, systemctl es la forma correcta: se la pide, y si
# no esta, usa la senal. Y DICE cual uso, porque un reinicio que no dice como se hizo no se puede
# auditar despues.
#
# Uso:  bash tools/reiniciar_servicios.sh
#       bash tools/reiniciar_servicios.sh --solo-ver   # no toca nada: muestra que haria
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
SOLO_VER=0
[ "${1:-}" = "--solo-ver" ] && SOLO_VER=1

# ---------- El destino sale del script de despliegue, no de una copia ----------
# Dos lugares con la misma direccion terminan diciendo dos direcciones distintas.
DEST="$(grep -m1 '^DEST=' "$RAIZ/deploy/deploy_local_a_vps.sh" | cut -d'"' -f2)"
if [ -z "$DEST" ]; then
  echo "NO SE a donde desplegamos: no encontre DEST= en deploy/deploy_local_a_vps.sh." >&2
  exit 2
fi
SERVIDOR="${DEST%%:*}"
REMOTO="${DEST#*:}"; REMOTO="${REMOTO%/}"     # p.ej. "recetario"

# ---------- Las unidades se DERIVAN, con la misma regla que el despliegue ----------
# Solo las de arranque permanente (declaran WantedBy=). Una oneshot que dispara un timer no se
# reinicia: reiniciarla la EJECUTARIA. Es la regla que ya vive en deploy_local_a_vps.sh, y el
# motivo esta escrito alli: la lista a mano omitio recetario-admin y el sitio estuvo CINCO HORAS
# con codigo viejo.
cd "$RAIZ/deploy/systemd" 2>/dev/null || { echo "NO SE que reiniciar: falta deploy/systemd/." >&2; exit 2; }
UNIDADES=$(grep -l '^WantedBy=' recetario-*.service 2>/dev/null | sed 's/\.service$//')
[ -n "$UNIDADES" ] || { echo "NO SE que reiniciar: ninguna unidad declara WantedBy=." >&2; exit 2; }
cd "$RAIZ"

# ---------- De cada unidad, la firma de SU proceso ----------
# Tambien derivada del ExecStart: una tabla de procesos escrita al lado de las unidades es la
# misma forma de defecto que la lista de servicios a mano.
firma_de() {
  local ejec resto primero segundo
  ejec=$(grep -m1 '^ExecStart=' "$RAIZ/deploy/systemd/$1.service" | cut -d= -f2-)
  resto=${ejec#*uv run }                 # fuera el lanzador
  resto=${resto#python }                 # fuera el interprete
  primero=${resto%% *}
  case "$primero" in
    */*|*.py) printf '%s' "$primero" ;;  # ya identifica (src/canales/web.py)
    *) segundo=${resto#* }; printf '%s %s' "$primero" "${segundo%% *}" ;;  # "uvicorn src.api.app:app"
  esac
}

echo "Servidor: $SERVIDOR · proyecto remoto: ~/$REMOTO"
echo "Unidades ($(echo "$UNIDADES" | wc -w | tr -d ' ')): $(echo $UNIDADES)"
for u in $UNIDADES; do printf '  %-22s -> %s\n' "$u" "$(firma_de "$u")"; done

# El ancla: SOLO los procesos que corren desde el entorno de ESTE proyecto. La VPS es compartida
# -ahi viven tambien ia_vetdesk_back y agente2-, y un patron mas corto se los llevaria puestos.
ANCLA="$REMOTO/.venv/bin/"
echo "Ancla de los procesos propios: '$ANCLA'"

if [ $SOLO_VER -eq 1 ]; then
  echo
  echo "--solo-ver: no toco nada."
  ssh -o BatchMode=yes -o ConnectTimeout=20 "$SERVIDOR" \
    "ps -o pid,etimes,cmd -u \$(id -un) --no-headers | grep -F '$ANCLA' | grep -v grep" || true
  exit 0
fi

FIRMAS=""
for u in $UNIDADES; do FIRMAS="$FIRMAS|$(firma_de "$u")"; done
FIRMAS="${FIRMAS#|}"

# La mitad remota se MANDA POR STDIN y no se copia al servidor: vive en el repositorio, se revisa
# como codigo, y no queda alla una copia que envejezca. Y asi no hay ningun nivel de escapado: la
# version anterior la llevaba embebida entre comillas dentro del ssh y ahi se colo un error de
# sintaxis que no aparecio hasta ejecutarlo.
# ---------- Los PID de ANTES, para poder comparar ----------
# Se toman antes de tocar nada: la verificacion de despues compara contra ESTO.
pid_remoto_de() {
  ssh -o BatchMode=yes -o ConnectTimeout=20 "$SERVIDOR" \
    "ps -o pid=,args= -u \$(id -un) | awk -v a='$ANCLA' 'index(\$2,a)>0' | grep -F -- '$1' | head -1 | awk '{print \$1}'" 2>/dev/null
}

REMOTO_SH="$RAIZ/tools/reiniciar_servicios_remoto.sh"
[ -r "$REMOTO_SH" ] || { echo "Falta $REMOTO_SH." >&2; exit 2; }

for u in $UNIDADES; do
  eval "ANTES_$(echo "$u" | tr -c 'a-zA-Z0-9' '_')=\"$(pid_remoto_de "$(firma_de "$u")")\""
done
echo
# Los argumentos van ENTRE COMILLAS SIMPLES para el shell remoto. `ssh servidor sh -s -- a b c`
# junta todo en UNA cadena que el shell del otro lado vuelve a interpretar: el `|` que separa las
# firmas se leia como TUBERIA y el remoto intentaba EJECUTAR `src/canales/monitor.py`. Y el
# reinicio no ocurria, mientras la verificacion daba verde.
ssh -o BatchMode=yes -o ConnectTimeout=20 "$SERVIDOR" \
    "sh -s -- '$ANCLA' '$FIRMAS' '$(echo $UNIDADES)'" < "$REMOTO_SH" || true
echo

# ---------- Verificar: cada unidad volvio, y es OTRO proceso ----------
# "Verificar es un paso": el reinicio no termina cuando el comando vuelve, sino cuando cada
# servicio esta otra vez ahi Y ES UNO NUEVO.
#
# Dos versiones anteriores de esto fallaron, y las dos de la misma forma:
#
#  1. Preguntaba "tiene menos de 300 segundos?" y dio VERDE sobre un reinicio que NO OCURRIO
#     -los procesos llevaban 130 s vivos de un reinicio anterior-. Un umbral de edad inventado
#     aprueba cualquier cosa reciente. Lo que prueba el reinicio es que el PID CAMBIO.
#  2. Tomaba UNA FOTO y la foto llegaba temprano: `configurar_fichas` tarda unos 30 s mas que el
#     resto, y aparecia como "no volvio" cuando estaba arrancando.
#
# Por eso verificar aca es ESPERAR LA CONDICION con un limite, no muestrear una vez. Un servicio
# que no vuelve en 90 s es un fallo de verdad; uno que tarda 30 s no lo es, y distinguirlos no se
# puede con una sola lectura.
FALLA=0
INTENTO=0
while [ $INTENTO -lt 45 ]; do
  FALLA=0
  RESUMEN=""
  for u in $UNIDADES; do
    f=$(firma_de "$u")
    despues=$(pid_remoto_de "$f")
    antes=$(eval printf '%s' "\$ANTES_$(echo "$u" | tr -c 'a-zA-Z0-9' '_')")
    if [ -z "$despues" ]; then
      RESUMEN="$RESUMEN$(printf '  \033[0;31mFALTA\033[0m  %-22s (%s) no volvio\n' "$u" "$f")"$'\n'
      FALLA=1
    elif [ "$despues" = "$antes" ]; then
      RESUMEN="$RESUMEN$(printf '  \033[0;31mIGUAL\033[0m  %-22s sigue en el pid %s: NO reinicio\n' "$u" "$antes")"$'\n'
      FALLA=1
    else
      RESUMEN="$RESUMEN$(printf '  \033[0;32mok\033[0m     %-22s pid %s -> %s\n' "$u" "${antes:-?}" "$despues")"$'\n'
    fi
  done
  [ $FALLA -eq 0 ] && break
  INTENTO=$((INTENTO + 1))
  sleep 2
done
printf '%s' "$RESUMEN"
[ $INTENTO -gt 0 ] && echo "  (verificado tras esperar $((INTENTO * 2))s mas)"

if [ $FALLA -ne 0 ]; then
  echo
  echo "REINICIO INCOMPLETO. Revisa en el servidor antes de dar nada por desplegado." >&2
  exit 1
fi
echo
echo "OK · las $(echo "$UNIDADES" | wc -w | tr -d ' ') unidades reiniciaron y responden."
