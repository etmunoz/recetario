<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0012-flujo-tres-ciclos.md`  
> **Objetivo:** Prompt 0012 — ronda de revision del PR #1: el flujo en tres ciclos y el pre-commit de rama protegida  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2215 · **Última modificación:** 20261129 2215
<!--/encabezado-grupo-->

# Prompt 0012 — ronda de revision del PR #1

**Fecha:** 2026-11-29 · **Pedido por:** el PM (Ezequiel Muñoz) · **Sobre:** [PR #1](https://github.com/etmunoz/recetario/pull/1)

Este registro es el **ciclo 2** del flujo: las observaciones llegaron despues de abrir el PR. Son
cuatro instrucciones del PM, en orden.

## 1 — el flujo le faltaba la cabeza

> el flujo debiese ser: editar, probar, reparar, documentar, commit, push, deployar, o no?

## 2 — y la revision es un ciclo, no un paso

> si metemos el pr debiese ser:
> editar → probar → reparar → documentar → PR → analizar → implementar → probar → reparar →
> documentar → commit → push → deployar → reiniciar → verificar

## 3 — el control de rama protegida

> ok, el commit de la rama de trabajo es antes del pr

(precedido por «si, me parece el pre-commit», aceptando la propuesta de frenar tecnicamente el
commit directo a `main`.)

## 4 — que significa «documentar» en el ciclo 2

> y en este caso el documentar despues del pr corresponde hacer documentación del prompt,
> resultado y evidencia, al ser una tarea de la u

## Que se pidio, leido en limpio

1. Completar el flujo de trabajo con su cabeza: **probar y reparar antes de documentar**.
2. Reconocer que **revisar produce trabajo**: hay un segundo ciclo que se repite por ronda.
3. Implementar en el `pre-commit` el bloqueo del commit directo a `main`.
4. Que el `documentar` del ciclo 2 sea la **bitacora de tres patas con numero propio**, porque las
   observaciones del PM son prompts y esto es una tarea de universidad.
