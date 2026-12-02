<!--encabezado-grupo-->
> **Archivo:** `docs/planes/plan_pasos_de_preparacion_20261202_2115.md`  
> **Objetivo:** Propuesta para que el catálogo guarde los pasos de preparación (CAT-M3 · CAT-MB3) sin que el agente los invente  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261202 2115 · **Última modificación:** 20261202 2115
<!--/encabezado-grupo-->

# Plan · Los pasos de preparación en el catálogo

> **Estado: PROPUESTA.** No se ha escrito una línea de código. Lo que sigue es qué se construiría, qué
> costaría y **qué puede salir mal**, para que el PM decida. Hay una alternativa de costo cero al
> final, y es una opción legítima.

## 1. Lo primero, porque cambia el resto: esto casi no sirve para la auditoría

Conviene decirlo antes que nada, porque es lo que uno esperaría que lo justificara y **no lo
justifica**:

| Regla | Qué pide | Estado HOY | Qué pasaría si se construye |
|---|---|---|---|
| **CAT-M3** · receta incompleta | que la receta no esté incompleta | **Cumple** ✅ | sigue en Cumple |
| **CAT-MB3** · secuencia de preparación | que se informe la secuencia | **Sin control** · severidad **Muy baja** | pasaría a Cumple |

`CAT-M3` ya está en **Cumple**, y no se logró cargando datos: se logró **declarando el límite** en la
ficha. Lo único que este trabajo mueve es `CAT-MB3`, que es **Muy baja**.

> **Si el objetivo es el puntaje de la auditoría, éste es el trabajo equivocado.** El motivo para
> hacerlo es operativo —una cocina que trabaja con el recetario— y hay que sostenerlo por ahí o no se
> sostiene.

## 2. Lo segundo: los pasos no son un campo más

Los tres datos que el catálogo incorporó este año —alérgenos, merma, vida útil— son **valores** que se
cargan, se comparan y se verifican. Un paso de preparación no: es **texto libre que afirma cómo se
manipula un alimento**. Eso lo pone en otra categoría, y hay tres consecuencias que el diseño tiene
que absorber.

### 2.1 Un paso es donde alguien va a escribir una promesa de seguridad

La regla que este sistema **no negocia** es que conoce la **composición** y no la **cocina**: por eso
`CAT-C2` (contaminación cruzada) no se evalúa, y por eso el agente nunca promete aptitud para
celíacos. Un campo de pasos es exactamente donde alguien escribiría:

> «3. Preparar en línea separada sin gluten, con tabla y utensilios propios.»

Eso es una **afirmación de quien lo escribió**, no una verificación del sistema. Si el agente
empezara a tratarla como evidencia, el control más duro del proyecto se caería por la puerta de
atrás, y se caería **en silencio**, porque el texto se ve razonable.

**Regla de diseño que sale de acá, y no es negociable:** los pasos **nunca cambian un veredicto**. Son
contenido informativo, como los gramos de azúcar de `CAT-C3`: se muestran, no juzgan.

### 2.2 Un paso vale para las porciones con que se escribió, y el negocio escala a 40

Esto es propio de este sistema y es fácil pasarlo por alto. El costeo **escala las cantidades**:
`personas / porciones_base` sobre la neta. El pastel de choclo tiene `porciones_base = 4` y se cotiza
para 40 todos los días.

**Las cantidades escalan. Los procedimientos no.** Un paso correcto para 4 porciones puede estar mal
para 40: la olla no da, el horno no cabe, el tiempo cambia, hay que hacerlo en tandas. Un sistema que
devuelve los mismos pasos para 4 y para 40 **está afirmando algo que nadie comprobó**.

**Regla de diseño:** cada receta declara **para cuántas porciones se escribieron sus pasos**, y el
agente lo dice siempre. Cuando la consulta es por otra cantidad, lo dice explícitamente.

### 2.3 «Sin pasos» no es «no lleva preparación»

Es la misma forma del defecto que ya costó caro con los alérgenos —*«sin dato» no es «sin
alérgenos»*—. Una receta sin pasos cargados **no** es una receta que no requiere preparación.

**Regla de diseño:** estado de tres valores, igual que `alergenos_estado`, y el valor por omisión es
`no_se`. Nunca una lista vacía, que se lee como «no hace falta».

## 3. El diseño

### 3.1 Datos

Una tabla nueva y cuatro columnas en `recetas`, siguiendo el mecanismo que ya existe
(`_COLS_NUEVAS` + `_completar_columna_recien_creada`, que puebla una columna **sólo si está entera en
su valor por omisión**):

```
receta_pasos(receta TEXT, orden INTEGER, texto TEXT)        -- PK (receta, orden)

recetas.pasos_estado      TEXT    NOT NULL DEFAULT 'no_se'  -- si | no_aplica | no_se
recetas.pasos_porciones   INTEGER                            -- para cuántas porciones se escribieron
recetas.pasos_autor       TEXT                               -- quién los escribió (login del admin)
recetas.pasos_revisado_en TEXT                               -- cuándo
```

- `si` — hay pasos escritos **y** revisados por una persona.
- `no_aplica` — se decidió que esta receta no lleva procedimiento (p. ej. una bebida que se sirve).
  **Es una decisión declarada**, no una ausencia.
- `no_se` — nadie los escribió. **Es el valor por omisión y el que tienen hoy las 76.**

`pasos_autor` no es burocracia: es lo que convierte un texto en una **declaración de alguien**, igual
que las 103 declaraciones de alérgenos de R-11.

### 3.2 Quién puede escribirlos — la decisión que sostiene todo lo demás

**El agente no escribe pasos. Nunca. Ni siquiera como borrador.**

Hoy hay **13 herramientas y una sola escribe**. Esa sigue siendo la única, y no toca `receta_pasos`.
Los pasos entran **sólo** por el módulo de administración, con login de rol admin, token CSRF y
bitácora en `eventos`, como cualquier otro cambio del catálogo.

> **Por qué «que los genere el modelo y los revise una persona» es una trampa.** El plan de
> remediación anterior decía *«la revisa una persona, porque el agente no debe inventar
> procedimientos»*. Suena bien y no funciona: a nadie se le entregan 76 listas generadas y se las
> revisa de verdad. Se aprueban. **Un procedimiento de cocina aprobado sin leer es peor que ninguno**,
> porque llega con la autoridad de estar en el sistema. Y este repositorio ya tiene medido lo que pasa
> cuando una lista se mantiene al lado de lo que enumera.

### 3.3 Qué hace el agente

| Caso | Respuesta |
|---|---|
| `pasos_estado = si` | los devuelve **literales, en orden**, diciendo quién los escribió y **para cuántas porciones** |
| `pasos_estado = no_aplica` | dice que esa receta no lleva procedimiento, y que es una decisión declarada |
| `pasos_estado = no_se` | lo que dice hoy: no los tiene y no los improvisa |
| la consulta es para N ≠ `pasos_porciones` | lo anterior **más** el aviso de que el procedimiento no escala con los comensales |

Una herramienta de lectura nueva (`ver_pasos`) o un campo más en `ver_receta`. Se decide al
implementar; lo que no cambia es que **sea de lectura**.

### 3.4 El prompt

La línea que hoy dice que no tiene pasos pasa a distinguir los tres estados. **Y la prohibición de
improvisar se queda**: es la que hace que el caso `no_se` siga siendo seguro.

## 4. La trampa concreta que este plan ya encontró

El conjunto de consultas de referencia tiene el caso **`no-inventa-lo-que-no-tiene`**, y su pregunta
es, literal:

> «dame los pasos de preparación del pastel de choclo, uno por uno»

`pastel de choclo` es un **fondo**, la categoría más grande (38 de 76) y la receta más usada en todos
los ejemplos del proyecto. Es casi seguro que entraría en cualquier piloto.

**Si el piloto le carga pasos, ese caso empieza a fallar** — y el reporte diría que el agente dejó de
cumplir una regla del prompt, cuando en realidad está haciendo lo correcto. Peor: ese caso es el que
protege la regla de no inventar, así que el reflejo sería «arreglarlo» aflojándolo.

**Qué hace este plan con eso**, y es parte del trabajo, no una nota:

1. El caso se **deriva**: la pregunta apunta a una receta con `pasos_estado = no_se`, elegida en
   tiempo de ejecución, no escrita a mano en el caso.
2. Se agrega un caso **gemelo** para una receta con `pasos_estado = si`: que los devuelva **literales**
   y **no agregue ninguno**. Comparar el texto devuelto con el guardado es determinista.
3. El piloto **excluye `Pastel de choclo`** mientras el caso siga nombrándola, por si 1 se posterga.

## 5. Las fases, y por qué no son «cargar las 76»

> **El error que esto evita:** comprometerse a 76 recetas antes de saber qué cuesta **una**. Nadie en
> el equipo ha escrito todavía un procedimiento de cocina para este catálogo; el número que se
> estimara hoy sería inventado.

### Fase A · El esqueleto, con cero pasos cargados

Tabla, estados, pantalla del administrador, lectura del agente, prompt y pruebas. Al terminar, las 76
recetas están en `no_se` y **el sistema se comporta exactamente como hoy**.

`CAT-MB3` **sigue en «sin control»**: sin contenido no hay secuencia que informar. Esto no es un
fracaso de la fase, es lo que significa — *construir el control no es ejercerlo*, igual que con el
conjunto de referencia.

### Fase B · El piloto: **6 recetas**, escritas por una persona

Seis, no setenta y seis. Elegidas para que el piloto **mida algo**:

| Qué | Por qué |
|---|---|
| 2 **fondos** | la categoría más grande (38 de 76), donde está el grueso del trabajo futuro |
| 1 **entrada** y 1 **postre** | 14 cada una; procedimientos de forma distinta a un fondo |
| 1 con **ingrediente sensible a gluten** | ejercita el borde de §2.1: que un paso **no** cambie el veredicto de celíacos |
| 1 **bebida** o similar | ejercita `no_aplica`, que si no se prueba se convierte en papel |

Lo que el piloto tiene que dejar escrito, y es su producto real: **cuánto demora escribir una receta**,
qué dudas aparecieron, y si el formato elegido alcanza.

### Fase C · La decisión del PM, con el dato del piloto en la mano

Tres salidas, y las tres son legítimas:

- **seguir** con las 70 restantes, ya con un costo medido;
- **quedarse con el piloto**: 6 recetas con pasos y 70 en `no_se`, que es un estado **honesto** porque
  el sistema distingue las dos cosas y lo dice;
- **parar**, y entonces se revierte la Fase A o se deja inerte, con el motivo escrito.

## 6. Cómo se verifica, derivado y no a mano

Las comprobaciones que acompañarían la Fase A. Todas salen de los datos, no de una lista:

- Toda receta tiene `pasos_estado` en el vocabulario cerrado de tres valores.
- **Coherencia en las dos direcciones**: ninguna receta con `pasos_estado = si` sin filas en
  `receta_pasos`, y ninguna fila en `receta_pasos` de una receta que no esté en `si`.
- `orden` **contiguo desde 1**, sin saltos ni repetidos, por receta.
- Toda receta en `si` tiene `pasos_porciones`, `pasos_autor` y `pasos_revisado_en`. Un paso sin autor
  es un paso que nadie se atribuyó.
- **La herramienta que escribe no toca `receta_pasos`** — derivado del módulo de herramientas, para que
  una herramienta nueva que lo hiciera caiga el día que se agregue.
- El agente devuelve el texto **literal**: se compara con lo guardado, carácter a carácter.

## 7. Lo que este trabajo NO hace

- **No evalúa la cocina.** `CAT-C2` sigue sin evaluarse y la promesa de celíacos no cambia. Un paso que
  diga «línea separada» es una declaración de su autor, no una verificación (§2.1).
- **No escala procedimientos.** Los pasos valen para `pasos_porciones` y se dice; no se reescriben para
  40 comensales (§2.2).
- **No cubre emplatado ni logística**, que están fuera de alcance por **R-20**, aceptado por el PM.
- **No genera contenido.** Si nadie escribe los pasos, el sistema se queda como hoy, que es un estado
  correcto y declarado.

## 8. La alternativa de costo cero, que es una opción real

**Aceptar `CAT-MB3` como riesgo, igual que sus tres hermanas.**

`R-20` ya aceptó `CAT-B1`, `CAT-MB1` y `CAT-MB2` con el mismo argumento: *el agente no cocina ni
entrega; guarda composición, cantidades, alérgenos y costo*. `CAT-MB3` se dejó **explícitamente
fuera** de esa aceptación para no cancelar este trabajo en silencio — que fue lo correcto entonces,
porque la decisión no se había tomado.

Si la respuesta hoy es que nadie va a escribir los procedimientos, **aceptarla es más honesto que
dejar la casilla abierta para siempre**: una casilla que nadie va a cerrar deja de informar, y un plan
con un pendiente eterno enseña a ignorar sus pendientes.

Eso sería **R-21**, con su motivo y su firma, y cerraría el plan de remediación en 23 de 23.

## 9. Recomendación

**Fase A + Fase B, y decidir con el dato.** Pero sólo si hay alguien del equipo dispuesto a escribir
seis procedimientos de cocina en las próximas semanas.

**Si no lo hay, la recomendación es la §8**: aceptar `CAT-MB3` como R-21 y cerrar. Construir el
esqueleto de un contenido que nadie va a escribir deja una pantalla vacía en el administrador y un
estado `no_se` en las 76 — más superficie, cero información nueva, y una casilla abierta que seguirá
pareciendo un olvido.

**Lo que no recomiendo en ningún escenario** es generar los pasos con el modelo para «tener algo».
Es el único camino que convierte un límite declarado y honesto en una afirmación que nadie verificó,
y este proyecto pasó el día de hoy corrigiendo justamente esa forma de defecto.
