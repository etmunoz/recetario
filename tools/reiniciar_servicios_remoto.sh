#!/bin/sh
# --8<-- encabezado-grupo
# Archivo: tools/reiniciar_servicios_remoto.sh
# Objetivo: La mitad que corre EN la VPS: senala, espera y lista. No decide nada por su cuenta.
# Proyecto: Recetario para Servicios de Catering.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# --8<-- fin-encabezado-grupo
#
# Se manda por stdin ("ssh servidor sh -s -- ancla firmas unidades") y NO se copia al servidor:
# vive en el repositorio, se revisa como codigo y no hay una copia alla que envejezca.
#
# Existe separado porque la version anterior lo llevaba embebido en una cadena entre comillas
# dentro del ssh, con tres niveles de escapado. Ahi se colo un error de sintaxis que bash no
# detecto hasta ejecutarlo. Un script que hay que escapar tres veces no se puede leer, y lo que
# no se puede leer no se puede revisar.
set -u
ANCLA="${1:?falta el ancla}"
FIRMAS="${2:?faltan las firmas}"
UNIDADES="${3:?faltan las unidades}"
YO="$(id -un)"

# ---------- Los PID se buscan por el EJECUTABLE, no por la linea entera ----------
# Medido el 2026-12-23, y costo creer que el reinicio habia fallado cuando habia funcionado:
# `pkill -f` compara contra TODA la linea de comandos, y la del shell que corre este script
# CONTIENE el ancla -se la pasamos como argumento-. El script se mataba a si mismo, se cortaba
# antes de verificar, y no imprimia nada.
#
# El segundo campo de `args` es el ejecutable. El de un servicio vive dentro del venv del
# proyecto; el de un shell es `sh` o `bash`. Ese campo discrimina; la linea entera no.
#
# Y es ademas la propiedad de seguridad de este script: la VPS es COMPARTIDA -ahi corren tambien
# agente2 (el Agente Auditor), ia_vetdesk_back y demo_agente, con el mismo uid-. Mirar el
# ejecutable y exigir el venv de ESTE proyecto es lo unico que impide tocarlos.
pids() {
    ps -o pid=,args= -u "$YO" | awk -v a="$ANCLA" 'index($2,a)>0 {print $1}'
}

listar() {
    ps -o etimes=,args= -u "$YO" | awk -v a="$ANCLA" 'index($2,a)>0 {
        linea = $0
        sub(/^ *[0-9]+[ \t]+/, "", linea)
        printf "  %6ss  %s\n", $1, substr(linea, 1, 100)
    }'
}

estan_todas() {
    for f in $(printf '%s' "$FIRMAS" | tr '|' '\n' | tr ' ' '\001'); do
        f=$(printf '%s' "$f" | tr '\001' ' ')
        ps -o args= -u "$YO" | grep -F "$ANCLA" | grep -qF -- "$f" || return 1
    done
    return 0
}

echo "--- antes ---"
listar

# ---------- La forma correcta primero, SI el sistema la permite ----------
# "aca no hay sudo" es un dato sobre OTRO sistema, y esos envejecen sin avisar. Se pregunta.
if sudo -n systemctl restart $UNIDADES 2>/dev/null; then
    echo "REINICIO: via systemctl (habia sudo sin clave)."
else
    echo "REINICIO: via senal -- sudo no esta disponible en esta cuenta."
    echo "  (los procesos son nuestros: mismo uid. Restart=always los vuelve a levantar.)"
    P=$(pids)
    if [ -z "$P" ]; then
        echo "  AVISO: no habia ningun proceso del proyecto corriendo." >&2
    else
        echo "  senalados: $(echo "$P" | wc -w | tr -d ' ') proceso(s) del proyecto"
        kill -TERM $P 2>/dev/null || true
    fi
fi

# ---------- Esperar, EN DOS TIEMPOS ----------
# Primero que MUERAN los viejos, y recien despues que vuelvan. Las dos esperas hacen falta y
# saltarse la primera produce un verde falso, medido hoy:
#
#   `langgraph dev` NO muere al instante con SIGTERM -tardo unos 20 s-. La version anterior
#   preguntaba "estan todas las firmas?" de inmediato, los procesos VIEJOS seguian vivos, la
#   respuesta era SI, y el script daba por terminado un reinicio que recien empezaba. Despues la
#   verificacion por PID encontraba a langgraph con el MISMO pid y lo reportaba como fallo.
#
# No se cuenta procesos ni se usa un umbral de edad: se espera a que los PID SENALADOS -los de
# antes, que tenemos en la mano- desaparezcan. Eso no depende de cuantos sean ni de cuanto tarden.
VIEJOS="${P:-}"
i=0
while [ "$i" -lt 90 ]; do
    quedan=0
    for pid in $VIEJOS; do
        kill -0 "$pid" 2>/dev/null && quedan=1
    done
    [ "$quedan" -eq 0 ] && break
    i=$((i + 1))
    sleep 1
done
[ "$quedan" = "1" ] && echo "  AVISO: tras ${i}s siguen vivos procesos senalados." >&2

# Y ahora si, que vuelvan. `uv run` tarda bastante mas que el RestartSec=3: 8 segundos NO
# alcanzan -la primera comprobacion de hoy salio vacia y parecio un fallo-, y `configurar_fichas`
# tarda unos 10 s mas que el resto.
j=0
while [ "$j" -lt 90 ]; do
    estan_todas && break
    j=$((j + 1))
    sleep 1
done
sleep 1
i=$((i + j))

echo "--- despues (espere ${i}s) ---"
listar
estan_todas || { echo "FALTAN servicios por volver despues de ${i}s." >&2; exit 1; }
