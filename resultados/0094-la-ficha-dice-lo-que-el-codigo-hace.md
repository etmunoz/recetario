> **Archivo:** `resultados/0094-la-ficha-dice-lo-que-el-codigo-hace.md`
> **Objetivo:** Los cinco hallazgos de la revisión documental, corregidos, y la causa de fondo atada
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1700 · **Última modificación:** 20261222 1700

# 0094 · Resultado — cinco hallazgos, y por qué ninguno lo vio una herramienta

## El dato que explica a los cinco

El verificador de cifras dio **7 de 7**. Y ese verde es lo más importante de la revisión **por lo que
no cubre**: sólo mira las cifras que **declaran su comando al lado**, todas en el Anexo D. Su lista
blanca de programas es `git grep wc cut cat head echo printf` — **sin Python**, así que no puede
contar nada que haya que *ejecutar* para contar. Las cifras del catálogo y de las tablas viven en
prosa, y por eso envejecen sin que nada avise.

**Tres de los cinco hallazgos son exactamente eso.**

## Los cinco, corregidos

| | Hallazgo | Corrección |
|---|---|---|
| **H1** | Una celda se contradecía a sí misma: *«la interfaz programática **no tiene tope por usuario**»* y, dos frases después, *«tiene su propio tope declarado —**60**—»*. El código dice `SIN_TOPE_PROPIO = None`: la primera era cierta y la del 60 era un **resto** de cuando sí lo tenía | Se eliminó el tope fantasma y la celda se partió en tres filas —exenciones, por minuto, a la vez— que es como se lee |
| **H2** | *«**Once** tablas no se purgan»* · `SIN_PLAZO` declara **12** | Corregido a doce, **y atado a una prueba** |
| **H3** | La tabla de cabecera decía *«Versión y fecha: **0.2.4 · 17 de diciembre**»* con el título en **v0.2.7**: tres versiones sin actualizar, en lo primero que lee quien evalúa desde fuera | Corregido, **y atado a una prueba** que compara nombre de archivo, título y tabla |
| **H4** | La fila «Canales» omitía la **interfaz programática**, que es la puerta por la que el auditor externo consulta al agente | Agregada, con su clave propia y el cierre por omisión |
| **H5** | Dos filas de tabla de **982** y **2.104** caracteres, ilegibles en el PDF | Partidas. El máximo pasó de 2.104 a **755** |

**H5 era en parte mío**: la fila de 2.104 caracteres la escribí ese mismo día, acumulando tres
remediaciones en una sola entrada del historial.

## La causa de fondo, atada

Corregir las cifras no impide que vuelvan a envejecer. Como el verificador del manual central **no
puede** contarlas —su lista blanca no tiene Python—, se cerró por la vía del proyecto: **pruebas
atadas al hecho**, en `tests/test_ficha_del_auditor.py`.

| Prueba nueva | Qué compara |
|---|---|
| `test_las_cifras_del_catalogo_coinciden_con_el_catalogo` | 76 recetas · 7 categorías · 103 ingredientes · 82 sinónimos · 15 composiciones, contra `bd_recetas` |
| `test_la_cifra_de_tablas_sin_purga_coincide_con_la_politica` | la cifra en prosa contra `len(retencion.SIN_PLAZO)` |
| `test_la_cifra_del_conjunto_de_referencia_coincide_con_el_codigo` | contra `len(golden.CASOS)` |
| `test_la_version_de_la_cabecera_es_la_del_titulo` | nombre del archivo = título = tabla de resumen |

Leen la cifra **del propio texto de la ficha** y fallan si la frase desapareció: *una prueba que no
encuentra qué comparar no puede dar verde*.

**Probadas por mutación:** devolviendo los tres hallazgos a la ficha —«once tablas», «0.2.4 · 17 de
diciembre», «12 preguntas»— fallan las tres pruebas que les corresponden.

## Lo que la revisión NO pudo verificar, y queda dicho

- **«4 cuentas» de login**: la suite es hermética y sin base no hay a quién contar.
- **Las afirmaciones sobre procesos humanos** —el comité que aprueba, el acta para reactivar un
  agente pausado, la firma del paso a paso—: no hay código contra el cual contrastarlas. Sólo el PM
  puede confirmarlas.
- **Los comandos del Anexo C**: no se ejecutaron. La skill de revisión prohíbe correr scripts del
  proyecto, y con motivo medido: una revisión corrió uno y el script modificó un documento vivo.

## Una propuesta que no se ejecutó

La §3 describe el flujo en **doce pasos numerados en prosa** —guardias de entrada, ruteo, pausa,
agente, cinco guardias de salida—. Un diagrama ahorraría tres párrafos. **Es una propuesta, no un
hallazgo**, y no se hizo en esta ronda.

## Verificación

- Suite: **753 pruebas en verde** (antes 749).
- Las trece cifras con comando declarado, en verde.
- Arnés, con la ficha nombrada como documento de diseño: **33 de 33**, cero verdes falsos.
