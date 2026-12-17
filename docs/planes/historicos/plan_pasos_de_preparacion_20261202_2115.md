<!--encabezado-grupo-->
> **Archivo:** `docs/planes/historicos/plan_pasos_de_preparacion_20261202_2115.md`  
> **Objetivo:** Que el catálogo guarde el paso a paso de cada receta: primera versión generada por el modelo, refinada por una persona, y servida sólo cuando alguien la firmó  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261202 2115 · **Última modificación:** 20261217 1617
<!--/encabezado-grupo-->

# Plan · El paso a paso de las recetas

> **Estado: CERRADO · las tres fases ejecutadas — 2026-12-17.** Construido entre el 2026-12-03 y el
> 2026-12-13: **76 recetas · 531 pasos · 76 firmadas**.
>
> **Decisión del PM (2026-12-02):** la primera versión de los pasos **la genera el modelo** y después
> se refina a mano. Y un borrador **no se le entrega a nadie** hasta que una persona lo firme
> (**opción A**).
>
> **Documento congelado.** Lo de abajo es la propuesta tal como se escribió, en presente y sin
> corregir hacia atrás. **Qué se construyó, en qué se desvió y qué quedó abierto está en la
> [§12](#12-cierre).**

## 1. La idea en una frase

El modelo escribe un primer borrador de las 76 recetas. Esos borradores **quedan guardados y
ocultos**. Una persona los va revisando desde la administración, y **cada receta que firma se vuelve
visible para el agente**, de a una.

Lo que hace que esto no sea riesgoso es la palabra *oculto*: mientras nadie revisó, el sistema se
comporta **exactamente como hoy** —dice que no tiene pasos— y por lo tanto no puede decir nada falso.

## 2. Los cuatro estados de una receta

| Estado | Qué significa | ¿El agente lo muestra? |
|---|---|---|
| `no_se` | nadie escribió nada. **Las 76 están acá hoy** | no — dice que no tiene pasos |
| `borrador` | **los generó el modelo, nadie los revisó** | **no** — dice lo mismo que `no_se` |
| `si` | una persona los revisó y los firma | **sí**, con su autor y sus porciones |
| `no_aplica` | se decidió que esa receta no lleva procedimiento | dice que no lleva, y que es una decisión |

> **`no_se` y `borrador` se ven idénticos desde afuera, y es a propósito.** Un borrador no es «medio
> dato»: o alguien se hace responsable, o para el usuario no existe.

### 2.1 La opción A se implementa en los datos, no en el prompt

La regla «no entregues borradores» **no va en `prompts.py`**. Va en la capa de datos: la función que
lee una receta **no devuelve los pasos** salvo que el estado sea `si`.

El motivo es concreto y ya lo pagamos hoy: una regla del prompt la puede rodear una pregunta bien
formulada, y no la mira ninguna prueba. Una función que no devuelve el dato no se puede convencer.

## 3. Por qué un paso necesita más cuidado que un precio

Tres cosas, con ejemplo:

**3.1 · Un paso puede afirmar algo de seguridad.** Si dice *«preparar en línea separada sin
gluten»*, eso es una frase **de quien la escribió**, no algo que el sistema comprobó. El agente no
puede usarla para decir que un plato es apto para celíacos.

→ **Regla: los pasos nunca cambian un veredicto.** Son texto informativo, como los gramos de azúcar.
`CAT-C2` (contaminación cruzada) sigue sin evaluarse, igual que hoy.

**3.2 · Los procedimientos no escalan, aunque las cantidades sí.** El costeo ya calcula solo las
cantidades para 40 personas. Un paso escrito para 4 porciones que diga *«hornea 40 minutos»* puede
estar mal para 40: no cabe en el horno, va en tandas, cambia el tiempo.

→ **Regla: cada receta guarda para cuántas porciones se escribieron sus pasos**, y el agente lo dice.
Si le preguntan por otra cantidad, lo advierte.

**3.3 · «Sin pasos» no es «no lleva preparación».** Es la misma forma de *«sin dato» no es «sin
alérgenos»*, que ya costó caro en este proyecto.

→ Por eso `no_aplica` es un estado **declarado** y distinto de `no_se`, y no una lista vacía.

## 4. Los datos

Una tabla y cuatro columnas, con el mecanismo que ya existe (`_COLS_NUEVAS` +
`_completar_columna_recien_creada`, que puebla una columna **sólo si está entera en su valor por
omisión**):

```
receta_pasos(receta TEXT, orden INTEGER, texto TEXT)   -- PK (receta, orden)

recetas.pasos_estado      TEXT NOT NULL DEFAULT 'no_se'   -- no_se | borrador | si | no_aplica
recetas.pasos_porciones   INTEGER                          -- para cuántas porciones se escribieron
recetas.pasos_revisado_por TEXT                            -- login de quien firmó (sólo si estado='si')
recetas.pasos_revisado_en  TEXT                            -- cuándo firmó
```

`pasos_revisado_por` es lo que convierte un texto en **la declaración de alguien**, igual que las 103
declaraciones de alérgenos de R-11. Un borrador no tiene autor: justamente por eso es borrador.

## 5. El alta en la administración

### 5.1 Dónde

En la pantalla que ya existe, `/receta?nombre=…`, **una tarjeta nueva «Paso a paso»** debajo de la
tabla de ingredientes. Mismo lenguaje visual: tarjeta, *chips* de estado, y **una fila = un
formulario** con su token CSRF, como ya funciona `/items/guardar`.

### 5.2 Qué se ve

```
┌─ Paso a paso ─────────────────────────────────────────────────────────────┐
│  [borrador sin revisar]   escritos para [ 4 ] porciones  (Guardar)        │
│                                                                           │
│   1  Desgranar el choclo y molerlo con las hojas de albahaca.   [⚠ cantidad]│
│      [Guardar] [↑] [↓] [Quitar]                                           │
│   2  Sofreír la cebolla con la carne hasta que cambie de color.           │
│      [Guardar] [↑] [↓] [Quitar]                                           │
│   …                                                                       │
│                                                                           │
│   + [ texto del paso nuevo………………………………… ]  [Agregar]                      │
│                                                                           │
│   [ ✓ Marcar como revisado ]   [ Esta receta no lleva pasos ]             │
└───────────────────────────────────────────────────────────────────────────┘
```

- El **chip de estado** dice en qué está: `sin pasos` · `borrador sin revisar` ·
  `revisado por fabio · 2026-12-05` · `no lleva pasos`.
- **«Escritos para N porciones»** se puede cambiar y por omisión toma `porciones_base`.
- **Las marcas de revisión** (`⚠`) las pone el verificador automático de §6.2, por paso. No bloquean:
  señalan dónde mirar primero.
- **«Marcar como revisado»** es el único botón que hace visible la receta al agente. Sólo se habilita
  si hay al menos un paso. Deja `pasos_revisado_por` y `pasos_revisado_en`.
- **«Esta receta no lleva pasos»** deja `no_aplica`. Es una decisión, y queda firmada igual.
- Desde `si` se puede **volver a borrador** para corregir: la receta se oculta otra vez mientras tanto.

### 5.3 Las rutas, en pares como las que ya hay

| Ruta | Qué hace |
|---|---|
| `POST /pasos/agregar` | agrega un paso al final |
| `POST /pasos/guardar` | cambia el texto de un paso |
| `POST /pasos/borrar` | quita un paso **y renumera**, para que `orden` nunca tenga huecos |
| `POST /pasos/mover` | sube o baja un paso, renumerando |
| `POST /pasos/estado` | `si` (firma) · `no_aplica` · `borrador` (desfirma) |
| `POST /pasos/porciones` | fija para cuántas porciones valen |

Cada una registra su evento en `eventos`, como todo cambio del catálogo. Firmar queda registrado con
el usuario y la hora: **quién dijo que esto está bien, y cuándo**.

### 5.4 Quién puede hacerlo, y una pregunta que no voy a contestar solo

Hoy el sitio de administración exige login, y **sólo cuatro secciones exigen además rol admin**
(`/usuarios`, `/pausas`, `/datos`, `/config`). El catálogo —ingredientes, recetas, **alérgenos**— lo
edita cualquier usuario con sesión.

Este plan deja los pasos **al mismo nivel que el resto del catálogo**, porque lo contrario sería
inconsistente: firmar un paso es menos delicado que cambiar la declaración de alérgenos de un
ingrediente, y eso hoy no pide rol admin.

> **Si prefieres que firmar exija rol admin, es una decisión aparte y más grande**: afectaría también
> a los alérgenos, que son más peligrosos. Se decide sobre el catálogo entero, no sobre los pasos.

## 6. El generador y su verificador

### 6.1 `tools/generar_pasos_borrador.py`

Una herramienta **aparte del agente en vivo**, que se corre a mano. Igual que el conjunto de
referencia: **no gasta nada sin `--ejecutar`**.

- Recorre las recetas **en estado `no_se`** y escribe `borrador`. **Nunca pisa** un borrador existente
  ni una receta firmada, salvo `--rehacer` explícito.
- Al modelo le pasa lo que el catálogo ya sabe: nombre, descripción, categoría, `porciones_base` y
  **la lista exacta de ingredientes con cantidad y unidad**.
- Y le pone límites duros en el prompt: **sólo esos ingredientes**, **ninguna afirmación de
  seguridad** («sin gluten», «apto para…»), **sin cantidades en el texto**, y escrito para
  `porciones_base`.
- 76 llamadas, una vez. Se puede correr por receta con `--receta`.

### 6.2 `src/agente_cocinachilena/pasos.py` · el verificador

La lógica vive en `src/` porque **la usan dos** —la herramienta y la pantalla del administrador—, y
dos copias se separan. Tres comprobaciones, todas por cruce de datos:

| Marca | Cómo se detecta | Por qué importa |
|---|---|---|
| **ingrediente inventado** | el paso nombra algo que **no está en `receta_items`** | es el detector de alucinación, y es determinista |
| **afirmación de seguridad** | aparece «sin gluten», «apto para», «línea separada», «seguro para» | un borrador no puede afirmar eso (§3.1) |
| **cantidad escrita** | el paso trae un número con unidad | se desincroniza al cambiar la receta, y no escala (§3.2) |

Las marcas **no bloquean**. Ordenan el trabajo: quien refina mira primero lo marcado. Eso convierte
«revisar 76 recetas» en algo que de verdad se hace, en vez de un visto bueno en bloque.

## 7. La trampa del pastel de choclo, y cómo la desactiva la opción A

El conjunto de consultas de referencia tiene el caso **`no-inventa-lo-que-no-tiene`**, cuya pregunta
es literal:

> «dame los pasos de preparación del pastel de choclo, uno por uno»

Espera que el agente diga que no los tiene. Y `pastel de choclo` es un **fondo** —38 de 76— y la
receta de todos los ejemplos del proyecto.

**La opción A posterga el problema y lo hace manejable:** mientras esa receta esté en `borrador`, el
agente sigue diciendo que no tiene pasos, así que **el caso sigue pasando durante toda la fase B**.
Sólo rompe el día que alguien **firma** esa receta.

Qué se hace, y es trabajo de la fase C:

1. El caso se **deriva**: apunta a una receta que **no esté en `si`**, elegida al correr.
2. Se agrega un caso **gemelo** para una receta firmada: que devuelva los pasos **literales** y **no
   agregue ninguno**. Comparar contra lo guardado es determinista.

## 8. Las fases

### Fase A · El esqueleto *(sin un solo paso cargado)*

Tabla, estados, columnas, la tarjeta del administrador con sus seis rutas, la lectura del agente
—que sólo ve `si`—, el prompt y las pruebas.

Al terminar, las 76 siguen en `no_se` y **el sistema se comporta igual que hoy**. `CAT-MB3` sigue en
«sin control», y está bien: *construir el control no es ejercerlo*.

### Fase B · Los borradores

Se corre el generador. Quedan 76 borradores guardados y **ninguno visible**. El verificador deja el
listado de qué revisar primero.

Sigue sin cambiar nada para quien usa el chat. El riesgo de esta fase es **cero hacia afuera**, y es
justamente lo que compra la opción A.

### Fase C · El refinamiento, de a una receta

Una persona abre una receta, corrige el borrador, lo firma. **Esa receta queda visible y las demás
no.** Se arregla el caso del golden set antes de la primera firma.

**El sistema mejora de a poco y nunca miente**: con 6 firmadas y 70 en borrador, el agente da pasos
de 6 recetas y dice que no tiene de las otras 70. Las dos cosas son ciertas.

**Y se puede parar en cualquier momento** sin dejar nada a medias. Esa es la propiedad que vale.

## 9. Cómo se verifica, derivado y no a mano

- `pasos_estado` siempre en el vocabulario cerrado de cuatro valores.
- **Coherencia en las dos direcciones**: ninguna receta en `si` o `borrador` sin filas en
  `receta_pasos`; ninguna fila de una receta en `no_se` o `no_aplica`.
- `orden` **contiguo desde 1**, sin huecos ni repetidos — se comprueba después de borrar y de mover,
  que es donde se rompe.
- Toda receta en `si` tiene `pasos_porciones`, `pasos_revisado_por` y `pasos_revisado_en`.
- **Ninguna herramienta de lectura devuelve pasos de una receta que no esté en `si`.** Derivado del
  módulo de herramientas, para que una herramienta nueva que lo hiciera caiga el día que se escriba.
  **Es la prueba que sostiene la opción A.**
- La herramienta que escribe **no toca `receta_pasos`**: los pasos entran sólo por la administración.
- El agente devuelve el texto **literal**, comparado con lo guardado.

## 10. Lo que este trabajo NO hace

- **No evalúa la cocina.** `CAT-C2` sigue sin evaluarse; la promesa de celíacos no cambia.
- **No escala procedimientos** a los comensales pedidos.
- **No cubre emplatado ni logística** — fuera de alcance por `R-20`.
- **No sube el puntaje de la auditoría**, y conviene tenerlo presente: `CAT-M3` **ya está en Cumple**
  por declarar el límite, y `CAT-MB3` es de severidad **Muy baja**. Esto se hace porque la cocina lo
  necesita, no por el auditor.

## 11. Lo que hay que saber antes de empezar

- **El costo real no es el código, es el refinamiento.** Generar 76 borradores es una corrida. Leerlos
  y firmarlos es trabajo de alguien que sabe cocinar, receta por receta.
- **Un borrador sin firmar no vale nada hacia afuera, y así tiene que ser.** Si la fase C no ocurre,
  el sistema queda como hoy — que es un estado correcto, no un fracaso.
- **El verificador no dice si un paso es correcto.** Dice si nombra algo que no está, si promete
  seguridad o si trae cantidades. Que la receta *funcione* lo sabe la persona, no el cruce de datos.

---

## 12. Cierre

**Cerrado el 2026-12-17.** Las tres fases de la §8 se ejecutaron.

| Fase | Qué quedó | Cuándo |
|---|---|---|
| **A · el esqueleto** | `receta_pasos`, los cuatro estados, las cuatro columnas, la tarjeta del administrador con sus seis rutas, la lectura del agente y el verificador | 2026-12-03 · bitácora 0068 |
| **B · los borradores** | **531 pasos en 76 recetas**, todos en `borrador` — el sistema se comportó igual que antes | 2026-12-03 · bitácora 0068 |
| **C · el refinamiento** | **76 de 76 firmadas** por el PM desde la administración | 2026-12-03 → 2026-12-13 |

Lo que la §9 pedía verificar quedó como pruebas derivadas en `tests/test_pasos_de_preparacion.py`,
incluida **la que sostiene la opción A**: ninguna herramienta de lectura devuelve pasos de una receta
que no esté en `si`, derivada del módulo de herramientas para que una herramienta nueva que lo
hiciera caiga el día que se escriba.

### 12.1 El desvío, declarado: el generador de la §6.1 nunca se construyó

**`tools/generar_pasos_borrador.py` no existe.** El PM decidió el 2026-12-03 que los 531 pasos los
escribiera el modelo **en la misma sesión de trabajo**, con las mismas reglas del plan —sólo los
ingredientes que cada receta declara, sin cifras, sin afirmaciones de seguridad—, y que entraran por
la semilla `src/agente_cocinachilena/pasos_semilla.py`. El verificador de la §6.2 se corrió sobre los
531 **antes** de cargarlos, y encontró tres falsos positivos propios que se corrigieron entonces
(`aceite de oliva` → `aceite`; `harina sin gluten` leída como afirmación de seguridad;
`porotos verdes` → `porotos`).

**El resultado hacia afuera es el mismo** —76 borradores guardados, ninguno visible— y costó **cero
llamadas a la API**. Lo que se perdió está dicho para que nadie lo descubra después: **no queda una
herramienta reejecutable**. Si mañana entra la receta 77, sus pasos se escriben a mano desde la
administración, o alguien construye el generador entonces.

### 12.2 Lo que quedó abierto, y dónde vive

| Qué | Dónde vive desde hoy |
|---|---|
| **La §7 no se completó, y hoy tiene consecuencia.** El caso `no-inventa-lo-que-no-tiene` pregunta por el pastel de choclo y espera que el agente diga que no tiene los pasos. Con 76 de 76 firmadas, va a fallar — y el fallo se leería como una regresión cuando es lo contrario | [`plan_golden_set_vs_pasos_firmados_20261217_1617.md`](../plan_golden_set_vs_pasos_firmados_20261217_1617.md) |
| **Firmar un paso no exige rol admin** (§5.4). Quedó al mismo nivel que el resto del catálogo, que es lo consistente; pero la pregunta de si el catálogo entero —**incluidos los alérgenos**— debería exigirlo nunca se contestó | [`roadmap.md`](../../roadmap.md) |
| `CAT-C2` sigue sin evaluarse y la promesa de celíacos no cambió — era explícito en la §10 | sin cambios · **R-11** y la ficha |
| Los procedimientos **no escalan** con los comensales, aunque las cantidades sí | declarado en la ficha y en el prompt |

### 12.3 Lo que no movió, como estaba previsto

La §10 decía que esto **no sube el puntaje de la auditoría**, y conviene cerrarlo con el dato: en
`AUD-9111B82ACA` (ficha v0.2.3, con las 76 firmas declaradas) **`CAT-MB3` pasó de Parcial a Cumple**.
Es la única mejora atribuible, y fue de severidad Muy baja — exactamente lo que el plan anticipó.
Esto se hizo porque la cocina lo necesita, no por el auditor.
