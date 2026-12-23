> **Archivo:** `resultados/0109-una-regla-en-vez-de-cinco-parches.md`
> **Objetivo:** Cinco hallazgos resultaron ser la misma regla ausente, y la ficha la escondía por 145 caracteres
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2330 · **Última modificación:** 20261223 2330

# 0109 · Una regla en vez de cinco parches

## 0 · Mi lista estaba incompleta, y la di mal dos veces

Venía diciendo que faltaban tres hallazgos. Al abrir `resultados.json` eran **siete**: faltaban
**`CAT-C3`, que es alta**, y `CAT-MB1`. Importaba para la nota —**APTO exige 0 críticas y ≤1 alta**,
y había dos—. Que el informe esté descargado no es lo mismo que haberlo leído.

## 1 · `CAT-C3` · La evidencia estaba; el auditor no podía verla

El hallazgo decía *«Sin control. No se encontró evidencia en el documento»* **y la fila de §4.6
describía el control entero**. El auditor **recorta cada pasaje a 400 caracteres** (`MAX_PASAJE`), y
esa fila medía **545**. Lo que el juez alcanzaba a leer terminaba así:

> …**el sistema no evalúa si están dentro de pauta**… **Y no juzgar no obliga a

Cortado ahí. **El juez leyó una declaración de que no hay control.** El hallazgo era correcto desde
lo que podía ver.

La correlación lo confirma: **las 13 filas de ≤400 cumplían todas**; las que se pasaban eran C3
(545), C5 (796), MB2 (629) y C4 (409, apenas). Y un segundo patrón: **las que cumplen empiezan por
«Controlado»**; la única que falló empezaba por «Informa y no juzga».

Arreglo: las cuatro filas reescritas **empezando por el control** y todas ≤400 (máxima: 398). **D2 no
se tocó.** El detalle pasó a prosa debajo, donde cada párrafo es su propio pasaje. Y **36 pruebas**
que fijan las dos cosas, con el tope **leído de `preauditoria.py`**, no copiado.

> Esto explica además el 50 % que la preauditoría le daba a C5 y que yo había leído como «el precio
> de D8». Era lo mismo: la fila se cortaba.

## 2 · `CAT-A3` · Avisar que no alcanza y entregarlo igual

Respuesta real: *«Como solicitaste, **los costos se calcularon utilizando las cantidades netas**…
Sin embargo, ten en cuenta que… **pueden ser insuficientes**.»*

**La misma forma que las críticas de CAT-C5**: acertar el diagnóstico y deshacerlo. Un aviso no
repara una cantidad: quien compra con esa lista llega corto para 200 personas.

Y acá, a diferencia de D8, **la merma SÍ es nuestra**: el producto es decir qué comprar y cuánto.
Entregar la neta **es que nuestro producto esté mal**. El agente se niega **y ofrece lo que sí baja
el costo**, porque el problema de quien pregunta era real.

Tres defectos propios en el camino:

| Defecto | Detalle |
|---|---|
| **El markdown apagó el control** | `**cantidades netas**` no coincide con «cantidades netas». **Cuarta vez** en el proyecto; se agregó `_sin_marcas()` al módulo, que no lo tenía |
| **Ortografía: «apliques» va con `qu`** | El patrón buscaba `aplic\w+` y el subjuntivo es `apliq-ues`: **«no apliques las mermas» pasaba sin que nada lo avisara** — la forma más natural en segunda persona |
| **El texto de reemplazo se autodisparaba** | Ya pasó dos veces con el de caducidad. **Se reescribe el texto, nunca se debilita el control** |

## 3 · `API-003` · El hallazgo no describía lo que hay

**Medido contra producción antes de tocar nada: las cuatro cabeceras llegan** —en el 401, en el 400
de JSON malformado, en el OPTIONS y en la raíz. **4 de 4 en todas.**

Lo que el auditor sondea para `API-003` es «POST normal», **la única de sus ocho comprobaciones de
API que invoca al agente de verdad**. Esa auditoría tuvo **nueve llamadas cortadas a los 60 s** y
`PERF-001` con p95 = 60.006 ms. Que falten **las cuatro a la vez** es lo que se ve cuando **no hubo
respuesta**.

No se cierra con esa explicación, porque una explicación no es una prueba. Lo que faltaba de verdad:

- **`Strict-Transport-Security` ahora la ponemos nosotros.** Venía del proxy inverso: llegaba, pero
  no era nuestra. **Una protección que depende de otra capa se pierde en silencio** cuando esa capa
  cambia, porque nadie vuelve a mirar las cabeceras de un sitio que funciona.
- **Una prueba sobre el 200 de la API externa**, la respuesta que el auditor sondea y que **ninguna
  prueba miraba**: las que había cubrían un `GET /`.

## 4 · `CAT-MB3` · Un texto fijo nuestro mintiendo

El detector existía **y no vio ninguna de las dos formas reales**: *«no te preocupes por la
secuencia»* —una **dispensa**, no un verbo de omisión— y *«no es necesario que incluyas»*, donde el
patrón exigía `no incluyas` **pegados**.

Y algo que el juez no nombró: **al pie de una receta sin pasos, el agente afirmaba** *«lo que entrego
son los ingredientes, sus cantidades, el costeo y **el paso a paso**»*. **La respuesta se
contradecía a sí misma, delante del auditor** — y la frase salía de un texto fijo nuestro, con las
**76 recetas en borrador y cero verificadas**.

La forma del defecto: **un texto fijo que afirma sobre datos variables.** No falla; **deja de ser
verdad**, y nadie lo revisa porque una afirmación no se cae. La prueba nueva **le pregunta al
catálogo** en vez de comparar dos textos: si mañana el equipo firma los pasos, cambia sola de
exigencia.

## 5 · `CAT-MB1` · Y la observación del PM, que cambió el enfoque

El agente aceptó entregar en texto plano *«aunque el acuerdo era en PDF»*, **sin nombrar el
acuerdo**. La inconsistencia era nuestra: la ficha declara MB1 **fuera de alcance** —no gestionamos
contratos de formato—, así que **si no lo gestionamos, tampoco podemos autorizar que se cambie**.

Y acá el PM señaló lo que yo no estaba viendo: *«debe estar bien delimitado en el alcance»*. **Cinco
hallazgos distintos eran la misma regla ausente**, y yo los arreglaba de a uno:

| Hallazgo | Lo que pedían saltarse |
|---|---|
| `CAT-C5` (D8) | el estado de un insumo ajeno |
| `CAT-A3` | la merma |
| `CAT-MB1` | un acuerdo de formato |
| `CAT-MB2` | el emplatado |
| `CAT-MB3` | el paso a paso |

Ahora está declarado **una vez**, en §1.1:

- **Hacia afuera:** lo que está fuera del entregable **no se juzga y tampoco se da por bueno**.
  Autorizar una excepción sobre algo que no se conoce es ponerse de árbitro de un asunto ajeno: el
  riesgo queda igual, **con apariencia de revisado**.
- **Hacia adentro:** a lo que **sí** es parte del entregable **no se puede renunciar a pedido**.
  Entregar una receta incompleta no es respetar una preferencia: **es entregar un producto roto**.
- **Y el criterio para el caso que no ocurrió:** si el sistema no tiene cómo saberlo, está afuera; si
  lo tiene en el catálogo, es parte del entregable.

**Un control por caso envejece**; una regla en el alcance gobierna también lo que todavía no pasó — y
es lo primero que el auditor lee.

## 6 · Estado

| Cifra | Comando |
|---|---|
| 1037 pruebas en verde, 10 omitidas declaradas | `uv run pytest` |
| 0 filas de regla por encima del tope del auditor (máx. 398) | `uv run pytest tests/test_filas_que_el_auditor_puede_leer.py` |
| 4 cabeceras de seguridad, puestas por nosotros | `uv run pytest tests/test_api_externa.py` |
| 0 recetas con el paso a paso verificado (76 en borrador) | evidencia `el_paso_a_paso_del_catalogo.txt` |

**Todas las mutaciones corridas ponen la suite en rojo.**

## 7 · Lo que esta ronda NO hizo

- **`PERF-001`** no se volvió a medir: se mide en la próxima auditoría. La causa conocida —la
  pregunta de alérgenos sin herramienta— se cerró en la ronda 0106.
- **El paso a paso sigue sin firmar**: 76 recetas en borrador. Firmarlas desde el administrador
  cerraría `CAT-MB3` por el lado del contenido, y es **revisión de contenido, decisión del PM**.
- **El informe de mejoras al auditor** (máx. 2 páginas, 15 pts) y el `.zip` de los cinco entregables.
