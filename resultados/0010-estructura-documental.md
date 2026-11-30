<!--encabezado-grupo-->
> **Archivo:** `resultados/0010-estructura-documental.md`
> **Objetivo:** Registro 0010 — reporte del paso 4: estructura documental y hoja de ruta
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 0100 · **Última modificación:** 20261130 0100
<!--/encabezado-grupo-->

# Registro 0010 · La estructura documental

Prompt: [`prompts_ejecutados/0010`](../prompts_ejecutados/0010-estructura-documental.md) ·
Evidencia: [`evidencias/0010-estructura/`](../evidencias/0010-estructura/)

## 1. El error que el PM corrigió dos veces

El agente declaró que `resultados/` «cumple la función de `docs/revisiones/`». **Es falso.** Un
*walkthrough* cierra un **plan**; un *resultado* cierra un **prompt** de la bitácora del curso.
Mezclarlos habría sobrecargado la entrega del curso con una función que no le toca.

La confusión estaba en dos lugares y se corrigió en ambos: la propuesta del paso y las **reglas
§10.1**, que ahora declara los dos mecanismos en una tabla y dice explícitamente que **los dos
aplican**, ninguno reemplaza al otro.

## 2. Cuatro movimientos, con historia preservada

| De | A |
|---|---|
| `PLAN.md` | `docs/planes/historicos/plan_scaffold_20261127_1135.md` |
| `docs/MEJORAS_FUTURAS.md` | `docs/roadmap.md` |
| `CONVENCIONES.md` | `docs/reglas/convenciones.md` |
| *(línea 10 del plan)* | `respuestas/` → `resultados/` |

Los tres primeros con `git mv`, **detectados por git como renombres al 100 %**. La línea 152 del plan
también dice `respuestas/`, y **no se tocó**: describe lo que el scaffold hizo cuando la carpeta se
llamaba así. Es historia, no un puntero.

## 3. La hoja de ruta, creada de verdad

`docs/roadmap.md` no es el archivo viejo renombrado: se **reestructuró** con la plantilla y se sembró
con lo que vivía disperso en tres documentos —`MEJORAS_FUTURAS`, `PLAN` §8 y el §9 de `analisis.md`—.
Quedó con **11 entradas** en Próximo / Después / Algún día, y 6 en *Ya hecho* enlazadas a su registro.

Se respetó la frontera que la mantiene útil: **lo roto no entra**. La violación del principio §6 de la
constitución —que el sistema pueda afirmar una ausencia de alérgeno que no puede respaldar— **no** está
en la hoja de ruta; vive en `analisis.md` §7.1, que es donde va un defecto. Una hoja de ruta llena de
defectos es un rastreador de errores con peores herramientas.

## 4. Las carpetas ausentes: las cuatro aplican

Ninguna se creó vacía. `docs/planes/` activa y `docs/revisiones/` esperan el primer **trabajo
planificado de varias sesiones** —que será la entrada *Próximo* de la hoja de ruta—; `manuales/` y
`referencias/` las crean los pasos 6 y 7.

## 5. Enlaces: 0 rotos, y la bitácora intacta

19 documentos vivos revisados, **0 enlaces rotos**. Dos no los cubrió el reemplazo automático —uno con
prefijo `docs/` y la nueva profundidad de `convenciones.md`— y se corrigieron a mano.

**La bitácora del curso no se tocó.** Seis registros citan las rutas viejas: dicen lo que era cierto
cuando se escribieron. La equivalencia quedó anotada **una sola vez** en el registro de adopción, que
es el lugar correcto para una nota de este tipo.

Antes de mover se verificó algo que un enlace de documentación no es: **tres archivos de código**
—`src/memoria/almacen.py`, `tools/aplicar_encabezados.py`, `tools/guardar_evidencias.py`— mencionan los
archivos movidos. Las cuatro menciones resultaron ser **texto en docstrings**, no rutas que el código
abra: nada funcional se rompió. Es la comprobación que el PM pidió al decir «cuidado con romper cosas».

## 6. Los dos hallazgos, con lo que se propuso

1. **El comando `ingenieria` está roto en toda la máquina.** No hay ningún Python ≥3.10 fuera de los
   venv (3.9.6 del sistema, 3.9.13 de anaconda) y al menos seis herramientas del manual exigen 3.10+.
   **No se tocó**: el lanzador es global y compartido con los otros proyectos del usuario. Acá se
   invocan con `.venv/bin/python <ruta>`, que funciona. La reparación la decide el PM.
2. **`APRENDIZAJES.md` y las reglas §11.1 se solapan** en cuatro temas. No se fusionaron: §11.1 es
   normativo y solo lleva trampas **con mecanismo**; APRENDIZAJES es la guía práctica de 33 entradas.
   Se agregó un puntero entre ambos y la resolución real queda para el paso 6.

## 7. Estado

Paso 4 cerrado. Suite: 151 pasan, 10 se saltan. El siguiente es el 5 (`readme-proyecto`).
