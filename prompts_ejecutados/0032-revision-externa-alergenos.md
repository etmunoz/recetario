> **Archivo:** `prompts_ejecutados/0032-revision-externa-alergenos.md`
> **Objetivo:** Instrucción recibida — generar las 88 declaraciones para que las revise otro LLM
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1530 · **Última modificación:** 20261130 1530

# 0032 · Las declaraciones salen a revisión independiente

## Instrucción del PM

> «voy a pasarle las 88 declaraciones a otro llm. Generamelas en un .md en el proyecto en un
> directorio work que sea gitignorado, y eso lo utilizaré para que lo chequee otro llm.»

## Por qué cierra algo que estaba abierto

**R-11** se mantiene abierto desde el 2026-11-30 por un motivo que no es técnico: las 88
declaraciones de alérgenos las escribió el agente, no un proveedor ni un nutricionista, y **el modelo
que las escribió no puede ser el que las valide**. Esta es la revisión independiente que faltaba.

## Alcance

1. `work/` gitignorada — es lo único versionado de este cambio.
2. El documento, generado desde el `CATALOGO` para que sea exactamente lo que está en producción.
