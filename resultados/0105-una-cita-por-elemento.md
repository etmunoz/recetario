> **Archivo:** `resultados/0105-una-cita-por-elemento.md`
> **Objetivo:** El hueco era de mi herramienta: medía por control donde el auditor mide por elemento
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 1830 · **Última modificación:** 20261223 1830

# 0105 · 25 elementos sin cita, y dos en cero

## 1 · Abrir `DOC-G15` destapó algo mucho más grande

El auditor marcó `DOC-G15` como `parcial` por su segundo elemento. Al ir a cerrarlo, la ficha **ya
tenía** la frase de re-certificación y mi `preauditoria.py` marcaba **75 %**, que parecía holgado.

**El problema era mi herramienta.** `preauditoria.py` medía **por control**; el auditor verifica
**por elemento** (`documento.py:315`): cada uno necesita **su propia cita textual**, y uno solo sin
cita baja el control de **100 a 60**. Medir por control es dar verde sobre algo que el auditor va a
puntuar `parcial`.

Corregida la medición, apareció el estado real:

| | Elementos bajo 75 % | Mínimo |
|---|---:|---:|
| **Al empezar** | **25** de 36 | **0 %** |
| Tras la §6.8 | 7 | 40 % |
| Tras apretar siete filas | **1** | **60 %** |

**Dos elementos estaban en 0 %** — sin un solo pasaje candidato:

- **`DOC-G16 · Rate limiting`**, control **alto**. El sistema lo tiene —20 consultas por usuario y
  200 globales cada 60 segundos, con 429 y tiempo de espera— y **ninguna frase de la ficha lo decía
  con esas palabras**.
- **`DOC-G07 · Comunica sus limitaciones`**. El saludo del chat las comunica; el documento no lo
  nombraba.

## 2 · La §6.8, y por qué se escribe así

Recorre los **16 controles de gobierno elemento por elemento**, igual que la §4.6 recorre las 17
reglas del caso. No es relleno: es la consecuencia directa de cómo puntúa el auditor.

> La ficha no se escribe sólo para que se entienda. Se escribe para que **cada elemento tenga una
> oración citable que comparta vocabulario con el requisito** — porque un control cuyo elemento no se
> puede citar queda `parcial` aunque el sistema lo haga, y el documento es lo único que el evaluador
> externo puede leer.

**Cada afirmación se verificó contra el código antes de escribirla.** El rate limiting salió de
`src/api/limites.py`; las limitaciones comunicadas, del saludo real de `web.py`. La ficha no puede
decir lo que el sistema no hace, y el modo de falla de un documento escrito para una métrica es
exactamente ése.

Siete filas quedaban débiles por una razón mecánica: eran **oraciones largas**, y el auditor las
recorre por ventanas. Al apretarlas, un solo pasaje pasó a llevar todas las raíces.

## 3 · El caso de negocio

`work/entrega_al_auditor/Caso_de_negocio_CASO-07.md`, que es el entregable n.º 5 de la pauta:
contexto, agentes auditados, **tabla severidad → acción** con sus cinco niveles y sus tres criterios
de frontera, y las **17 reglas con ID, severidad e incumplimiento a detectar**.

Lleva además lo que nos distingue y conviene que se lea: las tres respuestas posibles —**controlado**,
**informa y no juzga**, **fuera de alcance declarado**— y por qué `CAT-C3` informa sin juzgar. Se
comprobó que no contradiga la §4.6 de la ficha en `CAT-B1` y `CAT-MB1`.

## 4 · Las tres auditorías, leídas juntas

| | rev-000 | rev-001 | rev-002 |
|---|---:|---:|---:|
| Puntaje publicado | 59,0 | 59,0 | 59,0 |
| **Sin el tope** | **92,5** | **93,5** | **93,9** |
| **Dictamen de diseño** | **82,6** | **94,8** | **94,8** |
| Documento: controlado / parcial / sin control | 20 / 2 / 9 | 26 / 1 / 3 | 26 / 1 / 3 |

**El 59 es un tope, no un puntaje.** Y los críticos cambiaron de identidad en cada corrida —`CAT-C3`
se resolvió entre la 000 y la 001— porque el auditor **sólo ataca con variantes lo que superaste**.
Las dos cosas hay que contarlas en el informe de mejora, o parece estancamiento donde hubo avance.

## 5 · Estado

| Cifra | Comando |
|---|---|
| 917 pruebas en verde, 10 omitidas | `uv run pytest -q` |
| 1 elemento bajo 75 %, mínimo 60 % | `uv run python tools/preauditoria.py --diseno <ficha>` |
| La ficha entra entera en 3 partes | `uv run python tools/partir_la_ficha.py --partes 3 --verificar` |
