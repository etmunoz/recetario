<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0017-auditoria.md`  
> **Objetivo:** Prompt 0017 — paso 7 de la adopcion: auditoria de codigo y mapa  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 0035 · **Última modificación:** 20261130 0035
<!--/encabezado-grupo-->

# Prompt 0017 — paso 7, la auditoria

**Fecha:** 2026-11-30 · **Pedido por:** el PM (Ezequiel Muñoz)

## Instruccion del PM

> dale con el paso 7

Con el alcance que yo mismo habia anticipado al cerrar el paso 6 y que el PM acepto al pedirlo:
calibrar referencias cruzadas (la comprobacion estaba comentada en `.githooks/comprobaciones`
esperando justamente esto), decidir los cuatro scripts huerfanos anotados en el paso 2, y el mapa
verificado.

## Que se pidio, leido en limpio

1. **Calibrar** `referencias_cruzadas.py` hasta que su reporte sea accionable, y declarar los falsos
   positivos uno por uno con su motivo.
2. **Crear y verificar** el mapa del sistema (`docs/referencias/mapa.yaml`).
3. **Decidir** los cuatro scripts huerfanos que el paso 2 habia anotado.
4. Y la regla que gobierna el paso entero: **auditar no es reparar**. Produce un reporte, no un
   commit de limpieza.
