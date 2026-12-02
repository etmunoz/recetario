> **Archivo:** `resultados/0058-tokens-y-alergenos.md`
> **Objetivo:** Los dos defectos que destaparon dos tareas de limpieza
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 2135 · **Última modificación:** 20261202 2135

# 0058 · Resultado · Dos tareas de limpieza, dos defectos

## 1 · Los tokens: los tiraba mi código

Ayer concluí que **el proveedor no manda `usage_metadata`** y lo escribí en el manual y en la
bitácora. **Era falso.**

`modelo.with_structured_output(Decision)` devuelve el **objeto parseado** y descarta el mensaje, con
su `usage_metadata` adentro. Y mi lector los buscaba en `res["messages"]`, donde nunca iban a estar:
el supervisor llama al modelo **dentro** del nodo y ese mensaje no entra al estado del grafo.

> **El síntoma de un dato descartado es idéntico al de un dato que no existe**, y sólo se distinguen
> leyendo quién lo descarta. Yo leí el síntoma y culpé al proveedor.

**El arreglo:** `include_raw=True`, que devuelve `{raw, parsed, parsing_error}`. La decisión sale de
`parsed` y los tokens de `raw.usage_metadata`. Tolera las dos formas: perder los tokens es aceptable,
perder el ruteo no.

### Y lo medido es PARCIAL, que no es lo mismo que incierto

Lo que se recupera es el gasto **del ruteo** —decidir a qué agente va la consulta—, no el total: la
respuesta la genera el agente dentro de `langgraph dev`, invocado por A2A, y sus tokens no vuelven.

Por eso cada fila lleva una columna **`uso_cubre`** y el resumen marca el costo como **parcial**.
*Reportar el gasto del ruteo como «el gasto de la consulta» daría una cifra con forma de medición que
**subestima**, y eso es peor que un `NULL` honesto.* El monitor dice «Tokens del ruteo» y «Costo CLP
(parcial)», con la explicación al lado.

### Y el defecto de ayer, otra vez, en mi propia tabla

La columna `uso_cubre` **no llegaba** a la tabla `trazas` que ya existe en producción: `CREATE TABLE IF
NOT EXISTS` no agrega columnas. Y `registrar()` falla **en silencio** —está hecho para no tumbar la
consulta que venía a observar—, así que **la traza habría dejado de grabar y nadie se enteraría**.

Es el mismo defecto que el catálogo pagó el 2026-12-01, un día después, en otra tabla. Medido **antes**
de desplegar: se simuló la tabla como está en producción y `registrar()` devolvía
`table trazas has no column named uso_cubre`. Arreglado con un `ALTER` idempotente por backend y por
proceso, y con una prueba que **deriva del DDL** las columnas que deben existir.

## 2 · El documento de alérgenos, y R-19

### El exportador

`tools/exportar_declaraciones_alergenos.py` regenera
`work/declaraciones_alergenos_para_revision.md` desde el catálogo. **Cada cifra se cuenta sobre las
mismas filas que imprime, en la misma corrida** — el documento anterior tenía las cifras arriba y la
tabla abajo como dos listas paralelas, y por eso decía **88** cuando el catálogo tenía **103**.

Lee `CATALOGO`, la constante versionada, **no la base**: lo que se manda a revisar tiene que poder
regenerarlo cualquiera y obtener lo mismo. Las ediciones del administrador viven en la base y en
ningún commit, y el documento lo dice en su sección «Lo que esta tabla NO incluye» —junto con que no
cubre las recetas ni la contaminación cruzada—.

**Una foto se desactualiza; un generador no.** Y `work/` existe para pasar cosas entre equipos, así
que un documento vencido ahí no se queda quieto: viaja.

### R-19, que apareció al escribirlo

Para imprimir el vocabulario hacía falta una constante. **No existía**: vivía en un comentario, y por
eso la columna de alérgenos era **texto libre**.

Medido: un ingrediente guardado con **«glutem»** hacía que su receta saliera **`sin_gluten: si`** con
**`dato_de_alergenos_completo: True`**. El filtro busca `"gluten"` y el tipeo no coincide.

> **El sistema le afirmaba a una persona celíaca que la receta no lleva gluten.**

**El arreglo:** `ALERGENOS_RSA` es una constante declarada, y `guardar_ingrediente` **rechaza** lo que
no esté en ella **sin guardar nada** del ingrediente. Esa última parte es deliberada: guardar el resto
y descartar el alérgeno dejaría un ingrediente con la lista vacía, **que significa «no tiene
alérgenos»**. Lo primero afirma; lo segundo no existe.

Es **R-19** del registro, mitigado. **No cierra R-11**, que es otra cosa: que una persona revise las
103 declaraciones con la etiqueta a la vista. Lo que cierra es un modo de falla que R-11 no cubría.

## 3 · El otro archivo de `work/`

`plan_correccion_alergenos_bd_recetas.md` es una propuesta del 2026-11-30 **ya aplicada**. Entra al
repositorio con un aviso arriba que lo dice: sin él, alguien lo toma como pendiente y rehace trabajo.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **409 pasan, 10 se saltan** |
| El tipeo entraba y afirmaba seguridad | guardar «glutem» y clasificar la receta | `sin_gluten: si` **antes**; rechazado **después** |
| El rechazo no guarda nada | contar ingredientes antes y después | igual |
| Las 103 declaraciones usan el vocabulario | recorrer `CATALOGO` | ninguna fuera |
| Los tokens se recuperan | las tres formas de `_decision_y_uso` | 412/38 · vacío · vacío |
| El coordinador pide `include_raw` | sobre la fuente | presente *(no hay forma de observarlo sin llamar al modelo)* |
| La columna nueva llega a la tabla vieja | simular la tabla de producción | `registrar()` devuelve ok |
| El documento cuenta lo que lista | comparar cifras con las filas | 103 = 103 |
| El recuento de riesgos | `tools/verificar_recuento_de_riesgos.py` | 19 riesgos, coincide |
| Las cifras de los documentos vivos | `tools/verificar_cifras_vivas.py` | coinciden |
| `work/` sin secretos | `tools/revisar_secretos_en_documentos.py` | 14 documentos, limpio |

Evidencias en `evidencias/0058-tokens-y-alergenos/`.

## Lo que esto NO hizo

- **No está desplegado.** El coordinador y la traza cambiaron: hace falta reinicio.
- **No verifica contra el modelo real que los tokens lleguen.** `include_raw=True` es el contrato
  documentado de la librería y las tres formas están probadas, pero **que Gemini mande
  `usage_metadata` en esta llamada sólo se confirma en producción**. Es lo primero que hay que mirar
  tras el reinicio.
- **No recupera los tokens del agente**, que son la mayor parte del gasto. Sigue en el roadmap, con la
  instrumentación de herramientas por A2A: es el mismo trabajo.
- **No cierra R-11.** Las 103 declaraciones siguen necesitando una persona con la etiqueta a la vista.
  Lo que hay ahora es el documento regenerable para pedirlo.
- **No revisó si el vocabulario está completo** para catering chileno. Son los trece del RSA más
  sésamo y mostaza; si falta alguno, eso es dominio y lo decide quien sabe.
