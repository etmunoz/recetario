> **Archivo:** `prompts_ejecutados/0067-aviso-claves-duplicadas.md`
> **Objetivo:** Cablear el aviso de claves duplicadas en las dos herramientas que borran
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 2020 · **Última modificación:** 20261202 2020

# 0067 · El aviso de claves duplicadas, cableado

## Instrucción del PM

> «cablea el claves_duplicadas en las dos que borran»

## Qué pidió exactamente

El registro 0066 dejó `claves_duplicadas()` escrita **y sin usar**, declarada como pendiente y no
como control. Esto la pone a trabajar en `tools/reset_evaluador.py` y `tools/purgar_datos_antiguos.py`.

## La pregunta que había que contestar antes de escribir nada

**¿Avisa o se niega?** No es lo mismo, y la respuesta dependía de un hecho: `purgar_datos_antiguos.py`
lo lanza un timer a las **04:30**, sin nadie mirando. Una herramienta que se niega ahí cambia un
problema por otro — un control de retención (DOC-G05) que deja de correr en silencio.

Se comprobó antes de decidir: **el despliegue excluye el `.env`**, así que en el servidor no existe
el archivo y el aviso nunca puede dispararse. Con eso, negarse quedó seguro.
