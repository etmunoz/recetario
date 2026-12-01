> **Archivo:** `resultados/0040-verificador-usa-el-guardrail.md`
> **Objetivo:** Resultado — un verificador que reimplementa lo que verifica se desincroniza de ello
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 2211 · **Última modificación:** 20261201 2211

# 0040 · El verificador que imitaba al guardrail

## Lo que reportó

```
✗ FALLA — quedaron datos sin enmascarar:
    [asistente] ['correo']: El Agente de Cocina Chilena está pausado...
```

**No era una fuga.** El mensaje contenía `recetario@etmk.cl` — la dirección **publicada** del
servicio, que el guardrail exime a propósito desde el PR 28. **Era el arreglo funcionando, reportado
como defecto.**

## La causa

`_en_claro()` recorría los **patrones** del guardrail:

```python
return [tipo for tipo, patron, _ in guardrails._PII if patron.search(texto)]
```

La intuición era buena —**derivar en vez de copiar**, que es la lección que vengo aplicando todo el
día— pero **insuficiente**: la exención del buzón propio no vive en los patrones, vive **dentro de**
`enmascarar_pii()`.

**Derivé los ingredientes de la función y reimplementé la receta.**

## Lo que esto enseña, y es distinto de lo de antes

Hasta ahora el patrón era *«no mantengas una lista al lado de lo que enumera»*. Esto es un grado más
fino:

> **Derivar los datos de una función no es lo mismo que usar la función.** Si la lógica tiene una
> excepción, una guarda o un orden, eso no está en sus datos — y un verificador que sólo toma los
> datos se desincroniza en cuanto la lógica cambia.

Éste se desincronizó **una hora** después de escribirse. Y falló del peor modo para una herramienta
de verificación: **gritando lobo**. Es la segunda vez hoy que un falso positivo amenaza con entrenar
a alguien a ignorar una alarma — la primera fueron los cuatro ingredientes que «no coincidían con la
semilla» por estar en otro orden.

## El arreglo: componer, no imitar

```python
_, encontrados = guardrails.enmascarar_pii(texto)
return encontrados
```

El texto guardado **ya pasó** por el enmascarado. Si volver a pasarlo **todavía cambia algo**, eso es
una fuga de verdad. La propiedad se sostiene sola, sin que la herramienta sepa nada de patrones ni de
exenciones — y sigue valiendo si mañana el guardrail agrega un tipo de dato, cambia un patrón o suma
otra excepción.

| | Antes | Ahora |
|---|---|---|
| el buzón propio | **✗ en claro** | nada en claro |
| un tercero | ✗ `['correo']` | ✗ `['correo']` |
| un RUT suelto | ✗ `['rut']` | ✗ `['rut']` |
| ya enmascarado | nada | nada |

## Las dos pruebas

- Que el buzón publicado **no** se reporte como dato en claro — **falla contra la versión vieja**.
- Que lo que el guardrail sí enmascararía **se reporte igual**, comparando contra el guardrail mismo
  en vez de contra una lista esperada: la prueba tampoco reimplementa nada.

## Verificación

| Cifra | Comando |
|---|---|
| **229 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| La salida real y el falso positivo | `evidencias/0040-verificador-usa-el-guardrail/el_falso_positivo.txt` |

## Lo que la corrida sí verificó

Dejando aparte el falso positivo, la salida confirma lo que importaba:

```
✓ enmascarado  [usuario] mi rut es [RUT], ¿qué me recomiendas para 10 personas?
✓ enmascarado  [usuario] que pasa con el pedido de [RUT]
```

**Ningún RUT en claro en la base de producción**, y el mensaje del agente pausado publicando el buzón
de derivación sin enmascarar. Los dos controles haciendo lo suyo.
