> **Archivo:** `prompts_ejecutados/0055-traza-y-limites.md`
> **Objetivo:** Fase 4 · los tres medios: traza por decisión, límites propios y ritmo
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1720 · **Última modificación:** 20261202 1830

# 0055 · Fase 4 · DOC-G08, DOC-G11 y DOC-G16

## Instrucciones del PM, en orden

> «fusiona el 42 y sigue con los tres medios»

Y a mitad del trabajo, la que cambió el resultado:

> «q nos falta, que no explicas en relaciòn a eso????»

Y al final:

> «confirmo los números y cierra el g08 con la excepción»

## Qué hizo la segunda

Me obligó a buscar lo que no estaba diciendo, y ahí apareció **un defecto de diseño propio** que
ninguna prueba mía iba a encontrar, porque mis pruebas medían lo que yo había pensado: el límite «por
origen» era un **techo global disfrazado**. El gateway escucha sólo en loopback y el chat entra por el
BFF, así que todos los usuarios llegan con el mismo origen.

No fue una pregunta sobre el código: fue una pregunta sobre **qué estaba dejando fuera del relato**.
