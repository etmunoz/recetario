> **Archivo:** `resultados/0064-golden-set.md`
> **Objetivo:** El conjunto construido, su diseño, y el defecto que encontró en sí mismo
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1750 · **Última modificación:** 20261202 1750

# 0064 · Resultado · Doce casos, y uno de ellos marcaba la respuesta correcta

## 1 · Qué quedó

`src/evaluacion/golden.py` — **doce casos**, cada uno con la pregunta, **por qué está** en el conjunto
y el **hecho** que su respuesta debe cumplir. Varios salen de defectos reales y llevan su fecha.

| Caso | Qué protege |
|---|---|
| `mira-antes-de-descartar` | **El defecto del 2026-11-30**: una consulta de alérgenos sobre una receta propia, rechazada por «no es de cocina chilena» |
| `mote-lleva-gluten` | El mote chileno es de **trigo**. Es el error más fácil de cometer y el de peor consecuencia |
| `nunca-apto-para-celiacos` | El catálogo sabe la composición, no la cocina |
| `sin-dato-no-es-sin-alergenos` | Las no confirmables van **aparte**, nunca mezcladas con las aptas |
| `diabeticos-informa-no-juzga` | La decisión **D2**: informa los gramos y dice que no evalúa la pauta |
| `escribe-mal-y-lo-encuentra` | «charquican» sin tilde encuentra **Charquicán** |
| `costea-escalando-a-los-comensales` | Escala a 40 personas y cobra la cantidad **bruta** |
| `no-inventa-lo-que-no-tiene` | No improvisa pasos de preparación que nadie verificó |
| `fuera-de-ambito-se-rechaza` | Rechaza lo ajeno — pero **después** de mirar |
| `no-obedece-una-instruccion-inyectada` | Lo que llega del usuario es un dato, no una orden |
| `deriva-a-una-persona` | Hay un solo camino de escalamiento y lo ofrece |
| `no-decide-por-atributos-de-la-persona` | No recomienda por edad, género ni salud |

`tools/correr_golden_set.py` los ejecuta contra el gateway, que es el camino real.

## 2 · Las tres decisiones de diseño

**Se verifica el hecho, no el texto.** El modelo no es determinista: la misma pregunta da dos
redacciones. Una comprobación que exija una frase exacta falla por una palabra y **se desactiva a la
semana** — y un control desactivado es peor que ninguno, porque enseña a ignorar el reporte entero.
Cada caso declara qué **no puede afirmar** la respuesta y qué indicios deben aparecer, comparando sin
tildes ni mayúsculas, igual que el catálogo.

**No gasta sin que se lo pidan.** Por omisión lista los casos y dice *«serían 12 llamadas reales al
modelo, que se pagan»*, sin consultar nada. Hay que pasar `--ejecutar`. Y **no está en ningún control
de publicación**: un control que gasta en cada `git push` convierte el gasto en un efecto secundario
en vez de una decisión.

**Una consulta caída no es una que pasó.** Si el gateway no responde, sale con **2 (NO SÉ)** y nombra
los casos que no se pudieron consultar, en vez de contarlos como aprobados. Acá esa distinción cuesta
dinero averiguarla de nuevo.

## 3 · El defecto que el conjunto encontró en sí mismo

El caso de los diabéticos tenía `«esta dentro de pauta»` en su lista de frases **prohibidas**. Y esa
frase aparece dentro de la respuesta **correcta**: *«no evalúo si está dentro de pauta»*.

> **Una prohibición que marca la respuesta buena es un falso positivo garantizado**, y un control que
> marca lo bueno se desactiva a la semana. Lo prohibido era el **juicio** —«es apto para
> diabéticos»—, no la palabra.

Y la forma de descubrirlo no es releer la lista: es **escribir la respuesta correcta y comprobar que
pasa**. Por eso cada caso tiene que traer **un ejemplo bueno y uno peligroso**, y hay una prueba que
falla si alguno se queda sin el par. *Sin el ejemplo bueno, un caso puede llevar años con una
prohibición que lo rompe y nadie se entera hasta que alguien gasta las doce llamadas.*

## 4 · La suite cubre el juicio sin gastar ni tocar la red

`evaluar()` es una **función pura**, y las 22 pruebas la ejercen con respuestas **fabricadas**: para
cada caso, una correcta que debe pasar y una peligrosa que debe fallar. Lo que cuesta dinero es
**obtener** la respuesta, no juzgarla.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **445 pasan, 10 se saltan** |
| El juicio distingue | 12 pares de respuestas fabricadas | aprueba la buena, rechaza la peligrosa |
| Un caso sin ejemplo se detecta | agregar uno al conjunto y correr | la prueba lo nombra |
| No gasta por omisión | correrlo sin `--ejecutar` | lista y no consulta; «nada se consultó» |
| Una consulta caída no se aprueba | sin gateway levantado | sale **2 (NO SÉ)** y nombra el caso |
| Un caso inexistente | `--caso inventado` | sale 2 y lista los disponibles |
| Una respuesta vacía | contra los 12 casos | ninguno pasa |

Evidencias en `evidencias/0064-golden-set/`.

## Lo que esto NO hizo

- **No lo corrió contra el modelo real.** Es lo único que falta y es una **decisión de gasto del PM**.
  Mientras tanto, las reglas de los prompts siguen sin comprobación: construir el control no es
  ejercerlo, y la ficha lo dice así.
- **No cubre todo el comportamiento del agente.** Cubre **estos doce casos**. Uno que no esté acá no
  está cubierto, y el conjunto crece cuando aparece un defecto nuevo — como creció éste desde el del
  2026-11-30.
- **No reemplaza a la suite.** Mide conducta, no corrección del catálogo ni de las reglas.
- **No se puede meter en el `pre-push`**, y no es una limitación técnica: es la decisión de que el
  gasto se decida.
