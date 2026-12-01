> **Archivo:** `prompts_ejecutados/0050-columna-nueva-vacia.md`
> **Objetivo:** Que una columna nueva no llegue a producción existiendo y vacía
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1745 · **Última modificación:** 20261201 1745

# 0050 · Una columna nueva no puede llegar a producción existiendo y vacía

## Instrucción del PM

> «si» — a *«¿Fusiono el #37 y despliego?»*

## Qué apareció al desplegar

El ciclo 3 es **fusionar → desplegar → reiniciar → verificar**, y el paso que faltaba —reiniciar—
habría dejado producción peor que antes. Esto no es un cambio de alcance: es lo que hace falta para
que el despliegue autorizado termine bien.

El código subió a la VPS (`febbc10`). Antes de pedir el reinicio comprobé qué pasaría al arrancar los
servicios, y la respuesta era: **CAT-C5 retiene todas las recetas**.
