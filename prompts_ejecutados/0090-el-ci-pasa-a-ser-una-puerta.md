> **Archivo:** `prompts_ejecutados/0090-el-ci-pasa-a-ser-una-puerta.md`
> **Objetivo:** La instrucción del PM: hacer obligatorio el CI en main y corregir la cabecera del workflow
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 0100 · **Última modificación:** 20261222 0100

# 0090 · El CI deja de ser un aviso y pasa a ser una puerta

## La instrucción, textual

> «sigue con esto: Sigue pendiente el paso 3 de antes, que ya estaba acordado y ahora es más fácil:
> agregar comprobaciones como check obligatorio en main —ya corre las diez— y corregir la cabecera
> del workflow, que todavía dice que hay un hueco mientras no exista el secreto.»

## Por qué recién ahora

Es el último eslabón de una cadena que arrancó el 30 de noviembre, cuando el propio
`comprobaciones.yml` escribió su hueco: *«Sin branch protection este chequeo se VE pero no es
OBLIGATORIO: nada impide fusionar en rojo»*. No se podía cerrar por tres motivos, y los tres se
fueron resolviendo en orden:

1. **La protección de rama exigía GitHub Pro** en un repositorio privado — la API respondía 403. El
   PM contrató Pro el 2026-12-21.
2. **El CI estaba en rojo permanente** por una comprobación de diez, y exigir un check que no puede
   pasar habría trancado toda fusión (bitácora 0088).
3. **Faltaba el secreto** que le da acceso al verificador del manual central. El PM lo creó el
   2026-12-22, y desde entonces las diez corren.

Recién con los tres resueltos tiene sentido exigirlo: *exigir un check que se omite sería exigir
nada*.

## Alcance

Se decidió hacer obligatorios **los dos** trabajos, no sólo `comprobaciones`:
`instalador-en-windows` tarda poco y es lo único que prueba el instalador que va a usar Gustavo —un
instalador de PowerShell que nadie ejecutó no es un instalador—.
