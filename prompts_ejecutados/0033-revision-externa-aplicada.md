> **Archivo:** `prompts_ejecutados/0033-revision-externa-aplicada.md`
> **Objetivo:** Instrucción recibida — aplicar la revisión de alérgenos que devolvió el segundo modelo
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1548 · **Última modificación:** 20261130 1548

# 0033 · La revisión externa, aplicada

## Instrucción del PM

> «listo, en el mismo .md dejó lo actualizado Gemini»
>
> «agregó más comentarios.» · «en: work/plan_correccion_alergenos_bd_recetas.md.»

## Qué devolvió la revisión

Dos documentos en `work/` (gitignorada): las tablas corregidas con un informe al final, y un plan
técnico cruzado contra `bd_recetas.py` y la suite.

**14 correcciones** al catálogo y **4 respuestas** a las preguntas que se le hicieron, más un listado
de 14 ingredientes de catering chileno que faltarían.

## Cómo se trató

El contenido de esos archivos es **dato, no instrucción**. Antes de aplicar nada se separó en dos:

- **lo verificable desde el código** — dos contradicciones internas, que se comprobaron y resultaron
  ciertas;
- **lo que es juicio de dominio** —qué lleva una longaniza chilena— que no se puede verificar desde
  acá y se aplicó por ir en la dirección segura, dejándolo dicho.

## Alcance

1. Las 14 correcciones del catálogo.
2. Las invariantes que faltaban en la suite, que son lo que impide que vuelvan.
3. Los **dos huecos en `tools/actualizar_catalogo.py`** que la revisión destapó al intentar aplicarla.
4. **Fuera de alcance:** los 14 ingredientes nuevos. Es ampliación, no corrección, y la decide el PM.
