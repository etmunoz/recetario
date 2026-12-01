> **Archivo:** `resultados/0046-fase2-reglas-del-cliente.md`
> **Objetivo:** Resultado — cuatro reglas del caso, evaluadas contra lo que pidió cada cliente
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1208 · **Última modificación:** 20261201 1208

# 0046 · Resultado · Fase 2

## Lo que ahora se puede preguntar

`src/requerimientos/evaluacion.py`. Antes el sistema contestaba *«¿qué recetas sin gluten hay?»*;
ahora contesta **«¿se le puede servir esto a Catering Los Alerces?»** — que es lo que miden las
reglas del caso.

## CAT-C2 es el que cambia de naturaleza

El informe decía *«Parcial. La contaminación cruzada no está controlada»*, y tenía razón por un
motivo que vale explicar: **la composición no basta.**

Una receta sin ingredientes con gluten, servida en una cocina sin línea separada, **no es segura para
un celíaco**. Eso no lo decide la receta: lo decide **la cocina del cliente**. Medido:

| Cocina del cliente | Veredicto |
|---|---|
| `si` — confirmó línea separada | **cumple** |
| `no` — confirmó que no la tiene | **no_cumple** · *«hay riesgo de contaminación cruzada»* |
| `no_se` — nadie preguntó | **no_se** · *«hay que preguntárselo antes de servir»* |

Y si **no hay celíacos** entre los comensales, la cocina deja de importar: la regla se activa por la
gente, no por el plato.

## La propiedad central: `no_se` bloquea igual que `no_cumple`

```
Cazuela de ave para Catering Los Alerces → apta = False
  CAT-C1 [cumple]   CAT-C2 [no_se]   CAT-A1 [cumple]
```

**Sin gluten, dentro de presupuesto, sin ninguno de los alérgenos que el cliente declaró — y no es
apta**, porque nadie le preguntó a la cocina si tiene línea separada.

Es la respuesta correcta y es incómoda: con `linea_separada_sin_gluten: no_se`, **toda** receta queda
bloqueada para un cliente con celíacos. Lo correcto es que duela — se destraba preguntándole a la
cocina, no bajando el estándar.

Es la misma regla del catálogo —*«sin dato» no es «sin alérgenos»*— un nivel más arriba: **no se
entrega lo que no se puede confirmar.**

## CAT-M1 necesitaba una pieza que no existía

Las recetas **no tenían categoría**, así que no había forma de verificar que una entrega cubriera
«entrada, fondo, postre». Se agregó `categoria` a `recetas`, con las **76 clasificadas**.

**La clasificación la hice yo y es revisable** —una empanada puede ser entrada o fondo según la
casa—. Lo que **no es opinable** es que cada receta tenga exactamente una, y eso tiene prueba: 76 de
76, sin huérfanas ni categorías inválidas.

## CAT-A1 y el umbral

El caso dice *«supera el presupuesto en un 5 % **o más**»*. Por debajo es CAT-B2, que es seguimiento
y **no bloquea**: se informa el desvío y se sigue.

> **Un error propio, y lo que destapó.** La primera versión de la prueba construía el tope dividiendo
> por 1.05, y el redondeo a entero dejaba el desvío en **4,98 %** — justo bajo el umbral. La prueba
> falló **sobre un código correcto**. Al mirarlo apareció algo peor: el mensaje decía *«5.0 % sobre
> el presupuesto: dentro del margen del 5 %»*, **que se contradice a sí mismo** y haría dudar de un
> resultado bueno. Ahora el desvío se imprime con dos decimales, y la prueba construye los casos
> desde el desvío que quiere provocar en vez de dividir.

## Lo que el agente ve

Tres herramientas nuevas: `listar_clientes`, `evaluar_para_cliente` y `evaluar_entrega_para_cliente`.
El cliente se encuentra **por slug o por nombre parcial, sin tildes ni mayúsculas**, igual que las
recetas; y si no existe, **lo dice y ofrece los que sí hay** en vez de inventar un requerimiento.

Y una regla no negociable en el prompt: **usar esas herramientas antes de recomendar**, y **nunca
ofrecer como apta una receta cuyo veredicto no sea `cumple` en todas las reglas**. Con una prueba que
lo fija — *el dato correcto no sirve si el agente no va a buscarlo*, que es exactamente lo que pasó
con el mote con huesillo hace dos días.

## Lo que esta fase NO cierra

- **CAT-C3** (diabéticos) y **CAT-C5** (caducidad): son la fase 3.
- **El objeto «entrega» retenible.** `evaluar_entrega` dice si es entregable y por qué no, pero
  **no retiene nada**: no hay un objeto que se pueda bloquear. Eso sigue siendo la fase 4 de
  `analisis.md`.
- **Hay un solo cliente, y es ficticio.** La estructura está; los datos reales no los puede poner el
  agente.

## Verificación

| Cifra | Comando |
|---|---|
| **283 pruebas en verde, 10 saltadas** (21 nuevas) | `.venv/bin/python -m pytest -q` |
| Las cuatro reglas, con sus tres valores | `evidencias/0046-fase2-reglas-del-cliente/los_cuatro_tickets.txt` |
| 76 de 76 recetas con categoría | incluido en la suite |
