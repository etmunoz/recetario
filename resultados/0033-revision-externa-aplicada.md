> **Archivo:** `resultados/0033-revision-externa-aplicada.md`
> **Objetivo:** Resultado — 14 correcciones aplicadas, 2 contradicciones internas y 2 huecos en la herramienta de migración
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1548 · **Última modificación:** 20261130 1608

# 0033 · Resultado

## Lo más valioso de la revisión no fueron los alérgenos

Fueron **dos contradicciones internas del dato** — cosas que no requieren saber de cocina y que las
pruebas de este proyecto no veían:

### 1. `pancutras`: declaraba huevo y estaba marcada apta para veganos

```python
"pancutras": ("g", 2.0, 2.8, "cereal", 1, 1, "gluten,huevo", True)
                                        ↑  ↑
                                      veg  vegano=1, con «huevo» declarado
```

Y además tenía `huevo` entre sus **componentes**. Tres lugares del mismo registro decían cosas
incompatibles.

**Por qué mi prueba no lo vio:** `test_el_grupo_del_ingrediente_y_su_aptitud_no_se_contradicen`
cruzaba el **grupo** con la aptitud —`carne`, `pescado`, `lacteo`… no pueden ser veganos—. `pancutras`
es grupo `cereal`. **El ingrediente animal entraba por dentro de un grupo vegetal**, y la prueba
miraba la etiqueta de afuera.

### 2. El sinónimo «caldo de pollo» resolvía a un ingrediente vegano

```python
"caldo de pollo": "caldo de verduras",   # que está marcado apto vegetariano Y vegano
```

Un sinónimo es **otro nombre de la misma cosa**, así que no puede cambiar lo que la cosa es. Éste sí:
preguntar por caldo de pollo devolvía un ingrediente vegano.

**Las dos se verificaron desde el código antes de aceptarlas.** No son juicio de dominio: son
contradicciones que se comprueban sin saber de cocina.

## Las 14 correcciones de alérgenos

| Ingrediente | Cambio |
|---|---|
| `pancutras` | `apto_vegano` → **no** |
| `pan de completo` | `+soya`, `+lactosa`, `apto_vegano` → **no** |
| `longaniza` | `+gluten`, `+soya`, `+lactosa` (declaraba **ninguno**) |
| `vienesa` | `+lactosa` |
| `mayonesa` | `+soya` |
| `queso parmesano` | `+huevo` (lisozima E1105) y `ficha` |
| `queso`, `mantequilla`, `crema`, `leche condensada` | `ficha` |
| `manteca`, `merkén`, `vino tinto`, `vino blanco` | `ficha` |

Más el `caldo de pollo` como **ingrediente propio** (no vegetariano, no vegano) y dos compuestos
nuevos: `merkén` y `vinagre`.

**Qué parte de esto NO pude verificar:** que la longaniza chilena lleve soya y caseinato, que la
mayonesa use aceite de soya, que los quesos duros lleven lisozima. Eso es **conocimiento de dominio
del revisor**, y se aplicó porque va en la **dirección segura** del catálogo: ante la duda en un
elaborado, se declara el alérgeno. Queda dicho que es así y no una verificación.

## Lo que la revisión costó, medido

| | Antes | Después |
|---|---|---|
| Recetas **sin gluten** | 44 | **42** (46 tras ampliar el surtido) |
| Veganas | 21 | 21 |
| Vegetarianas | 33 | 33 |
| Ingredientes con `ficha_proveedor` | 17 | **27** (39 tras ampliar) |

`Lentejas` y `Pulmay` dejaron de ser sin gluten, por la longaniza. **Es el resultado correcto**: un
embutido comercial chileno lleva ligantes con gluten, y ofrecerlas a un celíaco era el error.

## Los dos huecos que esto destapó en mi propia herramienta

Al intentar aplicar la revisión a producción con `tools/actualizar_catalogo.py`, **no habría
funcionado**. Se comprobó ejecutándolo contra una base que simula producción:

1. **La ficha del proveedor no se marcaba si los alérgenos no cambiaban.** `ficha_proveedor` sólo se
   escribía dentro de la rama `--unir-alergenos`, que recorre `declarados_que_difieren`. `queso`,
   `mantequilla`, `crema`, `manteca`, `merkén` y los vinos **no cambian de alérgenos** — sólo de
   ficha — así que no entraban ahí y se quedaban sin la marca **para siempre**.
2. **Nunca quitaba un sinónimo.** La herramienta sólo agregaba, así que el `caldo de pollo`
   equivocado iba a quedar en producción indefinidamente. Y un sinónimo malo **miente en silencio**.

Los dos arreglados, con su prueba, y **las dos pruebas verificadas contra la herramienta vieja: las
dos fallan**. Si hubieran pasado, no estarían midiendo nada.

La ficha ahora **sólo se marca, nunca se desmarca**: agregar el aviso de «confirmá con el proveedor»
no le quita capacidad a nadie; quitarlo es asumir que la marca ya no importa, y eso no lo decide una
herramienta de migración.

## Las invariantes nuevas

1. **`test_ningun_ingrediente_con_alergeno_animal_es_vegano`** — si declara `huevo`, `lactosa`,
   `pescado`, `crustaceos` o `moluscos`, o hereda de un componente no vegano, no puede estar marcado
   vegano. Es la invariante simétrica que faltaba.
2. **`test_un_sinonimo_no_puede_cambiar_la_aptitud_del_ingrediente`** — un sinónimo que nombra un
   animal no puede resolver a algo vegano.
3. **`test_la_longaniza_y_la_vienesa_declaran_lo_de_un_embutido_elaborado`** — fija el hallazgo para
   que nadie lo «simplifique» después.

Las tres **se verificaron contra el estado roto**: las tres fallan. Y las dos primeras llevan sus
**excepciones declaradas con motivo** —la miel y el caldo de pollo son de origen animal pero se
clasifican por función; «leche de almendras» lleva la palabra *leche* sin ser animal—, porque una
heurística sin excepciones declaradas se afina hasta que calza con los casos de hoy, y eso es peor.

## Lo que esta revisión NO cierra

1. **Que dos modelos coincidan no prueba que algo esté bien.** Pueden compartir el mismo error. Lo
   que aporta una revisión independiente es que **un desacuerdo señala dónde mirar**.
2. **Una segunda opinión no es la ficha de un proveedor.** Para los 27 elaborados la autoridad sigue
   siendo la marca.
3. **R-11 sigue abierto.** Lo que falta es una revisión **humana**, con la etiqueta a la vista.

## Los 14 ingredientes, agregados con sus recetas

El PM los aprobó con una condición: **«debes agregar recetas que los contengan de inmediato en el
mismo PR»**. Es la condición correcta — un ingrediente sin receta es peso muerto en el catálogo y
nadie lo descubre hasta que estorba.

Entraron **14 ingredientes y 12 recetas**:

| Receta nueva | Trae al catálogo |
|---|---|
| Choripán | `marraqueta` |
| Sándwich de arrollado en hallulla | `hallulla`, `arrollado de huaso` |
| Prietas con puré | `prieta` |
| Cazuela de cerdo con chuchoca | `chuchoca` |
| Empanadas de mariscos | `masa de empanada` |
| Ostiones a la parmesana | `ostión` |
| Arroz con mariscos | `piure` |
| Salmón marinado en soya y merkén | `salsa de soya` |
| Ensalada con aderezo de mostaza y miel | `mostaza` |
| Alfajores de maicena | `maicena`, `manjar`, `coco rallado` |
| Sopaipillas pasadas | `chancaca` |
| Arroz a la valenciana chilena | `caldo de pollo` |

**Ningún ingrediente quedó sin receta y ninguna receta nombra un ingrediente inexistente** — las dos
direcciones comprobadas.

**El `manjar` dejó de ser un sinónimo de `leche condensada`** y pasó a ser su propio ingrediente: son
dos productos distintos, y los `Alfajores` clásicos pasaron a usar manjar, que es lo que llevan de
verdad. El sinónimo viejo habría chocado con el ingrediente nuevo, y eso lo detectó la prueba que ya
existía (`test_los_sinonimos_no_chocan_ni_apuntan_a_nada`).

**Otra trampa que entra documentada:** la **salsa de soya** corriente se fermenta **con trigo**, así
que lleva gluten. El nombre no lo sugiere, y es de las que se cuelan en una cocina «sin gluten».

### El catálogo, después de todo

| | Antes de hoy | Ahora |
|---|---|---|
| Ingredientes | 37 | **103** |
| Recetas | 20 | **76** |
| Con `ficha_proveedor` | 0 (no existía) | **39** |
| Sinónimos | 0 | **82** |
| Sin gluten | ~16 «aptas» que no se podían confirmar | **46** |
| Vegetarianas | — | **35** |
| Veganas | — | **21** |

## Verificación

| Cifra | Comando |
|---|---|
| **189 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| Los dos huecos reproducidos + el control del instrumento | `evidencias/0033-revision-externa-aplicada/los_dos_huecos.txt` |
| El plan del revisor, tal como llegó | `evidencias/0033-revision-externa-aplicada/plan_del_revisor.md` |

## Para desplegar

El orden de siempre: fusionar → desplegar → `tools/actualizar_catalogo.py` sin `--aplicar` para ver
el plan → `--aplicar --unir-alergenos` (**esta vez la bandera sí hace falta**: los alérgenos nuevos
van sobre filas ya declaradas) → reiniciar → verificar que «sin gluten» baje de 44 a **42**.
