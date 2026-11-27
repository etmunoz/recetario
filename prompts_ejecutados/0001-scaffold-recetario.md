<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0001-scaffold-recetario.md`
> **Objetivo:** Registro 0001 — instrucción ejecutada para construir el scaffold del Recetario.
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
<!--/encabezado-grupo-->

# Registro 0001 · Prompt ejecutado — Scaffold del Recetario

**Fecha:** 2026-11-27 · **Sesión:** construcción inicial (derivación desde `tarea_2_curso_2`).

## Instrucción del usuario (verbatim, lo esencial)

> «dale ahora, arranca, y cuando ya tengas el tema estabilizado, me voy a la nueva sesión para seguir
> ahí, después de que documentes en un reporte de bitácora, todo, completamente todo lo realizado.»

Precedida de las decisiones ya acordadas y escritas en [`PLAN.md`](../PLAN.md):

- Crear la repo **privada** `etmunoz/recetario` ("Recetario para Servicios de Catering").
- **Copia parcial** de `tarea_2_curso_2`: conservar **toda la arquitectura** (coordinador/supervisor,
  gateway FastAPI, web+voz, correo, monitor, memoria, guardrails, capacidades RAG/MCP) y dejar **un solo
  agente funcional** (`cocinachilena`) + `administrador`; **podar los otros 7**.
- **Memoria persistente: TODO a PostgreSQL** (store de la app + checkpointer del coordinador), con
  **InMem como fallback** cuando la conexión a Postgres falle (tolerancia total). PostgreSQL es un
  servicio **compartido** de la VPS → rol/base **dedicados** `recetario`.
- Migrar el agente de cocina **tal cual** (rebranding a `agente_recetario` queda para el backlog).
- Conservar librerías/capacidades de **Redis y MCP** (se usarán después); no implementarlas aún.
- Desplegar **aislado** en la VPS (sin tocar `t2c2-*`): servicios `recetario-*`, puertos
  **2026/8810/8811/8812** (verificados libres en el server), publicación **`recetario.etmk.cl`** +
  **`monitorrecetario.etmk.cl`**. El usuario hace la config de ISPConfig con guía puntual.

## Alcance de este registro

Construir el scaffold completo siguiendo `PLAN.md` §5 (Fases 1–6), estabilizarlo (tests verdes) y dejar
este reporte de bitácora. La respuesta detallada está en
[`respuestas/0001-scaffold-recetario.md`](../respuestas/0001-scaffold-recetario.md).
