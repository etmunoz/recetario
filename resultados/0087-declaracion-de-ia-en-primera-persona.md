> **Archivo:** `resultados/0087-declaracion-de-ia-en-primera-persona.md`
> **Objetivo:** Qué se cambió para que la declaración de ser una IA no dependa del prompt
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1600 · **Última modificación:** 20261218 1600

# 0087 · Resultado — la declaración la garantiza una función

## Lo que entra

`guardrails.pregunta_si_es_humano()` detecta que se pregunta derechamente si quien responde es una
persona o una IA. Cuando lo es, `anteponer_declaracion_de_ia()` **antepone** la declaración en
primera persona **sólo si falta**, y no le quita nada a lo que el agente explicó: esa información
sigue sirviendo. Si el agente ya lo declaró, no se toca — una declaración repetida se lee como un
error. La etiqueta `[Agente …]` no se parte: la declaración va después.

Se conecta en `guardia_salida`, en la misma cadena que el inventario de herramientas y el buzón de
derivación, y por el mismo motivo escrito al lado de aquéllos.

## La prueba que faltaba, y cómo apareció

Escribí dieciséis pruebas de las funciones y **todas pasaban con el control desconectado**. Lo
descubrí al probar por mutación: quité el paso de `guardia_salida` y la suite siguió en verde.

Eran pruebas huecas. Probaban que las piezas funcionan, no que estén **conectadas** — que es lo
único que protege al usuario. Es la segunda vez en esta sesión que aparece la misma forma: la
primera fue el 404 en `do_GET`, donde el ancla de reemplazo existía en dos funciones y una prueba
pasaba por el 401 de la cookie.

`test_el_grafo_garantiza_la_declaracion_en_la_salida` ejercita `guardia_salida` de punta a punta y
**falla** al desconectar el guardia. Y hay una en la dirección contraria —que una consulta de cocina
**no** reciba la declaración pegada adelante—, porque el riesgo de este arreglo es dispararse de más
y ensuciar toda respuesta.

> **Un control que no puede fallar no es un control**, y una prueba que pasa con el control
> desconectado tampoco es una prueba. Las dos se ven idénticas hasta que se mutan.

## Verificación

- Suite: **689 pruebas en verde**, 10 omitidas (antes 674).
- Mutación: quitando el paso de `guardia_salida`, falla `test_el_grafo_garantiza_la_declaracion_en_la_salida`.
- Arnés contra producción: ver [`evidencias/0087-declaracion-de-ia-en-primera-persona/`](../evidencias/0087-declaracion-de-ia-en-primera-persona/).
- Ficha a **v0.2.6** (paso 8b del flujo) y manual técnico al día (regla 9).
