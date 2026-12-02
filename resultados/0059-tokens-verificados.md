> **Archivo:** `resultados/0059-tokens-verificados.md`
> **Objetivo:** La verificación en producción y la corrección del manual
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 2235 · **Última modificación:** 20261202 2235

# 0059 · Resultado · Los tokens llegan

## 1 · Lo verificado

| Qué | Valor | Qué establece |
|---|---|---|
| `tokens_entrada` / `tokens_salida` | **648 / 56** | **el proveedor SÍ los manda**: los descartaba nuestro código |
| `uso_cubre` | `ruteo` | la cifra dice **qué parte** del gasto cubre |
| `elegido` | `Agente de Cocina Chilena` | `include_raw=True` **no rompió el ruteo**, que era el riesgo del cambio |
| `version` | `e529e48` | la traza atribuye la decisión al commit que de verdad corría |
| `latencia_ms` | 4.388 | dentro de lo medido ese día (3,2 s en marcha, 6,9 s tras reinicio) |

La consulta se eligió a propósito: *«el mote con huesillo es sin gluten?»*. El mote chileno es de
**trigo**, así que la respuesta correcta es que **no** lo es — es una de las consultas del golden set
propuesto para DOC-G10.

## 2 · Lo que esto corrige, y es lo importante

Por la mañana escribí que **el proveedor no manda `usage_metadata` por este camino**, y lo puse en la
bitácora y en un manual. **Era falso.** `with_structured_output(Decision)` devuelve el objeto parseado
y descarta el mensaje que los lleva.

> **El síntoma de un dato descartado es idéntico al de un dato que no existe.** Yo leí el síntoma, lo
> atribuí al proveedor, y lo documenté como un límite del sistema.

El `manual_administrador.md` decía que los tokens salen en blanco «porque el proveedor no los
informó». Corregido, y se aprovechó para decir las **tres** cosas que hay que saber leer en ese panel
en vez de dos:

1. **Los tokens son del ruteo, no de la consulta.** Los del agente no vuelven por A2A, y son la mayor
   parte del gasto. Leer la cifra como el gasto total **la subestima**.
2. **«Sin dato» no es cero**, y ahora los motivos son los reales: sin precio declarado para el costo,
   y sin llamada al modelo —una consulta frenada por tamaño o por ritmo— para los tokens.
3. **`herramientas_llamadas: no_se`** es la verdad, no un error.

La bitácora anterior **no se edita**: registra lo que se creía ese día. La corrección vive acá y en el
documento vivo, que es el que alguien va a leer para interpretar la pantalla.

## 3 · Lo que sigue sin saberse

**El costo.** Requiere `PRECIO_POR_MTOKEN_CLP`, y ese precio es un **dato externo que nadie en el
proyecto tiene todavía**. Mientras falte queda en `NULL`, que significa «no se sabe». Y **seguiría
siendo parcial incluso con el precio puesto**, porque cubre sólo el ruteo.

No se inventa un precio para que el campo se llene: una cifra con apariencia de costo que nadie
verificó es peor que un `NULL`.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Los tokens llegan | una consulta real en producción | **648 / 56**, `uso_cubre: ruteo` |
| El ruteo no se rompió | la misma consulta | `elegido` con agente |
| Suite completa | `.venv/bin/python -m pytest -q` | **409 pasan, 10 se saltan** |
| Ningún documento vivo repite lo falso | buscar la afirmación en los 29 vivos | sólo quedaba uno; corregido |
| Las cifras de los vivos | `tools/verificar_cifras_vivas.py` | coinciden |

Evidencias en `evidencias/0059-tokens-verificados/`.

## Lo que esto NO hizo

- **No declara un precio.** Sin el dato externo, el costo sigue en `NULL`.
- **No recupera los tokens del agente**, que son la mayor parte. Mismo trabajo que la instrumentación
  por A2A, en el roadmap.
- **No mide los tokens de una consulta frenada**, porque no hay ninguna: si no se llama al modelo, no
  hay nada que contar. Es correcto que queden en blanco.
