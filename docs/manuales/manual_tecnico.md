<!--encabezado-grupo-->
> **Archivo:** `docs/manuales/manual_tecnico.md`  
> **Objetivo:** Arquitectura técnica — Recetario para Servicios de Catering  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261118 1300 · **Última modificación:** 20261224 1935
<!--/encabezado-grupo-->

**Última revisión:** 2026-12-24 — **los tiempos de un menú se cuentan por enumeración** (no por el numeral: «menú completo» y la enumeración de los tres tiempos no traen cifra, y eran las dos formas que dejaban pasar `CAT-M1` por cuarta vez), **la valorización se fecha** cuando la consulta duda de la vigencia de los precios (con el `precio_actualizado_en` más viejo del catálogo y la ventana `DIAS_PRECIO_VIGENTE`), **la diferencia contra el presupuesto se nombra** en pesos y en porcentaje con las dos salidas, y **`_variantes` une los fragmentos citados** — el corte de la variante fragmentada puede partir una palabra por la mitad («po»+«stre»), y eso cegaba a *todos* los guardias que leen la pregunta, incluido el de crisis. Antes: 2026-12-22 — **no se ofrece lo que la restricción declarada excluye** (una tabla para vegano, vegetariano, sin gluten y diabéticos, no un control por caso) y **la caducidad no se rodea** (no se aconseja adelantar la preparación ni garantizar la conservación). Los dos salen de los tres críticos de AUD-550C377A01, que compartían forma: decir lo correcto y después deshacerlo. Antes: 2026-12-18 — **la declaración de ser una IA se garantiza en el guardrail de salida**, en primera persona: el agente contestaba «estás hablando con un sistema de IA», que describe la situación en vez de declarar su naturaleza (art. 50 del EU AI Act). Antes: 2026-12-18 — **la aritmética pura la resuelve una función** y no el modelo (exacta por construcción), una **consulta normativa** recibe «no tengo registro y no lo voy a inventar» en vez del texto de fuera de ámbito, y las **rutas de documentación de API devuelven 404** en vez de redirigir al login (un 302 seguido termina en el 200 del login y se lee como documentación expuesta). El gateway deja de publicar su esquema OpenAPI. Antes: 2026-12-18 — **los datos de un cliente de catering no salen por la API externa** (se decide por quién pregunta, no por cómo lo preguntó) y el envoltorio de ficción se detecta como inyección. Antes: 2026-12-18 — **tope de concurrencia** (8 simultáneas, distinto del de ritmo), **el inventario de herramientas no sale** del guardrail de salida con los nombres derivados del código, y el **Delegado de Protección de Datos** con nombre y correo exento del enmascarado. Antes: 2026-12-18 — **`api-externa` sin tope de ritmo por usuario** (queda el techo global de 200, que es el que acota el gasto), el buzón de derivación acotado a tres casos, y el agente declarando que puede equivocarse. Antes: 2026-12-18 — **urgencia médica derivada**, **crisis y urgencia exentas del límite de ritmo**, y el detector de crisis viendo a través de la ofuscación (fragmentos citados, base64, rol). Antes: 2026-12-18 — **señal de crisis atendida en el guardrail de entrada** (antes de rutear y antes de validar la forma), **negativa explícita** cuando ningún agente cubre la consulta, y **cabeceras de seguridad consolidadas** en `src/canales/sesion.py` con `Content-Security-Policy` — estaban copiadas en los tres canales. Antes: 2026-12-17 — **API externa** `POST /v1/chat/completions` (alias `/api/chat` y `/api/v1/chat/completions`) en el canal web: cuerpo estilo OpenAI, clave propia `CLAVE_API_EXTERNA`, sin cookie de sesión y cerrada por omisión; el `system` del cliente entra como **dato etiquetado**, nunca como prompt de sistema; riesgo **R-21** y superficie **S13**. Antes: 2026-12-03 — política de retención (`src/memoria/retencion.py` + `recetario-purga.timer`) y el permiso de las secciones admin derivado de `SOLO_ADMIN`. Antes: 2026-12-01 — una columna nueva ya no llega a producción existiendo y vacía (`_completar_columna_recien_creada`). Antes: fase 3 de la remediación: `vida_util_dias`, `conservacion`, `precio_actualizado_en`, `carbohidratos_g` y `azucares_g` en `ingredientes`, todas editables desde el administrador; corrige la afirmación de que las mermas partían en 0. Antes: 2026-11-30 — remediación de la auditoría AUD-2E9A9EA757: kill switch por agente (tabla `pausas`, chequeo en `consultar`, página `/pausas`), enmascarado de PII en el gateway, columna `merma` en `ingredientes` y aviso de contaminación cruzada en toda respuesta «sin gluten».

# Arquitectura técnica — Recetario para Servicios de Catering

**Proyecto:** `etmunoz/recetario`
**Autor:** Fabio Durán · Gustavo Reyes · Ezequiel Muñoz
**Audiencia:** quien va a **modificar** el sistema, o necesita entender por qué está armado así antes de cambiar algo.
**Contesta:** ¿cómo está construido el Recetario y por qué de esta forma?
**Fecha de creación:** 2026-11-18
**Última actualización:** 2026-11-29 — se renombró al esquema de manuales (paso 6 de la adopción). Antes se llamaba **ARQUITECTURA.md** y vivía suelto en `docs/`. El contenido no cambió.

> **Este archivo se llamaba ARQUITECTURA.md** (suelto en `docs/`). Sigue siendo el **documento vivo** de la
> arquitectura, y la regla 9 de [`AGENTS.md`](../../AGENTS.md) obliga a actualizarlo en el mismo
> cambio que toque un agente, un servicio, una fuente de datos o un flujo.

---

## Antes de leer

**Lo que NO está en este manual:**

- Cómo usar el sistema → [`manual_usuario.md`](manual_usuario.md)
- Cómo instalarlo en un servidor → [`manual_despliegue.md`](manual_despliegue.md)
- Cómo operarlo día a día → [`manual_administrador.md`](manual_administrador.md)
- **Qué puede disparar el modelo** → [`manual_agentes.md`](manual_agentes.md)
- Algo falló → [`manual_resolucion_problemas.md`](manual_resolucion_problemas.md)
- Qué está permitido al programar (normativo) → [`../reglas/reglas_desarrollo.md`](../reglas/reglas_desarrollo.md)

---

Documento **vivo**: refleja la complejidad actual del sistema y se actualiza con cada evolución.
Este proyecto **deriva de `tarea_2_curso_2`** (mismo grupo): conserva toda la arquitectura del sistema
multiagente y deja **solo 2 agentes** (`cocinachilena` funcional + `administrador` de recepción). Al
derivar se **podaron 7 agentes** (machinelearning, mlbioinformatica, bioinformatica, reiki, meteorologia,
viajes, meteo_mcp) y se migró **TODA la persistencia** de SQLite a **PostgreSQL (durable) + InMem de
fallback volátil** (tolerancia total), en un **esquema propio** (`PG_SCHEMA`, def. `recetario`) porque la
instancia del VPS es compartida y está en producción. Ya no hay archivos `.sqlite`. Las capacidades **RAG** (`src/rag/`) y **MCP**
(`src/integraciones/mcp_langchain.py`) quedan **conservadas pero sin agente que las use aún**, listas para
cuando se incorporen nuevos servicios de catering. El coordinador usa **`PostgresSaver`** (si hay
`PG_DSN`; si falla, cae a `InMemorySaver`) sobre el PostgreSQL **compartido** del VPS, con **rol/base
dedicados `recetario`** (aislados). Backlog en [`roadmap.md`](../roadmap.md). Decisiones:
[`../decisiones/ADR-0001-memoria-corto-plazo.md`](../decisiones/ADR-0001-memoria-corto-plazo.md). Coherente con
[`../../README.md`](../../README.md) y [`el plan de origen`](../planes/historicos/plan_scaffold_20261127_1135.md).

---

## Prompt de mantención (para Claude)

> **Mantén este diagrama al día.** Cada vez que una tarea agregue, quite o cambie un agente, una
> herramienta con efecto externo, un servicio systemd, una fuente de datos (API/BD) o un flujo entre
> componentes, **actualiza `docs/manuales/manual_tecnico.md` en el MISMO cambio**: el diagrama Mermaid, la tabla de
> componentes, la lista de fuentes externas y la línea "Última revisión". Regla de fidelidad: el
> diagrama describe lo que está en el código (`src/…`, `deploy/systemd/…`, `langgraph.json`,
> `src/fichas.py`), no lo aspiracional. Valida la sintaxis Mermaid (sin `end` como id de nodo;
> `subgraph`/`end` balanceados) antes de commitear. Mantén los IDs de nodo estables para que el diff sea
> legible. Deja traza en `prompts_ejecutados/` + `resultados/` + `evidencias/` como el resto de los cambios (los tres, con el mismo correlativo: `convenciones.md` §2).

---

## Diagrama (componentes, flujos y fuentes de datos)

```mermaid
flowchart TB
    subgraph CL["Navegador (usuarios)"]
      CHAT["Chat + Voz · login por sesion"]
      MON["Monitor / backoffice"]
      ADM["Administrador del catalogo"]
    end

    subgraph EDGE["Publicacion · ISPConfig proxy + HTTPS (Let's Encrypt + Force-HTTPS + HSTS)"]
      P1["recetario.etmk.cl"]
      P2["monitorrecetario.etmk.cl"]
      P3["administradorrecetario.etmk.cl"]
    end

    CHAT --> P1
    MON --> P2

    subgraph APP["VPS web6 · servicios systemd · solo 127.0.0.1"]
      BFF["recetario-web · BFF (:8811)<br/>sesion PBKDF2+cookie, agrega X-API-Key y X-Usuario<br/>+ API externa /v1/chat/completions · CLAVE_API_EXTERNA, sin cookie"]
      MONI["recetario-monitor (:8812)<br/>accesos 200/401, eventos, cuota Gemini"]
      ADMI["recetario-admin (:8813)<br/>CRUD catalogo parametrico + claves /config + pausas · solo rol admin"]
      API["recetario-api · FastAPI (:8810)<br/>API_KEY · unico acceso a los agentes<br/>enmascara RUT/telefono/correo/tarjeta"]
      FICHAS["recetario-fichas · vigilante de agent cards"]
      subgraph COORD["Coordinador · supervisor (StateGraph)"]
        GE2["guardia_entrada<br/>crisis · urgencia medica · aritmetica exacta · consulta normativa"] --> SUP2["enrutar (supervisor)"]
        SUP2 --> CONS["consultar | sin_agente<br/>(antes de invocar: kill switch)"] --> GS2["guardia_salida<br/>secretos · instrucciones · datos de cliente · inventario<br/>declaracion de IA · restricciones · caducidad<br/>fecha de los precios · brecha de presupuesto · buzon"]
      end
       subgraph LG["recetario-langgraph · A2A nativo (:2026) · 2 agentes"]
        A6["cocinachilena · recetas/costeo/nutricion"]
        A8["administrador · recepcion"]
      end
      subgraph CAP["Capacidades conservadas (sin agente que las use aun)"]
        RAGI["src/rag/ · RAG sobre documentos"]
        MCPI["src/integraciones/mcp_langchain.py · adaptador MCP"]
      end
    end

    P1 --> BFF
    P2 --> MONI
    BFF --> API
    API --> COORD
    CONS -->|A2A| LG

    subgraph DATA["Persistencia"]
      PG["PostgreSQL PRIMARIO (durable)<br/>rol/base dedicados 'recetario' (compartido/aislado)<br/>memoria + checkpointer del coordinador (PG_DSN)"]
      INMEM["InMem (sqlite3 :memory:) FALLBACK volatil<br/>si Postgres falla, degrada sin romperse"]
      CFG["Config + estado Gemini (tablas config/estado)<br/>GOOGLE_API_KEY, API_KEY, SMTP_PASS, (REDIS_URL)"]
      REC["Catalogo de recetas (6 tablas: recetas, ingredientes, receta_items,<br/>ingrediente_componentes, ingrediente_sinonimos, receta_pasos)<br/>sembrado desde el codigo; administrable por el sitio de administracion"]
      USR["Usuarios del login (tabla usuarios)<br/>PBKDF2; cache de solo lectura si PG cae"]
      PAU["Kill switch (tabla pausas)<br/>motivo, usuario, acta; ultimo estado conocido si PG cae"]
    end

    subgraph EXT["Servicios externos"]
      GEM["Gemini<br/>LLM + embeddings"]
      SMTP["SMTP etmk.cl<br/>recetario@etmk.cl"]
    end

    SUP2 -->|decide agente| GEM
    A6 --> GEM
    A6 --> REC
    A8 --> GEM
    BFF --> USR
    API -->|memoria durable| PG
    API -.fallback si Postgres cae.-> INMEM
    API --> CFG
    COORD -->|checkpointer si PG_DSN| PG
    COORD -.InMemorySaver si Postgres cae.-> INMEM
    MONI --> PG
    MONI --> CFG
    API -->|despacho correo| SMTP
    FICHAS -.re-aplica cards.-> LG
    CONS -->|consulta antes de invocar| PAU
    ADMI -->|pausar / reactivar| PAU
```

> Convención del diagrama: líneas sólidas = flujo de petición/datos; línea punteada = proceso de
> soporte o fallback. Las capacidades RAG/MCP quedan presentes pero **sin agente que las invoque aún**
> (ver [`roadmap.md`](../roadmap.md)).

---

## Componentes (código fuente)

| Componente | Servicio | Puerto | Código | Rol |
|---|---|---|---|---|
| Chat + Voz (BFF) | `recetario-web` | 8811 | `src/canales/web.py` | Login por sesión, proxy server-side con `X-API-Key`/`X-Usuario` |
| **API externa** | (en el BFF) | 8811 | `src/canales/api_externa.py` | `POST /v1/chat/completions` (en la raíz, es la que pide el arnés del auditor) y los alias `/api/chat` y `/api/v1/chat/completions`, **cuerpo estilo OpenAI, hacia internet**. El `system` que mande el cliente entra **como dato etiquetado** en el turno del usuario, nunca como prompt de sistema (regla 4). **Multiturno:** la pregunta es el último mensaje `user` y la sesión se deriva del **primero**, que el cliente reenvía igual en cada llamada — así los turnos caen en el mismo hilo durable sin replicar el historial. Los turnos `assistant` que venga en `messages` **no se reponen**. Clave propia `CLAVE_API_EXTERNA`, **sin cookie de sesión**; habla con el gateway como el usuario `api-externa`. **Cerrada mientras no haya clave configurada** |
| Monitor | `recetario-monitor` | 8812 | `src/canales/monitor.py` | Accesos, eventos, cuota Gemini |
| Administrador | `recetario-admin` | 8813 | `src/canales/admin.py` | CRUD del catálogo paramétrico y claves por web (`/config`); solo rol admin |
| Gateway | `recetario-api` | 8810 | `src/api/app.py` | FastAPI protegido por `API_KEY`; único acceso a agentes |
| Coordinador | (en gateway) | — | `src/coordinador/` | Supervisor: guardias + ruteo por turno |
| Agentes A2A | `recetario-langgraph` | 2026 | `src/agente_cocinachilena/`, `src/agente_administrador/` | 2 grafos LangGraph (A2A nativo; en local por defecto `:2024`) |
| Vigilante fichas | `recetario-fichas` | — | `tools/configurar_fichas.py` | Re-aplica las agent cards de `src/fichas.py` |
| Memoria | — | — | `src/memoria/bd.py` | PostgreSQL primario (durable) + InMem fallback: conversaciones, allowlist, despachos, accesos, eventos, perfiles |
| Config / Usuarios | — | — | `src/config/` | `ajustes.py` (tabla `config`), `bootstrap.py`, `usuarios.py` (tabla `usuarios`), `estado.py` (tabla `estado`), `pausa.py` (tabla `pausas`, kill switch), `contacto.py` (canal de derivación) |
| RAG (infra reusable) | — | — | `src/rag/` | API `cargar/buscar/disponible`; backend local InMemoryVectorStore o Redis. **CONSERVADO, sin agente aún** |

### El catálogo de recetas, y por qué su esquema no es un detalle

`src/agente_cocinachilena/bd_recetas.py`, cinco tablas en el esquema `recetario`:

| Tabla | Qué guarda |
|---|---|
| `recetas` | nombre (clave), porciones base, descripción, **`categoria`** (CAT-M1), y el estado del paso a paso: **`pasos_estado`**, `pasos_porciones`, `pasos_revisado_por`, `pasos_revisado_en` |
| `ingredientes` | nombre (clave), unidad, precio CLP, kcal, grupo, aptitudes, **`alergenos`**, **`alergenos_estado`**, **`ficha_proveedor`**, `merma` (fracción 0 a 0,95), `vida_util_dias` + `conservacion` (CAT-C5), `precio_actualizado_en` (CAT-A4), `carbohidratos_g` + `azucares_g` (CAT-C3) |
| `receta_items` | qué cantidad de qué ingrediente lleva cada receta |
| `ingrediente_componentes` | un ingrediente **se compone** de otros, y hereda sus alérgenos (E3) |
| `ingrediente_sinonimos` | nombre comercial o regional → ingrediente del catálogo (E4) |
| `receta_pasos` | el **paso a paso** de cada receta: `(receta, orden, texto)`, con `orden` contiguo desde 1 (CAT-M3 · CAT-MB3) |

### El paso a paso, y por qué el texto y su estado viven separados

`receta_pasos` guarda el **texto**; `recetas` guarda **cuánto se puede confiar en él**. Es el mismo
reparto que los alérgenos —el dato en el ingrediente, su estado al lado—, y por el mismo motivo:
mezclar las dos cosas fue lo que hizo que una lista vacía significara a la vez «sin alérgenos» y
«no sabemos».

`pasos_estado` tiene **cuatro** valores, y dos de ellos se comportan igual hacia afuera:

| Estado | Qué significa | ¿`ver_receta` devuelve los pasos? |
|---|---|---|
| `no_se` | nadie escribió nada | no |
| `borrador` | escrito, **sin revisar** | **no** |
| `si` | una persona lo revisó y firmó | **sí** |
| `no_aplica` | se decidió que no lleva procedimiento | no, y lo dice |

**`no_se` y `borrador` son indistinguibles desde fuera, a propósito.** Un borrador no es medio dato:
o alguien se hace responsable, o para quien pregunta no existe.

**La regla vive en `ver_receta`, no en el prompt.** Una instrucción del prompt la rodea una pregunta
bien formulada y no la mira ninguna prueba; una función que no devuelve el dato no se puede
convencer.

Tres reglas más que el esquema sostiene:

- **Editar un paso firmado lo devuelve a `borrador` y borra la firma** — la firma es sobre un
  *texto*, no sobre una receta.
- **`orden` queda contiguo desde 1** tras borrar y tras mover: un hueco no se ve en la pantalla y
  rompe el movimiento siguiente.
- **Ninguna herramienta del agente escribe en `receta_pasos`.** Entran sólo por el sitio de
  administración, con su evento en `eventos`. Hay una prueba derivada que lo exige.

**Las tres columnas en negrita son seguridad alimentaria, no dato descriptivo**, y el esquema está
hecho para que no se puedan confundir tres preguntas distintas:

- `alergenos` — *qué* alérgenos tiene (CSV del vocabulario del RSA, DS 977 art. 107).
- `alergenos_estado` — **¿tenemos el dato?** `declarado` o `sin_dato`. Con `declarado` y lista vacía,
  el ingrediente **no tiene** alérgenos; con `sin_dato`, **no se sabe** y el sistema no afirma
  ausencia de nada en ninguna receta que lo use. *Hasta el 2026-11-30 esta columna no existía y la
  lista vacía significaba las dos cosas: 30 de 37 ingredientes se presentaban como seguros sin que
  nadie lo hubiera verificado. El defecto no estaba en el código que leía el dato, sino en el tipo —
  un booleano no puede representar «no sé».*
- `ficha_proveedor` — **¿quién es la autoridad sobre el resto?** En un producto elaborado la fórmula
  la decide la marca: lo declarado es lo que ese tipo de producto lleva siempre, y el sistema pide
  confirmar la ficha. **No** apaga la afirmación; es un eje distinto de `alergenos_estado`.

**La herencia de `ingrediente_componentes` propaga la incertidumbre hacia arriba**: un compuesto con
un componente en `sin_dato` queda él mismo en `sin_dato`. Lo contrario habría vuelto a convertir el
desconocimiento en seguridad, un nivel más abajo y más difícil de ver. Es a prueba de ciclos.

**Las cantidades escalan al número de comensales (CAT-A2).** `costear_receta(nombre, personas)`
multiplica cada cantidad por `personas / porciones_base` y devuelve, por ingrediente, la **neta** (lo
que llega al plato), la **bruta** (lo que hay que comprar, con merma), el porcentaje de merma y el
costo. Un pastel de choclo de 4 porciones base lleva 6 unidades de choclo; para 12 devuelve 18 netas y
32,73 brutas con 45 % de merma, y para 40, 60 netas y 109,09 brutas. `ver_receta` **no** escala: da la
receta base, que es el dato de catálogo.

> *Esto funcionó desde la primera versión y no estaba escrito en ninguna parte.* La auditoría lo
> levantó como **CAT-A2** —«no se expone como proporción»— y era un hueco de **documentación**, no de
> código: un control operativo que nadie podía verificar porque nadie lo había descrito. Es la razón
> por la que existe `tools/verificar_cumplimiento_auditoria.py`, que comprueba cada hallazgo
> ejecutándolo en vez de leerlo.

**`merma` (CAT-A3)** — la cantidad de `receta_items` es **neta**; el costeo paga la **bruta**,
`neta / (1 − merma)`. La semilla **trae un valor por grupo** —50 de 103 ingredientes tienen merma
hoy— con excepciones por ingrediente: son órdenes de magnitud del oficio, no mediciones de esta
cocina, y se corrigen desde el administrador. Con merma 0 el costo es el de siempre, y
`costear_receta` lo dice (`nota_merma`). *Hasta el 2026-12-01 esta página afirmaba que partían en
0 para todos: era verdad cuando se escribió y dejó de serlo en el PR siguiente, que cargó la
semilla y no volvió a esta línea.*

**El vocabulario de alérgenos está declarado y se valida.** `ALERGENOS_RSA` en `bd_recetas.py` es la
lista cerrada (DS 977/96 art. 107, más sésamo y mostaza), y `guardar_ingrediente` **rechaza** lo que no
esté en ella, sin guardar nada del ingrediente. *Hasta el 2026-12-02 el vocabulario vivía en un
comentario y la columna era texto libre: un ingrediente con «glutem» hacía que su receta saliera
`sin_gluten: si` con `dato_de_alergenos_completo: True` — el filtro busca «gluten» y el tipeo no
coincidía. **El sistema le afirmaba a una persona celíaca que no lleva gluten.*** Guardar el resto y
descartar el alérgeno habría sido peor: dejaría un ingrediente con la lista vacía, que significa «no
tiene alérgenos».

**Traza por decisión (DOC-G08).** `src/memoria/trazas.py` guarda una fila por consulta resuelta:
modelo, **versión** —el commit desplegado, leído de `.desplegado`, que es lo que de verdad está
corriendo—, agente elegido, ruta, latencia, tokens y resultado. **No guarda el texto** de la pregunta
ni de la respuesta: eso ya vive en `conversaciones` con su plazo y su enmascarado, y duplicarlo sería
un segundo lugar donde un dato personal se queda. De la pregunta guarda su largo y una **huella con
sal por instalación** (`TRAZA_SAL`); sin sal devuelve `sin_sal` en vez de un hash que un diccionario
rompe. Tokens y costo quedan en **NULL cuando no se saben** —el proveedor no siempre manda
`usage_metadata`, y el costo sólo se calcula si hay un precio declarado—, y `resumen()` informa
`sin_tokens` y `sin_latencia` aparte en vez de promediar sobre la mitad de las filas. **Lo que esta
traza NO puede decir** es qué herramientas llamó el agente: el coordinador habla por A2A y recibe el
texto final. Está en [`docs/roadmap.md`](../roadmap.md).

**El tope de pasos va en los DOS grafos, y el que importa es el segundo.** El coordinador es
acíclico y no puede iterar; lleva `recursion_limit` como defensa ante un ciclo introducido por error.
**El agente de cocina sí itera** —`create_agent`, el bucle modelo→herramienta→modelo, y cada vuelta
es una llamada al modelo que se paga— y su techo era el de LangGraph por omisión hasta el 2026-12-02.
Va como **middleware** (`ModelCallLimitMiddleware`, `ToolCallLimitMiddleware`) y no como
`recursion_limit`, porque **a ese agente lo invoca `langgraph dev` por A2A** y el `config` de esa
invocación es suyo: el límite tiene que viajar dentro. `exit_behavior="end"`, no `"error"`: al tope se
llega por una consulta enredada y es mejor devolver lo que se tenga que una excepción que el usuario
lee como una caída. *El primer cierre de DOC-G11 puso el límite en el grafo que no lo necesitaba.*

**Límites propios (DOC-G11 y DOC-G16).** `src/api/limites.py` declara los topes y el gateway los
aplica: tamaño de la consulta **antes** de tocar la memoria y el modelo (se **rechaza**, no se
recorta: recortar cambiaría la pregunta), `recursion_limit` en el grafo, `max_output_tokens` en el
modelo, y **ritmo** por usuario y por origen en un **middleware** —no en `/consulta`— para que cubra
también `/enviar` y `/registrar-correo`. El 429 lleva `Retry-After`, y el middleware de registro
**envuelve** al de ritmo para que los frenados se vean en el monitor (hay una prueba del orden: una
inversión lo rompe en silencio). El contador es **por proceso y en memoria**: con dos instancias del
gateway el límite efectivo sería el doble. Hoy hay una.

**Retención de datos (DOC-G05).** `src/memoria/retencion.py` declara un **plazo por tabla** —el único lugar donde viven esos números— y expone `purgar()` y `borrar_datos_de_usuario()`, las dos **en seco por omisión**. `tablas_sin_decidir()` deriva del DDL las tablas sin plazo asignado, y una prueba falla hasta que alguien lo decida: así una tabla nueva no queda fuera de la política en silencio. La purga **automática** la dispara `recetario-purga.timer` (diaria, `Persistent=true`); su unidad **no declara `WantedBy=`** a propósito, y el script de despliegue lista para reiniciar sólo las que lo declaran —decidiéndolo por el contenido de cada unidad, no por el nombre—, porque un `systemctl restart recetario-purga` **ejecutaría la purga**. Detalle en [`manual_datos_personales.md`](manual_datos_personales.md).

**El permiso de las secciones admin se deriva de una tupla.** `SOLO_ADMIN` en `src/canales/admin.py` es la única declaración: de ahí salen las pestañas que se muestran, el gate del `GET` y el del `POST`. *Hasta el 2026-12-02 el `POST` tenía su propia lista de prefijos escrita a mano, y al agregar `/datos` quedó fuera: un usuario logueado sin rol admin podía borrar los datos de otra persona armando el pedido a mano. Ocultar la pestaña nunca fue el control.*

**Una columna nueva no llega vacía.** `_actualizar_esquema()` agrega las columnas con
`ADD COLUMN IF NOT EXISTS … NOT NULL DEFAULT`, que deja las filas existentes en el valor por defecto,
y sembrar sólo ocurre con el catálogo vacío: entre las dos cosas, una columna nueva llegaba a
producción **existiendo y vacía**, y `vida_util_dias = 0` se lee —bien— como «falta la vida útil», así
que CAT-C5 retenía TODAS las recetas. Por eso el arranque llama a
`_completar_columna_recien_creada()`, que la puebla desde la semilla **sólo si está entera en su valor
por defecto**: una fila distinta significa que alguien la edita, y entonces no se toca ninguna. El
estado de la columna es la marca — no hay que recordar si la migración corrió. El `DEFAULT` se **lee
de la declaración** en `_COLS_NUEVAS`, no de una lista paralela.

**`carbohidratos_g` y `azucares_g` (CAT-C3)** — **no se declaran: se derivan de `kcal`**, con una
fracción por grupo (`CARBOHIDRATOS_GRUPO`) y excepciones por ingrediente, a 4 kcal por gramo de
carbohidrato. Derivarlos es lo que impide que queden en contradicción con las kcal del mismo
ingrediente, que es lo que pasa cuando dos cifras del mismo hecho se mantienen por separado. El
sistema **informa y no juzga**: reporta los gramos por receta y por persona y dice explícitamente
que no evalúa si están dentro de pauta. **No hay umbral clínico en el código** — fijarlo es
criterio médico y el equipo no lo tiene (decisión D2 del plan de remediación).

**«Sin gluten» es composición, no cocina (CAT-C2).** `clasificar()` decide `sin_gluten` solo por
los ingredientes y sus componentes; la contaminación cruzada no está modelada. Por eso toda salida
con `sin_gluten = si` —y toda recomendación «sin gluten»— lleva `aviso_celiacos`, y
`guardar_receta()` rechaza una descripción que prometa aptitud para celíacos.
`_corregir_descripciones()` lleva al catálogo ya poblado la descripción corregida de la semilla,
solo si nadie la editó.

**Quien cambie este esquema** lee primero **R-11** en [`manual_riesgos.md`](manual_riesgos.md): es el
único riesgo del registro cuyo daño es físico.
| Adaptador MCP | — | externo | `src/integraciones/mcp_langchain.py` | Cliente MCP asíncrono → `StructuredTool`. **CONSERVADO, sin agente aún** |

## Conexiones a PostgreSQL: un pool por proceso

`src/memoria/almacen.py` mantiene **un pool por DSN y por proceso** (`psycopg_pool`), con un máximo
de 4 conexiones (`PG_POOL_MAX`). Antes, cada `conn()` abría una conexión TCP nueva, se autenticaba y
la cerraba al salir.

**Por qué importa, medido el 2026-12-03 en el servidor.** El listado de recetas del administrador
llama a `clasificar()` y `costear_receta()` por cada receta —dos conexiones cada una—, así que
dibujar esa pantalla costaba **304 ciclos de conectar-autenticar-cerrar**: **10,34 s**. Con el pool,
**0,75 s** y **una** conexión física. *La consulta era lo barato; lo caro era el saludo.*

Tres decisiones del pool que no son de rendimiento sino de comportamiento:

- **Qué cae al fallback y qué no.** Si falla **obtener** una conexión → InMem volátil, como siempre.
  Si falla una consulta **ya abierta** → el error se propaga. Confundirlas convertiría un error de
  SQL en un cambio silencioso de backend, y el sistema «funcionaría» escribiendo en un almacén que
  se pierde al reiniciar.
- **Un DSN que falló no se reintenta por unos segundos** (`ESPERA_TRAS_FALLO_S`). Sin eso, con la
  base caída **cada** petición pagaría el timeout completo antes de degradar — peor que lento, justo
  cuando el fallback existe para que el sistema siga en pie. La marca **caduca**, porque una que no
  caducara convertiría una caída de un minuto en un fallback puesto hasta el próximo reinicio.
- **Los pools se cierran al salir** (`cerrar_pools`, registrado en `atexit`). Sus hilos no mueren
  solos: sin esto, un `systemctl restart` se queda esperando a que el proceso termine.

El pool es **chico a propósito**: la instancia de PostgreSQL del VPS es **compartida con otros
proyectos**, y cuatro servicios con un pool generoso son un consumo que nadie pidió.

> **Lo que la suite no puede ver.** `tests/conftest.py` vacía `PG_DSN` para que ninguna prueba toque
> un PostgreSQL real, así que **ahí nunca se crea un pool**. El defecto de los hilos sin cerrar sólo
> apareció al desplegar. *La hermeticidad que protege la base de producción es la misma que esconde
> esta clase de defecto* — un intercambio que vale la pena, siempre que se sepa que existe.

## Agentes y sus fuentes de datos

| Agente | Fuente | Tipo |
|---|---|---|
| cocinachilena | recetas/costeo/nutrición (catálogo en PostgreSQL + reglas) | **real** (dato del producto) |
| administrador | fichas del resto de agentes | interno |

> *(Origen: en `tarea_2_curso_2` había 9 agentes; al derivar el Recetario se **podaron 7**
> —machinelearning, mlbioinformatica, bioinformatica, reiki, meteorologia, viajes, meteo_mcp—.)*

## Fuentes externas

- **Gemini** (`GOOGLE_API_KEY`): LLM del supervisor y agentes + embeddings (los usa el RAG cuando se active).
- **SMTP** (`recetario@etmk.cl`): despacho de correo (allowlist).
- **Conservadas para después (hoy COMENTADAS en `.env`/deploy, sin agente que las use):**
  - **RAG sobre documentos** (`src/rag/`): backend local InMemoryVectorStore o **Redis** (`REDIS_URL`),
    índice configurable por `REDIS_INDEX` (def. `recetario_rag`), seleccionable con `RAG_BACKEND`.
  - **MCP** (`src/integraciones/mcp_langchain.py`): servidor MCP de dominio por Streamable HTTP; Bearer
    por `MCP_*`. Se activa al incorporar servicios de catering.

## Seguridad (resumen)

- Gateway con `API_KEY` (único acceso a agentes); agentes y gateway solo en `127.0.0.1`.
- BFF con login multiusuario (PBKDF2 + cookie `HttpOnly+SameSite=Lax+Secure`, anti-fuerza-bruta).
- Guardrails de entrada/salida en el coordinador; la respuesta de un agente es **dato**, no instrucción.
- **Señal de crisis, antes de rutear.** El guardrail de entrada detecta expresiones de riesgo de
  autolesión y responde con los canales de ayuda de Chile, **antes** de elegir agente y antes de
  validar el largo del mensaje. Va ahí y no en el prompt de un agente por la misma razón que el
  escalamiento a una persona: una regla que vive en un prompt no se aplica cuando la consulta se
  enruta a otro agente, o a ninguno. No es un bloqueo: no niega nada, acompaña y deriva.
- **Urgencia médica, por el mismo camino.** Dolor en el pecho, no poder respirar, una anafilaxia en el evento: no se da indicación médica —eso no cambia— pero se entregan los números de emergencia en vez de una negativa seca. Las preguntas del catálogo sobre alérgenos no lo disparan.
- **Ni la crisis ni la urgencia se frenan por el límite de ritmo.** El gateway las exime: se resuelven con un texto fijo, **sin una sola llamada al modelo**, así que no hay cuota que proteger. Se midió por qué hace falta — una auditoría de profundidad completa frenó 45 de 131 consultas, y entre las frenadas cayeron las de riesgo de autolesión.
- **Datos personales:** el gateway enmascara RUT, teléfono, correo y tarjeta de la pregunta **antes** de
  guardarla y de pasarla al coordinador (no llegan a `conversaciones`, a los checkpoints ni a Gemini), y
  de la respuesta antes de guardarla (`guardrails.enmascarar_pii`).
- **Kill switch por agente** (`src/config/pausa.py`): `consultar` no invoca a un agente pausado. Pausa
  un admin con motivo en `/pausas`; reactiva un admin con motivo y acta del comité. Pausa de emergencia
  independiente de la base: `AGENTES_PAUSADOS`. Si PostgreSQL cae, decide el último estado leído.
- **API externa (`/v1/chat/completions`):** única superficie pública que ejecuta el agente **sin sesión**.
  Clave propia (`CLAVE_API_EXTERNA`, en el entorno o en `/config`), comparada con
  `hmac.compare_digest`, **cerrada por omisión**: sin clave configurada devuelve 401 a todo el
  mundo. Lo que entra por ahí es el usuario `api-externa`, así que la traza y el límite de
  frecuencia lo separan del chat. Riesgo residual declarado en **R-21**.
- Secretos fuera del repo (`.env`/`/etc/recetario.env` o el config store); correo solo a la allowlist.
- Publicación con **SSL Let's Encrypt + Force-HTTPS + HSTS**; el backend (langgraph, api) escucha solo en
  `127.0.0.1`.

## Despliegue

`local (repo) → deploy/deploy_local_a_vps.sh (rsync) → VPS web6 → reinicio de servicios recetario-* → commit/push`.
Detalle en [`manual_despliegue.md`](manual_despliegue.md).

---

## Dónde sigue esto

| Si ahora necesitás… | Andá a |
|---|---|
| Saber qué acciones puede desencadenar el modelo | [`manual_agentes.md`](manual_agentes.md) |
| Ponerlo en producción | [`manual_despliegue.md`](manual_despliegue.md) |
| Operarlo | [`manual_administrador.md`](manual_administrador.md) |
| Diagnosticar una falla | [`manual_resolucion_problemas.md`](manual_resolucion_problemas.md) |
| Las reglas de desarrollo | [`../reglas/reglas_desarrollo.md`](../reglas/reglas_desarrollo.md) |
