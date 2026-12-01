> **Archivo:** `prompts_ejecutados/0040-verificador-usa-el-guardrail.md`
> **Objetivo:** Instrucción recibida — correr el verificador de enmascarado; reportó una falla que no existía
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 2210 · **Última modificación:** 20261201 2210

# 0040 · El verificador que imitaba al guardrail

## Contexto

El PM corrió `tools/ver_pii_guardada.py` contra producción, por primera vez desde que existe. La
herramienta reportó **✗ FALLA — quedaron datos sin enmascarar**.

## No era una fuga

El mensaje marcado contenía `recetario@etmk.cl`, la dirección **publicada** del servicio, que el
guardrail exime a propósito desde el PR 28 — hace una hora. **Era el arreglo funcionando, reportado
como defecto.**

## Alcance

Que el verificador le pregunte al guardrail en vez de imitarlo.
