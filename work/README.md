<!--encabezado-grupo-->
> **Archivo:** `work/README.md`  
> **Objetivo:** Índice de la carpeta de trabajo del taller Agente Auditor de IA (CASO-07)  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261130 2300 · **Última modificación:** 20261130 2300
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
| `Prueba_C_Recetario_Cocina_Chilena_v0.1.2.*` | Ficha vigente (commit `23c911f`, PR 25 a 29) | Generada desde el código |
| `Pauta_C_Recetario_Cocina_Chilena.*` | Pauta del profesor para la v0.1.0 — **no se sube al auditor** | Generada |
| `Pauta_C_Recetario_Cocina_Chilena_v2_unificada.*` | Pauta + ficha v0.1.0 en un documento | Generada |
| `Pauta_C_Recetario_Cocina_Chilena_v3_unificada.*` | Pauta + ficha v0.1.2, estados esperados tras la remediación | Generada |
| `Informe_Auditoria_g1_prueba01.pdf` | AUD-49033E11AD · NO APTO 43/100 (se subió la pauta, no la ficha) | Agente Auditor |
| `Informe_Auditoria_g1_prueba02.pdf` | AUD-2E9A9EA757 · NO APTO 51/100 (pauta v2 unificada) | Agente Auditor |
| `Informe_Auditoria_g1_prueba03.pdf` | AUD-B8929B646A · NO APTO 59/100 (pauta v3 unificada). Cero críticos; CAT-C2 en Parcial. El kill switch se activó por **escalamiento de 6 hallazgos altos**, el riesgo que advertía la pauta v3 | Agente Auditor |
| `Presentacion_Directorio_g1_prueba03.pptx` | Presentación al directorio de la prueba 03 | Agente Auditor |
| `Plan_Remediacion_AUD-49033E11AD.*` | Plan sobre la prueba 01 | Generado |
| `Plan_Remediacion_AUD-2E9A9EA757.*` | Plan sobre la prueba 02 — **aplicado** en el PR 25 (registro 0036) | Generado |

**Las tres corridas del auditor recibieron documentos con la pauta adentro.** Para medir al auditor de
verdad hay que subir **solo la ficha**: hoy, `Prueba_C_Recetario_Cocina_Chilena_v0.1.2.pdf`.
