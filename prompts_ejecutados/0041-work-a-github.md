<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0041-work-a-github.md`  
> **Objetivo:** Instrucción recibida — versionar la carpeta work/ en GitHub sin desplegarla a la VPS  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261130 2305 · **Última modificación:** 20261130 2305
<!--/encabezado-grupo-->

# 0041 · `work/` a GitHub, no a la VPS

## Contexto

`work/` estaba gitignorada desde el commit `d86822f` (2026-11-30): era la carpeta para sacar material
a revisión externa y «lo que entre puede traer datos de terceros». Hoy guarda el material del taller
Agente Auditor del CASO-07: fichas, pautas, los tres informes del auditor, la presentación al
directorio y los planes de remediación.

## Instrucción, tal como se dio

> la carpet work/ que se vaya a GitHub también, commitea y pushea

> pero llévala a GitHub pero no a la VPS

## Alcance

- Dejar de ignorar `work/` y versionar su contenido.
- Que el despliegue **no** la suba: hoy sube todo lo versionado (`git ls-files`) menos `EXCLUIR`.
- Commit y push por rama + PR (no se commitea a `main`; AGENTS.md y reglas §8).
