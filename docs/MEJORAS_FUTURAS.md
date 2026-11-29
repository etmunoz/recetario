<!--encabezado-grupo-->
> **Archivo:** `docs/MEJORAS_FUTURAS.md`  
> **Objetivo:** Mejoras futuras (backlog)  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261118 1320 · **Última modificación:** 20261129 1609
<!--/encabezado-grupo-->

# Mejoras futuras (backlog)

Ideas acordadas pero **no implementadas** aún. Alineado con [`../PLAN.md`](../PLAN.md) §8. Al tomar una,
dejar su registro en `prompts_ejecutados/` + `respuestas/` y actualizar [`ARQUITECTURA.md`](ARQUITECTURA.md).

## 1. Renombrar `agente_cocinachilena → agente_recetario` y abrir a recetas del mundo

- **Estado hoy:** el agente funcional se llama `cocinachilena` y su prompt/datos están acotados a cocina
  **chilena** (`data/recetas_cl.sqlite`).
- **Propuesta:** renombrar a `agente_recetario` y **abrir prompt/datos a recetas del mundo** (no solo
  Chile), sin perder el costeo en CLP ni la estimación nutricional. Actualizar `langgraph.json`,
  `A2A_GRAFOS_LOCALES`, las fichas (agent cards) y la documentación.

## 2. RAG de recetarios sobre documentos

- **Estado hoy:** la **infra RAG** (`src/rag/`, API `cargar/buscar/disponible`, backend local
  InMemoryVectorStore o Redis) está **conservada pero sin agente que la use** (en `.env`/deploy va
  COMENTADA: `RAG_BACKEND`/`REDIS_URL`/`REDIS_INDEX` con índice por defecto `recetario_rag`).
- **Propuesta:** indexar PDFs/MD de recetarios y que un agente consulte ese índice. Requiere activar el
  backend (local o **Redis**) y rotar la `REDIS_URL` por el almacén de config (ver `deploy/set_redis_url.sh`).

## 3. Incorporar nuevos servicios de catering (Redis y MCP)

- Sumar **nuevos agentes** de catering (los que usarán **Redis** para el RAG y **MCP** para fuentes
  externas de dominio — por eso se conservó la infra `src/rag/` y `src/integraciones/mcp_langchain.py`).
  En `.env`/deploy, las variables `RAG_BACKEND`/`REDIS_URL`/`REDIS_INDEX` y `MCP_*` quedan comentadas y se
  activan al incorporar cada servicio.

## 4. ✅ HECHO — Rebrand del texto del `administrador`

- El `administrador` ya no se presenta como «tarea2curso2»: responde que es el **Agente Administrador
  del Recetario para Servicios de Catering**, tanto en su prompt como en la ficha (agent card) que
  publica `langgraph`.
- Junto con eso se cerró lo otro: el prompt de `cocinachilena` ya no deriva a los agentes **podados**
  (meteorología, viajes, reiki, ML, bioinformática); solo menciona al `administrador`, que es el único
  otro agente que existe.

## 5. ✅ HECHO — Memoria persistente en PostgreSQL (primario) + InMem (fallback)

- La memoria persistente se **migró de SQLite a PostgreSQL primario (durable)** con **InMem
  (SQLite `:memory:`) de fallback volátil** = tolerancia total (conversaciones, destinatarios, despachos,
  accesos, eventos, perfiles — `src/memoria/bd.py`, `PG_DSN`). El **checkpointer del coordinador** usa
  `PostgresSaver` con `PG_DSN` y cae a `InMemorySaver` si falla. PostgreSQL es un servicio **compartido**
  del VPS; recetario usa **rol/base dedicados `recetario`** (aislados).
- **Decisión formal:** [`decisiones/ADR-0001-memoria-corto-plazo.md`](decisiones/ADR-0001-memoria-corto-plazo.md).

## 6. ✅ HECHO — Literalmente TODA la persistencia en PostgreSQL

- Ya **no queda ningún SQLite**: `config.sqlite` (config + estado de la clave Gemini),
  `usuarios.sqlite` (login) y `data/recetas_cl.sqlite` (catálogo) pasaron a ser **tablas** de
  PostgreSQL, en el **esquema propio** `recetario` (`PG_SCHEMA`). Motor común en
  `src/memoria/almacen.py`; la data histórica se trasladó con `tools/migrar_sqlite_a_postgres.py`
  (preserva salt/hash, así nadie vuelve a la `CLAVE_INICIAL`). `sqlite3` solo sobrevive como motor en
  RAM del fallback volátil.
- **Decisión formal:** [`decisiones/ADR-0002-persistencia-unica-postgresql.md`](decisiones/ADR-0002-persistencia-unica-postgresql.md).

## 7. Durabilidad de los hilos de los AGENTES (no solo el coordinador)

- Los agentes corren bajo `langgraph dev` (`langgraph-api`), cuya persistencia de hilos es **en memoria**
  (runtime `inmem`). Para que el contexto de cada agente sobreviva reinicios haría falta `langgraph up`
  (Docker, con su propia base) — más pesado. Evaluar si se justifica.

## 8. Hardening de PostgreSQL: `listen_addresses = 'localhost'`

- Si el PostgreSQL compartido escucha en `0.0.0.0:5432`, conviene fijar `listen_addresses = 'localhost'`
  (y revisar `pg_hba.conf`) para que ni siquiera escuche hacia afuera; recetario solo lo usa en
  `localhost`. Cambio en el VPS (con reinicio de `postgresql`), coordinado con los demás proyectos que
  comparten la instancia.
