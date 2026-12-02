> **Archivo:** `resultados/0067-aviso-claves-duplicadas.md`
> **Objetivo:** Resultado de cablear el aviso de claves duplicadas en las herramientas destructivas
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 2020 · **Última modificación:** 20261202 2020

# 0067 · El aviso de claves duplicadas, cableado · resultado

## Qué hace ahora

| Situación | Conducta |
|---|---|
| Sin duplicadas | nada: ni una línea de más |
| Duplicada que **no** decide dónde se borra (`MODELO`…) | avisa y sigue |
| Duplicada que **sí** decide dónde se borra (`PG_DSN`, `PG_SCHEMA`) | **se niega**, salida 2 |
| Lo mismo, con `--dry-run` o `--con-claves-duplicadas` | avisa y sigue |

El aviso nombra la clave, **las líneas** donde está definida y cuál manda.

## Las dos decisiones que lo sostienen

**1 · Imprime líneas, nunca valores.** `PG_DSN` lleva la contraseña de la base, y esto lo consume una
herramienta que escribe avisos en pantalla (regla 3 de `AGENTS.md`). Un número de línea ubica el
problema sin filtrar nada. Hay una prueba que mete contraseñas de juguete en un `.env` y exige que no
aparezcan en la salida.

**2 · Negarse es seguro porque en el servidor no hay `.env`.** El despliegue lo excluye, así que el
aviso **no puede** dispararse allá y la purga de las 04:30 no corre riesgo de quedarse sin correr.
Ese supuesto no quedó escrito en un comentario: hay una prueba que lee el script de despliegue y
falla si dejara de excluir el `.env`. *Un control que depende de un supuesto necesita que el supuesto
también falle ruidosamente.*

## La lista de claves peligrosas, y por qué no se queda sola

`CLAVES_QUE_DECIDEN_DONDE_SE_BORRA = ("PG_DSN", "PG_SCHEMA")` **es** una lista escrita a mano, que es
justo lo que este repositorio ya pagó varias veces. No se pudo derivar del código —son nombres de
variables de entorno leídos en un `os.environ.get`—, así que se ató: una prueba comprueba que las dos
siguen apareciendo en `src/memoria/almacen.py`, que es la capa que de verdad decide dónde se escribe.
Si alguien renombra la variable, la lista deja de proteger **y la prueba lo dice**.

## Verificado de punta a punta, no sólo la función

Evidencia en `evidencias/0067-aviso-claves-duplicadas/01-las-cuatro-rutas.txt`: se agregan dos líneas
`PG_DSN` al `.env` local con contraseñas de juguete, se corren las **cuatro** rutas y se restaura el
archivo **verificando el sha256**.

Las dos que borran se negaron (salida 2, antes de tocar la base), el `--dry-run` avisó y siguió, y el
forzado funcionó. En ninguna de las cuatro apareció la contraseña.

> **Un detalle que casi me hace leer mal el resultado.** El cuarto caso —el forzado— devuelve
> **también** 2, y no es la negativa: es el `NO SÉ` propio de la purga, «el backend no es durable».
> Dos códigos 2 con significados distintos en la misma salida. Se leyó la salida completa en vez de
> quedarse con el número, que era lo que parecía suficiente.

Y antes de eso, un error de la preparación de la prueba, no del código: la primera corrida agregó
**una** línea `PG_DSN` a un `.env` que no tenía ninguna — o sea no creó ningún duplicado, y las dos
herramientas siguieron adelante con razón. *Una prueba que no reproduce la condición mide otra cosa.*

## Verificación

- **476 pruebas en verde** (eran 470), 6 nuevas.
- Las cuatro rutas, ejercidas de verdad contra el `.env` real, con respaldo y verificación de sha256.

## Lo que NO se hizo

- **No se tocó el `.env`.** Sigue con `A2A_BASE` y `A2A_GRAFOS_LOCALES` duplicadas, que son inocuas
  para este control. Ahora el operador las ve cada vez que corre algo destructivo, que era el punto.
- **No se agregó a `ver_estado_catalogo.py` ni a `correr_golden_set.py`**: no borran.

## Ronda 2 de la revisión · el aviso dejaba de informar con el uso

> **Observación del PM:** «dale, ajústalo» — sobre que el aviso iba a repetirse para siempre por una
> duplicada legítima.

Al arreglar el `.env` quedó una duplicada que **no se va a ir**: `A2A_BASE` está dos veces a
propósito, con valores distintos, porque el bloque «sólo local» pisa el puerto del servidor. Es un
override, no una repetición. (La otra, `A2A_GRAFOS_LOCALES`, tenía el **mismo valor** en las dos
líneas, así que era repetición pura y se quitó.)

Con el formato de la ronda 1, eso significaba que **el bloque completo iba a salir en cada corrida
destructiva, para siempre**, diciendo algo que no cambia y que no decide nada.

> *Un aviso que siempre aparece por un motivo legítimo enseña a ignorar el aviso* — y el que importa,
> el de la clave que decide dónde se borra, viaja por el mismo canal. Es la misma forma de «una lista
> mitad ruido enseña a ignorarla».

**Ahora:** sin peligrosas, **una línea** que nombra las claves. Con alguna peligrosa, el bloque
detallado sólo para ésas, y las inocuas en una línea de cierre — **abreviadas, no escondidas**.

Comprobado por mutación: quitando el camino corto caen **dos** pruebas, incluida la que cuenta las
líneas de la salida.

**478 pruebas en verde** (eran 476).
