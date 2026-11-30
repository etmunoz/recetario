<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0024-aviso-un-filtro.md`  
> **Objetivo:** Prompt 0024 — el aviso del despliegue tenia dos filtros que divergian  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1600 · **Última modificación:** 20261130 1600
<!--/encabezado-grupo-->

# Prompt 0024 — un solo filtro en el aviso

**Fecha:** 2026-11-30 · **Pedido por:** el PM (Ezequiel Muñoz)

## Instruccion del PM

> fusuona

(Fusionar el PR #12, que hacia que el despliegue subiera solo lo versionado.)

## Lo que aparecio al verificar ese despliegue

El aviso nuevo —el de las dos direcciones, agregado en el PR #12— **disparo un falso positivo en su
primera corrida real**: dijo que `.env.example` no habia llegado a la VPS, y si habia llegado.

No fue una instruccion nueva: fue el paso «verificar» del ciclo encontrando algo.
