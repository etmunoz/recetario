> **Archivo:** `prompts_ejecutados/0037-aviso-de-reinicio.md`
> **Objetivo:** Instrucción recibida — desplegar el PR 25; apareció que un servicio llevaba cinco horas sin reiniciar
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 2141 · **Última modificación:** 20261201 2141

# 0037 · El aviso de reinicio deriva los servicios

## Instrucción del PM

> «hay un pr que tenemos que actualizar y desplegar. revisa por favor»
>
> «despliega entonces.»

Y, sobre el origen de esa rama: *«viene de un trabajo contigo mismo pero en otro computador»*.

## Lo que había

El **PR 25** —remediación de la auditoría `AUD-2E9A9EA757`, hecho en otra máquina— **ya estaba
fusionado** en `origin/main`. El `main` local estaba desactualizado, por eso parecía pendiente. No
había nada que fusionar: faltaba desplegar.

## Lo que apareció al revisar antes de desplegar

Al listar las unidades de systemd para saber qué reiniciar, aparecieron **seis**, no cinco. Y
`recetario-admin` llevaba **cinco horas sin reiniciarse**.

## Alcance

1. Desplegar el PR 25 y reiniciar los **seis**.
2. Arreglar la causa: la lista de servicios escrita a mano en el script de despliegue.
