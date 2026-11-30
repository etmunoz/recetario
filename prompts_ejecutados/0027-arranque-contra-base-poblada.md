> **Archivo:** `prompts_ejecutados/0027-arranque-contra-base-poblada.md`
> **Objetivo:** Instrucción recibida — fusionar el PR 15; la verificación previa al reinicio destapó un defecto grave
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1427 · **Última modificación:** 20261130 1427

# 0027 · El arranque contra una base ya poblada

## Instrucción del PM

> «fusiona pr15»

## Lo que apareció al cumplirla

El PR 15 se fusionó y el código se desplegó a la VPS (verificado por hash). **Antes de pedir el
reinicio** comprobé qué pasaría al arrancar contra la base de producción, que **no está vacía**, y
aparecieron dos cosas:

1. **Un defecto que revienta el catálogo entero** en el arranque del servicio, alcanzable con los
   valores por omisión del formulario de alta del administrador. Venía del cambio de E1 (que agregó
   un sexto valor a la tupla de la semilla), no de este lote.
2. **El catálogo nuevo no llegaría a producción.** `asegurar_bd()` sólo siembra si el catálogo está
   **vacío**: los 51 ingredientes y las 44 recetas nuevas no se habrían agregado, y los 37
   ingredientes existentes habrían seguido con el dato viejo. El reinicio habría dejado el sistema en
   el estado honesto-pero-inútil que el PM rechazó explícitamente.

## Alcance

1. Arreglar el desempaque de `_rellenar_parametros` y cubrirlo con prueba.
2. Una herramienta de migración que lleve un catálogo ya poblado a la semilla actual **sin pisar lo
   que editó una persona**.
3. Avisar al PM que **no reinicie** hasta que esto esté desplegado.
