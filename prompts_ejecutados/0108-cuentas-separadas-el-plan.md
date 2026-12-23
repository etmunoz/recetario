> **Archivo:** `prompts_ejecutados/0108-cuentas-separadas-el-plan.md`
> **Objetivo:** Escribir el plan para que cada aplicación de la VPS tenga su propia cuenta
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2200 · **Última modificación:** 20261223 2200

# 0108 · El plan de las cuentas separadas

## Las instrucciones, textuales

> «ENTONCES A agente2, ia_vetdesk_back y demo_agente HAY QUE CAMBIARLOS A OTROS UID CADA UNO POR
> SEPARADO.»

> «es necesario moverlos para poder seguir con las pruebas de recetario?»

> «escríbelo ahora, y después seguimos con lo de la nota»

## Qué se pidió, y qué resultó ser

El PM pidió separar los UID. **Al verificarlo, la operación resultó ser otra:** ISPConfig ya creó
~20 sitios con cuenta propia cada uno; las cuatro aplicaciones comparten el UID 5009 porque **se
instalaron en el home de `web6`**, no porque el panel lo imponga. Así que no es cambiar UIDs —que
además dejaría a ISPConfig inconsistente con su propia base de datos— sino **mover cada aplicación
al home de su sitio**.

La segunda pregunta del PM era la correcta y la respuesta fue **no**: nada de lo que falta para la
nota lo necesita. De ahí la decisión de escribir el plan y **no ejecutarlo todavía**.
