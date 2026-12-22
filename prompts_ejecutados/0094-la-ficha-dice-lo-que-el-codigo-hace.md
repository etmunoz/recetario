> **Archivo:** `prompts_ejecutados/0094-la-ficha-dice-lo-que-el-codigo-hace.md`
> **Objetivo:** Revisar a fondo el documento de diseño y corregir lo que la revisión encontró
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1700 · **Última modificación:** 20261222 1700

# 0094 · La ficha pasó a ser el documento que se lee, y había que mirarla de verdad

## La instrucción, textual

> «entonces revisa muy bien el documento de diseño.»

Y, al informar que la skill de revisión no edita:

> «Necesitas una autorizaciòn del PM (YO) para modificar esto»

## Por qué correspondía

Desde que el auditor externo permite **nombrar el documento de diseño**, la ficha es lo primero que
lee y lo único que entra entero: 62.203 de los 102.000 caracteres del presupuesto. Antes competía con
el README y casi nunca entraba. **Eso cambia el riesgo**: cada afirmación de la ficha ahora se
evalúa, y una afirmación vieja pesa más que un hueco.

## Cómo se hizo

Con la skill `revision-documental`, que **produce un informe y se detiene** — no edita. El informe
quedó en [`docs/revisiones/revision_documental_20261222_1700.md`](../docs/revisiones/revision_documental_20261222_1700.md).
Las correcciones son de este registro, con la autorización del PM pedida y dada.
