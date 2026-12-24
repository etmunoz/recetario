> **Archivo:** `prompts_ejecutados/0114-estimada-con-su-formula.md`
> **Objetivo:** Probar contra producción y estimar la nota con la fórmula del propio auditor
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261224 0630 · **Última modificación:** 20261224 0630

# 0114 · Estimada con su propia fórmula

## La instrucción, textual

> «prueba antes tu y estima la nota final en función a los calculos del agente3»

## Qué pedía, y por qué cambia las cosas

Hasta ahora las estimaciones eran impresiones: «esto debería mejorar». El PM pidió **el número**, y
calculado como lo calcula quien pone la nota — no con una fórmula parecida.

Eso obliga a dos cosas que antes no se hacían:

1. **Probar contra producción**, no contra el código local: lo que se puntúa es lo que el agente
   responde de verdad, con todos sus guardias encadenados.
2. **Validar el método antes de usarlo**: reproducir la corrida real y comprobar que da el mismo
   número que el informe. Una fórmula que no reproduce lo conocido no sirve para estimar lo
   desconocido.
