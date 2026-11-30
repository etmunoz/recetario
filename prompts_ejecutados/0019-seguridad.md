<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0019-seguridad.md`  
> **Objetivo:** Prompt 0019 — paso 8 de la adopcion: seguridad  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1100 · **Última modificación:** 20261130 1100
<!--/encabezado-grupo-->

# Prompt 0019 — paso 8, seguridad

**Fecha:** 2026-11-30 · **Pedido por:** el PM (Ezequiel Muñoz)

## Instrucciones del PM

> dale con el paso 8

> retoma el paso 8

Y la autorizacion que el paso exige por escrito y por adelantado, puesta la pregunta sobre el alcance
del arnes de pentest:

> correr el arnes contra la app local en el Mac y la publicada en la VPS

## Que se pidio, leido en limpio

1. El **modelo de amenaza** primero: sin el, un pentest es tocar puertas al azar.
2. El **registro de riesgos**, con estado, evidencia de verificacion, y nombre y fecha de quien acepta.
3. El **inventario de superficie**, para poder afirmar cobertura en vez de decir «corrimos unas pruebas».
4. El **arnes de pentest**, con autorizacion explicita, alcance declarado y **no destructivo**.
5. Y los dos manuales que el paso 6 habia declarado como hueco: `manual_seguridad` y `manual_riesgos`.

## El contexto en que se ejecuto

Este paso se corrio **dos veces**. En la primera, el arnes **borro la carpeta completa del proyecto**
(R-16): se le paso la raiz del repositorio en un campo que el arnes borra. Se recupero todo lo
commiteado desde `origin`, se reconstruyo el `.env` desde la VPS, y se rehizo el trabajo perdido.
