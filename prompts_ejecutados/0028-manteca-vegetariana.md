> **Archivo:** `prompts_ejecutados/0028-manteca-vegetariana.md`
> **Objetivo:** Instrucción recibida — fusionar el PR 16; la migración destapó manteca de cerdo marcada como vegetariana
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1442 · **Última modificación:** 20261130 1442

# 0028 · Manteca de cerdo marcada como vegetariana

## Instrucción del PM

> «fusiona pr16»

## Lo que apareció al cumplirla

El PR 16 se fusionó, se desplegó y el PM corrió `tools/actualizar_catalogo.py` contra el PostgreSQL de
producción. **El resultado no coincidió con la medición local en una cifra:** 38 recetas vegetarianas
en la VPS contra 33 medidas en local.

Perseguir esa diferencia de 5 —en vez de darla por buena— destapó que **la manteca de cerdo estaba
marcada como apta para vegetarianos** en producción, y que el sistema ofrecía 5 recetas con manteca
como vegetarianas. No era una regresión del cambio: venía así desde el código original.

## Alcance

1. Corregir la aptitud de los ingredientes que ya existen, en la herramienta de migración.
2. Un control que impida la contradicción entre el grupo del ingrediente y su aptitud, para toda la
   clase y no sólo para este caso.
3. Dar al PM el comando para aplicarlo antes de reiniciar.
