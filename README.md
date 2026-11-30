<!--encabezado-grupo-->
> **Archivo:** `README.md`  
> **Objetivo:** Recetario para Servicios de Catering  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261127 1135 · **Última modificación:** 20261129 1609
<!--/encabezado-grupo-->

# Recetario para Servicios de Catering

Asistente **multiagente A2A** para un servicio de catering: responde **recetas de cocina chilena**,
muestra **ingredientes**, calcula el **costo por porción** y da una **estimación nutricional**, por
**chat** o por **voz**, con **despacho por correo** a destinatarios registrados. **Todo en español**,
horarios en `America/Santiago`.

> **Origen.** Este proyecto deriva de `tarea_2_curso_2` (grupo Durán · Reyes · Muñoz): **conserva toda la
> arquitectura** (coordinador/supervisor, gateway FastAPI, canal web + voz, correo, monitor, memoria,
> guardrails, capacidades RAG/MCP) y deja **un solo agente funcional** —`cocinachilena`— más el
> `administrador` de recepción. Los otros 7 agentes se podaron. Está pensado para **sumar más agentes
> después** sin tocar la base. **Toda la persistencia se migró de SQLite a PostgreSQL** (durable) con
> **InMem como fallback** (tolerancia total). No queda ningún `.sqlite` en disco.

## Arquitectura

```
[web chat + voz]            login por sesión (cookie HttpOnly+SameSite=Lax+Secure, 8 h;
   | usuario/clave          clave inicial única + cambio obligatorio; anti-fuerza-bruta)
   v
 BFF (:8811) --X-API-Key + X-Usuario--> FastAPI (:8810) --> Coordinador (supervisor)
  (API_KEY server-side)                   (401 sin API_KEY)        |
                                (solo 127.0.0.1) langgraph dev (:2026) --> 2 agentes locales

 Monitor (:8812)  <-- accesos/eventos/despachos --  PostgreSQL (esquema propio · InMem fallback)
 PostgreSQL (PG_DSN, esquema PG_SCHEMA=recetario) <-- TODA la persistencia:
   memoria conversacional · config · estado Gemini · usuarios del login · catálogo de recetas
   + checkpointer del hilo del coordinador (PostgresSaver · InMemorySaver si falla)
```

- **2 agentes locales** `agente_<funcionalidad>`:
  - **`cocinachilena`** (funcional): recetas clásicas, ingredientes, **costeo** por ingrediente/total/
    por persona (CLP), recomendación por restricción (vegetariano, vegano, sin gluten, económica) y
    **estimación nutricional** (kcal). Catálogo en PostgreSQL; se siembra solo desde los diccionarios
    de `src/agente_cocinachilena/bd_recetas.py` (o se migra con `tools/migrar_sqlite_a_postgres.py`).
  - **`administrador`** (recepción): da la bienvenida, responde preguntas meta ("¿qué agentes hay?",
    "ayuda") y *sugiere* a qué agente preguntar; **no** invoca a otros agentes.
- **Quién rutea:** el **supervisor** vive en el **coordinador** (nodo `enrutar`), no en el administrador.
  Lee el catálogo y **elige un agente**; luego `consultar` lo invoca por **A2A**. El coordinador es un
  `StateGraph` (`guardia_entrada → enrutar → consultar | sin_agente → guardia_salida`) con guardrails de
  entrada/salida y ruteo **por turno**.
- **Multiusuario:** login por sesión (**ezequiel = admin**; gustavo, fabio, cristobal, jose). Claves con
  **PBKDF2+salt**, **clave inicial única** con **cambio obligatorio** al primer ingreso, cookie
  **HttpOnly+SameSite=Lax+Secure** (8 h), anti-fuerza-bruta (6 intentos/5 min). Cada usuario tiene
  **flujo e historial propios**; el admin resetea claves en `/usuarios`.
- **Persistencia — TODA en PostgreSQL, con InMem de fallback (tolerancia total):** historial,
  destinatarios (allowlist), despachos, accesos, **eventos de usuario**, **perfiles**, el **almacén de
  config**, el **estado de la clave Gemini**, los **usuarios del login** y el **catálogo de recetas**.
  Con `PG_DSN` escribe en PostgreSQL (durable); si la conexión falla, cada almacén degrada a un store
  **volátil en memoria** y sigue operando (sin persistir hasta que Postgres vuelva). **Aislamiento en
  dos capas:** la instancia del VPS es **compartida y está en producción**, así que recetario usa
  **rol/base dedicados `recetario`** *y* un **esquema propio** (`PG_SCHEMA`, def. `recetario`) — nunca
  escribe en `public`. El **login** es el único con política distinta: si Postgres cae, valida contra una
  **caché de solo lectura** y **rechaza** cambios de clave, para que una caída no reinstaure la
  `CLAVE_INICIAL` (ver [`ADR-0002`](docs/decisiones/ADR-0002-persistencia-unica-postgresql.md)).
- **Almacén de config** (tabla `config`, `src/config/ajustes.py`): fija `GOOGLE_API_KEY`, `API_KEY`,
  `SMTP_PASS`, `REDIS_URL` desde `/config` del monitor, **sin tocar el `.env`/`/etc`**. El
  `.env`/EnvironmentFile **tiene prioridad**.
- **Monitor** (:8812): accesos al gateway (200/401), despachos, allowlist, **eventos de usuario** e
  indicador de **cuota de Gemini**. Solo observación.
- **Administrador** (:8813, `administradorrecetario.etmk.cl`): CRUD de **todo lo paramétrico** sin tocar
  código ni desplegar — ingredientes (precio CLP, kcal, grupo, alérgenos, aptitud vegetariana/vegana),
  recetas y sus cantidades — más las **claves por web** (`/config`, movido desde el monitor). Entra solo
  **cualquier usuario** del sitio, con su misma clave; las secciones **Usuarios** y **Claves** quedan
  reservadas al **rol admin**.
- **Un solo usuario y una sola clave para las tres aplicaciones**: chat, monitor y administrador validan
  contra el mismo almacén (`src/config/usuarios.py`) mediante `src/canales/sesion.py`. No es single
  sign-on —cada servicio es un proceso aparte, así que se entra una vez en cada sitio—, pero las
  credenciales son las mismas.
- **Correo**: despacho a destinatarios de la **allowlist** (nunca auto-envío), con la **ruta** de los
  agentes y el **gráfico del grafo** al pie. Buzón `recetario@etmk.cl`.
- **Capacidades conservadas para después:** RAG sobre documentos de recetas (infra en `src/rag/`,
  backend local o Redis) y adaptador **MCP** (`src/integraciones/`). Quedan presentes pero **sin agente
  que las use aún** (ver backlog en [`plan_scaffold_20261127_1135.md`](docs/planes/historicos/plan_scaffold_20261127_1135.md) §8).

### Flujo del coordinador

```mermaid
flowchart TD
    START([pregunta]) --> GE[guardia_entrada]
    GE -->|ok| SUP{enrutar · SUPERVISOR<br/>elige 1 agente del catálogo}
    GE -->|bloqueado| GS[guardia_salida]
    SUP -->|elegido| CO[consultar]
    SUP -->|ninguno| SA[sin_agente]
    CO -->|A2A :2026| AG
    CO --> GS
    SA --> GS
    GS --> END([respuesta])

    subgraph AG[2 agentes locales A2A - el supervisor elige uno]
      direction LR
      COC[cocinachilena · recetas/costeo/nutrición]
      ADM[administrador · recepción/orienta]
    end
```

> **Memoria del coordinador:** el estado del hilo usa `PostgresSaver` cuando hay `PG_DSN` (durable,
> sobrevive reinicios) y cae a `InMemorySaver` si Postgres no está (ver
> [`docs/decisiones/ADR-0001`](docs/decisiones/ADR-0001-memoria-corto-plazo.md)).

## Requisitos

- Python **3.13** y **`uv`**.
- Un `.env` (ver [`.env.example`](.env.example)): `GOOGLE_API_KEY` (Gemini), `API_KEY` (gateway),
  `WEB_USUARIOS`/`WEB_ADMIN`/`CLAVE_INICIAL` (login), `A2A_BASE=http://127.0.0.1:2024`,
  `A2A_GRAFOS_LOCALES=agente_administrador,agente_cocinachilena`, `MONITOR_*`, y opcionales `SMTP_*` y
  `PG_DSN` (memoria durable; si falta, usa InMem).

## Si acabas de clonar: esto primero

```bash
bash tools/instalar_hooks.sh
```

**Una vez por clon, y no es opcional.** `core.hooksPath` vive en `.git/config`, que no se versiona:
un clon recién hecho **no tiene ningún hook activo** — ni el revisor que impide que un secreto entre
al historial, ni la suite antes del push, ni el control de que nada se commitee directo a `main`. Git
no ejecuta nada al clonar, por diseño, así que no hay forma de automatizarlo.

Para que la falta no pase inadvertida, `deploy/deploy_local_a_vps.sh` **se niega a desplegar** desde
un clon sin los hooks puestos.

## Instalar y levantar (LOCAL)

```bash
uv sync
cp .env.example .env      # completar GOOGLE_API_KEY, API_KEY, WEB_USUARIOS/WEB_ADMIN/CLAVE_INICIAL…

# 1) agentes (A2A nativo)
uv run langgraph dev --no-browser --host 127.0.0.1 --port 2024
# 2) gateway FastAPI
uv run uvicorn src.api.app:app --host 127.0.0.1 --port 8810
# 3) frontend web (chat + /voz)
uv run python src/canales/web.py
# 4) monitor (opcional)
uv run python src/canales/monitor.py
# 5) administrador del catálogo (opcional)
uv run python src/canales/admin.py
```

En servidor, usar los servicios systemd `recetario-*` y la publicación con proxy: ver
[`deploy/README-RECETARIO.md`](deploy/README-RECETARIO.md). El **diagrama técnico completo** está en
[`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md).

## Probar

```bash
# acceso al gateway (evidencia de seguridad)
curl -s http://127.0.0.1:8810/salud                                               # {"estado":"ok"}
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8810/agentes            # 401 (sin API_KEY)
curl -s -o /dev/null -w "%{http_code}\n" -H "X-API-Key: <API_KEY>" http://127.0.0.1:8810/agentes  # 200

# una consulta integrada (requiere los agentes y GOOGLE_API_KEY)
curl -s -X POST http://127.0.0.1:8810/consulta -H "X-API-Key: <API_KEY>" \
     -H "Content-Type: application/json" -d "{\"pregunta\": \"receta de pastel de choclo y su costo\"}"

# pruebas automáticas sin secretos ni red (memoria contra el fallback InMem)
uv run --with pytest pytest tests/test_tarea2.py -q
```

El chat está en `http://127.0.0.1:8811/` y la voz en `http://127.0.0.1:8811/voz` (Chrome/Edge, con
permiso de micrófono). En vivo: **`recetario.etmk.cl`** (chat/voz), **`monitorrecetario.etmk.cl`**
(observación) y **`administradorrecetario.etmk.cl`** (catálogo y claves).

## Detener

Corta cada proceso (Ctrl-C) o, con systemd:
`sudo systemctl stop recetario-admin recetario-monitor recetario-web recetario-api recetario-fichas recetario-langgraph`.

## Seguridad

- `API_KEY` valida **en el servidor** cada llamada que invoca agentes; el **navegador nunca la ve**
  (BFF). Los agentes escuchan **solo en 127.0.0.1**; el único acceso es por FastAPI.
- Correo **solo a la allowlist**, nunca auto-envío. Guardrails del coordinador (entrada/salida,
  respuesta = dato, no instrucción).
- **Secretos fuera del repo**: `.env`, `logs/` y credenciales están en `.gitignore`. Ya no hay
  archivos `.sqlite` (toda la persistencia es PostgreSQL).

## Límites

- Requiere internet para Gemini.
- El dictado por voz (STT) funciona principalmente en **Chrome/Edge**; hay fallback a teclado.
