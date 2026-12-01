> **Archivo:** `prompts_ejecutados/0038-ver-pii-guardada.md`
> **Objetivo:** Instrucción recibida — verificar el enmascarado de datos personales en la base real
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 2151 · **Última modificación:** 20261201 2151

# 0038 · La herramienta para verificar el enmascarado

## Contexto

De las tres verificaciones de comportamiento que dejó pendientes la bitácora 0036 (PR 25), la
segunda —**DOC-G05/G08**, enmascarado de datos personales— **no se puede hacer mirando el chat**: la
burbuja muestra lo que la persona tecleó y vive en el navegador, no en el servidor.

## Lo que pasó

Le pasé al PM una línea de shell **sin probarla**, y falló con `KeyError: "'rol'"`. La segunda, con
heredoc, sí la probé antes y funcionó — pero el patrón de improvisar shell contra la base de
producción es el que hay que cortar.

## Alcance

Una herramienta de solo lectura que haga esa verificación, con su prueba.
