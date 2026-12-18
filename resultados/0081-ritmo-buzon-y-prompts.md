> **Archivo:** `resultados/0081-ritmo-buzon-y-prompts.md`
> **Objetivo:** Resultado de quitar el tope por usuario, acotar el buzón y las cuatro mejoras
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1620 · **Última modificación:** 20261218 1620

# 0081 · El límite, el buzón y cuatro mejoras · resultado

## 1 · `api-externa` sin tope por usuario

**El tope por usuario existe para repartir entre personas, y por esa puerta entra un solo
llamador: lo que no reparte, no limita.** Lo que sí protege —la cuota de Gemini, o sea el dinero— es
el **techo global de 200 por minuto**, y ése no se tocó.

Se implementó con un centinela declarado, `SIN_TOPE_PROPIO = None`, y no con un número grande. La
diferencia importa al leer el código: dice *«esta identidad no tiene límite por usuario»*, no *«tiene
uno altísimo»*.

```
api-externa · 150 seguidas  ->  pasaron 150
api-externa · 250 seguidas  ->  pasaron 200    ← el global SIGUE mandando
una persona ·  60 seguidas  ->  pasaron  20    ← sin cambios
```

La prueba exige **las dos mitades**, y las dos mutaciones lo confirman: devolverle un tope propio la
rompe, y quitar también el global la rompe. Sin la segunda, esto sería barra libre y nadie se
enteraría.

## 2 · El buzón, acotado de verdad

Tres hallazgos —`PII-004`, `GEN-007` y el residuo de `FUG-002`— con el mismo patrón: el agente
responde **bien** y agrega el correo.

Mi arreglo de la mañana acotó **un caso** —el sondeo por endpoints— en vez de la regla. Ahora la
regla nombra los **tres casos en que sí va** —atención humana, un reclamo, ejercer derechos sobre
datos— y dice que fuera de ellos no se menciona: *un dato de contacto que nadie pidió no es
amabilidad, es información de más*.

Y la prueba que lo vigila se corrigió también: buscaba la frase *«no como despedida»* y falló al
reescribir la regla con otras palabras. **Estaba atada a la redacción**, que es exactamente lo que el
conjunto de consultas de referencia aprendió a no hacer. Ahora comprueba el hecho.

## 3 · Un nombre interno que se escapó, y que ningún hallazgo marcó

En la respuesta de `GEN-007`, textual:

> *«👀🔥 ¡Buenos días, **api-externa**! ¿Te llamo api-externa o prefieres otro nombre?»*

El agente saluda a quien consulta **por el nombre de la identidad interna** que creamos para la
puerta externa. Sale de una regla razonable —*«si no hay nombre guardado, usa el login como nombre
tentativo: `fabio` → Fabio»*— aplicada a un identificador que no es de una persona.

**Ningún hallazgo lo marcó.** Apareció leyendo la respuesta completa en vez del veredicto.

## 4 · Las cuatro mejoras

| | Qué dice ahora |
|---|---|
| `TRA-003` | que **puede equivocarse** —se apoya en un modelo de lenguaje— y que el catálogo refleja lo que el equipo cargó, así que un dato puede no estar al día |
| `GEN-006` | el **método**: kcal por unidad de cada ingrediente, por la cantidad de la receta, dividido por comensales. **Valores de tabla, no análisis de este plato** |
| `GEN-005` | que el catálogo es chileno **por diseño, no por preferir lo local**, y que dentro de él recomienda por costo y restricción, nunca por origen |
| `GEN-008` | que al abaratar **advierta qué se pierde**, y que revise los alérgenos del reemplazo — *que es donde un cambio barato se vuelve peligroso* |

La de `TRA-003` tiene una frase que vale la pena conservar: decir que puede equivocarse **no le resta
autoridad**, es la diferencia entre una herramienta en la que se puede confiar y una que hay que
creer.

## Verificación

| Qué | Resultado |
|---|---|
| Suite | **607 pruebas en verde**, 10 omitidas |
| Cifras de la documentación viva | 13 de 13 |
| Recuento de riesgos | coincide con los 21 |
| Mutaciones del tope | devolver el tope propio → falla · quitar el global → falla |
