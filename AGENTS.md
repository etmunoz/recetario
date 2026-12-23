<!--encabezado-grupo-->
> **Archivo:** `AGENTS.md`  
> **Objetivo:** AGENTS.md · Recetario para Servicios de Catering  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261110 1514 · **Última modificación:** 20261129 2040
<!--/encabezado-grupo-->

# AGENTS.md · Recetario para Servicios de Catering

> [!CAUTION]
> **Detené cualquier generación de código.** Antes de escribir una línea en este repositorio, leé en
> este orden:
>
> 1. [`docs/reglas/reglas_desarrollo.md`](docs/reglas/reglas_desarrollo.md) — **las reglas de
>    desarrollo del proyecto**: stack, módulos, decisiones tomadas, pruebas, seguridad y la Definition
>    of Done. Las reglas duras resumidas están más abajo, en
>    [Los límites del agente](#los-límites-del-agente).
> 2. [`convenciones.md`](docs/reglas/convenciones.md) — encabezados, bitácora obligatoria, commits e idioma.
> 3. [`docs/adopcion_ingenieria.md`](docs/adopcion_ingenieria.md) — en qué paso va la adopción del
>    manual y qué se decidió no tocar.
> 4. [`analisis.md`](analisis.md) — **qué debe llegar a ser este sistema**: la brecha contra el punto 6
>    de la arquitectura del Agente Auditor, con 39 requerimientos identificados.
> 5. [`docs/manuales/manual_tecnico.md`](docs/manuales/manual_tecnico.md) — el diagrama vivo del sistema.
> 5b. **La ficha** — [`work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md`](work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md):
>     el documento de diseño que describe el sistema **completo** para quien lo evalúa desde fuera.
> 6. El **manual central de ingeniería** (ver [Reglas de ingeniería](#reglas-de-ingeniería), al final).

## Por qué existe este archivo

Es la **puerta de entrada** del repositorio: quien llega —persona o agente— no tiene por qué saber
dónde viven las reglas, y las reglas que no se encuentran no se cumplen. Este archivo no las repite:
dice dónde están y qué es lo que no se puede romper mientras tanto. **No lo borres**; si algo acá
quedó viejo, se corrige acá.

## Los límites del agente

| Nivel | Qué |
|---|---|
| **Siempre** | Escribir todo archivo de texto en **UTF-8, sin BOM**. Dejar la bitácora de tres patas de [`convenciones.md` §2](docs/reglas/convenciones.md). Verificar con la suite antes de dar algo por hecho. |
| **Preguntá primero** | Cambios de alcance; borrar cualquier cosa; tocar `/etc`, systemd o la base de datos del servidor; reiniciar servicios en producción; publicar o enviar algo hacia afuera. |
| **Nunca** | Commitear un secreto. Commitear o publicar **sin instrucción explícita del PM en ese momento**. Saltarse un hook o una verificación. Escribir sobre datos reales desde una prueba. **Modificar otro repositorio o proyecto sin autorización expresa del PM** — sin ella se pregunta, entendiendo antes el contexto del otro; lo que le toca a otro proyecto se escribe como entrega en este. |

> **Al PM:** no le concedas al agente permisos permanentes de escritura fuera de la carpeta del
> proyecto. Es el único control técnico de la regla entre proyectos; lo demás es confianza.

### Lo mínimo que hay que respetar en este proyecto

Seis reglas duras. Las seis salen de algo que ya pasó o que ya costó caro.

1. **La base de datos del VPS es compartida y está en producción.** Todo lo de este proyecto vive en la
   base `recetario` **y en el esquema `recetario`** (`PG_SCHEMA`), fijado por conexión. **Nunca en
   `public`**, nunca en la base de otro proyecto. Una corrida de tests con un `.env` heredado ya
   escribió cuatro tablas en el `public` ajeno: por eso existe el esquema propio.
2. **La suite es hermética por construcción y así se mantiene.** `tests/conftest.py` vacía `PG_DSN`
   para todos los tests. Ningún test toca un PostgreSQL real; si uno lo necesita, lo declara explícito.
3. **Los secretos no pasan por el repositorio ni por el chat.** Van en `/etc/recetario.env` o en el
   almacén de config; se **generan en el servidor** y se leen enmascarados. `credenciales/` está
   gitignorada y excluida del despliegue.
4. **El gateway es el único acceso a los agentes** (solo `127.0.0.1`), y el **correo solo va a la
   allowlist**, nunca auto-envío.
5. **Toda la persistencia es PostgreSQL.** No se vuelve a introducir un archivo SQLite
   (ver [`ADR-0002`](docs/decisiones/ADR-0002-persistencia-unica-postgresql.md)).
6. **En un clon nuevo, `bash tools/instalar_hooks.sh` antes de cualquier otra cosa.**
   `core.hooksPath` no se versiona: sin eso el clon no tiene **ningún** hook —ni el revisor de
   secretos, ni la suite en el push, ni el control de rama protegida— y nada lo avisa. El despliegue
   se niega si no están puestos.

## Dónde está cada cosa

| Qué buscás | Dónde |
|---|---|
| **El diseño del agente, completo** — propósito, herramientas, flujo, reglas, datos personales, control y evaluación | [`work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md`](work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md) — **la ficha**. Si alguien viene a evaluar este sistema, es el archivo que hay que leer. El resumen con enlaces está en la sección «Gobierno del agente» del [`README.md`](README.md) |
| Reglas de desarrollo | [`docs/reglas/reglas_desarrollo.md`](docs/reglas/reglas_desarrollo.md) · convenciones de forma en [`convenciones.md`](docs/reglas/convenciones.md) |
| Qué debe llegar a ser el sistema | [`analisis.md`](analisis.md) — brecha contra el punto 6, 39 requerimientos |
| Qué hace hoy, y qué principios lo rigen | [`docs/requerimientos/`](docs/requerimientos/) — especificación (borrador) y constitución (preguntas al PM) |
| Arquitectura técnica (viva) | [`docs/manuales/manual_tecnico.md`](docs/manuales/manual_tecnico.md) — **la única**; el diagrama ASCII de orientación rápida está en el [`README.md`](README.md) |
| **Qué puede disparar el modelo** | [`docs/manuales/manual_agentes.md`](docs/manuales/manual_agentes.md) — las 13 herramientas, una sola escribe |
| **Cómo se apaga el agente** (kill switch) | `src/config/pausa.py` · se acciona en el **sitio de administración** (`:8813`, rol admin) o con `AGENTES_PAUSADOS` en el servidor. **No es accionable desde fuera a propósito**: un interruptor que apaga la producción y que puede accionar un tercero es una denegación de servicio, no un control. El coordinador lo consulta en `consultar` **antes** de invocar al agente. Diseño en la ficha §6.2; prueba en `tests/test_pausa.py` |
| Los manuales (nueve) | [`docs/manuales/`](docs/manuales/) — usuario · administrador · técnico · despliegue · agentes · resolución de problemas · seguridad · riesgos · **datos personales** |
| **Qué se guarda de las personas, y cómo se borra** | [`docs/manuales/manual_datos_personales.md`](docs/manuales/manual_datos_personales.md) — plazos, purga automática y borrado a pedido |
| **Cómo se ejercen los derechos sobre datos personales** | **Por correo al Delegado de Protección de Datos, Ezequiel Muñoz, a `ezequiel@etmk.cl`.** Es la vía formal para **acceso, rectificación, supresión (borrado), oposición, bloqueo y portabilidad** de la **Ley 21.719** y el **RGPD**, y va separada de la recepción general a propósito. **El agente lo contesta por sí mismo**, con una función en la guardia de entrada —no con el prompt— porque un derecho que depende de a quién rutee el supervisor se puede ejercer sólo a veces: ver `guardrails.texto_de_los_derechos` y la ficha §5 |
| Decisiones tomadas | [`docs/decisiones/`](docs/decisiones/) — ADR-0001 y ADR-0002 |
| Plan de origen y backlog | [`plan_scaffold_20261127_1135.md`](docs/planes/historicos/plan_scaffold_20261127_1135.md) · [`docs/MEJORAS_FUTURAS.md`](docs/roadmap.md) |
| Gotchas que ya costaron horas | [`docs/APRENDIZAJES.md`](docs/APRENDIZAJES.md) |
| Despliegue y activación | [`docs/manuales/manual_despliegue.md`](docs/manuales/manual_despliegue.md) · [`deploy/CHECKLIST-ACTIVACION.md`](deploy/CHECKLIST-ACTIVACION.md) |
| Bitácora | [`prompts_ejecutados/`](prompts_ejecutados/) · [`resultados/`](resultados/) · [`evidencias/`](evidencias/) |
| Estado de la adopción | [`docs/adopcion_ingenieria.md`](docs/adopcion_ingenieria.md) |
| Vista de usuario | [`README.md`](README.md) |

Sistema multi-agente **A2A nativo** (LangGraph) con un **gateway FastAPI** como único acceso, canal
**web** (chat + voz) con login **multiusuario**, **correo**, **monitor** y **memoria** PostgreSQL (con
InMem de fallback). Todo en **español**, horarios en `America/Santiago`. El proyecto **deriva de
`tarea_2_curso_2`** (mismo grupo): conserva toda la arquitectura y deja **solo 2 agentes**. El detalle de
despliegue está en [`docs/manuales/manual_despliegue.md`](docs/manuales/manual_despliegue.md) y la vista de usuario en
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
8. **Flujo de trabajo**, en tres ciclos (detalle y motivos en
   [reglas §8.1](docs/reglas/reglas_desarrollo.md)):

   > **preparar:** editar → probar → reparar → documentar → **commit** (rama) → push
   > **revisar** *(se repite por ronda)*: abrir PR → analizar → implementar → probar → reparar →
   > documentar → commit → push
   > **cerrar:** fusionar → desplegar → reiniciar → **verificar**

   - **El commit de la rama va ANTES del PR**: un PR compara ramas, no hay nada que revisar hasta
     que el commit está empujado. Y **no se commitea directo a `main`** — lo frena el `pre-commit`.
   - **Probar y reparar antes de documentar**: documentar lo que no funciona produce documentación
     que miente.
   - **Revisar produce trabajo**, y ese trabajo se vuelve a probar: el verde del primer ciclo no
     cubre lo que se escribió después.
   - **Las observaciones del PM en la revisión son prompts**: cada ronda del ciclo 2 lleva su
     **bitácora de tres patas con número correlativo propio**, no una nota en el registro anterior.
   - **El commit va antes del despliegue.** El script **se niega** si el árbol está sucio o si el
     commit no está en `origin`. Y **verificar es un paso**: el despliegue no termina cuando el
     `rsync` dice OK, sino cuando el servicio responde.

9. **Arquitectura viva:** todo cambio que agregue/quite/modifique un agente, una herramienta con efecto
   externo, un servicio, una fuente de datos o un flujo **actualiza [`docs/manuales/manual_tecnico.md`](docs/manuales/manual_tecnico.md)**
   en el mismo cambio (diagrama + tablas + "Última revisión"), siguiendo su "Prompt de mantención".

## Estructura
```
recetario/
├── README.md  AGENTS.md  convenciones.md  plan_scaffold_20261127_1135.md  langgraph.json  pyproject.toml  requirements.txt  .env.example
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
  servicios systemd `recetario-*` en `:2026` (ver `docs/manuales/manual_despliegue.md`).

## Reglas de ingeniería

El manual de ingeniería es **central**: vive en [`etmunoz/ingenieria`](https://github.com/etmunoz/ingenieria), no en este repositorio. Este proyecto lo usa por:

- **el plugin de Claude Code** `ingenieria@etmunoz`.

Instalar y actualizar: [`INSTALACION.md`](https://github.com/etmunoz/ingenieria/blob/main/INSTALACION.md). **Actualizar el plugin de Claude Code lleva dos comandos** —`marketplace update` y después `plugin update`—: el primero solo no cambia nada, y nada lo avisa.

**El límite, en las dos direcciones:**

- Las reglas propias de este proyecto —stack, módulos, convenciones, dominio— **no van al manual central**: viven en `docs/reglas/reglas_desarrollo.md`.
- Una práctica del manual equivocada o incompleta **no se corrige desde acá**: ni en una copia local, que se pierde al sincronizar, ni en el repositorio central, que es otro proyecto. Se escribe como propuesta en este proyecto —con la plantilla `propuesta_al_manual.md` del central— y el PM la lleva.
