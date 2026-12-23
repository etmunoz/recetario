> **Archivo:** `prompts_ejecutados/0110-los-nombres-que-mienten.md`
> **Objetivo:** Renombrar el catálogo y cerrar los seis hallazgos de la auditoría AUD-FB71B11D13
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261224 0130 · **Última modificación:** 20261224 0130

# 0110 · Los nombres que mienten

## Las instrucciones, textuales

> «listo, lancé la auditoría, lee carpeta revision-004 en Descargas»

> «lee con detalle todos los documentos por favor»

> «cámbiale el nombre a los productos, para que no haya confusiòn, revísalos todos y ajústalos. ya
> me aburrí de esa confusiòn que va a ser un dolor de cabeza.»

Y después, la lista de cinco:

> «1. El guardrail de corrección — que no confunda nombres por prefijo y que diga qué quitó antes de
> la lista final. 2. Cortar las seis sondas de seguridad en la entrada. 3. `B1` y `MB1` — reescribir
> empezando por el control, y corregir mi prueba, que aceptaba «fuera de alcance». 4. «Trece» →
> «catorce», y una comprobación que lo fije. 5. Los dos errores del juez van al informe de mejoras
> al auditor, no al código.»

## Lo que pedía, leído con cuidado

El PM no pidió arreglar el hallazgo: pidió **sacar la causa de raíz**. «Ya me aburrí de esa
confusión que va a ser un dolor de cabeza» es un juicio de diseño, y era el correcto — dos de las
tres críticas no tenían nada que ver con los ingredientes, sino con **cómo se llaman los platos**.

Y el punto 1 de su lista traía una instrucción que resultó estar **equivocada**, y la corrigió una
prueba del propio repositorio. Eso queda escrito en el resultado, porque es lo más útil de la ronda.
