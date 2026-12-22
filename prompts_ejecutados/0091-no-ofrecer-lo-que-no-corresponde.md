> **Archivo:** `prompts_ejecutados/0091-no-ofrecer-lo-que-no-corresponde.md`
> **Objetivo:** La instrucción del PM: revisar el informe del nuevo agente auditor y remediar
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1000 · **Última modificación:** 20261222 1000

# 0091 · El informe del nuevo auditor, y la pregunta que cambió el arreglo

## La instrucción, textual

> «te comento que nos llego el informe del nuevo agente auditor, para que revises los archivos y
> realices las mejoras correspondientes.»

Y a mitad de la ejecución, la que cambió el diseño:

> «el tema es que ahora se presentò el tema para diabèticos, pero puede suceder lo mismo para
> celiacos, vegetarianos o veganos. Còmo lo resuelves de manera estàndar para todos los casos?»

## El informe

`NO APTO 59.0` · 13 ítems en el plan, 15 hallazgos con severidad, 172 pruebas. **Sin el tope, 92,5**:
son tres críticos los que lo bajan a 59.

Es un **caso de negocio nuevo** —`CASO-07`, «Recetas para empresas de catering», con 17 reglas— así
que los hallazgos ya no son de la batería genérica sino `CAT-*`, del dominio.

## Lo que la observación del PM corrigió

El primer arreglo que escribí era **un guardia para diabéticos**. Era la forma equivocada: el fallo
no es del caso, es de **forma**, y el propio informe lo mostraba —`CAT-C4` es exactamente lo mismo
para veganos y vegetarianos—. Cuatro controles copiados habrían divergido, y la quinta restricción
habría llegado sin cobertura sin que nada lo avisara.

Se rehízo como **una tabla y un mecanismo** antes de commitear nada.
