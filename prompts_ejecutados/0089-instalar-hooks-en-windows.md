> **Archivo:** `prompts_ejecutados/0089-instalar-hooks-en-windows.md`
> **Objetivo:** La instrucción del PM: un instalador de hooks para Windows
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261221 1800 · **Última modificación:** 20261221 1800

# 0089 · El instalador de hooks en Windows

## La instrucción, textual

> «y para esto si es windows: bash tools/instalar_hooks.sh»

> «creale uno para windows como es bash tools/instalar_hooks.sh»

## De dónde salió

Se renovó la invitación de Gustavo al repositorio (estaba **expirada** desde el 30 de noviembre: las
de GitHub caducan a los 7 días). Al decirle que lo primero en un clon nuevo es
`bash tools/instalar_hooks.sh`, el PM preguntó qué pasa en Windows.

## Lo que se encontró al mirar, y no estaba reportado

1. **El instalador tenía un bug de plataforma.** Buscaba sólo `.venv/bin/python`; en Windows el
   intérprete está en `.venv/Scripts/python.exe`. Así que dejaba `ingenieria.python` **sin
   declarar** — y ahí los alias de Python de la Microsoft Store están antes en el PATH y **fallan
   al ejecutarse**: las comprobaciones devuelven NO SÉ, **no frenan**, y un push sin comprobar no se
   distingue de uno comprobado si nadie lee el aviso.
2. **No había una sola mención a Windows** en `README.md`, `AGENTS.md` ni `docs/`.
3. Lo que **sí** estaba bien: `.gitattributes` fija `eol=lf` en los hooks (un `#!/bin/sh` seguido de
   retorno de carro no corre) y los siete hooks están como `100755` en el índice.

## Decisión de alcance

El PM pidió «uno para Windows». Se hizo un **lanzador**, no un segundo instalador.
