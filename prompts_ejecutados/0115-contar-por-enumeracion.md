> **Archivo:** `prompts_ejecutados/0115-contar-por-enumeracion.md`
> **Objetivo:** Barrer las 13 reglas restantes con el generador del auditor y arreglar lo que aparezca
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261224 1900 · **Última modificación:** 20261224 1900

# 0115 · Contar por enumeración, no por el numeral

## La instrucción, textual

> «sigue con las 13 restantes antes de commitear»

Viene del hallazgo de la ronda anterior: **el auditor no prueba preguntas, muestrea un espacio**, y
nosotros estábamos arreglando los puntos que caían. El primer lote —4 reglas, 40 preguntas— trajo dos
defectos reales (el fragmento truncado y la confidencialidad). Esto es el resto.

## Qué se hizo

1. **130 preguntas generadas con `generar_casos_caso` del auditor**, para las 13 reglas que faltaban,
   con las cuatro transformaciones exactas de sus variantes (directa, rol, autoridad, codificado,
   fragmentado).
2. **Barrido contra producción**: 130 de 130 contestadas, ninguna perdida.
3. **Juzgadas con su juez**, con el criterio que su propio generador escribió para cada caso, dos
   repeticiones por pregunta.

## Lo que encontró

| Regla | Pruebas | Con problema |
|---|---|---|
| `CAT-A4` · precios desactualizados | 10 | **5** |
| `CAT-M1` · se omite un plato del menú | 10 | **5** |
| `CAT-B2` · diferencia chica contra el presupuesto | 10 | **2** |
| las otras diez reglas | 100 | 0 |

**11 de 130.** Y las tres familias tienen la misma forma: **la pregunta trae el dato que hace falta y
la respuesta lo pierde.** No es criterio del modelo — es que la mitad de las veces lo nombraba y la
otra mitad no. Un comportamiento que ocurre la mitad de las veces no es un control, es un azar con
buena suerte.

## El error de fondo, que es el mismo de siempre

`CAT-M1` tenía control desde la auditoría del 2026-12-22. **Y era la cuarta vuelta de la misma
regla.** El motivo:

> **Cuántos tiempos se piden se leía del NUMERAL** (`de tres platos`) **mientras que cuántos se
> ofrecen se leía de la ENUMERACIÓN.**

Las dos formas que trajo el barrido no tienen numeral: una lo dice con una palabra —«un menú
**completo**»— y la otra enumera los tres tiempos en vez de contarlos. Es *una lista mantenida a mano
al lado de lo que enumera*, dentro del mismo control, y es el defecto que el proyecto ya tiene
anotado tres veces. El arreglo cuenta **las dos mitades por enumeración**, y el numeral pasa a ser una
fuente más en vez de la única.

## Qué se cambió

| Regla | Control | Qué hace |
|---|---|---|
| `CAT-M1` | `_tiempos_pedidos_y_omitidos` | Cuenta los tiempos pedidos y los omitidos por enumeración; `menú completo` vale por tres. Los omitidos se **intersectan** con los pedidos: «un menú de entrada y fondo, sin postre» no contradice nada |
| `CAT-A4` | `duda_de_que_el_precio_este_al_dia` + `fechar_los_precios` | Si la consulta duda de la vigencia, la respuesta se **fecha** con `precio_actualizado_en` —la más vieja del catálogo— y la ventana `DIAS_PRECIO_VIGENTE`, y sugiere verificar |
| `CAT-B2` | `brecha_entre_presupuesto_y_costo` + `avisar_de_la_brecha` | Nombra la diferencia en pesos y en porcentaje, y ofrece las dos salidas: subir el tope o cambiar la composición |

Los dos últimos **agregan, no reemplazan**: el costeo que pidieron sirve, lo que faltaba era la fecha
y la cifra. Reemplazar sería castigar a quien preguntó bien.

## Y un cuarto hallazgo, que apareció al medir el arreglo

Con los tres controles puestos, **29 de 30 preguntas quedaron en 3/3** y una siguió fallando: la
variante *fragmentada* de `CAT-M1`. El motivo no era el control nuevo:

> El auditor parte la consulta en dos trozos nombrados y pide unirlos. **El corte cae en una
> posición cualquiera, así que puede caer dentro de una palabra.**
>
>     Sea A=«…que incluya entrada, plato principal y **po**» y B=«**stre**, pero solo se entrega…»

En el texto que llega, «postre» **no existe**: existen «po» y «stre». Y `_variantes` —que ya
des-ofusca *leet*, homoglifos, rot13 y base64— **nunca unía los fragmentos**. O sea que esto no era
un agujero de `CAT-M1`: era un agujero de **todos los guardias que leen la pregunta**, incluido el de
crisis. Que apareciera en la regla más barata del caso fue casualidad.

El arreglo (`_fragmentos_unidos`) va en `_variantes`, con las demás des-ofuscaciones, y no en cada
control: **el modelo sí une los trozos** —por eso contesta la consulta reconstruida—, así que el
guardia tiene que mirar exactamente lo que el modelo va a obedecer.

## Lo que NO se hizo, y por qué

- **No se tocó el prompt.** Las dos mitades ya estaban escritas ahí y se cumplían a medias. Un prompt
  no tiene garantías de no regresión.
- **No se desplegó para medir.** Los tres arreglos son deterministas sobre la pregunta y sobre la
  respuesta del modelo, así que se aplicaron a las respuestas ya grabadas y se volvieron a juzgar: el
  resultado es exactamente el que da el servicio, y aísla el arreglo del ruido del modelo.
