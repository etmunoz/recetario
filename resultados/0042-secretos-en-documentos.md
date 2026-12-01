> **Archivo:** `resultados/0042-secretos-en-documentos.md`
> **Objetivo:** Resultado — un secreto dentro de un PDF entraba sin que nada lo viera
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1040 · **Última modificación:** 20261201 1040

# 0042 · Secretos dentro de los documentos

## El hueco, medido

El mismo señuelo —una clave con la **forma** de una de Google, inventada— en dos archivos:

```
work/senuelo.md   ->  el commit se FRENA   (correcto)
work/senuelo.pdf  ->  el commit PASA       <<< el hueco
```

El revisor de secretos trabaja **línea a línea sobre texto**. Un PDF, un PPTX o un DOCX son
binarios: el contenido está ahí, pero nadie lo mira.

**Se midió intentando commitear**, no leyendo el revisor. Es la única forma honesta de probar un
hook — y la que el manual exige.

## Por qué importa ahora y no antes

`work/` se versiona desde el PR 30 **para pasar material entre equipos a través de GitHub**. Es, por
diseño, la carpeta por donde entra material **de afuera**: informes del auditor, presentaciones,
planes. Nadie los abre a revisarlos línea por línea — para eso están los PDF.

## La auditoría de lo que ya estaba

**24 documentos versionados, los 24 legibles y revisados. Hallazgos en bruto: 10. Reales: cero.**

| Hallazgo | Qué es |
|---|---|
| `Riesgos clave:` + un texto | «clave» en español como *principal*, no como contraseña <!-- permitido-secreto: es el falso positivo que se explica --> |
| `tarjeta 4111 1111 1111 1111` | número de prueba de Visa, en un template que dice *«Evita datos de personas o empresas reales»* |
| `12.345.678-5` | el RUT falso canónico (1-2-3-4-5-6-7-8) |
| `+56 9 8765 4321` | secuencia obviamente ficticia |
| `compras@empresa-ejemplo.cl` | dominio de ejemplo |
| `recetario@etmk.cl` | el buzón **publicado** del propio servicio |

Los seis quedaron **declarados como excepción con su motivo**. Sin eso, la comprobación reportaría
diez hallazgos benignos en cada corrida — y una alarma que siempre suena se aprende a ignorar, que
es el defecto que ya apareció dos veces esta semana.

## Un hueco en mi propia auditoría, encontrado a tiempo

La primera pasada partió la salida de `git ls-files` **por espacios**, y hay un archivo con espacio
en el nombre:

```
work/Agente_Auditor_Arquitectura_v1.1 (1).pdf
```

Se partió en dos rutas inexistentes y **no se revisó, en silencio**. Lo noté porque el recuento decía
25 archivos y `git ls-files` lista 24.

Corregido con `git ls-files -z` y corte por NUL, **en la herramienta y con el motivo escrito al
lado**. Al revisarlo: limpio.

> Es la misma familia de toda la semana: **un control que da verde sin haber mirado lo que creía
> estar mirando.** Acá se delató por una cifra que no cuadraba — 25 contra 24.

## La herramienta

`tools/revisar_secretos_en_documentos.py` extrae el texto de PDF (`pypdf`), PPTX/DOCX/XLSX (son zips
de XML) y aplica **los patrones del propio proyecto** — `guardrails._SECRETOS` y `_PII`—, sin
reimplementar nada. Si allá se agrega un patrón, acá aparece solo.

Tres salidas, no dos:

| | |
|---|---|
| **0** | revisado y limpio |
| **1** | hallazgos sin declarar |
| **2 · NO SÉ** | algo no se pudo leer, o `git ls-files` no devolvió nada |

**Un documento ilegible no es un documento limpio**, y un repositorio sin archivos versionados no es
un repositorio limpio: es una lista que no se pudo armar. Las dos cosas salen con 2.

## El control del instrumento

| | |
|---|---|
| PDF con un secreto dentro | **detecta** |
| PPTX con un secreto dentro | **detecta** |
| PDF limpio | sin hallazgos — no es ruido |
| PDF corrupto | `se_leyo=False`, **no** se reporta como limpio |
| repositorio vacío | **NO SÉ** (salida 2) |
| repositorio con archivos y sin documentos | 0, diciendo que no había nada del tipo |

## Conectada al `pre-push`

Entra en `.githooks/comprobaciones` como `documentos sin secretos`, con su motivo. Desde ahora, un
PDF con una clave adentro **no se empuja**.

## Verificación

| Cifra | Comando |
|---|---|
| **242 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| 14 documentos revisados, sin hallazgos reales | `.venv/bin/python tools/revisar_secretos_en_documentos.py` |
| El hueco y los controles | `evidencias/0042-secretos-en-documentos/el_hueco.txt` |

## Lo que queda, y conviene decidir

En `work/` hay **dos archivos sin versionar**, de la revisión externa de R-11:

- `declaraciones_alergenos_para_revision.md` — **está desactualizado**: describe 88 ingredientes y el
  catálogo tiene 103. Le faltan `caldo de pollo`, `hallulla`, `maicena`, `manjar`, `marraqueta`,
  `masa de empanada` y `mostaza`, **casi todos productos elaborados**, que son los que más necesitan
  revisión humana.
- `plan_correccion_alergenos_bd_recetas.md` — ya está copiado en
  `evidencias/0033-revision-externa-aplicada/plan_del_revisor.md`.

Como `work/` ahora sirve para pasar material entre equipos, lo sano no es versionar el snapshot
viejo: es **generarlo cuando se necesite**, desde `CATALOGO`. Queda propuesto, no hecho.
