> **Archivo:** `prompts_ejecutados/0035-comparar-conjuntos.md`
> **Objetivo:** Instrucción recibida — correr el plan tras el PR 23; la salida mostró un falso positivo permanente
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1624 · **Última modificación:** 20261130 1624

# 0035 · Comparar conjuntos, no cadenas

## Contexto

El PM corrió el plan de `tools/actualizar_catalogo.py` tras desplegar el PR 23. **Salió como se
esperaba** —todo en 0 salvo el sinónimo redirigido, y el encabezado ya arreglado—, pero debajo
aparecían **4 ingredientes marcados como «los declaró una persona y NO coinciden con la semilla»**.

Los cuatro eran **el mismo conjunto en distinto orden**.

## Alcance

Que la comparación de alérgenos deje de ser por cadena, en el origen y en la comparación.
