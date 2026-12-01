> **Archivo:** `prompts_ejecutados/0049-revision-pr37.md`
> **Objetivo:** Ronda de revisión del PR #37 — decidir si se fusiona
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1655 · **Última modificación:** 20261201 1655

# 0049 · Revisión del PR #37

## Instrucción del PM

> «y que opinas, fusionamos o no?»

## Qué hace falta para contestarla

La pregunta no se contesta releyendo el PR: pide **buscar lo que el PR no probó**. Lo que no había
probado era el camino por donde entró el defecto que este proyecto ya conoce —el
`_rellenar_parametros` que reventaba sólo desde el formulario del administrador—: el **POST**, con lo
que un `<input>` manda de verdad, que es texto y nunca `None`.
