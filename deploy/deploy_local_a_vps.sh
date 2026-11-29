# --8<-- encabezado-grupo
# Archivo: deploy/deploy_local_a_vps.sh
# Objetivo: Desplegar el codigo LOCAL del repo a la VPS (web6), sin secretos ni bitacora.
# Proyecto: Recetario para Servicios de Catering (aislado de t2c2-*).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# --8<-- fin-encabezado-grupo
#!/usr/bin/env bash
# Despliega el codigo del repo local a la VPS (web6). NO sube secretos (.env ni credenciales/),
# BD ni la bitacora (prompts_ejecutados/, resultados/, evidencias/).
# Uso:  bash deploy/deploy_local_a_vps.sh
# Luego: reinicia en la VPS los servicios afectados (requiere sudo / administrator).
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
DEST="etmkuseretmk2@etmk.cl:recetario/"
rsync -az \
  --exclude ".git" --exclude ".venv" --exclude "logs" --exclude "__pycache__" --exclude "*.pyc" \
  --exclude "*.sqlite" --exclude ".env" --exclude ".env.local" --exclude ".DS_Store" \
  --exclude "prompts_ejecutados" --exclude "resultados" --exclude "evidencias" \
  --exclude "credenciales" \
  --exclude ".langgraph_api" --exclude ".pytest_cache" \
  -e "ssh -o BatchMode=yes" "$RAIZ/" "$DEST"
echo "OK · codigo desplegado a la VPS."
echo "Reinicia los servicios afectados, por ejemplo:"
echo "  sudo systemctl restart recetario-web recetario-api recetario-monitor recetario-langgraph recetario-fichas"
