> **Archivo:** `resultados/0034-sinonimo-redirigido.md`
> **Objetivo:** Resultado — el tercer hueco de la migración, y por qué los tres eran el mismo error
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1616 · **Última modificación:** 20261130 1616

# 0034 · Resultado

## La migración funcionó

Producción quedó en **103 ingredientes (0 sin dato) · 76 recetas · 46 sin gluten, 21 veganas, 35
vegetarianas, 0 no confirmables** — exactamente las cifras medidas en local.

## El tercer hueco

En el plan **faltaba una línea**: `dulce de leche`. Al separar `manjar` de `leche condensada` en dos
ingredientes, ese sinónimo pasó a apuntar al manjar. La herramienta **no lo vio**:

```
  el plan ve que cambió de destino?
    en sinonimos_nuevos    : False
    en sinonimos_obsoletos : False
  tras aplicar, «dulce de leche» -> 'leche condensada'
  la semilla dice               -> 'manjar'
```

**Un sinónimo redirigido no se nota**, porque sigue resolviendo a *algo*.

## Los tres huecos de hoy eran el mismo error

Vale escribirlo, porque la forma se repite y el arreglo de uno no enseñaba nada sobre los otros dos.

La herramienta comparaba la semilla con la base **en una dirección por vez**:

| | |
|---|---|
| lo que **falta** en la base | se agrega |
| lo que **sobra** en la base | se reporta (y hoy, se quita) |
| lo que **cambió** | *no lo veía nadie* |

**«Falta» y «sobra» no cubren «es distinto».** Un elemento que cambió **sigue existiendo en los dos
lados**, así que no aparece en ninguna de las dos listas. Los tres huecos encontrados hoy son casos
de esa tercera dirección:

1. **`ficha_proveedor` que cambia sin que cambien los alérgenos** — la fila existía en los dos lados.
2. **Un sinónimo que la semilla dejó de declarar** — es el caso «sobra», que tampoco estaba cubierto.
3. **Un sinónimo que apunta a otro ingrediente** — existe en los dos lados, con otro valor.

La lección que queda: **una sincronización se mira en tres direcciones, no en dos.** Y la que falta
casi siempre es la tercera, porque los elementos que cambiaron no se distinguen a simple vista de los
que están bien.

## El defecto cosmético, visto en la salida real

Con `--unir-alergenos`, el encabezado salía así:

```
ya declarados con diferencias.
```

Sin el conteo ni el aviso. El ternario envolvía **toda la concatenación**, así que la rama del `else`
se quedaba sólo con el último trozo de texto. **Lo mostró la salida de producción, no leer el
código** — y es la segunda vez hoy que revisar la salida contra lo esperado encuentra algo que la
lectura no.

## Lo que queda pendiente en producción

`dulce de leche` **sigue apuntando a `leche condensada`** en la VPS. **No tiene consecuencia de
seguridad**: los dos son `lacteo`, declaran `lactosa`, son vegetarianos y no veganos, y los dos piden
ficha de proveedor. Es correctitud, no riesgo. Se corrige corriendo la herramienta otra vez después
de desplegar esto.

## Verificación

| Cifra | Comando |
|---|---|
| **190 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| El hueco reproducido + el control del instrumento | `evidencias/0034-sinonimo-redirigido/el_hueco.txt` |
