> **Archivo:** `prompts_ejecutados/0030-agente-se-nego-sin-mirar.md`
> **Objetivo:** Instrucción recibida — verificación de punta a punta; el agente se negó a una consulta de alérgeno
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1500 · **Última modificación:** 20261130 1500

# 0030 · El agente se negó sin mirar el catálogo

## Instrucción del PM

El PM corrió en producción las cuatro consultas de verificación acordadas y envió las capturas.

## Lo que mostraron

Tres de cuatro, correctas:

- «recomiéndame recetas sin gluten» → las **44** esperadas, ordenadas por costo, ninguna con gluten.
- «qué lleva el charquican» (sin tilde) → encontró **Charquicán**.
- «tienen algo vegetariano?» → **33** exactas, **sin** Humitas, Sopaipillas, Pan amasado, Milcao ni
  Calzones rotos: la corrección de la manteca, confirmada de punta a punta.

La cuarta, no:

> «el mote con huesillo es sin gluten?» → **«Eso no es de cocina chilena.»**

## Alcance

Corregir el prompt del agente de cocina para que **no declare nada fuera de alcance sin mirar antes
el catálogo**, y para que una consulta de alérgeno sobre una receta propia sea explícitamente suya.
