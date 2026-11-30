> **Archivo:** `prompts_ejecutados/0026-manual-tecnico-catalogo.md`
> **Objetivo:** Instrucción recibida — fusionar el PR 14; la regla 9 destapó una deuda en el manual técnico
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1356 · **Última modificación:** 20261130 1356

# 0026 · El manual técnico, al día con el esquema del catálogo

## Instrucción del PM

> «fusiona el pr14»

## Lo que apareció al cumplirla

El PR 14 se fusionó. Al verificar después la **regla 9 de `AGENTS.md`** —*todo cambio que agregue,
quite o modifique una fuente de datos actualiza `docs/manuales/manual_tecnico.md` **en el mismo
cambio***— quedó claro que el PR 14 **no la cumplió**: agregó la columna `ficha_proveedor` y sembró
`ingrediente_componentes` e `ingrediente_sinonimos`, y el manual seguía describiendo el catálogo como
«tablas recetas/ingredientes/items».

**No lo detectó ningún control**: la regla 9 no tiene comprobación automática, sólo está escrita. Es
una deuda de este cambio, no del PM.

## Alcance

1. El esquema real del catálogo en el manual técnico, con el motivo de cada columna de seguridad.
2. La línea «Última revisión» que el propio prompt de mantención del manual exige y que no existía.
3. Dos referencias del manual a cosas que no existen o cambiaron de nombre.
