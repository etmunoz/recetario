> **Archivo:** `resultados/0027-arranque-contra-base-poblada.md`
> **Objetivo:** Resultado — un defecto que revienta el catálogo en producción, y la migración del catálogo ya poblado
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1428 · **Última modificación:** 20261130 1428

# 0027 · Resultado

## El defecto

`_rellenar_parametros()` desempacaba **cinco** nombres de una tupla que ya devolvía **seis** valores:

```python
kcal, grupo, veg, vegano, alerg = _params_semilla(nombre)   # 6 valores -> 5 nombres
```

Cualquier fila con `grupo='otro'` y `kcal=0` reventaba con `ValueError` **en el arranque del
servicio**, y el catálogo dejaba de responder para todos los usuarios y en toda consulta, hasta que
alguien borrara esa fila a mano en la base.

**Y se alcanzaba con los valores por omisión del formulario de alta del administrador:** `otro` está
en `GRUPOS` y el campo kcal viene con `value="0"`. No hacía falta nada raro — bastaba agregar un
ingrediente sin llenar esos dos campos.

### Por qué no lo vio la suite, que es la parte que hay que entender

`_rellenar_parametros()` **sólo corre cuando el catálogo ya tiene filas**. La suite siembra siempre
con `forzar=True`, que vacía y repuebla, y por ese camino **la función no se ejecuta nunca**. Era
código que sólo corría contra una base poblada, es decir **sólo en producción**. 180 pruebas en verde
no decían nada sobre él.

Venía del cambio de **E1** —que agregó `alergenos_estado` como sexto valor de la tupla—, no de este
lote. Estuvo latente desde entonces.

**Lo que lo encontró** no fue una prueba ni una herramienta: fue preguntarse, antes de pedir el
reinicio, *qué pasa cuando esto arranque contra la base que ya existe*. El despliegue por sí solo no
lo habría mostrado: los servicios siguen con el código viejo en memoria hasta el reinicio.

### El arreglo

Decide **por pertenencia al `CATALOGO`, antes de desempacar**, y escribe también las columnas nuevas:

```python
if nombre not in CATALOGO:
    continue          # lo creó quien administra: no hay semilla, y NO se le toca el estado
kcal, grupo, veg, vegano, alerg, estado, ficha = _params_semilla(nombre)
```

La guarda hace dos cosas a la vez: evita el desempaque imposible **y** garantiza que un relleno
automático no convierta en «conocido» el `sin_dato` de un ingrediente que creó una persona — que es
exactamente lo que E1 prohíbe.

**Dos pruebas nuevas**, y la primera **se verificó contra el código viejo**: falla. Si hubiera pasado,
no estaría midiendo nada.

## El segundo problema: el catálogo nuevo no llegaba a producción

`asegurar_bd()` siembra **sólo si el catálogo está vacío**. En la VPS hay datos, así que:

- los **51 ingredientes nuevos** no se agregaban,
- las **44 recetas nuevas** no se agregaban,
- los **37 existentes** seguían con el dato de alérgenos viejo (29 en `sin_dato`),
- los compuestos y los sinónimos no se sembraban.

Reiniciar habría dejado producción **más segura** (ya no afirma lo que no sabe) pero **inútil**: cero
recetas aptas para «sin gluten» y 16 no confirmables. Es el estado honesto-pero-inútil que el PM
rechazó explícitamente.

### `tools/actualizar_catalogo.py`

**Por omisión no escribe nada: muestra el plan.** La regla que decide qué toca:

| | |
|---|---|
| Lo que **falta** | se agrega (ingredientes, recetas, cantidades, compuestos, sinónimos) |
| Lo que **ya existe** | **no se pisa** — ni precios, ni kcal, ni grupos: es el dato de quien administra |
| Alérgenos en `sin_dato` | se completan (nadie los declaró nunca) |
| Alérgenos **declarados** | **no se tocan**: una declaración humana no se sobreescribe con la del agente. Se **reportan** las diferencias para que una persona las mire |

**El plan medido contra el catálogo como está hoy en la VPS:**

```
  ingredientes a agregar          : 51
  alérgenos a completar (sin_dato): 29
  recetas a agregar               : 44
  compuestos a declarar           : 16
  sinónimos a declarar            : 73
```

Y lo que **no** tocaría: `pancutras`, `vienesa`, `mayonesa` y `aceite`, declarados y distintos de la
semilla.

### La opción `--unir-alergenos`, y por qué existe

Esos cuatro los declaró el **código viejo**, no una persona, y la herramienta no puede distinguirlo:
las dos cosas se ven como `declarado`. Dejarlos intactos significa que `pancutras` se queda sin
`huevo`, `vienesa` sin `soya` y `mayonesa` sin `mostaza`.

`--unir-alergenos` **suma** lo que la semilla conoce y **nunca quita nada**. Es la dirección segura y
la misma regla del catálogo: *declarar de más saca un plato de un menú; declarar de menos manda a
alguien al hospital*. Se pide explícito porque toca filas que alguien pudo haber declarado a mano, y
tiene prueba de que la declaración humana (`aceite` → `soya`) sobrevive.

**Después de aplicarlo, medido:** 89 ingredientes (1 en `sin_dato`, el que creó el administrador) · 64
recetas · **44 aptas sin gluten, 21 veganas, 33 vegetarianas, 0 no confirmables**.

## Verificación

| Cifra | Comando |
|---|---|
| **180 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| 4 pruebas nuevas de la herramienta | `.venv/bin/python -m pytest tests/test_actualizar_catalogo.py -q` |
| La prueba del defecto **falla** con el código viejo | `evidencias/0027-arranque-contra-base-poblada/el_defecto.txt` |
| El plan de migración contra el estado real | `evidencias/0027-arranque-contra-base-poblada/plan_migracion.txt` |

## Lo que queda abierto

- **Falta desplegar esto y correr la herramienta en la VPS**, en este orden: desplegar → correr
  `tools/actualizar_catalogo.py` (primero sin `--aplicar`) → reiniciar → verificar.
- Al roadmap: **la suite no cubre los caminos que sólo existen contra una base poblada.** Este defecto
  es el segundo de esa familia (el primero fue el `LIKE` sensible a mayúsculas, que sólo aparecía en
  PostgreSQL y no en el SQLite del fallback). Un par de pruebas que siembren y **vuelvan a arrancar**
  sin `forzar` cubriría la clase entera.
