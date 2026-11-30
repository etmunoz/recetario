<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0016-manuales.md`  
> **Objetivo:** Prompt 0016 — paso 6 (manuales) y el aviso de archivos huerfanos en el despliegue  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 0005 · **Última modificación:** 20261130 0005
<!--/encabezado-grupo-->

# Prompt 0016 — paso 6 y el aviso de huerfanos

**Fecha:** 2026-11-29/30 · **Pedido por:** el PM (Ezequiel Muñoz)

## Instruccion del PM

> dale, hazlo junto con el paso 6

Donde «hazlo» es lo que yo habia propuesto al cerrar el paso 5:

> ... que el script, al terminar, **liste** los archivos que estan en la VPS y ya no en el repo. No
> borra nada: solo lo dice, asi el `--delete` sigue siendo tu decision.

Y, puestas las decisiones del paso 6:

| Decision | Respuesta del PM |
|---|---|
| ¿Mover los dos manuales que existen al esquema estandar, o dejarlos con el motivo escrito? | **Mover al estandar completo** |
| ¿Cuales manuales escribir ahora? | **Tres: agentes, resolucion de problemas y usuario** |

## Que se pidio, leido en limpio

1. Agregar al script de despliegue un **aviso** de los archivos que quedaron en la VPS y ya no estan
   en el repo. Que avise, no que borre.
2. Ejecutar el **paso 6** (`manuales`) con el estandar completo: mover y renombrar lo que existe,
   partir lo que contesta dos preguntas, escribir los tres que faltan y declarar los huecos.
