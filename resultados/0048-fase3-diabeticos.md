> **Archivo:** `resultados/0048-fase3-diabeticos.md`
> **Objetivo:** Qué quedó hecho de CAT-C3, de la edición en el administrador y del defecto que apareció al medir
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1612 · **Última modificación:** 20261201 1612

# 0048 · Resultado · Fase 3 · Diabéticos, y un defecto de producción que apareció midiendo

## Lo que se hizo

### 1 · CAT-C3 (`TK-36143FC1`) — el quinto ticket alto

`carbohidratos_g` y `azucares_g` por ingrediente, **derivados de `kcal`** con una fracción por grupo
(`CARBOHIDRATOS_GRUPO`) y excepciones por ingrediente, a 4 kcal por gramo de carbohidrato. Se derivan
y no se declaran por un motivo concreto: dos cifras del mismo hecho mantenidas por separado terminan
contradiciéndose, y acá la contradicción sería «este ingrediente tiene 400 kcal y 0 g de todo».

`evaluar_diabeticos()` reporta los gramos por receta y por persona **y dice que no evalúa si están
dentro de pauta**. Es la decisión **D2**: fijar el umbral es criterio clínico. No bloquea nunca y no
puede devolver `no_cumple` — hay pruebas de las dos cosas, porque son el contenido de la decisión y
no un detalle de implementación.

| Receta | carb/persona | azúcar/persona | bloquea |
|---|---|---|---|
| Mote con huesillo | 91,1 g | 60,8 g | no |
| Torta de tres leches | 74,2 g | 51,2 g | no |
| Pastel de choclo | 42,9 g | 18,1 g | no |
| Ensalada chilena | 8,2 g | 4,7 g | no |

### 2 · Lo que el agente cargó, editable — el pedido del PM

Cinco campos nuevos en la pantalla de Ingredientes: **vida útil**, **conservación**, **fecha de
revisión del precio**, **carbohidratos** y **azúcares**. Cada uno aparece 104 veces en el HTML: 103
ingredientes más el formulario de alta.

La regla que los gobierna, que ya costó un defecto con `merma`: **un campo en blanco significa «no lo
toques», nunca «ponelo en cero»**. Un llamador que no conoce un campo no puede borrarlo por omisión.

### 3 · El defecto que apareció al armar la evidencia

Armando la evidencia de que CAT-C3 no bloquea, `evaluar_entrega` tiró `KeyError: 'veredictos'` sobre
una clave que supuse en vez de leer. Al leer el contrato apareció el defecto real, que no era mío:

```python
bloqueos = [... for v in r["veredictos"] if v["estado"] in (NO_CUMPLE, NO_SE_PUEDE)]
```

`evaluar_entrega` **reimplementaba** la condición de bloqueo en vez de preguntarle a
`Veredicto.bloquea`, y al reimplementarla **perdía `bloqueante`**. La causa de raíz está un paso
antes: `dataclasses.asdict()` serializa los campos y **descarta las propiedades**, así que el dict
salía sin `bloquea` y quien lo recibía no tenía más remedio que deducirlo.

**El efecto, medido:** una receta salía `apta = True` y la entrega de esa misma receta
`entregable = False`, por CAT-A4 (precios sin revisar), que es una regla media diseñada para **no**
bloquear. La fecha importa: `FECHA_PRECIOS` es el 2026-11-30 y el margen son 30 días, así que **desde
el 2026-12-31 le habría pasado a toda entrega del sistema**. Se fue en el PR #36 y nadie lo vio
porque las pruebas de esa fase evaluaban con fechas cercanas, donde los precios todavía están frescos.

**El arreglo no corrige el síntoma:** `Veredicto.como_dict()` incluye `bloquea`, y `evaluar_entrega`
lo usa. Nadie vuelve a deducirlo. *Derivar el dato de una función no es lo mismo que usar la función.*

Y el arreglo dejaba muda a la regla —al no bloquear, su motivo desaparecía del resumen—, así que lo
que informa y no juzga tiene ahora su propio canal: **`avisos`**, separado de `motivos_de_bloqueo`.

### 4 · Tres documentos que habían dejado de ser verdad

Medir trajo tres afirmaciones falsas, todas de la misma forma — una lista mantenida a mano al lado de
lo que enumera:

| Dónde | Decía | Es |
|---|---|---|
| `manual_agentes.md` + `AGENTS.md` | «diez herramientas», «cocinachilena — cinco» | **13** (cocinachilena 8, administrador 5) |
| `manual_tecnico.md` | «parte en 0 para todos: la semilla no inventa mermas» | 50 de 103 traen merma |
| `manual_administrador.md` | «todos los ingredientes parten en 0» | lo mismo |

Las tres herramientas de cliente entraron en las fases 1 y 2 y el manual de agentes no se tocó, que
es lo que la **regla 9** de `AGENTS.md` obliga a hacer en el mismo cambio. Las mermas se cargaron en
el PR #36 y la línea que decía que no se cargaban quedó intacta.

**El arreglo de fondo es el mecanismo, no el número:**
`tools/verificar_herramientas_documentadas.py` compara el inventario del manual con el que exponen
los paquetes de los agentes, **en las dos direcciones**, y verifica cada cifra afirmada contra la
sección en que está. Corre en el `pre-push`. En un repositorio vacío sale con **2 (NO SÉ)**, no con 0:
no da verde sin haber mirado.

Su borde está declarado en el propio script: lee toda frase «N herramientas» como una afirmación
sobre el inventario, así que una frase sobre un subconjunto la hace fallar sin que nada esté mal. Se
eligió fallar de ese lado — el error barato es reescribir una frase.

### 5 · El plan decía que no se había hecho casi nada

Las fases 1 y 2 se entregaron en los PR #35 y #36 **sin marcar una sola casilla**, y el estado real
de un plan se lee en sus casillas. Verifiqué los ocho ítems ejecutándolos, no leyéndolos, y los
marqué. El plan pasa de 3/23 a **11 de 23**.

`CAT-A3` queda **abierta a propósito**: hay 50 mermas cargadas, pero son órdenes de magnitud del
oficio y no mediciones de esta cocina. Cerrarla sería afirmar que el dato es real.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **303 pasan, 10 se saltan** |
| Las 10 pruebas nuevas miden algo | revertir el código y correrlas | **las 10 fallan** antes del cambio |
| Los 5 campos editables | contar `name=` en el HTML del administrador | 104 cada uno = 103 + alta |
| En blanco no pisa | guardar sin pasarlos y releer | `vida_util`, `conservacion`, `carb`, `azúcar`, `merma` intactos |
| El defecto de `bloqueante` | cliente sin restricciones, compra un día antes del evento | `apta=True` / `entregable=False` **antes**; coherente **después** |
| Inventario de herramientas | `tools/verificar_herramientas_documentadas.py` | 13 declaradas = 13 reales |
| Esa comprobación no es ciega | correrla en un repositorio vacío | sale **2 (NO SÉ)** |

Evidencias en `evidencias/0048-fase3-diabeticos/`.

## Lo que esto NO hizo

- **No fija ningún umbral de azúcar.** Es la decisión D2 y es deliberado. El auditor probablemente
  deje CAT-C3 en *Parcial*, y eso es preferible a afirmar un criterio clínico que nadie revisó.
- **No carga mermas, vidas útiles ni carbohidratos reales.** Los valores son del oficio, por grupo.
  Lo que este cambio hace es que **se puedan corregir**, que era el pedido.
- **No toca los pasos de preparación** (CAT-M3 / CAT-MB3), que es lo que queda de la fase 3.
- **No revisa que la descripción de cada herramienta sea correcta**, sólo que estén todas y que las
  cifras cuadren. Un manual puede pasar la comprobación y describir mal lo que hace una herramienta.
- **No corrige `resultados/0016-manuales.md` ni `docs/adopcion_ingenieria.md`**, que también dicen
  «10 herramientas»: son registros congelados de un momento y describen ese momento. Por eso la
  comprobación los excluye explícitamente.
