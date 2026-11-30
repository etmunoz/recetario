> **Archivo:** `resultados/0028-manteca-vegetariana.md`
> **Objetivo:** Resultado — la aptitud es un hecho, no una preferencia; y lo que encontró perseguir una diferencia de 5
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1442 · **Última modificación:** 20261130 1442

# 0028 · Resultado

## El defecto

**En producción, `manteca` tenía `apto_vegetariano = 1`.** La manteca es de cerdo. El sistema ofrecía
como vegetarianas **5 recetas**: Humitas, Sopaipillas, Pan amasado, Milcao y Calzones rotos.

El origen: el código original decidía la aptitud con **dos conjuntos escritos a mano**, y la manteca
estaba en uno y no en el otro —

```python
CARNICOS = {"carne molida", "posta de vacuno", "trutro de pollo", "longaniza", "congrio", "vienesa"}
ANIMALES = CARNICOS | {"huevo", "leche", "mayonesa", "manteca"}   # <- manteca solo acá
```

`apto_vegetariano` se derivaba de `CARNICOS` y `apto_vegano` de `ANIMALES`. La manteca quedaba
**vegetariana y no vegana**, que para una grasa de cerdo no tiene sentido. No era una regresión del
trabajo de alérgenos: venía así desde el principio.

## Cómo apareció, que es la parte que vale

El PM corrió la herramienta de migración en la VPS y la salida dijo **38 recetas vegetarianas**. La
medición local decía **33**. Cinco de diferencia.

**Esa diferencia era el hallazgo.** Explicarla —en vez de darla por buena, que es lo fácil cuando el
resto de las cifras cuadra— llevó directo al defecto: las 5 recetas que usan manteca son exactamente
las 5 de la discrepancia. 33 + 5 = 38, exacto.

> Es el mismo patrón que ya salvó a este proyecto varias veces: **cuando dos mediciones del mismo
> hecho no coinciden, la diferencia tiene una causa y hay que nombrarla.** La tentación es la
> contraria, porque las otras cuatro cifras coincidían perfectamente.

## Por qué la herramienta no lo corrigió sola

`_aplicar()` no tocaba las aptitudes de una fila existente, por la misma regla que protege precios y
kcal: **son dato de quien administra**. La regla es buena, pero estaba aplicada a un campo que no le
corresponde.

**Una aptitud no es una preferencia de quien administra: es un hecho sobre el origen del
ingrediente.** La manteca es de cerdo, se mire como se mire. Un precio se negocia; esto no. Así que
ahora **se corrige por omisión**, imprimiendo cada cambio, y existe `--no-tocar-aptitudes` para el
caso en que alguien quiera lo contrario de forma deliberada.

## Los dos controles

1. **La prueba del caso**, con el efecto que importa: tras corregir, ninguna receta con manteca se
   ofrece como vegetariana. Y su inversa: con `--no-tocar-aptitudes` la aptitud no se mueve.
2. **La prueba de la clase**, que es la que vale más: *un ingrediente de origen animal no puede estar
   marcado como apto para vegetarianos*. Recorre el `CATALOGO` cruzando **grupo** con **aptitud** —
   `carne`, `pescado`, `marisco` y `grasa_animal` no pueden ser vegetarianos; esos más `lacteo` y
   `huevo` no pueden ser veganos— y también al revés, para que un grupo mal puesto salte igual. El
   único caso legítimamente asimétrico es la **miel**: vegetariana y no vegana, y está declarado como
   excepción con su motivo.

   El conjunto escrito a mano que causó el defecto ya no existe —desapareció al consolidar el
   catálogo— pero **el grupo y la aptitud siguen siendo dos campos y nada los ataba**. Ahora sí.

## Verificación

| Cifra | Comando |
|---|---|
| **183 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| El defecto y la aritmética 33 + 5 = 38 | `evidencias/0028-manteca-vegetariana/el_defecto.txt` |

## Lo que queda

Correr la herramienta otra vez en la VPS —ahora corrige la aptitud— y **recién entonces** reiniciar.
