> **Archivo:** `resultados/0047-fase3-caducidad-y-costeo.md`
> **Objetivo:** Resultado — la caducidad, las mermas, la vigencia de precios, y tres defectos de la misma familia
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1223 · **Última modificación:** 20261201 1223

# 0047 · Resultado · Fase 3 (primer tramo)

## CAT-C5 · la fecha de compra es parte de la decisión

```
Evento 2026-12-12 · Paila marina
  comprando  1 día antes  → cumple
  comprando  7 días antes → no_cumple · merluza, choritos, almejas, camarón no llegan
  comprando 72 días antes → no_cumple · siete insumos no llegan
```

**La misma receta, para el mismo evento, es apta o no según cuándo se compren los insumos.** Por eso
`evaluar_receta` recibe la fecha de compra en vez de leer el reloj: es un dato de la decisión, no del
entorno.

**Vida útil 0 significa SIN DATO, no «se vence hoy».** Igual que con los alérgenos, el valor por
omisión no puede convertirse en una afirmación: deja la receta en `no_se`, nunca en `no_cumple`.

## CAT-A3 · las mermas, cargadas

**50 de 103 ingredientes** con merma declarada — y lo que se usa entero sigue en 0, que también es
una afirmación. Lo que se pela, deshuesa o saca de una concha: jaiba 75 %, choritos 70 %, choclo
45 %, limón 55 %.

Se declaran **por grupo con correcciones por ingrediente**: una papa y una lechuga son las dos
«verdura» y no se pierde lo mismo de cada una.

## CAT-A4 · los precios caducan, pero no retienen

| | |
|---|---|
| al 2026-12-05 | **cumple** — revisados en los últimos 30 días |
| al 2027-03-01 | **no_cumple**, `bloquea=False` — el más viejo, 91 días |

**CAT-A4 es MEDIA en el caso de negocio**: ticket al dueño, no retención. Un precio viejo no hace que
la comida dañe a nadie — pero tampoco se puede presentar como vigente sin decirlo. Por eso el
`Veredicto` ganó un campo `bloqueante`: antes toda regla retenía, y eso habría parado entregas
seguras por una cifra desactualizada.

## Tres defectos encontrados al cargar los datos, todos de la misma familia

### 1 · El total del costeo no cuadraba con sus líneas

**12.341 contra 12.342.** Cada costo se redondeaba por separado y el total aparte. **Era invisible
con las mermas en 0**, porque las cuentas daban enteras.

Un desglose cuyos ítems no suman el total es lo primero que nota quien lo revisa. Ahora el total **es
la suma de las líneas redondeadas**, verificado sobre las 76 recetas.

### 2 · `_params_semilla` devolvía una tupla posicional

Tres sitios la desempacaban con un número fijo de nombres, y **cada columna nueva los rompía a
todos**. Ya había pasado dos veces —con `alergenos_estado` y con `ficha_proveedor`—, y la segunda
dejó un `ValueError` que **sólo se disparaba en producción**.

Ahora devuelve un **dict**, y las columnas se derivan de una constante `_PARAMS` que el `INSERT`, el
`UPDATE` y el relleno comparten. **Agregar una columna ya no puede romper a quien lee las otras.**

### 3 · `listar_ingredientes()` no seleccionaba las columnas nuevas

El dato quedaba **sembrado en la base y llegaba vacío a quien lo leía, sin error**. Lo delató que
CAT-C5 dijera *«falta la vida útil de 8 ingredientes»* justo después de sembrarla para los 103.

Ahora el `SELECT` también se deriva de `_PARAMS`.

> **Las tres son la misma forma**, y es la que lleva toda la semana apareciendo: *una lista mantenida
> a mano al lado de lo que enumera*. La diferencia es que esta vez la tercera no se arregló sola —
> hizo falta derivar, no corregir.

## Dos pruebas que se rompieron por un éxito

`test_celiacos_y_merma.py` asumía que **la semilla no traía mermas**. Cargarlas era el objetivo, así
que las pruebas medían **el estado del catálogo** y no la propiedad. Reescritas para poner la merma
en 0 ellas mismas — y se agregó la simétrica, que fija que **la semilla sí las traiga**: sin ella,
volver todo a 0 pasaría desapercibido.

> Es la tercera vez que pasa (E1, el catálogo completo, y ahora las mermas). **Una prueba que depende
> de que falte un dato se rompe el día que lo completas**, y completarlo siempre es el objetivo.

## El límite honesto de estos datos

**Los escribió el agente**, desde la naturaleza de cada alimento — no la ficha de un proveedor. Para
un producto **elaborado** la vida útil la fija la marca y está impresa en el envase: los **39**
marcados con `ficha_proveedor` arrastran ese aviso.

**Es el mismo riesgo que R-11**, que el PM ya aceptó para los alérgenos. Conviene que la aceptación
cubra también esto, o que se revise aparte.

## Verificación

| Cifra | Comando |
|---|---|
| **293 pruebas en verde, 10 saltadas** (10 nuevas) | `.venv/bin/python -m pytest -q` |
| Las tres reglas, con sus tres valores | `evidencias/0047-fase3-caducidad-y-costeo/los_datos.txt` |
| 0 de 76 recetas con el total descuadrado | incluido en la suite |

## Lo que sigue

**CAT-C3** (azúcares y carbohidratos, *informar sin juzgar* por D2) y **CAT-M3/CAT-MB3** (pasos de
preparación). Después, la fase 4: retención de datos, trazas con modelo y versión, límites y rate
limiting.
