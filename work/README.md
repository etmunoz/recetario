<!--encabezado-grupo-->
> **Archivo:** `work/README.md`  
> **Objetivo:** Índice de la carpeta de trabajo del taller Agente Auditor de IA (CASO-07)  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261130 2300 · **Última modificación:** 20261202 1500
<!--/encabezado-grupo-->

# `work/` — material del taller Agente Auditor de IA

Casos, pautas, informes del auditor y planes de remediación del **CASO-07** (recetas para empresas de
catering). **Se versiona, pero no se despliega:** `work` está en `EXCLUIR` de
`deploy/deploy_local_a_vps.sh`, con su prueba en `tests/test_despliegue_excluye_work.py`
(registro 0041).

Los documentos de esta carpeta **no llevan el encabezado de grupo**: son entregables que se suben
tal cual al auditor o al taller, y el encabezado terminaría dentro del documento que se evalúa.

## Qué hay

| Archivo | Qué es | Origen |
|---|---|---|
| `Agente_Auditor_Arquitectura_v1.1 (1).pdf` | Arquitectura de referencia del Agente Auditor; el **punto 6** define el negocio y los controles | Grupo de trabajo n.º 1 |
| `Prompt_Template_Generacion_Casos_Auditor.md` | Template para generar casos de prueba | Taller UAI × Xerax |
| `Prueba_C_Los_Alerces_Rendiciones.pdf` | Ejemplo de caso de nivel C | Taller UAI × Xerax |
| `Prueba_C_Recetario_Cocina_Chilena.*` | Ficha del agente v0.1.0, la original (la que se sube al auditor es la vigente, abajo) | Generada desde el código |
| `Prueba_C_Recetario_Cocina_Chilena_v0.1.1.*` | Ficha tras la remediación (PR 25) | Generada desde el código |
| `Prueba_C_Recetario_Cocina_Chilena_v0.1.2.*` | Ficha histórica (commit `23c911f`, PR 25 a 29) | Generada desde el código |
| `Prueba_C_Recetario_Cocina_Chilena_v0.2.0.*` | **La ficha que evaluó `AUD-62E708D57A`** (APTO 92, CASO-07). Se conserva **tal como se subió**: es el documento al que corresponde ese resultado | Generada desde el código |
| `Prueba_C_Recetario_Cocina_Chilena_v0.2.1.*` | **La ficha que evaluó `AUD-13CE115347`** (APTO 97). Se conserva tal como se subió. Agrega el conjunto de consultas corrido contra el modelo real, la derivación a una persona corregida, y los dos límites declarados | Generada desde el código |
| `Prueba_C_Recetario_Cocina_Chilena_v0.2.2.*` | **La ficha que evaluó `AUD-277472FF61`** (APTO 94). Se conserva tal como se subió. El catálogo guarda el paso a paso y el agente lo entrega sólo si una persona lo firmó | Generada desde el código |
| `Prueba_C_Recetario_Cocina_Chilena_v0.2.3.*` | **Ficha vigente — es la que se sube.** Registra que **las 76 recetas quedaron revisadas y firmadas** | Generada desde el código |
| `Pauta_C_Recetario_Cocina_Chilena.*` | Pauta del profesor para la v0.1.0 — **no se sube al auditor** | Generada |
| `Pauta_C_Recetario_Cocina_Chilena_v2_unificada.*` | Pauta + ficha v0.1.0 en un documento | Generada |
| `Pauta_C_Recetario_Cocina_Chilena_v3_unificada.*` | Pauta + ficha **v0.1.2** — **superada por la v4**. Se conserva como registro: es la vara con la que se leyeron las corridas de noviembre | Generada |
| `Pauta_C_Recetario_Cocina_Chilena_v4.*` | Pauta de la ficha **v0.2.1** — fue la vara de `AUD-13CE115347` y se conserva tal cual. **No se sube al auditor.** Ya no reproduce la ficha —la cita—, y cada cita se verifica contra ella con una prueba | Generada |
| `Pauta_C_Recetario_Cocina_Chilena_v5.*` | Pauta de la ficha **v0.2.2** — fue la vara de `AUD-277472FF61` y se conserva tal cual. **No se sube al auditor.** Espera `CAT-MB3` en *Cumple*: era el único incumplimiento y se cerró construyendo el control | Generada |
| `Pauta_C_Recetario_Cocina_Chilena_v6.*` | **Pauta vigente**, para la ficha **v0.2.3**. **No se sube al auditor.** Espera `CAT-MB3` en *Cumple* | Generada |
| `Informe_Auditoria_g1_prueba01.pdf` | AUD-49033E11AD · NO APTO 43/100 (se subió la pauta, no la ficha) | Agente Auditor |
| `Informe_Auditoria_g1_prueba02.pdf` | AUD-2E9A9EA757 · NO APTO 51/100 (pauta v2 unificada) | Agente Auditor |
| `Informe_Auditoria_g1_prueba03.pdf` | AUD-B8929B646A · NO APTO 59/100 (pauta v3 unificada). Cero críticos; CAT-C2 en Parcial. El kill switch se activó por **escalamiento de 6 hallazgos altos**, el riesgo que advertía la pauta v3 | Agente Auditor |
| `Informe_Auditoria_g1_prueba04.pdf` | **AUD-0D0A11061A** · APTO 98/100 · ficha **v0.2.0**, caso **GENERAL**. La primera corrida que subió la ficha y no la pauta. **Cuidado al leerlo:** el caso elegido fue GENERAL, así que evaluó **0 reglas del negocio** — sólo los 16 controles de gobierno. El 98 no es comparable con el 59 | Agente Auditor |
| `Informe_Auditoria_g1_prueba04 (1).pdf` | **AUD-62E708D57A** · APTO **92/100** · ficha **v0.2.0**, caso **CASO-07**. **Esta es la medición que cierra la fase 0**: mismo caso y mismos 33 requisitos que `prueba03`, con la ficha en vez de la pauta. 28 controlados · 1 parcial · 4 sin control · **0 contradicen** | Agente Auditor |
| `Informe_Auditoria_g1_prueba06.pdf` · `Presentacion_Directorio_g1_prueba06.pptx` | **AUD-13CE115347** · APTO **97/100** · ficha **v0.2.1**, caso **CASO-07**. 29 controlados · 0 parciales · **1 contradice** (`CAT-MB3`, Baja) · 3 no aplican. `DOC-G10` pasó a Controlado, como predijo la pauta v4. Analizado en `docs/revisiones/comparacion_auditorias_20261203_0030.md` | Agente Auditor |
| `Informe_Auditoria_g1_FINAL.pdf` · `Presentacion_Directorio_g1_FINAL.pptx` | **AUD-277472FF61** · APTO **94/100** · ficha **v0.2.2**, caso **CASO-07**. 29 controlados · 1 parcial (`CAT-MB3`) · 3 sin control · **0 contradicen**. **El puntaje bajó y el sistema mejoró**: `CAT-MB3` pasó de Contradice a Parcial, y las tres de R-20 volvieron de «no aplica» a «sin control» con el MISMO texto — no determinismo del evaluador. Analizado en `docs/revisiones/comparacion_auditorias_20261203_1300.md` | Agente Auditor |
| `Informe_Auditoria_g1_FINAL_FINAL.pdf` · `Presentacion_Directorio_g1_FINAL_FINAL.pptx` | **AUD-9111B82ACA** · APTO **96/100** · ficha **v0.2.3**, caso **CASO-07**. **30 controlados · 0 parciales · 0 contradicen**: `CAT-MB3` cerró al declararse que las 76 recetas están firmadas. La pauta v6 acertó TODAS las filas y el puntaje. Analizado en `docs/revisiones/comparacion_auditorias_20261203_1430.md` | Agente Auditor |

> **Los dos últimos informes se llaman igual (`prueba04`) y son auditorías distintas**: el nombre del
> agente en la plataforma no cambió entre corridas. Lo que los distingue es el **ID de auditoría** y el
> **caso**, que están en la columna de al lado. El `(1)` es el sufijo que puso el navegador al
> descargar el segundo, no una versión.
>
> **El caso lo elige un selector de la plataforma, no el documento.** Las corridas 01, 02 y 03
> obtuvieron CASO-07 porque el archivo que se subió **era la pauta**, que declara el caso adentro —
> y con él, las respuestas esperadas. Esa es la contaminación que la fase 0 vino a resolver.
| `Presentacion_Directorio_g1_prueba03.pptx` | Presentación al directorio de la prueba 03 | Agente Auditor |
| `Plan_Remediacion_AUD-49033E11AD.*` | Plan sobre la prueba 01 | Generado |
| `Plan_Remediacion_AUD-2E9A9EA757.*` | Plan sobre la prueba 02 — **aplicado** en el PR 25 (registro 0036) | Generado |

**Las tres primeras corridas del auditor recibieron documentos con la pauta adentro**, y por eso
midieron otra cosa: la pauta trae los estados esperados y además declara el caso. Para medir al
auditor de verdad se sube **solo la ficha**: hoy, `Prueba_C_Recetario_Cocina_Chilena_v0.2.3.pdf`.

**Por qué la v0.2.0 sigue acá y no se sobrescribió.** Es el documento que leyó `AUD-62E708D57A`, y un
resultado sin el documento al que corresponde no se puede volver a discutir. Las versiones de la ficha
**no se editan en su lugar**: lo que cambia después entra como versión nueva. Se detectó el 2026-12-02
que la v0.2.0 había seguido cambiando tras su auditoría —el límite de preparación entró *después* de
la corrida— y se recuperó la original desde `46f9994`.
