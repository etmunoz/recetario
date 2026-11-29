<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0004-analisis-punto-6.md`
> **Objetivo:** Registro 0004 — instrucción: analizar la brecha contra el punto 6 del Agente Auditor
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2000 · **Última modificación:** 20261129 2000
<!--/encabezado-grupo-->

# Registro 0004 · Prompt ejecutado

Sesión del 2026-11-29. Instrucción dada con el documento adjunto
`Agente_Auditor_Arquitectura_v1.1.pdf`:

1. «Debes revisar con cuidado el punto 6, que tiene la definición de lo que hace el recetario, o
   debiese hacer, hoy partimos con lo que ya tiene, y hay que avanzar a lo que dice el punto 6. Debes
   hacer un analisis de lo que hay y de lo que falta para cumplir con el requerimiento escrito en el
   punto 6. me muestras ese anàlisis y lo dejas en un -md»
2. «hay requerimientos funcionales y no funcionales, tómalos para el análisis.»
3. «y eso tambièn debes tomar en cuanta» — señalando la **Figura 4**, el flujo de severidades y sus
   consecuencias (kill switch, receta retenida, ticket, scorecard, aviso al cliente).
4. «esto tambièn tienes que cumplir» — señalando los **Criterios de clasificación**: la frontera del
   5 %, «prevalece la salud» y los requerimientos por cliente en YAML.
5. «Deja el análisis en un archivo que se llame analisis.md»

Las instrucciones 3 y 4 corrigieron omisiones reales del primer borrador: trataba la Figura 4 solo
como criterio de severidad y no había recogido los criterios de clasificación.

Salida: [`resultados/0004-analisis-punto-6.md`](../resultados/0004-analisis-punto-6.md) ·
Entregable: [`analisis.md`](../analisis.md)
