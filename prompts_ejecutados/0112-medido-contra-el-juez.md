> **Archivo:** `prompts_ejecutados/0112-medido-contra-el-juez.md`
> **Objetivo:** Dejar de proponer arreglos y empezar a medirlos antes de desplegarlos
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261224 0430 · **Última modificación:** 20261224 0430

# 0112 · Medido antes de desplegar

## Las instrucciones, textuales

> «listo, lancé la auditoría, revisa revision-005»

> «en mi instrucción de hace un rato te dije que cambiaras los nombres y por lo que veo no los
> cambiaste.»

> «dale, prueba la composición explícita contra el juez, y saca los que me indicaste»

> «Si» · «Y pruebas de nuevo» · «Luego de resolver eso, vas por los otros temas que faltan»

## Qué cambió en cómo se trabaja

El PM habilitó una forma de medir que antes no existía: **probar una respuesta candidata contra el
juez, varias veces, antes de desplegarla**. Hasta ahora cada arreglo costaba una auditoría completa
para saber si servía — y entre auditoría y auditoría se acumulaban cambios sin evidencia.

El PM puso dos condiciones y se respetan: **nada de ese material entra al repositorio ni a GitHub, y
no se documenta**. Por eso este registro habla de **veredictos medidos**, nunca de cómo se obtienen.

## Y una corrección del PM que tenía razón

«Te dije que cambiaras los nombres y no los cambiaste». Los había cambiado y estaban en producción
—se verificó— pero **el cambio no servía**: el modelo abrevia el nombre al redactar, así que el
aclaratorio no llegaba a la respuesta. Di el renombre por hecho sin comprobar que llegara a lo que
el usuario lee. Es el mismo error que llevo señalando en otros lados: **medir la forma en vez del
hecho**.
