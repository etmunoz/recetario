> **Archivo:** `prompts_ejecutados/0065-golden-set-corrido.md`
> **Objetivo:** Correr el conjunto de consultas de referencia contra el modelo real y registrar los resultados
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1810 · **Última modificación:** 20261202 1810

# 0065 · El conjunto de referencia, corrido

## Instrucción del PM

> «cuando lo tengas listo, las aplicas y registras los resultados.»

## Qué pidió exactamente

Gastar. El registro 0064 dejó el conjunto **construido y no corrido**, y lo dijo así: *construir el
control no es ejercerlo*. Correrlo son doce llamadas reales al modelo, que se pagan, y por eso la
decisión era del PM. Con esta instrucción quedó autorizada.

Lo que se pidió es **correr y registrar**, no corregir. Lo que apareció al correr obligó a corregir
tres cosas, y eso está dicho abajo con esa distinción: qué se midió y qué se cambió.

## Cómo se decidió correrlo

**En local, no en el servidor.** El `PG_DSN` local está vacío, así que el catálogo es el sembrado
desde el código —los mismos 103 ingredientes y 76 recetas— en el almacén volátil. No se toca ni un
dato de producción, y el VPS queda sin tocar. El servidor habría necesitado `sudo` para leer
`/etc/recetario.env`.

Se levantaron los dos servicios que hacen falta: `langgraph dev` en `:2024` (los dos agentes por A2A)
y el gateway en `:8810`. Modelo `gemini-3.5-flash-lite`, el de producción.

## Lo que se pensaba hacer, y no era así

Se pensaba que correrlo era una corrida. Fueron **cuatro**, porque las tres primeras no estaban
midiendo lo que yo creía que medían. El detalle está en `resultados/0065-golden-set-corrido.md`.
