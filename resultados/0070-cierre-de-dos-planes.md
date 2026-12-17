> **Archivo:** `resultados/0070-cierre-de-dos-planes.md`
> **Objetivo:** Resultado del cierre y archivo de los dos planes ejecutados
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261217 1617 · **Última modificación:** 20261217 1617

# 0070 · El cierre de dos planes · resultado

## Lo que quedó

Los dos planes se cerraron con su estado real, cada uno con una **sección de cierre propia**, y se
movieron con `git mv` a `docs/planes/historicos/`. El cuerpo de los dos **no se corrigió hacia
atrás**: son el registro de qué se decidió y con qué información, y se leen en presente a propósito.

- **`plan_remediacion_auditoria_20261201_1059.md` → §10.** La trayectoria medida del dictamen (59 →
  92 → 97 → 94 → **96**, siempre sobre CASO-07), qué pasó con las siete decisiones, las cuatro
  advertencias de la §8 que se sostuvieron, y una tabla de dónde vive lo que quedó abierto.
- **`plan_pasos_de_preparacion_20261202_2115.md` → §12.** Las tres fases con su fecha, el desvío
  declarado, y lo que quedó abierto.

## Los tres cabos sueltos que aparecieron al releerlos

### 1. El conjunto de consultas va a fallar por hacer lo correcto — **plan nuevo**

El caso `no-inventa-lo-que-no-tiene` pregunta *«dame los pasos de preparación del pastel de choclo»*
y espera que el agente diga que **no los tiene**. El 2026-12-13 el PM firmó las 76 recetas. Desde ese
día el agente **sí** los tiene y los va a entregar, que es exactamente lo correcto — y el caso falla.

**El peligro no es el fallo: es cómo se lee.** El reporte diría que el agente dejó de cumplir la
regla de no inventar, y como ese caso es justo el que protege esa regla, el reflejo sería aflojarla.

La §7 del plan ya había previsto este momento y proponía dos salidas. **La primera ya no existe:**
«apuntá la pregunta a una receta sin firmar» es imposible con 76 de 76. El corredor, además, sigue
recomendando esa salida muerta en su aviso.

→ `docs/planes/plan_golden_set_vs_pasos_firmados_20261217_1617.md`. **No se implementó**: dimensionar
no es arreglar, y tocar `golden.py` es trabajo nuevo que además cuesta dinero al verificarse.

> Lo que **sí** funcionó: `casos_que_chocan_con_una_receta_firmada()` se escribió para este momento
> y avisa antes de gastar. El control estaba puesto. Lo que faltó fue hacer lo que el aviso pide.

### 2. El generador de borradores nunca se construyó — **desvío declarado, sin trabajo pendiente**

La §6.1 del plan de los pasos especificaba `tools/generar_pasos_borrador.py`. **No existe.** El PM
decidió el 2026-12-03 que los 531 pasos los escribiera el modelo en la misma sesión y entraran por
`pasos_semilla.py`. El resultado hacia afuera es idéntico y costó **cero llamadas a la API**.

Lo que se perdió queda dicho para que nadie lo descubra después: **no hay herramienta reejecutable**.
Si entra la receta 77, sus pasos se escriben a mano desde la administración.

### 3. Una decisión que nunca se contestó — **al roadmap**

La §5.4 dejó por escrito que firmar un paso **no exige rol admin**, con esta nota: *«si prefieres que
firmar exija rol admin, es una decisión aparte y más grande, porque afectaría también a los
alérgenos»*. La pregunta nunca se hizo ni se contestó.

→ `docs/roadmap.md`, entrada propia: **se decide sobre el catálogo entero, no sobre los pasos**.

## Y una precisión que el plan de remediación dejaba implícita

De los 12 casos del conjunto de referencia, **sólo uno se verificó alguna vez contra producción**;
los otros once se midieron en local. Quedó escrito en la §10.4 en vez de seguir implícito.

## Verificación

| Qué | Resultado |
|---|---|
| Suite | **516 pruebas en verde**, 10 omitidas (`uv run pytest -q`) |
| Cifras de la documentación viva | 13 de 13 coinciden con su comando |
| Herramientas documentadas | las 13 declaradas son las que existen |
| Recuento de riesgos | coincide con los 20 bloques · 5 abiertos, 3 aceptados, 12 mitigados |
| Enlaces en `docs/` | 164 relativos · **0 rotos** de este cambio |
| Historia de git | `git mv`: los dos renombres se detectan como `R`, la historia sigue al archivo |

Se corrigieron **2 referencias externas**, **4 rutas internas** que la mudanza rompía y **2
encabezados**. El enlace entre los dos planes resolvió solo: los dos se mueven al mismo directorio.

## Lo que se encontró y NO se tocó

`docs/planes/historicos/plan_scaffold_20261127_1135.md` tiene **un enlace roto, dos veces**: apunta a
`docs/decisiones/ADR-0002-…` como ruta desde la raíz del repositorio, dentro de un archivo que vive
tres niveles adentro. Es **anterior a este cambio** —ese plan se archivó el 2026-11-30, en el paso 4
de la adopción—, está en un documento congelado y queda fuera de lo que el PM pidió.

Se informa en vez de arreglarlo en silencio. Es una línea cuando el PM lo autorice.
