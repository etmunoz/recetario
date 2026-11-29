<!--encabezado-grupo-->
> **Archivo:** `PLAN.md`  
> **Objetivo:** Plan · Recetario para Servicios de Catering  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261127 1135 · **Última modificación:** 20261129 1609
<!--/encabezado-grupo-->

# Plan · Recetario para Servicios de Catering

> ✅ **PLAN EJECUTADO** (scaffold completo; bitácora en `respuestas/0001-scaffold-recetario.md`).
> Este documento se mantiene como **bitácora de las decisiones**. Lo que cambió después de escribirlo:
> la persistencia ya **no** deja nada en SQLite —§3.5 se amplió a *todos* los almacenes, en un **esquema
> propio** de PostgreSQL (ver [`ADR-0002`](docs/decisiones/ADR-0002-persistencia-unica-postgresql.md))—,
> y los sitios `recetario.etmk.cl` y `monitorrecetario.etmk.cl` ya están publicados con SSL y HSTS.
> **Pendiente:** activar los servicios en la VPS (§6) y el backlog de §8.

---

## 0. Resumen en una línea

Crear un nuevo sistema **multi-agente A2A** llamado **Recetario**, copiando toda la infraestructura de
`tarea_2_curso_2` (gateway, coordinador, web + voz, correo, monitor, seguridad, deploy, **y las
capacidades de Redis/MCP/Postgres**), dejando **un solo agente funcional hoy — cocina —** y
**quitando los otros 7**, desplegado **aislado** como `https://recetario.etmk.cl`. La arquitectura queda
**extensible** para sumar agentes nuevos (que usarán Redis y MCP) sin reinstalar nada.

## 1. Decisiones confirmadas (congeladas)

| # | Decisión | Valor |
|---|---|---|
| 1 | Arquitectura | **Completa** (coordinador/supervisor + guardrails + `administrador` de recepción). Extensible para agregar agentes después. |
| 2 | Agentes hoy | Solo **cocina** (funcional) + **administrador** (recepción). Se quitan los otros 7. |
| 3 | Migración del agente cocina | **Tal cual** (código y datos actuales). El rebrand/generalización queda **planificado** (§8), no se hace ahora. |
| 4 | Repo | **`etmunoz/recetario`**, **privado**. Copia limpia, con línea de origen en el README. |
| 5 | Claves | **Misma `GOOGLE_API_KEY`**, **parametrizada** en `/etc/recetario.env` (cambiable sin tocar código). `API_KEY` del gateway: **nuevo**. |
| 6 | Branding de producto | Título **"Recetario para Servicios de Catering"**. Alcance expandible más allá de lo chileno. |
| 7 | Redis y MCP | Los agentes que los usaban se van, **pero las capacidades/librerías/adaptadores se conservan** (habrá servicios futuros que los usen). |
| 8 | Datos / RAG | Recetas en SQLite hoy; **se confirma dirección a RAG de recetarios en documentos** (reusando la infra de Redis). |
| 9 | Despliegue | **Stack aislado** `recetario-*`, puertos nuevos, `/etc/recetario.env`, sitio `recetario.etmk.cl`. Sin tocar `t2c2-*`. |
| 10 | Ejecución | **Opción A:** se scaffoldea desde la sesión actual; luego se continúa en una **sesión nueva** en la carpeta del repo. |
| 11 | **Memoria persistente** | **Toda en PostgreSQL** (primaria); **InMemory solo como fallback** si la conexión a Postgres falla → **tolerancia total** (§3.5). **Ampliado (2026-11-29):** *toda* la persistencia —config, estado, usuarios y catálogo incluidos— pasó a PostgreSQL, en un **esquema propio**. Ya no hay SQLite. Ver `ADR-0002`. |
| 12 | **Servicios compartidos de la VPS** | PostgreSQL (y otros) son **comunes** a varios proyectos. Recetario **reutiliza** la instancia con **rol/base dedicados** (`recetario`), sin instalar ni tocar lo de otros (§6.3). |

## 2. Arquitectura resultante

```
[web chat + voz]  --login por sesión-->  BFF (web)  --X-API-Key + X-Usuario-->  Gateway FastAPI (API_KEY)
                                                                                      |
                                                                           Coordinador / Supervisor
                                                                           (guardia_entrada -> enrutar
                                                                            -> consultar | sin_agente
                                                                            -> guardia_salida)
                                                                                      |  A2A (:2026)
                                                                     langgraph dev  -> 2 agentes:
                                                                        - administrador (recepción)
                                                                        - cocinachilena (recetas)

Monitor (backoffice)   Config SQLite    PostgreSQL (memoria persistente PRIMARIA) · InMem = fallback
Capacidades listas, sin agente que las use hoy:  Redis/RAG  ·  MCP (adaptador)
```

- Con **un solo agente funcional**, el supervisor rutea casi siempre a cocina; el `administrador`
  recibe/orienta. La maquinaria A2A se mantiene **idéntica** para enchufar agentes nuevos.

## 3. Inventario: qué se copia, qué se poda, qué se conserva

### 3.1. Se COPIA (infraestructura — tal cual, salvo `src/memoria/` que se reescribe a PostgreSQL, §3.5)
- `src/api/app.py` — gateway FastAPI (API_KEY).
- `src/coordinador/` — supervisor + guardrails (se ajusta el catálogo, ver §5 · Fase 4).
- `src/canales/` — `web.py` (chat + voz, BFF), `monitor.py`, `correo.py`, `grafo_imagen.py`.
- `src/memoria/` — se **reescribe a PostgreSQL** (`psycopg`) conservando las mismas funciones públicas
  (conversaciones, allowlist, despachos, accesos, eventos, perfiles) + capa de fallback volátil (§3.5).
- `src/config/` — `ajustes.py`, `bootstrap.py`, `usuarios.py`, `estado.py`.
- `src/fichas.py` — se reduce a `cocinachilena` + `administrador` (ver §5 · Fase 4).
- `tools/` — `configurar_fichas.py`, `reset_evaluador.py`, `prueba_voz_correo.py`, etc.
- `requirements.txt`, `pyproject.toml`, `.gitignore`.

### 3.2. Agentes que se CONSERVAN
- `src/agente_administrador/` — recepción.
- `src/agente_cocinachilena/` — `__init__.py`, `bd_recetas.py`, `graph.py`, `herramientas.py`,
  `prompts.py`. **Migrado tal cual.**
- Dato del agente: **`data/recetas_cl.sqlite`** (recetas/costeo/nutrición) + su test `tests/test_bd_recetas.py`.

### 3.3. Agentes que se PODAN (se eliminan por completo)
`src/agente_meteorologia/`, `src/agente_meteo_mcp/`, `src/agente_reiki/`, `src/agente_bioinformatica/`,
`src/agente_mlbioinformatica/`, `src/agente_machinelearning/`, `src/agente_viajes/`.
- Más: sus entradas en `langgraph.json`, `A2A_GRAFOS_LOCALES`, `src/fichas.py`, y sus tests/datos
  específicos (`data/reiki/`, `data/modelos_ds.sqlite`, tests de esos agentes).

### 3.4. Capacidades que se CONSERVAN aunque hoy no haya agente que las use
- **MCP:** `src/integraciones/mcp_langchain.py` (adaptador) + libs (`mcp`, `mcp-types`) en `requirements.txt`.
- **Redis/RAG:** la lógica de `src/agente_reiki/rag.py` se **extrae** a un módulo reutilizable
  **desacoplado** (propuesta: `src/rag/__init__.py` + `src/rag/redis_rag.py`), sin dependencia del
  agente reiki. Libs (`redis`/RediSearch) y variables (`REDIS_URL`, `RAG_BACKEND`, `REDIS_INDEX`) se
  conservan parametrizadas. **Nota:** `data/reiki/` (documentos de reiki) NO se copia; el módulo queda
  listo para indexar documentos de **recetas** en el futuro.
- **PostgreSQL (memoria persistente PRIMARIA, con tolerancia total):** ver §3.5.

### 3.5. Memoria persistente — **PostgreSQL primario + InMemory fallback (tolerancia total)**
- **Toda la memoria persistente vive en PostgreSQL.** El coordinador usa **`PostgresSaver` como almacén
  durable del hilo (primario, no "opcional")**: historial, `ruta`, seguimiento.
- **`InMemorySaver` es SOLO el fallback de resiliencia**: si la **conexión a PostgreSQL falla** (caído,
  timeout, credencial mala), el sistema **no se cae** — degrada a memoria en RAM y sigue operando. Es la
  **tolerancia total** que pediste: Postgres manda; InMem solo salva cuando Postgres no está.
- **Importante:** PostgreSQL es un **servicio COMPARTIDO** de la VPS (lo usan otros proyectos). Recetario
  **no instala otro**: crea un **rol y base dedicados** (`recetario`) dentro de esa instancia, con su
  propio `PG_DSN` (aislado del resto). Pool con `timeout` corto para que el fallback sea inmediato.
- **Alcance (CONFIRMADO: TODO a PostgreSQL en v1).** No solo el checkpointer: el **store de la app**
  (conversaciones, allowlist, despachos, accesos, eventos, perfiles) se **migra de SQLite a PostgreSQL**
  reescribiendo `src/memoria/bd.py` de `sqlite3` a **`psycopg`** (mismo esquema de tablas, mismas
  funciones públicas, para no tocar el resto del código). Toda la memoria persistente queda en Postgres.
  - **Tolerancia total también para el store:** una capa de resiliencia envuelve el acceso — si la
    conexión a Postgres falla, **no se cae**: degrada a un almacén **volátil en memoria** (la sesión
    sigue funcionando sin persistir) y **reconecta** cuando Postgres vuelve. Mismo principio que el
    checkpointer: Postgres manda; la memoria volátil es la red de seguridad.
  - ~~**Fuera de este alcance (se quedan como están):** el catálogo de recetas, `config.sqlite` y
    `usuarios.sqlite`.~~ **SUPERADO (2026-11-29, a pedido del usuario):** también se migraron. Hoy
    **toda** la persistencia es PostgreSQL —memoria, config, estado de la clave Gemini, usuarios del
    login y catálogo de recetas— dentro de un **esquema propio** (`PG_SCHEMA`, def. `recetario`),
    porque la instancia del VPS es **compartida y está en producción**. La data histórica se **trasladó**
    (no se re-sembró) con `tools/migrar_sqlite_a_postgres.py`, preservando salt/hash de cada clave. El
    login tiene una política propia ante caídas (caché de solo lectura, sin escrituras). Motor común:
    `src/memoria/almacen.py`. Detalle y alternativas descartadas en
    [`ADR-0002`](docs/decisiones/ADR-0002-persistencia-unica-postgresql.md).

## 4. Estructura objetivo del repo

```
recetario/
├── PLAN.md                 (este documento; se mantiene como bitácora del plan)
├── README.md  LEAME.txt  AGENTS.md  CONVENCIONES.md
├── langgraph.json          (2 grafos: administrador + cocinachilena)
├── requirements.txt  pyproject.toml  .env.example  .gitignore
├── src/
│   ├── agente_administrador/   agente_cocinachilena/
│   ├── integraciones/mcp_langchain.py      (MCP, reutilizable)
│   ├── rag/                                 (RAG/Redis reutilizable, extraído de reiki)
│   ├── coordinador/  api/  canales/  memoria/  config/  fichas.py
├── data/recetas_cl.sqlite
├── deploy/                 (systemd recetario-*.service · README-recetario.md · env.example)
├── tools/                  (configurar_fichas · reset_evaluador · prueba_voz_correo · …)
├── tests/                  (hermética; sin los tests de los agentes podados)
└── docs/                   (ARQUITECTURA.md · decisiones/ · MEJORAS_FUTURAS.md)
```

## 5. Plan de ejecución del scaffold (paso a paso)

> Todo esto se hace **después** de tu aprobación.

### Fase 1 · Base
1. Copiar el árbol de `tarea_2_curso_2` al repo `recetario` (sin `.git`, `.venv`, `logs`, `*.sqlite`
   salvo `data/recetas_cl.sqlite`, sin la bitácora `prompts_ejecutados/`/`respuestas/`/`evidencias/`
   de tarea_2 — el recetario arranca su propia bitácora).

### Fase 2 · Poda de agentes
2. Eliminar los 7 directorios de §3.3 y sus datos (`data/reiki/`, `data/modelos_ds.sqlite`).
3. Quitar sus tests de `tests/`.

### Fase 3 · Extraer el módulo RAG reutilizable
4. Mover la lógica de `src/agente_reiki/rag.py` a **`src/rag/`** (clase/funciones de indexado y búsqueda
   RediSearch), **desacoplada** de reiki; dejar el índice configurable por `REDIS_INDEX`.
5. Conservar `src/integraciones/mcp_langchain.py` intacto.

### Fase 4 · Ajustes de catálogo y config
6. `langgraph.json` → solo `agente_administrador` y `agente_cocinachilena`.
7. `.env.example` → `A2A_GRAFOS_LOCALES=agente_administrador,agente_cocinachilena`; **`PG_DSN` ACTIVA**
   (memoria persistente primaria, §3.5); `REDIS_*` y `MCP_*` parametrizadas y **comentadas** (listas para
   agentes futuros).
8. `src/fichas.py` → solo las fichas de `cocinachilena` y `administrador`.
9. `src/coordinador/` → el catálogo se construye desde `A2A_GRAFOS_LOCALES`; revisar `prompts.py` del
   supervisor (quitar menciones a agentes eliminados).
10. `tools/configurar_fichas.py` → aplica solo las 2 fichas.

### Fase 4b · Migrar el store de memoria a PostgreSQL (§3.5)
10a. Reescribir **`src/memoria/bd.py`** de `sqlite3` a **`psycopg`**: mismas tablas y **mismas funciones
     públicas** (`guardar_mensaje`, `ultimo_agente`, `registrar_destinatario`, `listar_destinatarios`,
     `registrar_acceso`, `registrar_evento`, `guardar_perfil`, `obtener_perfil`, …) para no tocar el
     resto del código (gateway, web, monitor).
10b. **Capa de tolerancia:** si la conexión a Postgres falla, degradar a un **almacén volátil en
     memoria** (no romper) y reconectar al volver Postgres. Pool reutilizable (idealmente el mismo del
     checkpointer).
10c. Esquema inicial (`CREATE TABLE IF NOT EXISTS …`) idempotente al arrancar, en la base `recetario`.
10d. Ajustar los tests de memoria para Postgres (o marcarlos skip si no hay `PG_DSN`), manteniendo la
     suite **hermética**.

### Fase 5 · Rebrand de PRODUCTO (no del agente)
11. Título/encabezados de la UI (`src/canales/web.py`) → **"Recetario para Servicios de Catering"**.
12. `README.md`, `LEAME.txt`, `AGENTS.md`, `docs/ARQUITECTURA.md` → reescritos para el recetario, con
    **línea de origen** (derivado de `tarea_2_curso_2`).
13. `administrador`: su **texto** de auto-presentación se **deja tal cual por ahora** (rebrand en §8).

### Fase 6 · Claves y entorno
14. `GOOGLE_API_KEY` se mantiene (parametrizada en `/etc/recetario.env`). `API_KEY` del gateway: **nuevo**.
15. `deploy/env.example` (plantilla de `/etc/recetario.env`) con todas las variables del recetario.

## 6. Despliegue aislado en la VPS (web6, sin tocar `t2c2-*`)

### 6.1. Servicios systemd y puertos (todo en 127.0.0.1)
| Servicio | Puerto | Rol |
|---|---|---|
| `recetario-langgraph` | **2026** | `langgraph dev` con los 2 agentes (A2A). |
| `recetario-api` | **8810** | Gateway FastAPI (API_KEY). |
| `recetario-web` | **8811** | BFF chat + voz (login por sesión). |
| `recetario-monitor` | **8812** | Backoffice (accesos, despachos, eventos). |
| `recetario-fichas` | — | Vigilante que re-aplica las agent cards. |

### 6.2. Secretos
- `/etc/recetario.env` (root:client1, 640): `GOOGLE_API_KEY`, `API_KEY` (nuevo), `A2A_BASE=http://127.0.0.1:2026`,
  `A2A_GRAFOS_LOCALES`, login (`WEB_USUARIOS`/`WEB_ADMIN`/`CLAVE_INICIAL`), `MONITOR_*`, `SMTP_*`,
  **`PG_DSN` ACTIVA** (memoria persistente, §6.3), y **comentadas para después** `REDIS_URL`/`RAG_BACKEND`/
  `REDIS_INDEX`, `MCP_*`.

### 6.3. Base de datos — PostgreSQL **compartido** (rol/base dedicados)
PostgreSQL es un servicio **común** del servidor (lo usan otros proyectos). Recetario **reutiliza esa
instancia** con un rol y base **propios** (aislados). El administrador, una vez en la VPS:
```bash
# rol + base dedicados para recetario (la clave se rota después, fuera del chat)
sudo -u postgres psql -c "CREATE ROLE recetario LOGIN PASSWORD 'rotar';"
sudo -u postgres psql -c "CREATE DATABASE recetario OWNER recetario;"
# luego: rotar la clave y escribir PG_DSN en /etc/recetario.env
#   PG_DSN=postgresql://recetario:<clave>@localhost:5432/recetario
```
Con `PG_DSN` presente, el coordinador arranca con `PostgresSaver` (memoria durable); si la conexión
falla, cae a `InMemorySaver` sin romperse (§3.5). **No se instala ni se toca** el PostgreSQL de los otros
proyectos: solo se agrega el rol/base `recetario`.

### 6.4. Publicación
- Sitio ISPConfig **`recetario.etmk.cl`** (web nuevo) → Redirect **proxy** a `http://127.0.0.1:8811/`
  (la **web/chat/voz**, `recetario-web`).
- **Monitor** (`recetario-monitor`, :8812): como en tarea_2, va en un subdominio propio
  **`monitorrecetario.etmk.cl`** → proxy a `http://127.0.0.1:8812/`.
- **SSL Let's Encrypt** + **Force-HTTPS antes del proxy** (+ HSTS) en cada sitio, igual que t2c2.
- Egress: Gemini (y, cuando se usen, Redis/MCP). El backend (langgraph, api) escucha solo en 127.0.0.1.

### 6.5. Flujo de despliegue
- `deploy/deploy_local_a_vps.sh` adaptado (destino `tarea_2_curso_2/` → `recetario/`), reinicio de los
  servicios `recetario-*` (sudo administrator), commit/push. **Nota operativa:** el Mac a veces no
  resuelve `etmk.cl`; hay fallback por IP.

## 7. Verificación (cómo probar que quedó bien)
1. `GET /salud` del gateway → 200; `GET /agentes` sin API_KEY → 401; con API_KEY → 200 (**2 agentes**).
2. `POST /consulta` "receta de pastel de choclo" → rutea a **cocinachilena** con datos reales.
3. `POST /consulta` "¿qué puedes hacer?" → **administrador** (recepción).
4. Chat web `recetario.etmk.cl` con login; voz (STT→agente→TTS).
5. Suite de tests **hermética** (sin los agentes podados) en verde.
6. Monitor operativo (accesos 200/401).

## 8. Planificado para DESPUÉS (backlog · `docs/MEJORAS_FUTURAS.md`)
1. **Renombrar** `agente_cocinachilena → agente_recetario`; abrir prompt/datos a **recetas del mundo**
   (no solo Chile).
2. **RAG de recetarios en documentos** (usar `src/rag/` + Redis; indexar PDFs/MD de recetas).
3. Rebrand del texto del `administrador` (presentarse como anfitrión del Recetario).
4. Nuevos agentes de catering (los que usarán Redis y MCP — por eso se conservó la infra).
5. ~~*(Opcional, no en v1)* Mover también `config.sqlite` y `usuarios.sqlite` a PostgreSQL.~~
   ✅ **HECHO (2026-11-29):** literalmente toda la persistencia está en PostgreSQL (`ADR-0002`).

## 9. Riesgos y mitigaciones
| Riesgo | Mitigación |
|---|---|
| Colisión de puertos/servicios con `t2c2-*` | Puertos y nombres **nuevos** (2026/8810/8811/8812, `recetario-*`; **8801 estaba ocupado** — verificado con `ss -ltn`). |
| Secretos en el repo (es privado, pero igual) | Nada de secretos; `.env`/`/etc/recetario.env` gitignorados; `.env.example` con valores ficticios. |
| Romper la suite al podar agentes | Quitar también sus tests; dejar la suite **hermética** (lección del fix 072 de tarea_2). |
| Referencias colgantes a agentes eliminados | Grep de `meteo`, `reiki`, `viajes`, etc. en prompts/fichas/catálogo antes de cerrar. |
| DNS del Mac no resuelve `etmk.cl` | Deploy/verificación por **IP** (`69.197.134.192`). |
| Perder la capacidad Redis/MCP al podar | **Extraer** el RAG a `src/rag/` y **conservar** el adaptador MCP + libs (§3.4). |
| Interferir con PostgreSQL compartido de otros proyectos | **No** se instala ni reconfigura la instancia; solo **rol/base `recetario`** aislados; `PG_DSN` propio (§6.5). |
| Postgres caído deja al recetario sin servicio | **Fallback automático** (§3.5): checkpointer → InMemory; store → almacén volátil. Sigue operando, sin persistir hasta que Postgres vuelva. |
| Migrar `src/memoria/bd.py` a Postgres rompe el resto | Conservar **las mismas funciones públicas** (firmas idénticas); gateway/web/monitor no se tocan. Tests de memoria adaptados; suite hermética. |

## 10. Checklist antes de construir
- [x] **Plan aprobado** por el usuario (razonable).
- [x] **Puertos verificados en el server (`ss -ltn`):** 8801 estaba ocupado → se usan **2026 / 8810 / 8811 / 8812** (libres). 5432 y 6379 compartidos, reusables.
- [x] **Sitios CONFIRMADOS:** se publican **`recetario.etmk.cl`** (web) y **`monitorrecetario.etmk.cl`** (monitor).
- [x] **ISPConfig:** lo configura el usuario (sudo), con **mi guía paso a paso en el momento**; yo preparo el resto.
- [x] **Memoria (§3.5): CONFIRMADO — TODO a PostgreSQL en v1** (checkpointer **+** store de la app), con
      fallback volátil para tolerancia total. **Ampliado el 2026-11-29:** `config`, `estado`, `usuarios` y
      el catálogo de recetas también migraron, en un esquema propio (`ADR-0002`). Cero SQLite.

---

**Siguiente paso:** lee este plan y confírmame si procede (o qué cambiar). Recién con tu OK arranco el
scaffold en el repo `recetario`.
