> **Archivo:** `prompts_ejecutados/0088-ci-sabe-que-no-puede-correr.md`
> **Objetivo:** La instrucción del PM: proteger `main` en el servidor y arreglar el CI que quedaba en rojo
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261221 1100 · **Última modificación:** 20261221 1100

# 0088 · Proteger `main` y que el CI distinga «no puedo correr» de «fallé»

## La instrucción, textual

> «Proteger main: exigir PR, al menos una revisión aprobada y que la rama esté al día. Esto frena
> el commit directo incluso en un clon sin hooks.»

Y después, al ver la consecuencia:

> «pero yo necesito que fusiones tu, por cierto.» · «con mi aprobacón»

Y al final:

> «dale, arréglalo y después commitea, pushea y despliega»

## Contexto

El PM contrató GitHub Pro. Hasta entonces la protección de rama del lado del servidor exigía Pro en
un repositorio privado —la API respondía 403—, y el propio `comprobaciones.yml` lo tenía escrito
como hueco conocido. Lo único que protegía `main` era el `pre-commit` local, y `core.hooksPath`
**no se versiona** (regla 6 de `AGENTS.md`): un clon nuevo no tenía ningún control.

## Lo que hubo que resolver, y no estaba en la instrucción

**Tres propiedades deseables resultaron incompatibles**, y hubo que elegir dos:

1. exigir una revisión aprobada,
2. que la regla alcance también a los administradores,
3. que el agente pueda fusionar.

GitHub no permite que el autor de un PR apruebe su propio PR, y aplicada a administradores la regla
no admite bypass. Como los PR los abre la cuenta del PM, exigir una aprobación dejaría cada fusión
esperando al otro colaborador. El PM pidió explícitamente conservar (3), así que se sacó (1).

**Y el CI estaba en rojo permanente**, lo que bloqueaba el paso siguiente —hacerlo obligatorio—.
Causa: una sola comprobación de siete.
