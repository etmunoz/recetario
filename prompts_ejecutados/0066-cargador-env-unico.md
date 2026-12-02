> **Archivo:** `prompts_ejecutados/0066-cargador-env-unico.md`
> **Objetivo:** Arreglar el cargador del .env de reset_evaluador.py
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1950 · **Última modificación:** 20261202 1950

# 0066 · Un solo cargador del `.env`

## Instrucción del PM

> «arregla el reset_evaluador»

## Qué pidió exactamente

Cerrar el pendiente que dejó el registro 0065: `tools/reset_evaluador.py` tenía el mismo bucle de
carga del `.env` que resolvía `A2A_BASE` al valor equivocado.

## Por qué terminó siendo más que un archivo

Al ir a arreglarlo, **eran cuatro** herramientas con su propia copia del cargador, y dos seguían con
el defecto. Una de ellas es `purgar_datos_antiguos.py`, que **borra**.

Arreglar una de cuatro habría sido exactamente el defecto que encontramos el mismo día con DOC-G14:
*un control implementado en uno de los caminos no es un control*. Así que se hizo un cargador único.
El alcance se amplió a propósito y queda dicho, no escondido.
