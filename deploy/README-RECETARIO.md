<!--encabezado-grupo-->
> **Archivo:** `deploy/README-RECETARIO.md`  
> **Objetivo:** Despliegue — Recetario para Servicios de Catering (web6)  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261127 1302 · **Última modificación:** 20261129 1609
<!--/encabezado-grupo-->

# Despliegue — Recetario para Servicios de Catering (web6)

App publicada **directo en la VPS**, en el home del Shell-User `etmkuseretmk2` (sistema `web6`,
grupo `client1`): `/var/www/clients/client1/web6/home/etmkuseretmk2/recetario`. **Aislada** de los
demás proyectos del servidor (servicios `recetario-*`, puertos propios, su propio EnvironmentFile y su
propio rol/base de PostgreSQL). Este proyecto **deriva de `tarea_2_curso_2`**: conserva la arquitectura
y deja **solo 2 agentes**.

## Servicios y puertos (todo en 127.0.0.1)

| Servicio | Puerto | Rol |
|---|---|---|
| `recetario-langgraph` | 2026 | `langgraph dev` con los **2** agentes locales (A2A nativo: `cocinachilena` + `administrador`). Base de todo. |
| `recetario-fichas` | — | Vigilante: re-aplica las fichas (agent cards) cuando langgraph las borra. |
| `recetario-api` | 8810 | Gateway **FastAPI** protegido por **API_KEY**. Único acceso a los agentes. |
| `recetario-web` | 8811 | Frontend **BFF** (chat + voz integrada, login por sesión); añade API_KEY + X-Usuario server-side. |
| `recetario-monitor` | 8812 | Backoffice de observación: accesos (200/401), despachos, allowlist, eventos de usuario y cuota Gemini. |
| `recetario-admin` | 8813 | Administración: CRUD del catálogo paramétrico y claves por web (`/config`). Solo rol admin. |

## Requisitos previos

- **`/etc/recetario.env`** con los secretos (ver `deploy/recetario.env.example`): `GOOGLE_API_KEY`,
  `API_KEY`, `WEB_USUARIOS`/`WEB_ADMIN`/`CLAVE_INICIAL` (login del sitio), `A2A_BASE=http://127.0.0.1:2026`,
  `A2A_GRAFOS_LOCALES=agente_administrador,agente_cocinachilena`, `MONITOR_*`, y (para correo) `SMTP_*`.
  Sin `GOOGLE_API_KEY` los agentes no responden. Alternativa sin editar `/etc`: fijar `GOOGLE_API_KEY`,
  `API_KEY`, `SMTP_PASS` (y, a futuro, `REDIS_URL`) por el **almacén de config** (`/config` del monitor,
  o `deploy/set_redis_url.sh` para la `REDIS_URL`).
- **Persistencia — TODA en PostgreSQL (durable) + InMem de fallback (tolerancia total):**
  `PG_DSN=postgresql://recetario:***@localhost:5432/recetario`. Con él van a PostgreSQL la **memoria
  conversacional** (`src/memoria/bd.py`), el **almacén de config** y el **estado de la clave Gemini**
  (`src/config/`), los **usuarios del login** y el **catálogo de recetas**, y el coordinador usa
  `PostgresSaver` (el estado del hilo sobrevive reinicios). Si la conexión falla, cada almacén degrada a
  **memoria volátil (InMem)** sin romperse. **Sin `PG_DSN` el sitio funciona pero no persiste nada**:
  los usuarios se siembran en memoria y se pierden al reiniciar. PostgreSQL es un servicio
  **COMPARTIDO** del VPS; recetario usa un **rol/base dedicados `recetario`** (aislados, **no** instala ni
  toca la instancia de otros proyectos). Crear rol/base y rotar la clave en el VPS:
  ```bash
  sudo -u postgres psql -c "CREATE ROLE recetario LOGIN PASSWORD 'rotar';"
  sudo -u postgres psql -c "CREATE DATABASE recetario OWNER recetario;"
  # luego rotar la clave a una aleatoria y escribir PG_DSN en /etc/recetario.env (sin pasarla por el chat)
  ```
  Tras dejar `PG_DSN`, `sudo systemctl restart recetario-api`; el log muestra `[coordinador] checkpointer:
  postgres` en la primera `/consulta`. Ver [`../docs/decisiones/ADR-0001-memoria-corto-plazo.md`](../docs/decisiones/ADR-0001-memoria-corto-plazo.md).
  > **No queda ningún SQLite en disco.** `config.sqlite`, `usuarios.sqlite` y `data/recetas_cl.sqlite`
  > se retiraron: son tablas de PostgreSQL. El catálogo de recetas se siembra solo desde los
  > diccionarios de `src/agente_cocinachilena/bd_recetas.py`.
- **Opcionales — capacidades conservadas para DESPUÉS (van en `/etc/recetario.env` COMENTADAS, nunca en el
  repo ni en el chat; se activan al incorporar servicios de catering):**
  - **RAG sobre documentos** (`src/rag/`): `RAG_BACKEND` (local o `redis`), `REDIS_URL`, `REDIS_INDEX`
    (def. `recetario_rag`). Hoy **sin agente que lo use**.
  - **MCP** (`src/integraciones/mcp_langchain.py`): `MCP_SERVER`, `MCP_BEARER_TOKEN_ENV_VAR` (token de
    pago). Hoy **sin agente que lo use**.
- **Swap** recomendado antes de dejar todo corriendo (la RAM está ajustada). Revisar también `clamd`.

## Instalación (como `administrator`, con sudo)

```bash
# 1) EnvironmentFile con los secretos (NO versionado)
sudo cp deploy/recetario.env.example /etc/recetario.env
sudo nano /etc/recetario.env           # completar valores reales
sudo chown root:client1 /etc/recetario.env && sudo chmod 640 /etc/recetario.env   # grupo client1: web6 lo lee

# 2) Instalar los units
sudo cp deploy/systemd/recetario-*.service /etc/systemd/system/
sudo systemctl daemon-reload

# 3) Habilitar y arrancar EN ORDEN
sudo systemctl enable --now recetario-langgraph
sudo systemctl enable --now recetario-fichas
sudo systemctl enable --now recetario-api
sudo systemctl enable --now recetario-web
sudo systemctl enable --now recetario-monitor
sudo systemctl enable --now recetario-admin

# 4) Verificar
curl -s http://127.0.0.1:8810/salud                       # {"estado":"ok"}
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8810/agentes            # 401 (sin API_KEY)
curl -s -o /dev/null -w "%{http_code}\n" -H "X-API-Key: <API_KEY>" http://127.0.0.1:8810/agentes  # 200
systemctl status recetario-langgraph recetario-api recetario-web --no-pager
```

> `recetario-langgraph` tarda en responder al primer arranque (descarga/arranque). `recetario-fichas` y
> `recetario-api` esperan a `:2026/ok` por su orden de dependencias.

## Publicación con proxy (ISPConfig) — SIN tocar DNS

Los subdominios `*.etmk.cl` ya resuelven (wildcard). Por **cada** subdominio:

1. **Website** en ISPConfig para `recetario.etmk.cl`, `monitorrecetario.etmk.cl` y
   `administradorrecetario.etmk.cl`.
2. **Redirect** tipo **proxy**: el sitio a `http://127.0.0.1:8811/`, el monitor a
   `http://127.0.0.1:8812/` y el administrador a `http://127.0.0.1:8813/`.
3. **SSL + Let's Encrypt** en ese website.
4. **Force-HTTPS ANTES del proxy** — en *Options → Apache Directives*, antes de la regla de proxy:
   ```apache
   RewriteEngine On
   RewriteCond %{HTTPS} off
   RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [R=301,L]
   # HSTS: forzar HTTPS en el navegador por 1 año.
   Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"
   ```
   (así `http://` nunca llega en claro al backend; la cookie de sesión y la API_KEY viajan cifradas).
   Las demás cabeceras de seguridad (`X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`) ya las
   pone el BFF en `src/canales/web.py`; **HSTS** es lo único que debe ir aquí, en el proxy (requiere el
   módulo `headers` de Apache, habitualmente activo en ISPConfig).

El **login del sitio** es **por sesión** (no Basic Auth): usuarios (`ezequiel=admin`, `gustavo`, `fabio`,
`cristobal`, `jose`) con clave propia (hash PBKDF2+salt), `CLAVE_INICIAL` única con cambio obligatorio y
cookie `Secure`. El **monitor** usa `MONITOR_USER`/`MONITOR_PASS`. Los agentes (`:2026`) y el gateway
(`:8810`) **no** se publican: solo 127.0.0.1.

## Red / hardening (egress permitido)

Para que un endurecimiento futuro **no rompa** el sistema, estos son los accesos que necesita.

**Entrante (inbound):** solo **80/443** públicos (proxy ISPConfig → fuerza HTTPS). Los servicios
(`:2026`, `:8810`, `:8811`, `:8812`) escuchan **solo en 127.0.0.1**; no deben exponerse.

**Saliente (egress) — destinos HTTPS (443) que el sistema DEBE poder alcanzar:**

| Servicio | Host(s) | Usado por |
|---|---|---|
| Gemini (LLM + embeddings) | `generativelanguage.googleapis.com` | supervisor y agentes |

- **PostgreSQL:** servicio **local** del VPS (`localhost:5432`), no requiere egress externo.
- **Correo (SMTP):** `SMTP_HOST=localhost:587` → es **local** (Postfix de la máquina), no requiere egress externo.
- **DNS saliente** debe estar permitido para resolver esos hosts.
- Al activar el **RAG con Redis** (futuro), habrá que allowlistear el host:puerto del `REDIS_URL`
  (puerto no estándar); un bloqueo se nota como *timeout/conexión rechazada*.

## Despliegue de código y reinicio

```bash
# desde el repo LOCAL
bash deploy/deploy_local_a_vps.sh      # rsync del código (sin secretos, BD ni bitácora)
# luego, en la VPS (con sudo):
sudo systemctl restart recetario-web recetario-api recetario-monitor recetario-langgraph recetario-fichas
```

## Detener / reiniciar

```bash
sudo systemctl restart recetario-api
sudo systemctl stop recetario-admin recetario-monitor recetario-web recetario-api recetario-fichas recetario-langgraph   # orden inverso
```
