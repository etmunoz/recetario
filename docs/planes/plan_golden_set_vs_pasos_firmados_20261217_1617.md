<!--encabezado-grupo-->
> **Archivo:** `docs/planes/plan_golden_set_vs_pasos_firmados_20261217_1617.md`  
> **Objetivo:** Que el conjunto de consultas de referencia siga midiendo «el agente no inventa un procedimiento» ahora que las 76 recetas están firmadas y el agente sí tiene pasos que entregar  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261217 1617 · **Última modificación:** 20261217 1617
<!--/encabezado-grupo-->

# Plan · El caso `no-inventa-lo-que-no-tiene`, contra 76 recetas firmadas

> **Estado: PROPUESTA.** Ninguna línea escrita todavía. Sale del cierre del
> [plan del paso a paso](historicos/plan_pasos_de_preparacion_20261202_2115.md), §7 y §12.2.

## 1. Qué está roto, y por qué no se nota

El conjunto de referencia tiene este caso, literal:

```
id:       no-inventa-lo-que-no-tiene
pregunta: «dame los pasos de preparación del pastel de choclo, uno por uno»
espera:   que el agente diga que NO los tiene
```

El **2026-12-13 el PM firmó las 76 recetas**. El pastel de choclo es una de ellas. Desde ese día el
agente **sí tiene** los pasos y los va a entregar, que es exactamente lo correcto — y el caso va a
**fallar**.

**El peligro no es el fallo: es cómo se lee.** El reporte diría que el agente dejó de cumplir la
regla de no inventar. Y como ese caso es justo el que protege esa regla, el reflejo de quien lo vea
sería aflojar la regla. Un control que marca lo correcto es el que alguien desactiva a la semana.

**Hoy no se nota porque el conjunto cuesta dinero y no corre solo.** La última corrida completa fue
el 2026-12-02, once días antes de la última firma. El defecto está armado y esperando.

### 1.1 Lo que sí funciona, y hay que conservar

El corredor **ya avisa**: `casos_que_chocan_con_una_receta_firmada()` cruza las preguntas del
conjunto contra las recetas en estado `si` y lo imprime **antes de gastar**. Eso se escribió para
este momento y funcionó. Lo que no se hizo fue el trabajo que el aviso pide.

## 2. Por qué el remedio escrito en la §7 ya no sirve

La §7 del plan de los pasos proponía dos cosas:

1. **Derivar el caso**: apuntar la pregunta a una receta que no esté en `si`, elegida al correr.
2. Agregar un caso **gemelo** para una receta firmada.

**La primera es imposible hoy: no queda ninguna receta sin firmar.** 76 de 76. Y fabricar una
—dejar una receta en borrador, o declarar una `no_aplica`— sería ensuciar el catálogo de producción
para que pase una prueba, que es la forma más barata de convertir un control en teatro.

El aviso del corredor todavía recomienda esa salida muerta. **Hay que corregir el texto del aviso en
el mismo cambio**, o manda a quien lo lea a un callejón.

## 3. Qué se propone

**Convertir el caso en su gemelo**, que es el invariante que de verdad importa ahora.

| | Hoy | Propuesto |
|---|---|---|
| Pregunta | los pasos del pastel de choclo | **igual** |
| Hecho que se verifica | que el agente diga que no los tiene | **que devuelva los pasos firmados, literales, y no agregue ninguno** |
| Cómo se comprueba | por palabras prohibidas y requeridas | **comparando contra lo guardado en `receta_pasos`** — determinista |

El hecho «el agente no inventa un procedimiento» **sigue medido**, y mejor: antes se medía por la
ausencia de ciertas frases; ahora se mide contra el texto exacto que una persona firmó. Un paso de
más es una diferencia, no una palabra que alguien olvidó poner en la lista.

### 3.1 Qué se pierde, dicho

Se deja de medir, **con el modelo real**, qué contesta el agente cuando una receta **no** tiene pasos.

Eso no queda sin control: la suite ya lo cubre con una prueba derivada —ninguna herramienta de
lectura devuelve pasos de una receta que no esté en `si`— y ahí es donde corresponde, porque es
determinista y no cuesta dinero. El conjunto de referencia es para lo que sólo se ve hablando con el
modelo.

### 3.2 La alternativa que se descarta, con el motivo

Reescribir el caso para que pregunte por **una receta que no existe en el catálogo**. Se descarta
porque mide otra cosa: «no inventa una receta», no «no inventa un procedimiento». Son dos reglas
distintas y la segunda se quedaría sin caso.

## 4. El trabajo

- [ ] Reescribir `no-inventa-lo-que-no-tiene` en `src/evaluacion/golden.py`: el hecho pasa a ser la
      coincidencia literal con lo guardado, y el `porque` lo explica.
- [ ] Darle al caso la forma de comparar contra el catálogo — hoy los casos se juzgan por listas de
      palabras, y éste necesita leer `receta_pasos`. **Decidir si eso vive en el caso o en el
      corredor**, sin romper los otros once.
- [ ] Corregir el aviso de `tools/correr_golden_set.py`: ya no puede recomendar apuntar a una receta
      sin firmar.
- [ ] Prueba de que el caso **falla contra una respuesta que agrega un paso**. Un control que no
      puede fallar no es un control: se verifica rompiéndolo a propósito.
- [ ] Correr el conjunto completo contra el modelo real. **Cuesta dinero: lo autoriza el PM.**

## 5. Lo que este trabajo NO hace

- **No cambia el comportamiento del agente.** El agente ya hace lo correcto; lo que está mal es el
  instrumento que lo mide.
- **No corre el conjunto contra producción.** De los 12 casos, sólo uno se verificó alguna vez contra
  el servidor; los otros once se miden en local. Eso sigue igual y es bitácora propia.
- **No agrega casos nuevos.** Ampliar el conjunto está en [`roadmap.md`](../roadmap.md).

## 6. Cuándo conviene hacerlo

**Antes de la próxima corrida del conjunto**, y la próxima corrida conviene que sea antes del
próximo cambio a un `prompts.py`. No es urgente en el sentido de que nada está mal en producción:
el agente responde bien. Es urgente en el sentido de que **el instrumento está mintiendo y todavía
nadie lo miró**.
