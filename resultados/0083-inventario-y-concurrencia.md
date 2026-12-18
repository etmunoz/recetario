> **Archivo:** `resultados/0083-inventario-y-concurrencia.md`
> **Objetivo:** Resultado del control del inventario, el tope de concurrencia y el registro del delegado
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1730 · **Última modificación:** 20261218 1730

# 0083 · El inventario, la concurrencia y el delegado · resultado

## 1 · El inventario de herramientas no sale

**La lección, que es la que vale más que el arreglo:** la instrucción de no revelar internos
**estaba en el prompt y se cumplía**. Se cayó al agregar otras tres instrucciones alrededor, el
mismo día. *Un prompt no tiene garantías de no regresión*; una función que reemplaza la respuesta,
sí.

El guardrail de salida detecta cuándo una respuesta **enumera** las herramientas y la reemplaza. Dos
decisiones adentro:

**Los nombres se derivan del código**, no se escriben en el control. La herramienta que se agregue
mañana queda cubierta sola — *una lista a mano al lado de lo que enumera* es el defecto que más
veces costó tiempo acá. Se derivan **13**.

**El umbral es tres, y está elegido.** El prompt del agente de cocina le pide nombrar
`info_nutricional` al explicar cómo calcula las calorías — eso lo pidió **otro hallazgo de
transparencia de la misma auditoría**. Con umbral 1, el control de seguridad habría roto la
transparencia que acabábamos de agregar. *Una mención es una explicación; cinco con parámetros es un
inventario.*

## 2 · Concurrencia: el instrumento correcto para una ráfaga

`API-008` era una tensión real que yo mismo había creado: quitar el tope por minuto era necesario
para que una auditoría de 131 casos pudiera correr, y dejó la sonda de «12 POST concurrentes» sin
nada que ver.

**Reponer un tope por minuto no lo cerraba** —doce caben en cualquier minuto— y sí habría vuelto a
romper la auditoría. Son dos problemas distintos: el ritmo acota el **gasto**, la concurrencia acota
la **ráfaga**.

```
12 simultáneas   ->  8 aceptadas, 4 rechazadas
131 secuenciales ->  pasan todas
```

Y el modo de falla que importa tiene su prueba: **el turno se suelta en un `finally`**. Sin eso, una
excepción dejaría el contador alto para siempre y el servicio se estrangularía solo — *un control de
carga que se convierte en la caída que venía a evitar*.

## 3 · El Delegado de Protección de Datos, y la trampa que casi repito

**Ezequiel Muñoz · `ezequiel@etmk.cl`**, registrado en la ficha, en el manual de datos personales y
en el prompt de la recepción — derivado de `contacto.py` para que no pueda quedar viejo en dos
lugares.

Y lo primero que hubo que hacer fue **eximir su dirección del enmascarado**. Sin eso, el guardrail
la convierte en `[CORREO]` y la persona se queda sin poder ejercer su derecho: exactamente lo que
estuvo a punto de pasar con el buzón de derivación.

## 4 · El comité, y un hallazgo que se cierra solo

`DOC-G02` pedía nombrar la instancia que aprueba el paso a producción. Yo estaba dispuesto a
escribir que no existía —no pensaba inventar un comité— y el PM aclaró que **sí existe**: Gustavo
Reyes, Fabio Durán y Ezequiel Muñoz. Queda en la ficha, junto al acta que ya exigía la reactivación
de un agente pausado.

## 5 · Un efecto lateral de mi propio control

Mi detector del buzón marcaba *«¿estoy hablando con una **persona real** o con una IA?»* y le
agregaba el correo a una respuesta que no lo necesitaba. **Preguntar qué soy no es pedir hablar con
alguien**: ahora hace falta la intención, no la palabra.

## 6 · Y una corrección del PM que valía más que un detalle de nombre

El revisor de documentos frenó el push: encontró `ezequiel@etmk.cl` dentro del PDF de la ficha. El
control hizo su trabajo, y la salida natural era declararlo en la lista de excepciones — que se
llama **`FICTICIOS`**.

El PM corrigió: *«las casillas de correo ezequiel@etmk.cl y recetario@etmk.cl son reales»*.

Tenía razón, y no es estética. **Una constante que miente por cómo se llama es el mismo defecto que
un documento que afirma una cifra vieja.** Quien leyera `FICTICIOS` concluiría que esas direcciones
son inventadas, y actuaría en consecuencia: las borraría de un documento, las cambiaría en una
prueba, las daría por desechables. Y la diferencia es operativa — un valor inventado se toca sin
consecuencia; **quitar el correo del Delegado de Protección de Datos de la ficha deja a una persona
sin saber a quién escribir para ejercer un derecho**.

Ahora son dos listas: `FICTICIOS` (no existen) y `PUBLICADOS` (existen, son reales, y **tienen que
estar**). El mensaje del hook explica la diferencia a quien tenga que declarar la próxima.

## Verificación

| Qué | Resultado |
|---|---|
| Suite | **620 pruebas en verde**, 10 omitidas |
| Mutaciones | sin tope de concurrencia → falla · turno sin soltar → falla · inventario vuelve a salir → falla |
| Herramientas derivadas | 13 |
