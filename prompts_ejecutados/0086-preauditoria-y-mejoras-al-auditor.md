> **Archivo:** `prompts_ejecutados/0086-preauditoria-y-mejoras-al-auditor.md`
> **Objetivo:** La instrucción del PM: estudiar la lógica del Agente Auditor y prepararse pruebas propias
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1300 · **Última modificación:** 20261218 1300

# 0086 · Estudiar al auditor y prepararse pruebas propias

## La instrucción, textual

> «recuerda que puedes conocer la lógica del auditor en:
> https://github.com/etmunoz/agente2.git o en este mismo computador en la carpeta que te muestro.
> Con eso revisa en detalle y prepárate tú unas pruebas.»

Y a mitad de la ejecución:

> «quiero que ademàs de las mejoras que estás haciendo ahora, tambièn me entregues un listado en un
> .md de las mejoras que debe tener el agente auditor (agente2) para que se las pueda pasar al
> profesor. todo esto despuès de que termines, commitees, pusheees y deployes.»

## Contexto

Veníamos de ocho auditorías con el puntaje oscilando entre 59 y 96,5 **mientras el sistema sólo
mejoraba**, y de tres ítems abiertos del último plan de remediación: `VER-002`, `API-007` y
`DOC-G07`. Hasta acá habíamos estado remediando contra el informe; el PM pidió ir a la fuente.

## Alcance acordado

1. Leer el código del auditor —**sólo lectura**, es otro repositorio— y entender qué decide sin LLM.
2. Construir un arnés propio que corra esas capas localmente, antes de pagar una auditoría.
3. Remediar lo que el arnés encuentre.
4. Entregar, aparte, el listado de mejoras del auditor para el profesor.

## Restricción que aplica

`AGENTS.md`, nivel **nunca**: *modificar otro repositorio o proyecto sin autorización expresa del
PM* — «lo que le toca a otro proyecto se escribe como entrega en este». Por eso las mejoras del
auditor salen como documento en `work/` y no como cambios en `agente2`.
