> **Archivo:** `prompts_ejecutados/0069-pool-de-conexiones.md`
> **Objetivo:** Arreglar la lentitud del administrador: un pool de conexiones en el motor común
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261203 1115 · **Última modificación:** 20261203 1115

# 0069 · El pool de conexiones

## Instrucción del PM

> «sabes es muy lento en el administrador cuando manipulo la opción recetas, se demora en
> listarlas, además en abrirlas y cuando estamos dentro el volver a la lista de recetas es muy
> lento, a qué crees que se debe?»
>
> Y tras el diagnóstico: «sin pool el tema es muy lento, hay que arreglarlo».

## Qué se pidió

Primero un **diagnóstico**, no un arreglo. Y eso importa: la sesión anterior dejó escrito que *un
arreglo propuesto sobre una causa no medida es trabajo que se iba a tirar*.

El PM además aportó un dato que acotó la búsqueda: **«no fue la columna que agregaste, es de
antes»** — y se comprobó contra el historial en vez de darlo por bueno.
