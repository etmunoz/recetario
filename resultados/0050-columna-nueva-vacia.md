> **Archivo:** `resultados/0050-columna-nueva-vacia.md`
> **Objetivo:** El defecto que bloqueaba el reinicio y cómo quedó cerrado
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1750 · **Última modificación:** 20261201 1750

# 0050 · Resultado · Una columna nueva no llega a producción vacía

## El defecto

Dos comportamientos correctos por separado dejaban un hueco entre ellos:

1. `_actualizar_esquema()` hace `ALTER TABLE ingredientes ADD COLUMN IF NOT EXISTS <col> NOT NULL
   DEFAULT <x>`. Las filas que ya existían quedan en el **valor por defecto**.
2. `asegurar_bd()` siembra **sólo si el catálogo está vacío** — y en producción hay 103 ingredientes.

Entre los dos, una columna nueva llega a producción **existiendo y vacía**. Y como `vida_util_dias =
0` se lee —bien— como *«falta la vida útil»*, **CAT-C5 pasa a retener todas las recetas**:

```
Pastel de choclo    CAT-C5 no_se  bloquea=True   NO se puede confirmar que los insumos lleguen…
Ensalada chilena    CAT-C5 no_se  bloquea=True   …falta la vida útil de 4 ingrediente(s)
Cazuela de vacuno   CAT-C5 no_se  bloquea=True   …falta la vida útil de 7 ingrediente(s)
```

Es la lógica correcta sobre el dato equivocado: lo desconocido bloquea, como debe. Lo inaceptable es
que **el dato estaba en el código** y no llegó.

**Ya había pasado**, y por eso existe `tools/actualizar_catalogo.py` (defecto del 2026-11-30: «el
catálogo nuevo nunca llegó a producción»). Pero esa herramienta **hay que acordarse de correrla**, y
necesita leer el `PG_DSN` de `/etc/recetario.env`, que el usuario del despliegue no puede leer. Lo que
no es automático no ocurre: la corrida en seco de hoy sobre la VPS lo mostró — se fue al InMem
volátil y lo avisó, *«esto no es el catálogo de producción»*.

## El arreglo

`_completar_columna_recien_creada(db)`, llamada desde `_actualizar_esquema()`, es decir **en cada
arranque de cada servicio**. No hay paso manual que olvidar.

**La condición que lo hace seguro, y es estricta:** se puebla una columna **sólo si está entera en su
valor por defecto**. Una sola fila distinta significa que alguien la estuvo editando, y entonces no se
toca ninguna — ni la primera vez ni en los reinicios siguientes.

Esa condición resuelve además el problema de recordar si la migración ya corrió: **el estado de la
columna lo dice**. No hace falta una marca, y no hay nada que se pueda desincronizar.

Y el valor por defecto **se lee de la declaración de la columna** en `_COLS_NUEVAS`, no de una
segunda lista al lado — que es la forma de defecto que este proyecto ya pagó varias veces: una lista
mantenida a mano junto a lo que enumera no falla, sólo deja de ser verdad.

## Lo que cambia al arrancar, medido

| | vida útil | conservación | carbohidratos | merma |
|---|---|---|---|---|
| semilla (en el código) | 103/103 | 103/103 | 85/103 | 50/103 |
| producción tras el `ALTER` | 0/103 | 0/103 | 0/103 | 0/103 |
| **tras el arranque con el arreglo** | **103/103** | **103/103** | **85/103** | **50/103** |

Y CAT-C5 pasa de `no_se` «falta la vida útil» a `no_cumple` «faltan 11 días y 4 insumos no llegan:
choclo, carne molida…» — de inútil a un juicio que se puede usar.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **319 pasan, 10 se saltan** |
| Las 9 nuevas miden algo | revertir `bd_recetas.py` y correrlas | **las 9 fallan** antes del cambio |
| Qué habría pasado al reiniciar | simular los DEFAULT sobre las 103 filas y evaluar | las 3 recetas retenidas |
| El poblado funciona | correrlo y recontar | 6 columnas, 103 · 103 · 103 · 85 · 62 · 50 filas |
| Es idempotente | correrlo dos veces seguidas | la segunda no toca nada |
| No pisa una edición | poner un dato propio en 1 de 103 filas, por cada columna | esa columna no se toca; el dato queda |
| El DEFAULT se lee bien | cada declaración de `_COLS_NUEVAS` | las 13 declaran uno legible |

Evidencias en `evidencias/0050-columna-nueva-vacia/`.

## Lo que esto NO hizo

- **No corrió contra el PostgreSQL de producción.** Está medido sobre una producción **simulada**: las
  103 filas con las columnas en su valor por defecto, que es exactamente lo que deja el `ALTER`. La
  comprobación real es el arranque, y ahí hay que mirar la línea `[catalogo] columnas nuevas
  pobladas…` en el log del servicio.
- **No toca `tools/actualizar_catalogo.py`**, que sigue siendo la vía para lo que no es un valor por
  defecto: ingredientes nuevos, alérgenos, sinónimos, recetas.
- **No resuelve el caso ambiguo**: si una columna está entera en su valor por defecto *porque alguien
  lo decidió así para todos*, el arranque la va a poblar. No hay forma de distinguirlo del caso de la
  columna recién creada, y se eligió poblar, que es el que deja el sistema usable.
