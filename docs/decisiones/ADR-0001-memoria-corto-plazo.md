<!--encabezado-grupo-->
> **Archivo:** `docs/decisiones/ADR-0001-memoria-corto-plazo.md`  
> **Objetivo:** Decisión de arquitectura — memoria de corto plazo del coordinador (checkpointer)  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261119 1030 · **Última modificación:** 20261127 1245
<!--/encabezado-grupo-->

# ADR-0001 · Memoria de corto plazo del coordinador

- **Estado:** ACEPTADA (2026-11-19) · **ACTUALIZADA:** el coordinador usa `PostgresSaver` como
  checkpointer **PRIMARIO (durable)** con `InMemorySaver` de **fallback** (tolerancia total) — ver
  [§ Actualización](#actualización--checkpointer-postgres-primario-con-inmem-de-fallback).
- **Contexto:** implementación del seguimiento durable · checkpointer PostgreSQL · relacionados: fallos del sitio

## Contexto

El **coordinador** (supervisor que compila nuestro código y corre dentro de `recetario-api`) necesita
**memoria de corto plazo** del hilo de conversación para que las preguntas de **seguimiento**
("¿y el costo por persona?") se mantengan con el agente del turno anterior. El grafo del coordinador se
compilaba con `InMemorySaver`, que guarda el estado del hilo (mensajes + `ruta`) **en RAM del proceso**.
Problema: ese estado **se pierde en cada reinicio** del servicio (y reiniciamos seguido en los
despliegues), y no sería consistente si `recetario-api` corriera con varios workers.

> Nota: los agentes corren bajo `langgraph dev` (`langgraph-api`), que tiene su **propia** persistencia
> de hilos. Esta decisión aplica SOLO al grafo del coordinador, que no usa ese runtime.

## Opción evaluada y DESCARTADA — `SqliteSaver` de LangGraph

Checkpointer persistente nativo (`langgraph.checkpoint.sqlite.SqliteSaver`). **No se puede usar con
nuestra versión de LangGraph.**

**Matriz de versiones instalada (VPS, 2026-11-19):**

| Paquete | Versión |
|---|---|
| langgraph | **1.2.20** |
| langgraph-checkpoint | **4.3.1** |
| langgraph-api | 0.17.1 |
| langgraph-sdk | 0.4.14 |
| langgraph-cli | 0.4.42 |
| langgraph-swarm | 0.1.0 |

**Incompatibilidad comprobada:** `langgraph-checkpoint-sqlite` (último, 2.0.11) **pinnea
`langgraph-checkpoint` 2.x**, una línea **anterior** a la 4.3.1 que requiere nuestro `langgraph` 1.2.
Al intentar instalarlo, `uv` **degradó** `langgraph-checkpoint 4.3.1 → 2.1.2` (rompería el runtime):

```
+ aiosqlite==0.22.1
- langgraph-checkpoint==4.3.1
+ langgraph-checkpoint==2.1.2
+ langgraph-checkpoint-sqlite==2.0.11
+ sqlite-vec==0.1.9
```

Se **revirtió de inmediato** (`langgraph-checkpoint 2.1.2 → 4.3.1`) y se verificó el runtime sano
(`/salud` = 200). Evidencia completa en `evidencias/EVIDENCIAS.md` (Anexo 9).

**¿Y subir LangGraph a 2.x para habilitarlo?** Descartado por ahora: tocaría **todo el runtime A2A**
(`langgraph-api`/`langgraph dev` que sirve los agentes, `langgraph-cli`, `langgraph-sdk`,
`langgraph-swarm`), además del coordinador. Es una migración mayor, deliberada y que exige re-probar
todo el sistema; no se justifica solo por el checkpointer. Queda como **backlog**
(`docs/MEJORAS_FUTURAS.md`).

## Decisión

El coordinador usa **`PostgresSaver` como checkpointer PRIMARIO (durable)** para el estado del hilo
(mensajes y la `ruta` que el gateway recorta por turno), con **`InMemorySaver` de fallback** (tolerancia
total). Además **reforzamos la memoria del SEGUIMIENTO con el store `memoria`** (`src/memoria/bd.py`),
también durable sobre PostgreSQL, como respaldo determinista:

1. `src/memoria/bd.py` → `ultimo_agente(sesion)`: lee de la tabla `conversaciones` el agente del último
   turno `asistente` de ese hilo (PostgreSQL primario; InMem si Postgres falla).
2. `src/api/app.py` → el gateway obtiene `ultimo_agente(hilo)` y lo pasa en el `invoke` del coordinador
   como `agente_previo`.
3. `src/coordinador/graph.py` → `Estado.agente_previo`; el nodo `enrutar`, ante un **seguimiento corto**
   (≤6 palabras, patrón «¿y …»), **reusa ese agente** (fuente durable) en vez de re-rutear por palabras
   sueltas. Respaldo: inferirlo de los mensajes del hilo.

Así, aunque `recetario-api` se reinicie a mitad de una conversación, el estado del hilo (si Postgres
está) y el agente del seguimiento **se mantienen correctamente**.

## Consecuencias

- ✅ El estado completo del hilo del coordinador **sobrevive reinicios** del gateway cuando Postgres está.
- ✅ Degrada con gracia: sin Postgres, cae a `InMemorySaver` y el sistema sigue operando (tolerancia total).
- ✅ El seguimiento es **durable** por partida doble (checkpointer Postgres + `agente_previo` del store),
  así que ni un checkpointer volátil lo corta.
- 🔁 **Cuándo revisar:** si se migra a LangGraph 2.x (ver backlog), evaluar un checkpointer persistente
  nativo adicional y retirar el `agente_previo` manual.

## Actualización — checkpointer Postgres PRIMARIO, con InMem de fallback

El descarte de `SqliteSaver` sigue vigente por la incompatibilidad de versiones. Un **dry-run** mostró que
`langgraph-checkpoint-postgres` (3.2.x) **sí es compatible** con nuestro `langgraph-checkpoint` 4.3.1
(0 downgrades), a diferencia del de SQLite. El VPS ya tiene **PostgreSQL** corriendo como servicio
**compartido**, así que no agrega infraestructura nueva.

**Decisión:** el coordinador usa `PostgresSaver` (memoria durable real del hilo) como **opción primaria**
**cuando hay `PG_DSN`** y Postgres responde; **si no, cae a `InMemorySaver`** (regla explícita del grupo:
ante cualquier fallo de Postgres, InMemorySaver). Implementado en `src/coordinador/graph.py::_checkpointer()`:

- `PG_DSN` definido y alcanzable → `PostgresSaver(ConnectionPool(..., timeout=5))` + `.setup()`
  (crea las tablas, idempotente) → etiqueta `postgres`.
- Sin `PG_DSN`, o Postgres caído / credencial mala → `InMemorySaver` → etiqueta `memoria`. El
  `timeout=5` del pool hace que el fallback sea rápido y el arranque del gateway nunca se cuelgue.

**Base/rol dedicados:** PostgreSQL es un servicio **compartido** del VPS; recetario usa **rol `recetario`
+ base `recetario`** (aislados, no toca la instancia de otros proyectos). El `PG_DSN`
(`postgresql://recetario:***@localhost:5432/recetario`) se guarda en `/etc/recetario.env` (nunca en el
chat ni en el repo). La dependencia `langgraph-checkpoint-postgres>=3.2,<4` quedó en `requirements.txt`.

El `agente_previo` del store `memoria` **se mantiene** como respaldo determinista del seguimiento (defensa
en profundidad): aunque el checkpointer sea volátil, el seguimiento no se corta.

**Consecuencias de la actualización:**
- ✅ Con `PG_DSN`, el estado completo del hilo del coordinador **sobrevive reinicios** del gateway.
- ✅ Degrada con gracia: sin Postgres, el sistema funciona con `InMemorySaver` (tolerancia total).
- ✅ Verificado en el VPS: round-trip real contra la base `recetario` (tablas creadas), y las tres rutas de
  selección (`postgres` / `memoria` / fallback por credencial inválida).

## Qué usamos, en una línea

**`PostgresSaver` PRIMARIO si hay `PG_DSN`** (memoria durable del hilo; cae a `InMemorySaver` ante
cualquier fallo) **+** store `memoria` (PostgreSQL primario + InMem fallback) para el `agente_previo` del
turno anterior = **memoria de corto plazo del seguimiento durable, con el estado del hilo persistente
cuando Postgres está y tolerancia total cuando no**.
