<!--encabezado-grupo-->
> **Archivo:** `resultados/0009-constitucion.md`
> **Objetivo:** Registro 0009 — reporte: la constitución del proyecto, decidida por el PM
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 0010 · **Última modificación:** 20261130 0010
<!--/encabezado-grupo-->

# Registro 0009 · La constitución del Recetario

Prompt: [`prompts_ejecutados/0009`](../prompts_ejecutados/0009-constitucion.md) ·
Evidencia: [`evidencias/0009-constitucion/`](../evidencias/0009-constitucion/) ·
Documento: [`docs/requerimientos/constitucion.md`](../docs/requerimientos/constitucion.md)

## 1. Los siete principios

| § | Principio | Procedencia |
|---|---|---|
| 1 | Todo en español | respuesta del PM |
| 2 | Nada es una caja negra — la ruta visible, porque los profesores la evalúan | respuesta del PM |
| 3 | «Funciona» lo dicen Gustavo, Fabio y Ezequiel, usando el sistema | respuesta del PM |
| 4 | Los datos personales **no reciben tratamiento especial** | **decisión del PM**, registrada tal cual |
| 5 | Decir que no sabe y escalar al humano | respuesta del PM |
| 6 | **Nunca presentar como cierto algo que no se puede respaldar** | **propuesto por el agente, aceptado por el PM** |
| 7 | El agente no hace nada fuera de lo que se le pidió | respuesta del PM |

Cada uno dice **cuándo se rompe y cómo se nota**: un principio que no se puede ver roto no es un
principio, es una buena intención.

## 2. La discrepancia, registrada

En el §4 el agente propuso *«solo se guarda el dato mínimo para operar y no se usa para nada más»*,
señalando un hecho: el sistema guarda correos, usuarios y hashes de cinco personas reales en un sitio
público. **El PM la descartó** y mantuvo su formulación: no hay tratamiento especial porque es un
trabajo de curso.

Se escribió la del PM. Lo que sí quedó anotado es el **alcance** de la decisión —se tomó sobre los
datos que existen hoy— y **cuándo deja de aplicar**: cuando entren las alergias de los comensales del
punto 6, que son dato de salud y de otra categoría.

Esa es la función del documento: que dentro de un año se lea que fue **una decisión con motivo**, no un
olvido.

## 3. El §6 nace con una violación medida

El principio que el PM aceptó es, hoy, el que el sistema incumple: **30 de 37 ingredientes tienen el
campo de alérgenos vacío**, y el modelo no distingue «no tiene» de «no sabemos». Es decir, el sistema
**puede afirmar una ausencia que no puede respaldar**.

No es un defecto nuevo: estaba medido en [`analisis.md`](../analisis.md) §7.1. Lo que cambia es su
rango — ahora es una violación constitucional, no una brecha más de la lista, y cerrarla es la fase 2
de esa hoja de ruta.

## 4. Qué se actualizó en cadena

- `docs/requerimientos/especificacion.md` ya no dice que la constitución no existe: **existe y está
  vigente**, así que la especificación puede dejar de estar bloqueada por eso.
- `docs/reglas/reglas_desarrollo.md` §0: la fila 2 de la jerarquía pasa de 🚧 a vigente.

## 5. Lo que sigue pendiente del PM

1. **El «fuera de alcance» de la especificación sigue vacío.** Es lo que evita que alguien complete en
   seis meses algo que se descartó a propósito.
2. **Si los 39 requerimientos del punto 6 entran como requisitos decididos**, y en qué orden.
3. Los 14 requisitos de la especificación siguen como **«observado, sin revisar»**: describen lo que el
   sistema hace, no lo que se decidió que haga.
