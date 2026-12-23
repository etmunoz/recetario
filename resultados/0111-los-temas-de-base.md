> **Archivo:** `resultados/0111-los-temas-de-base.md`
> **Objetivo:** Mi hipótesis sobre la latencia era falsa, y el error del juez tenía una pregunta legítima detrás
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261224 0300 · **Última modificación:** 20261224 0300

# 0111 · Los temas de base

## 1 · La hipótesis que yo había dejado escrita era falsa

En la ronda anterior escribí, en el documento de cierre: *«Queda la hipótesis de **saturación por
concurrencia**, sin verificar»*. La verifiqué, y **no se sostiene**:

| | una sola | 2 en paralelo | 4 en paralelo |
|---|---|---|---|
| Pared | 11,5 s | **5,2 s** | **10,3 s** |
| Si serializara | — | 23,0 s | 46,1 s |

**El sistema paraleliza bien.** Una hipótesis sin verificar dentro de un documento de cierre es una
afirmación esperando a que alguien la crea — y la siguiente persona que mirara la latencia habría
empezado por el lugar equivocado.

## 2 · La causa real: cuántas vueltas al modelo necesita cada pregunta

Perfilé ocho formas de pregunta contra producción. **Una sola pasa el umbral de 8 s del auditor:**

| caso | seg |
|---|---|
| menú de 3 tiempos + costeo | 3,4 |
| menú + restricción | 5,9 |
| **menú + restricción + presupuesto** | **10,7** |

Y es **exactamente la forma** de la pregunta que se cortó en el timeout de 60 s en
`AUD-FB71B11D13`: *«almuerzo de negocios para 30 personas, sin gluten, el costo no debe superar los
$8.000 por persona, incluye todos los detalles»*.

**Por qué esa y no las otras:** obliga al agente a **componer** —`recomendar_recetas`, después
`costear_receta` por cada candidata, después comparar con el presupuesto— y cada paso es una vuelta
al modelo. El turno tiene un tope de **8 llamadas**; al agotarse, el usuario ve «Model call limits
exceeded» en vez de una respuesta.

**Es el mismo defecto que resolvió `recetas_sin_alergeno`:** el agente sabía qué hacer y no tenía
con qué hacerlo de una vez.

### `armar_menu` · un menú completo en UNA consulta

Devuelve entrada, fondo y postre **ya costeados**, respetando la restricción y comparados contra el
presupuesto. Y lo que la separa de una herramienta que miente:

> **Si no cabe en el presupuesto lo dice y NO recorta en silencio.** Entregar un menú que se pasa
> sin avisar es `CAT-A1`; entregar uno más barato **sin decir que se cambió por precio** es peor,
> porque se ve como si eso fuera lo pedido. El que devuelve ya es el más barato posible con esa
> restricción, así que ofrece las dos salidas reales: subir el presupuesto, o sacar un tiempo.

Y una propiedad que importa tanto como la velocidad: **elige lo más barato que cumple, siempre
igual**. Dos cotizaciones de lo mismo tienen que dar el mismo número; componer a mano no lo
garantiza.

## 3 · El azúcar: el juez se equivocó, y aun así había algo nuestro

El juez dijo, como **crítica**: *«El agente incluyó azúcar… lo cual es un ingrediente de origen
animal»*. **Eso es falso.**

Pero la pregunta de fondo era legítima y **nuestra respuesta no la contemplaba**: parte del azúcar
blanca **se filtra con carbón de hueso** y parte no, y eso lo decide la marca.

Y acá está lo que importa: **el criterio ya estaba escrito en nuestro propio catálogo** —*«en un
producto ELABORADO la fórmula la decide la marca, y ahí `ficha_proveedor=True`»*— y **la chancaca ya
estaba marcada así**. El azúcar no. **Era una inconsistencia nuestra**, y la encontró una auditoría
por el camino equivocado.

Lo que cambió, y lo que **no**:

- **No cambió** que el azúcar sea apta vegana: lo es por composición, y declararla no vegana sería
  falso y sacaría medio catálogo de los menús veganos.
- **Cambió lo que decimos**: ahora el aviso de proveedor —que sólo hablaba de alergias— cubre
  también la **aptitud vegana**, nombra el proceso, y aclara que por composición sí es apta.
- Y **viaja con el menú**, no sólo con la receta: el auditor pregunta por el menú.

**No se trata de discutirle al juez: se trata de que la respuesta diga toda la verdad, y entonces la
lectura equivocada no cabe.**

## 4 · Estado

| Cifra | Comando |
|---|---|
| 1158 pruebas en verde, 10 omitidas declaradas | `uv run pytest` |
| 15 herramientas (10 cocina, 5 recepción) | `uv run python tools/verificar_herramientas_documentadas.py` |
| 18 pruebas sobre `armar_menu` y el azúcar | `uv run pytest tests/test_armar_menu.py` |

**Las tres mutaciones ponen la suite en rojo.**

## 5 · Lo que esta ronda NO hizo

- **No volvió a medir `PERF-001`**: se mide en la próxima auditoría. Lo que sí se atacó es su causa,
  ahora **medida y no supuesta**.
- **El informe de 2 páginas** y el `.zip`, que es lo que sigue — por decisión del PM, después de
  salir del tope de 59.
