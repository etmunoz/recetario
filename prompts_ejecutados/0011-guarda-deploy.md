<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0011-guarda-deploy.md`  
> **Objetivo:** Prompt 0011 — impedir con certeza que se despliegue codigo sin commitear  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261129 2140 · **Última modificación:** 20261129 2140
<!--/encabezado-grupo-->

# Prompt 0011 — la guarda del despliegue

**Fecha:** 2026-11-29 · **Pedido por:** el PM (Ezequiel Muñoz)

## Lo que se reporto primero (el agente, sobre su propio error)

> Y algo peor que debo señalar: mi cadena de comandos siguió con el push y el deploy aunque el
> commit había fallado. Desplegué código sin commitear.

## Instruccion del PM

> esto: «mi cadena de comandos siguió con el push y el deploy aunque el commit había fallado.
> Desplegué código sin commitear.» no puede pasar nunca, es un error grave, debes ver cómo puedes
> evitar que suceda de nuevo con certeza absoluta

Y despues, al revisar el arreglo:

> el flujo debiese ser: editar, probar, reparar, documentar, commit, push, deployar, o no?

## Que se pidio, leido en limpio

1. Que desplegar codigo sin commitear sea **imposible**, no improbable. La condicion explicita es
   *certeza absoluta*: un control que dependa de que el operador se acuerde no cumple.
2. Fijar el **flujo de trabajo completo**, no solo su cola.
