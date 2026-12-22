<!--encabezado-grupo-->
> **Archivo:** `docs/revisiones/README.md`
> **Objetivo:** Qué son estos documentos y, sobre todo, qué NO son
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1200 · **Última modificación:** 20261218 1200
<!--/encabezado-grupo-->

# Revisiones · qué hay acá

> [!IMPORTANT]
> **Cada archivo de esta carpeta es la foto de un momento, no el estado del sistema.**
>
> Son auditorías, pentests y comparaciones **con fecha en el nombre**. Describen lo que se encontró
> **ese día**, y muchos enumeran defectos que ya se corrigieron. **No se reescriben**: su valor es
> registrar contra qué se midió y con qué información se decidió.
>
> **Lo que el sistema hace hoy está en la ficha:**
> [`work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md`](../../work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md),
> con el resumen y los enlaces en la sección «Gobierno del agente» del [`README.md`](../../README.md).
> Lo que sigue abierto, en [`manual_riesgos.md`](../manuales/manual_riesgos.md).

## Por qué este aviso existe

El **2026-12-18** un auditor externo leyó el repositorio de corrido —concatenando los archivos de
`docs/` y la raíz hasta llenar su presupuesto de lectura— y concluyó que **trece controles de
gobierno no estaban documentados**. Están todos, en la ficha; pero la ficha no entró en esa lectura,
y sí entraron estos archivos y [`analisis.md`](../../analisis.md), que enumeran huecos.

El auditor no se equivocó: **leyó lo que el repositorio le puso delante.** Un documento que describe
una ausencia y no dice de cuándo es, a la vuelta de unas semanas afirma algo falso sin que nadie haya
cambiado una letra.

## Qué hay, por tipo

| Prefijo | Qué es |
|---|---|
| `auditoria_codigo_*` | Hallazgos de la auditoría del repositorio: código muerto, duplicación, referencias cruzadas |
| `comparacion_auditorias_*` | Una corrida del Agente Auditor contra la anterior, regla por regla y por dimensión |
| `cumplimiento_auditoria_*` | El estado de cada control frente a una corrida concreta |
| `pentest_*` | Salida del arnés de ataque contra el sistema corriendo |
| `propuestas_al_manual_*` | Lo que este proyecto aprendió y propone subir al manual central de ingeniería |

## Dónde sigue esto

- **Qué hace el sistema hoy** → la ficha, y el [`manual_tecnico.md`](../manuales/manual_tecnico.md)
- **Qué puede salir mal, y qué se hizo** → [`manual_riesgos.md`](../manuales/manual_riesgos.md)
- **Qué se quiere llegar a hacer** → [`roadmap.md`](../roadmap.md)
- **Qué se decidió y con qué información** → [`docs/planes/historicos/`](../planes/historicos/)
