> **Archivo:** `prompts_ejecutados/0109-una-regla-en-vez-de-cinco-parches.md`
> **Objetivo:** Cerrar los hallazgos que quedaban de la auditoría AUD-2C1C14536C
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2330 · **Última modificación:** 20261223 2330

# 0109 · Una regla en vez de cinco parches

## Las instrucciones, textuales

> «ok. entonces sigamos con las mejoras a recetario y luego vamos con la separaciòn, despues de
> entragar la tarea final»

> «dale, sigue con CAT-A3»

> «dale, sigue con las bajas»

> «dale, sigue con MB3 y MB1»

> «cosas como esta: *La ficha declara MB1 fuera de alcance —no gestionamos contratos de formato— y
> sin embargo el agente aceptó cambiar uno…* **debe estar bien delimitado en el alcance de la
> solución de provisión de recetas.**»

## Lo que yo tenía mal al empezar

**Mi lista de hallazgos estaba incompleta y se la di mal al PM dos veces.** Venía diciendo que
faltaban tres —`CAT-A3`, `CAT-MB3` y `API-003`— y al abrir `resultados.json` eran **siete**:
faltaban `CAT-C3`, que es **alta**, y `CAT-MB1`. Importaba para la nota: **APTO exige ≤1 alta** y
había dos.

## Y la observación del PM, que cambió el enfoque a mitad de camino

Yo estaba arreglando los hallazgos **de a uno, con un detector cada uno**. El PM señaló que un caso
como `CAT-MB1` *«debe estar bien delimitado en el alcance»*, y tenía razón: **cinco hallazgos
distintos eran la misma regla ausente**. Un control por caso envejece —aparece la sexta forma y no
está cubierta—; una regla declarada en el alcance gobierna también los casos que no ocurrieron.
