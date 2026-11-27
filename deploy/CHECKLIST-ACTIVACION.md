<!--encabezado-grupo-->
> **Archivo:** `deploy/CHECKLIST-ACTIVACION.md`  
> **Objetivo:** Checklist para activar el Recetario en la VPS (secretos + servicios + publicación)  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
<!--/encabezado-grupo-->

# Checklist de activación — Recetario para Servicios de Catering (web6)

## 0. Antes de empezar (recomendado)
- [ ] **Swap** (la RAM está ajustada): crear 2 GB y activarlo.
  ```bash
  sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
  sudo mkswap /swapfile && sudo swapon /swapfile
  echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab
  free -h
  ```
- [ ] (Opcional) revisar `clamd` (≈966 MB) si la RAM queda corta.

## 1. Memoria PostgreSQL — rol/base dedicados `recetario`
- [ ] PostgreSQL es un servicio **COMPARTIDO** del VPS; crear **rol/base dedicados** (aislados, sin tocar
  la instancia de otros proyectos) y rotar la clave:
  ```bash
  sudo -u postgres psql -c "CREATE ROLE recetario LOGIN PASSWORD 'rotar';"
  sudo -u postgres psql -c "CREATE DATABASE recetario OWNER recetario;"
  # rotar la clave a una aleatoria y anotarla para el PG_DSN (sin pasarla por el chat)
  ```
- [ ] Dejar `PG_DSN=postgresql://recetario:***@localhost:5432/recetario` en `/etc/recetario.env`. Con él,
  memoria y checkpointer son durables; sin él (o si Postgres falla) caen a **InMem** (tolerancia total).

## 2. Secretos — `/etc/recetario.env`
- [ ] Editar el borrador y **pegar** `GOOGLE_API_KEY` y `SMTP_PASS` (las demás ya vienen generadas):
  ```bash
  nano ~/recetario.env.borrador      # (como etmkuseretmk2)
  ```
- [ ] Instalarlo en /etc (como administrator):
  ```bash
  sudo cp /var/www/clients/client1/web6/home/etmkuseretmk2/recetario.env.borrador /etc/recetario.env
  sudo chown root:client1 /etc/recetario.env && sudo chmod 640 /etc/recetario.env   # grupo client1: web6 lo lee
  ```
- [ ] Verificar `A2A_BASE=http://127.0.0.1:2026` y `A2A_GRAFOS_LOCALES=agente_administrador,agente_cocinachilena`.
- [ ] (Opcional, FUTURO) **RAG/MCP**: `RAG_BACKEND`/`REDIS_URL`/`REDIS_INDEX` (def. `recetario_rag`) y
  `MCP_*` quedan **comentadas** hasta que se incorporen servicios de catering (hoy sin agente que los use).

## 3. Servicios systemd
- [ ] Instalar y recargar:
  ```bash
  cd /var/www/clients/client1/web6/home/etmkuseretmk2/recetario
  sudo cp deploy/systemd/recetario-*.service /etc/systemd/system/
  sudo systemctl daemon-reload
  ```
- [ ] Habilitar y arrancar **en orden**:
  ```bash
  sudo systemctl enable --now recetario-langgraph
  sudo systemctl enable --now recetario-fichas
  sudo systemctl enable --now recetario-api
  sudo systemctl enable --now recetario-web
  sudo systemctl enable --now recetario-monitor
  ```
- [ ] Ver estado: `systemctl status recetario-* --no-pager`

## 4. Verificación local (en la VPS)
- [ ] Gateway salud / acceso:
  ```bash
  curl -s http://127.0.0.1:8810/salud
  curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8810/agentes            # 401
  API_KEY=$(sudo grep '^API_KEY=' /etc/recetario.env | cut -d= -f2)
  curl -s -o /dev/null -w "%{http_code}\n" -H "X-API-Key: $API_KEY" http://127.0.0.1:8810/agentes  # 200
  ```
- [ ] Consulta integrada (requiere GOOGLE_API_KEY y los agentes):
  ```bash
  curl -s -X POST http://127.0.0.1:8810/consulta -H "X-API-Key: $API_KEY" \
       -H "Content-Type: application/json" -d '{"pregunta":"receta de pastel de choclo y su costo"}'
  ```
- [ ] (Si hay `PG_DSN`) confirmar en el log `[coordinador] checkpointer: postgres` en la primera `/consulta`.

## 5. Publicación (ISPConfig, con proxy, SIN DNS)
- [ ] Website `recetario.etmk.cl` → Redirect **proxy** a `http://127.0.0.1:8811/`.
- [ ] Website `monitorrecetario.etmk.cl` → Redirect **proxy** a `http://127.0.0.1:8812/`.
- [ ] SSL + Let's Encrypt en cada uno.
- [ ] **Force-HTTPS + HSTS antes del proxy** (Options → Apache Directives):
  ```apache
  RewriteEngine On
  RewriteCond %{HTTPS} off
  RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [R=301,L]
  Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"
  ```

## 6. Prueba end-to-end (evidencias de rúbrica)
- [ ] Chat de texto en `https://recetario.etmk.cl/` (login de usuario).
- [ ] Voz en `https://recetario.etmk.cl/voz` (Chrome/Edge, permiso de micrófono) → audio/video.
- [ ] Correo: registrar un destinatario y disparar un envío → captura del correo recibido (con ruta + grafo).
- [ ] Monitor en `https://monitorrecetario.etmk.cl/` (login MONITOR_USER/MONITOR_PASS): accesos 200/401.
- [ ] Capturar acceso **permitido (200)** y **rechazado (401)** sin exponer la API_KEY.

## 7. Detener / reiniciar
```bash
sudo systemctl restart recetario-api
sudo systemctl stop recetario-monitor recetario-web recetario-api recetario-fichas recetario-langgraph
```
