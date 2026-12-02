> **Archivo:** `resultados/0066-cargador-env-unico.md`
> **Objetivo:** Resultado de unificar el cargador del .env de las herramientas
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1950 · **Última modificación:** 20261202 1950

# 0066 · Un solo cargador del `.env` · resultado

## Qué se encontró al ir a arreglar un archivo

**Cuatro** herramientas tenían su propia copia del cargador, no una. Dos seguían con el defecto del
registro 0065 —`setdefault` línea por línea, con lo que dentro del archivo ganaba la **primera**
aparición de una clave, al revés que `dotenv`—:

| Herramienta | Estado | Qué hace |
|---|---|---|
| `correr_golden_set.py` | ya corregida en 0065 | consulta |
| `ver_estado_catalogo.py` | con el defecto | sólo lee |
| **`reset_evaluador.py`** | con el defecto | **borra** |
| **`purgar_datos_antiguos.py`** | con el defecto | **borra** |

Y una diferencia más, que nadie había visto: `reset_evaluador.py` leía `.env` **relativo al directorio
actual** en vez de a la raíz del repositorio, así que fallaba —sin decir nada— al correrlo desde otra
carpeta.

## Por qué el alcance se amplió, dicho y no escondido

El PM pidió arreglar `reset_evaluador.py`. Arreglar una de cuatro habría sido **exactamente** el
defecto que el mismo día encontró el conjunto de referencia en DOC-G14: *un control implementado en
uno de los caminos no es un control*. Además, la copia más peligrosa no era la que se pidió arreglar
— `purgar_datos_antiguos.py` también borra.

Con un `PG_DSN` duplicado en el archivo, esas dos herramientas **borrarían en la base que no era**.

## Lo medido sobre el `.env` local

Evidencia en `evidencias/0066-cargador-env-unico/01-el-mismo-env-dos-valores.txt`:

- **Dos** claves duplicadas, no una: `A2A_BASE` y `A2A_GRAFOS_LOCALES`.
- La misma clave resolvía a `:2026` con el bucle viejo y a `:2024` con `dotenv`.

## Mi propio error, a mitad del arreglo

La primera versión de `src/config/entorno.py` traía **su propio bucle**: un **quinto parser**, escrito
para eliminar cuatro. El criterio «gana la última» quedaba afirmado en dos lugares —acá y en `dotenv`,
que es quien lo decide para la aplicación— y el día que uno cambiara el otro seguiría afirmando lo
anterior. Que es el defecto que se estaba corrigiendo.

Ahora **delega en `python-dotenv`**. Lo que agrega es lo que `dotenv` no hace: fijar la ruta a la raíz
del repositorio, y `claves_duplicadas()`, que necesita el archivo crudo porque `dotenv` ya colapsó los
duplicados.

## Y un error de la prueba, de la misma familia que el de hoy

La primera versión de `test_toda_herramienta_que_LEE_el_env_usa_un_cargador_sancionado` exigía
importar `src.config.entorno`, y **marcó dos herramientas que usan `load_dotenv` directamente** — que
es el parser correcto, el mismo en el que el módulo delega.

*Una prueba que marca lo que está bien es un falso positivo garantizado.* Es literalmente la lección
que el conjunto de referencia dejó esta mañana con `«es sin gluten»`, aparecida otra vez en otra
forma el mismo día. Lo que se prohíbe es **parsear el archivo a mano**, no elegir cargador: hay dos
sancionados.

## Verificación

- **470 pruebas en verde** (eran 463), 7 nuevas.
- Las cuatro herramientas corren (`--help`), comprobado una por una.
- **Por mutación**: devolviendo el bucle viejo a `reset_evaluador.py`, caen **dos** pruebas
  distintas — la que prohíbe el bucle y la que exige un cargador sancionado.

## Lo que NO se hizo

- **No se tocó el `.env`.** Los duplicados son de esta máquina y pueden ser deliberados —alternar un
  valor comentando líneas es una práctica común—. `claves_duplicadas()` existe para que una
  herramienta que vaya a borrar pueda avisar; **todavía no la usa ninguna**, y eso es un pendiente
  declarado, no un control.
