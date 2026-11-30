> **Archivo:** `resultados/0025-alergenos-y-surtido.md`
> **Objetivo:** Resultado — E1/E3/E4 cumplidos, E2 parcial, catálogo completado y surtido ampliado
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1351 · **Última modificación:** 20261130 1351

# 0025 · Resultado

## En una línea

El sistema dejó de presentar como seguro lo que no sabía, **y además dejó de no saber**: el catálogo
pasó de 37 a **88 ingredientes con el dato de alérgenos declarado** (antes 7 declarados y 30 en
blanco interpretados como «sin alérgenos») y de 20 a **64 recetas** con cobertura para cada tipo de
comensal. **174 pruebas en verde, 10 saltadas.**

## El defecto, medido antes de tocarlo

| | |
|---|---|
| Ingredientes en el catálogo | 37 |
| Con dato de alérgenos | 7 |
| **Sin dato, presentados como «sin alérgenos»** | **30 — el 81 %** |

La causa no estaba en el código que leía el dato: estaba en el **tipo**. `alergenos` era un CSV y la
lista vacía significaba a la vez «no tiene» y «no sabemos». **Un booleano no puede representar «no
sé»**, y mientras el tipo no lo admita, cualquier lector correcto produce la respuesta peligrosa.

## Qué se hizo

### E1 · El dato admite «no sé» — ✅

`alergenos_estado` con dos valores, `declarado` y `sin_dato`. Con `declarado` y lista vacía, el
ingrediente **no tiene** alérgenos; con `sin_dato`, no se sabe y no se afirma nada. Un ingrediente
creado desde el administrador arranca en `sin_dato`: el valor por omisión de una afirmación sobre
seguridad alimentaria tiene que ser «no lo sé».

### E2 · No afirmar lo que no se sabe — 🟡

`clasificar()` devuelve **tres valores** (`si` / `no` / `no_se`). `recomendar_recetas` separa
`recetas` de `no_confirmables` con su advertencia, y el prompt del agente lo exige como regla no
negociable. **`ver_receta` también lleva ahora los alérgenos y la advertencia** — antes la vía más
natural de consulta era la única sin el dato de seguridad.

Queda en 🟡 porque **no existe el objeto «entrega» que se pueda retener**: el sistema no afirma,
pero no puede impedir formalmente nada. Es la fase 4.

### E3 · Los compuestos heredan — ✅

`ingrediente_componentes`, con **16 relaciones reales**: la mayonesa de huevo y aceite, el queso y la
mantequilla de leche, la vienesa y la longaniza de carne, la bebida de almendras de almendras.

Y la propiedad que la hace segura: **la incertidumbre se hereda hacia arriba**. Un compuesto con un
componente sin dato queda él mismo en `sin_dato`. Lo contrario —heredar sólo lo declarado— habría
vuelto a convertir el desconocimiento en seguridad, un nivel más abajo y más difícil de ver.

### E4 · Nombres comerciales, y cómo escribe la gente — ✅

`ingrediente_sinonimos` con **73 nombres**: salchicha→vienesa, frijoles→porotos, manjar→leche
condensada, cubito de caldo→caldo de verduras, zucchini→zapallo italiano, cacahuate→maní.

Más la resiliencia que pidió el PM: **«Charquican» sin tilde, en mayúsculas o con una letra cambiada
de lugar resuelve a «Charquicán»**. No se hizo en SQL: `unaccent` es una extensión de PostgreSQL que
no está instalada —y no se instala, porque esa instancia es compartida y está en producción— y en
SQLite no existe. Se normaliza en Python, que da el mismo resultado en los dos motores.

**En ingredientes NO hay coincidencia por parecido, a propósito.** Resolver mal un plato devuelve el
plato equivocado; resolver mal un ingrediente devuelve una **afirmación equivocada sobre un
alérgeno**, porque el ingrediente es el que carga el dato. `leche` no puede resolverse a `lechuga`.

### El catálogo completado

Se declararon los alérgenos **ingrediente por ingrediente** con el vocabulario del **Reglamento
Sanitario de los Alimentos (DS 977, art. 107)** más sésamo y mostaza: los **13 quedaron cubiertos**
(gluten 9, lactosa 6, sulfitos 6, pescado 4, moluscos 4, huevo 3, frutos secos 3, soya 2, crustáceos
2, apio 2, mostaza 1, maní 1, sésamo 1).

La regla que decidió qué se puede declarar y qué no:

- **Alimento íntegro** (una papa, una cebolla, un trozo de posta): su composición es una propiedad
  del alimento, no de una fábrica. **Se declara.**
- **Producto elaborado** (embutido, salsa, cubo de caldo, premezcla): la fórmula la decide la marca.
  Se declara lo que ese tipo de producto lleva *siempre* y se marca **`ficha_proveedor`** — **17
  ingredientes**—, que agrega el aviso de confirmar la ficha. El flag no es un adorno: es lo que
  hace honesto declarar una lista corta.
- **Ante la duda en un elaborado, se declara el alérgeno.** Las dos equivocaciones no cuestan lo
  mismo: declarar de más saca un plato de un menú; declarar de menos manda a alguien al hospital.

### El surtido

De 20 a **64 recetas**, elegidas para cubrir a quien atiende un servicio de catering:

| Comensal | Recetas aptas (de 64) |
|---|---|
| Sin gluten (celíaco) | **44** |
| Sin lactosa | **51** |
| Sin huevo | **46** |
| Vegetariano | **33** |
| Vegano | **21** |
| Sin frutos secos ni maní | **60** |
| Sin pescado ni mariscos | **55** |

Entraron, entre otras: charquicán de cochayuyo, quinoa guisada con porotos, porotos hallados veganos,
ensalada de quinoa con palta, empanadas de pino **sin gluten**, cazuela de ave, paila marina, pulmay,
machas a la parmesana, chupe de jaiba, valdiviano, carne mechada, kuchen de frambuesa, torta de tres
leches, alfajores, picarones, pan amasado, milcao, vino navegado.

## Lo que el dato completo destapó

Dos cosas que ningún diseño habría anticipado y que sólo aparecen al declarar ingrediente por
ingrediente. Las dos quedaron con **prueba propia**, para que nadie las «corrija» sin pensar:

1. **El mote con huesillo lleva gluten.** El mote es de trigo. Se ofrece en todas partes como si
   fuera inocuo, y para una persona celíaca no lo es.
2. **El cubo de caldo arrastra gluten, apio y soya.** Es la trampa clásica de una cocina «sin
   gluten»: nadie lo piensa como ingrediente.

## Dos defectos encontrados de paso, y corregidos

1. **`recomendar_recetas` iteraba el diccionario del módulo, no la base.** Una receta creada desde el
   sitio de administración se podía crear y costear, pero **el agente nunca la ofrecía**. El catálogo
   es administrable; recomendar tenía que leer lo administrado. Con prueba de regresión.
2. **Cinco diccionarios paralelos sobre los mismos ingredientes** (`INGREDIENTES`, `KCAL`,
   `CARNICOS`, `ANIMALES`, `CON_GLUTEN`): agregar un ingrediente obligaba a tocar los cinco. Es la
   forma exacta de los tres defectos de listas paralelas que ya costaron tiempo en este proyecto. Se
   consolidaron en **una** tabla `CATALOGO` y los conjuntos ahora se **derivan**.

## Errores propios de esta sesión, para que queden

1. **Dejé el bloque viejo de conjuntos después del nuevo, y los redefinía.** Los derivados daban
   19/28/9 y el bloque escrito a mano los dejaba en 6/10/4. Lo vi porque imprimí las cifras, no
   leyendo el archivo: el import seguía funcionando perfecto.
2. **Medí «0 recetas aptas» con la clave equivocada.** Leí `res["aptas"]` cuando la clave del
   contrato es `res["recetas"]`, y un `.get()` con default me devolvió una lista vacía que interpreté
   como un resultado. Alcancé a escribirlo en tres documentos antes de notarlo. Es el **séptimo** caso
   de la misma familia en este proyecto: afirmar sobre una medición mal hecha. La defensa que
   funciona sigue siendo la misma — probar el instrumento contra un control conocido.
3. **Me equivoqué en las firmas de `clasificar` y `asegurar_bd`** al escribir el script de medición,
   por recordarlas en vez de leerlas.
4. **Cuatro pruebas se rompieron al completar el catálogo**, y tenían razón de romperse: afirmaban
   «hay algún ingrediente en sin_dato», que medía **el estado del catálogo**, no la propiedad.
   Completar el dato era el objetivo, así que la prueba fallaba por un éxito. Reescritas para traer su
   propio ingrediente sin dato.

## Verificación

| Cifra | Comando |
|---|---|
| 174 pruebas en verde, 10 saltadas | `.venv/bin/python -m pytest -q` |
| 22 pruebas sobre E1-E4 y el catálogo | `.venv/bin/python -m pytest tests/test_bd_recetas.py -q` |
| 88 de 88 ingredientes con dato declarado | `evidencias/0025-alergenos-y-surtido/medicion.txt` |
| 89 casillas en la pantalla del administrador | `evidencias/0025-alergenos-y-surtido/admin.txt` |

## Lo que queda abierto

- **R-11 sigue ABIERTO**, con la probabilidad bajada de media a baja. Lo que falta **no es código**:
  las 88 declaraciones las escribió el agente desde la composición de cada alimento, no un proveedor
  ni un nutricionista. **Una persona tiene que revisarlas** antes de que esto decida qué se le sirve
  a alguien con alergia. Es el único paso que no se puede delegar.
- El objeto «entrega» que se pueda retener (fase 4) — cierra E2.
- La pantalla del administrador para compuestos y sinónimos.
