<!--encabezado-grupo-->
> **Archivo:** `deploy/CHECKLIST-ACTIVACION.md`  
> **Objetivo:** Checklist para activar el Recetario en la VPS (secretos + servicios + publicación)  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
<!--/encabezado-grupo-->

# Checklist de activación — Recetario para Servicios de Catering (web6)

> **ACTIVADO el 2026-11-29.** Los 5 servicios `recetario-*` corren, los dos sitios están publicados con
> SSL + HSTS y la persistencia vive en PostgreSQL (base y esquema `recetario`, `public` vacío). El swap
> de 2 GB ya existía. El buzón `recetario@etmk.cl` quedó creado y verificado (envía y recibe).
> Queda pendiente: las evidencias de rúbrica de §6.

## 0. Antes de empezar (recomendado)
- [x] **Swap** (la RAM está ajustada): crear 2 GB y activarlo.
  ```bash
  sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
  sudo mkswap /swapfile && sudo swapon /swapfile
  echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab
  free -h
  ```
- [ ] (Opcional) revisar `clamd` (≈966 MB) si la RAM queda corta.

## 1. Memoria PostgreSQL — rol/base dedicados `recetario`
- [x] PostgreSQL es un servicio **COMPARTIDO** del VPS; crear **rol/base dedicados** (aislados, sin tocar
  la instancia de otros proyectos) y rotar la clave:
  ```bash
  sudo -u postgres psql -c "CREATE ROLE recetario LOGIN PASSWORD 'rotar';"
  sudo -u postgres psql -c "CREATE DATABASE recetario OWNER recetario;"
  # rotar la clave a una aleatoria y anotarla para el PG_DSN (sin pasarla por el chat)
  ```
- [x] Dejar `PG_DSN=postgresql://recetario:***@localhost:5432/recetario` en `/etc/recetario.env`. Con él,
  memoria y checkpointer son durables; sin él (o si Postgres falla) caen a **InMem** (tolerancia total).

## 2. Secretos — `/etc/recetario.env`
- [x] **Hecho de otra forma:** el borrador se generó **desde `/etc/t2c2.env`** (hereda `GOOGLE_API_KEY`,
  `WEB_USUARIOS`/`WEB_ADMIN`/`CLAVE_INICIAL`, `MONITOR_*` y `SMTP_*`) y se sobreescribieron `API_KEY`,
  `PG_DSN`, `PG_SCHEMA`, `A2A_BASE` y los puertos. Si se repite a mano:
  ```bash
  nano ~/recetario.env.borrador      # (como etmkuseretmk2)
  ```
- [ ] Instalarlo en /etc (como administrator):
  ```bash
  sudo cp /var/www/clients/client1/web6/home/etmkuseretmk2/recetario.env.borrador /etc/recetario.env
  sudo chown root:client1 /etc/recetario.env && sudo chmod 640 /etc/recetario.env   # grupo client1: web6 lo lee
  ```
- [x] Verificar `A2A_BASE=http://127.0.0.1:2026` y `A2A_GRAFOS_LOCALES=agente_administrador,agente_cocinachilena`.
- [ ] (Opcional, FUTURO) **RAG/MCP**: `RAG_BACKEND`/`REDIS_URL`/`REDIS_INDEX` (def. `recetario_rag`) y
  `MCP_*` quedan **comentadas** hasta que se incorporen servicios de catering (hoy sin agente que los use).

## 3. Servicios systemd
- [x] Instalar y recargar:
  ```bash
  cd /var/www/clients/client1/web6/home/etmkuseretmk2/recetario
  sudo cp deploy/systemd/recetario-*.service /etc/systemd/system/
  sudo systemctl daemon-reload
  ```
- [x] Habilitar y arrancar **en orden**:
  ```bash
  sudo systemctl enable --now recetario-langgraph
  sudo systemctl enable --now recetario-fichas
  sudo systemctl enable --now recetario-api
  sudo systemctl enable --now recetario-web
  sudo systemctl enable --now recetario-monitor
  ```
- [x] Ver estado: `systemctl status recetario-* --no-pager`

## 4. Verificación local (en la VPS)
- [x] Gateway salud / acceso:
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
- [x] Confirmado por el resultado, que es mejor evidencia que el log: tras la primera `/consulta` las
  tablas `checkpoint_*` aparecen **dentro del esquema `recetario`** y `public` sigue con 0 tablas.
- [x] **Migración de la data histórica** (paso nuevo, antes del primer arranque de `recetario-web`):
  ```bash
  cd ~/recetario && set -a && . /etc/recetario.env && set +a
  .venv/bin/python tools/migrar_sqlite_a_postgres.py --desde ~/tarea_2_curso_2            # dry-run
  .venv/bin/python tools/migrar_sqlite_a_postgres.py --desde ~/tarea_2_curso_2 --aplicar
  ```
  Resultado: 6 usuarios (con su clave real), config 1, estado 1, catálogo 20/37/106.

## 5. Publicación (ISPConfig, con proxy, SIN DNS)
- [x] Website `recetario.etmk.cl` → Redirect **proxy** a `http://127.0.0.1:8811/`.
- [x] Website `monitorrecetario.etmk.cl` → Redirect **proxy** a `http://127.0.0.1:8812/`.
- [x] SSL + Let's Encrypt en cada uno.
- [x] **Force-HTTPS + HSTS antes del proxy** (Options → Apache Directives):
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

**Para el día a día, desde tu máquina y sin sudo:** `bash tools/reiniciar_servicios.sh` — reinicia las seis y verifica que volvieron. Lo de abajo es para la activación inicial, que la hace alguien **con root en el servidor**; la cuenta de SSH del proyecto **no tiene sudo** (comparte UID con `web6`, el usuario de sitio de ISPConfig).

```bash
sudo systemctl restart recetario-api
sudo systemctl stop recetario-monitor recetario-web recetario-api recetario-fichas recetario-langgraph
```
