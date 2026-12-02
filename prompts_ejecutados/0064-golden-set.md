> **Archivo:** `prompts_ejecutados/0064-golden-set.md`
> **Objetivo:** Construir el conjunto de consultas de referencia contra el modelo real (DOC-G10)
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1745 · **Última modificación:** 20261202 1745

# 0064 · El conjunto de consultas de referencia

## Instrucción del PM

> «que es el golden set?» → «dale, ármalo»

## Qué pidió exactamente

Armarlo. **No correrlo**: correrlo cuesta dinero —doce llamadas reales al modelo— y eso es una
decisión del dueño del agente, no una consecuencia de haberlo construido.

## El hueco que viene a tapar

El proyecto tiene 445 pruebas automáticas y **ninguna mira los prompts**. La suite cubre el catálogo,
las reglas de evaluación, los límites y la retención; las instrucciones que gobiernan al agente no las
comprueba nada — ni la suite, ni los controles de publicación, ni el despliegue.

Ya costó un defecto: el **2026-11-30** el agente rechazó por *«eso no es de cocina chilena»* una
consulta de **alérgenos sobre una receta de su propio catálogo**. Lo encontró el PM probando a mano en
producción.
