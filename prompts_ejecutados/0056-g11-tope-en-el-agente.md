> **Archivo:** `prompts_ejecutados/0056-g11-tope-en-el-agente.md`
> **Objetivo:** Corrección de DOC-G11 — el tope de pasos tenía que ir en el grafo que itera
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1930 · **Última modificación:** 20261202 1930

# 0056 · DOC-G11 corregido: el tope en el grafo que sí itera

## Instrucción del PM

> «ábrelo como corrección de g11 en esta fase»

Sobre el hueco que yo mismo reporté al verificar el despliegue: el `recursion_limit` de DOC-G11
cubría el grafo del **coordinador**, que es acíclico y no podía iterar nunca; el que itera —el agente
de cocina— se quedó con el techo de LangGraph por omisión.

## De dónde salió el hallazgo

De mirar por qué la primera consulta en producción tardó **82 segundos**. Buscando si el agente
iteraba, encontré que **sí** itera y que su tope no era nuestro. El defecto no lo buscaba: apareció
investigando otra cosa.
