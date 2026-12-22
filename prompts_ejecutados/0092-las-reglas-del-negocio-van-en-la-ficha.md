> **Archivo:** `prompts_ejecutados/0092-las-reglas-del-negocio-van-en-la-ficha.md`
> **Objetivo:** Revisar el repositorio del auditor NUEVO y ajustar lo que cambió
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1400 · **Última modificación:** 20261222 1400

# 0092 · El auditor cambió, y nuestra estrategia quedó al revés

## La instrucción, textual

> «ok. tengo la repo que està ahora de auditor, la clonè en la carpeta agente3 debajo de proyecto.»

## Por qué importaba mirarla

`tools/preauditoria.py` replica las capas deterministas del auditor y trae `--verificar-fuente`
justamente para esto: **una réplica desincronizada mide el auditor equivocado, y lo hace en
silencio**. El auditor pasó de `agente2` a `agente3` y había que comprobar qué cambió.

Cambió bastante, y **varias de las mejoras que habíamos preparado para el profesor ya están
implementadas** en esta versión.
