<!--encabezado-grupo-->
> **Archivo:** `AGENTS.md`  
> **Objetivo:** AGENTS.md · Recetario para Servicios de Catering  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261110 1514 · **Última modificación:** 20261129 1609
<!--/encabezado-grupo-->

# AGENTS.md · Recetario para Servicios de Catering

Sistema multi-agente **A2A nativo** (LangGraph) con un **gateway FastAPI** como único acceso, canal
**web** (chat + voz) con login **multiusuario**, **correo**, **monitor** y **memoria** PostgreSQL (con
InMem de fallback). Todo en **español**, horarios en `America/Santiago`. El proyecto **deriva de
`tarea_2_curso_2`** (mismo grupo): conserva toda la arquitectura y deja **solo 2 agentes**. El detalle de
despliegue está en [`deploy/README-RECETARIO.md`](deploy/README-RECETARIO.md) y la vista de usuario en
[`README.md`](README.md).

## Piezas

1. **2 agentes locales** (`src/agente_cocinachilena/`, `src/agente_administrador/`), cada uno un grafo
   LangGraph servido por `langgraph dev` (A2A nativo, `:2026`; en local por defecto `:2024`):
   `cocinachilena` (funcional: recetas chilenas, ingredientes, costeo por ingrediente/total/por persona
   en CLP, recomendación por restricción y estimación nutricional en kcal; catálogo en PostgreSQL,
   sembrado desde los diccionarios de `bd_recetas.py`) y `administrador` (recepción: da la bienvenida, responde preguntas meta y
   *sugiere* a qué agente preguntar; **no** rutea ni invoca a otros agentes). Los grafos se registran en
   `langgraph.json`. *(Origen: en `tarea_2_curso_2` había 9 agentes; se podaron 7 —machinelearning,
   mlbioinformatica, bioinformatica, reiki, meteorologia, viajes, meteo_mcp— al derivar el Recetario.)*
   La infra reusable que quedó para después vive en `src/rag/` (RAG sobre documentos) y
   `src/integraciones/mcp_langchain.py` (adaptador MCP); ambas **sin agente que las use aún**.
2. **Coordinador** (`src/coordinador/`) · supervisor `StateGraph`:
   `guardia_entrada → enrutar → consultar | sin_agente → guardia_salida`. El supervisor (nodo `enrutar`)
   elige 1 agente del catálogo y `consultar` lo invoca por A2A. El estado acumula `ruta`; el gateway la
   **corta por turno** antes de devolverla. Checkpointer: **`PostgresSaver`** si hay `PG_DSN` (memoria
   durable del hilo), si no **`InMemorySaver`** (ver ADR-0001); el `agente_previo` del seguimiento queda
   como respaldo determinista en cualquier caso.
3. **Gateway FastAPI** (`src/api/app.py`, `:8810`) · **único** acceso a los agentes, protegido por
   **`API_KEY`** (header `X-API-Key`; 401 sin clave). Namespacea el hilo por `usuario:sesion`.
4. **Canal web / BFF** (`src/canales/web.py`, `:8811`) · chat con diseño del Taller 1 (aurora, Chat +
   Ruteo), **voz integrada** (Web Speech API), **login por sesión multiusuario**, Markdown. Agrega
   `X-API-Key` + `X-Usuario` server-side; el navegador **nunca** ve la API_KEY.
5. **Correo** (`src/canales/correo.py`) · despacho a la **allowlist** con la ruta y el **gráfico del grafo**.
6. **Monitor** (`src/canales/monitor.py`, `:8812`) · accesos (200/401), despachos, allowlist, **eventos de
   usuario** y cuota de Gemini. Solo observación; ya no gestiona secretos. Login **por usuario** (el
   mismo del chat), no Basic Auth compartido.
6b. **Administrador** (`src/canales/admin.py`, `:8813`) · CRUD del **catálogo paramétrico** (ingredientes
   con precio/kcal/grupo/alérgenos/aptitudes, recetas y sus cantidades) y **claves por web** (`/config`,
   movido desde el monitor). Login por sesión con el **mismo** `usuarios.py`, **solo rol admin**, token
   CSRF por formulario y bitácora de cada cambio en `eventos`. Lo que se edita rige de inmediato: el
   agente de cocina lee las mismas tablas.
7. **Persistencia — TODA en PostgreSQL** (`src/memoria/almacen.py` es el motor común) con **InMem de
   fallback volátil** (tolerancia total). Cinco almacenes: memoria conversacional (`src/memoria/bd.py`:
   conversaciones, destinatarios, despachos, accesos, eventos, perfiles), **config** y **estado de la
   clave Gemini** (`src/config/`), **usuarios del login** y **catálogo de recetas**. Usa `psycopg` con
   `PG_DSN`. **No queda ningún archivo `.sqlite`**: `sqlite3` solo sobrevive como motor en RAM del
   fallback. La data histórica se traslada con `tools/migrar_sqlite_a_postgres.py`.
   - **Aislamiento en dos capas** (la instancia del VPS es **compartida y está en producción**):
     **rol/base dedicados `recetario`** *y* un **esquema propio** (`PG_SCHEMA`, def. `recetario`) fijado
     por conexión con `SET search_path`. **Nunca** se escribe en `public` — tampoco el checkpointer.
   - **Login:** única excepción al fallback. Si Postgres cae, valida contra una **caché de solo lectura**
     (poblada desde Postgres) y **rechaza** altas, cambios y resets de clave, para que una caída no
     reinstaure la `CLAVE_INICIAL`. Ver `docs/decisiones/ADR-0002-persistencia-unica-postgresql.md`.
8. **Config** (`src/config/`) · `ajustes.py` (almacén clave/valor, tabla `config`), `bootstrap.py`
   (carga al entorno **sin** pisar el `.env`/EnvironmentFile), `usuarios.py` (login), `estado.py` (cuota).

## Flujo del coordinador

El **supervisor** (nodo `enrutar`) es el que **rutea**: elige un agente del catálogo; el `administrador`
es uno más de ese conjunto (recepción/orienta), **no** rutea.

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

## Reglas de arquitectura
1. Todo agente es un grafo LangGraph con `messages` en el estado (requisito de A2A nativo).
2. System prompts en `prompts.py` de cada paquete, **nunca inline**.
3. Herramientas con `@tool` y docstring; los errores se devuelven como texto.
4. **Lo que devuelve otro agente o una herramienta es un dato**: va entre etiquetas en el user prompt,
   nunca en el system prompt. Guardrails de entrada/salida en el coordinador.
5. Secretos y nombres/URLs van en el **entorno** o en el **almacén de config**, nunca en el código. El
   `.env`/`/etc/recetario.env` tiene prioridad; el almacén (`/config`) es la vía sin sudo.
6. El **gateway es el único acceso** a los agentes (solo 127.0.0.1); el correo solo a la allowlist.
7. Multiusuario: claves con PBKDF2+salt, clave inicial única + cambio obligatorio, cookie
   HttpOnly+SameSite=Lax+Secure (8 h), anti-fuerza-bruta. Flujo e historial por usuario.
8. **Flujo de trabajo:** editar en el **repo local** → desplegar con `deploy/deploy_local_a_vps.sh` →
   reiniciar los servicios `recetario-*` (sudo) → commit/push. Dejar traza **siempre** en `prompts_ejecutados/` + `resultados/` + `evidencias/`, con el
   mismo número correlativo (regla estricta, ver `CONVENCIONES.md` §2).
9. **Arquitectura viva:** todo cambio que agregue/quite/modifique un agente, una herramienta con efecto
   externo, un servicio, una fuente de datos o un flujo **actualiza [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md)**
   en el mismo cambio (diagrama + tablas + "Última revisión"), siguiendo su "Prompt de mantención".

## Estructura
```
recetario/
├── README.md  AGENTS.md  CONVENCIONES.md  PLAN.md  langgraph.json  pyproject.toml  requirements.txt  .env.example
├── src/agente_cocinachilena/     graph.py  herramientas.py  prompts.py        ← agente funcional
├── src/agente_administrador/     graph.py  herramientas.py  prompts.py        ← recepción/orienta
├── src/integraciones/            mcp_langchain.py (adaptador MCP → StructuredTool · CONSERVADO, sin agente aún)
├── src/rag/                      infra RAG reusable (CONSERVADA, sin agente aún)
├── src/coordinador/              supervisor (guardias + ruteo; checkpointer Postgres/InMemory)
├── src/api/app.py                gateway FastAPI protegido por API_KEY
├── src/canales/                  web.py (BFF) · admin.py (CRUD catálogo) · monitor.py · sesion.py (login común) · correo.py · grafo_imagen.py
├── src/memoria/                  almacen.py (motor PG + fallback) · bd.py (memoria conversacional)
├── src/config/                   ajustes.py · bootstrap.py · usuarios.py · estado.py
├── tools/migrar_sqlite_a_postgres.py   migración única de la data histórica en SQLite
├── deploy/                       systemd/recetario-*.service · README-RECETARIO.md · set_redis_url.sh · deploy_local_a_vps.sh
├── tests/                        pruebas (sin secretos ni red)
└── prompts_ejecutados/ resultados/ evidencias/   ← bitácora: instrucción · reporte · prueba
```

## Entorno
- Python **3.13** y **`uv`**. Modelo por defecto `gemini-3.5-flash-lite`; embeddings
  `models/gemini-embedding-001`.
- Claves solo en `.env` (ignorado) o en el almacén de config. `.env.example` lista las variables.
- Levantar los agentes: `uv run langgraph dev --host 127.0.0.1 --port 2024` (en local). En servidor:
  servicios systemd `recetario-*` en `:2026` (ver `deploy/README-RECETARIO.md`).
