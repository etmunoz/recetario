<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0018-huerfanos-suprimidos.md`  
> **Objetivo:** Prompt 0018 — al fusionar el paso 7, el reporte habia borrado sus propios hallazgos  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 0050 · **Última modificación:** 20261130 0050
<!--/encabezado-grupo-->

# Prompt 0018 — el reporte que borro sus propios hallazgos

**Fecha:** 2026-11-30 · **Pedido por:** el PM (Ezequiel Muñoz)

## Instruccion del PM

> fusiona el pr 5

## Que aparecio al verificar despues de fusionar

Al correr las herramientas sobre `main` para confirmar que seguian en verde, los numeros **no
coincidian** con los del reporte recien fusionado: 5 hallazgos nuevos en vez de 10, y 22
declaraciones vigentes en vez de 24.

No era una instruccion nueva del PM: era una **verificacion de rutina que encontro algo**. Se
investigo en vez de dejarlo pasar, y resulto ser un hallazgo sobre el propio metodo de la auditoria.
