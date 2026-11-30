> **Archivo:** `resultados/0029-ruteo-nombre-agente.md`
> **Objetivo:** Resultado — el paso del ruteo dice quién respondió; el ícono sigue diciendo dónde
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1456 · **Última modificación:** 20261130 1456

# 0029 · Resultado

## Qué cambió

En el panel «Ruteo del coordinador», el paso del agente ahora reparte la información en tres lugares
que contestan cosas distintas:

| | Dice | Ejemplo |
|---|---|---|
| **Ícono** | **dónde** se resolvió | 🏠 local · 🌐 remoto · 🏠 réplica |
| **Título** | **quién** respondió | «Agente de Cocina Chilena» |
| **Etiqueta** | la clave técnica | `agente_local` |

Antes el título decía «Agente local», que es la respuesta a *dónde* ocupando el lugar de *quién*. La
distinción local/remoto **no se pierde**: la cargan el ícono y la etiqueta, que es donde corresponde.

Aplica a `agente_local`, `agente_remoto` y `fallback_local`. Los demás pasos —guardias, supervisor,
`sin_agente`— conservan su rótulo, porque no son un agente.

## Lo que NO se tocó, y por qué

**El contrato de `ruta` queda igual.** La tentación era hacer que el coordinador emitiera
`agente_local:cocinachilena`, pero de los valores de `ruta` dependen `tools/coordinador_web.py` (que
hace `"agente_local" in ruta`) y una prueba de `tests/test_base.py`. **Romper un contrato para
mejorar un rótulo es un mal negocio**, y no hacía falta: el nombre del agente ya viajaba en la
respuesta como `d.elegido` — el mismo campo que el panel usa para el encabezado.

## Cómo degrada

Lo primero que se revisa en un cambio de presentación es qué pasa cuando el dato no está:

| Situación | Resultado |
|---|---|
| Hay agente elegido | «Agente de Cocina Chilena» |
| `elegido === "ninguno"` | «Agente local» (el rótulo de antes) |
| El campo no viene (`undefined`/`null`) | «Agente local» |
| Un paso que no está en la tabla | su propia clave, como antes |

**Nunca queda vacío.** Probado con `node`, caso por caso.

## La verificación que la suite no hace

`pytest` no prueba JavaScript: el código del panel vive en una cadena dentro de `web.py`, y **un error
de sintaxis ahí rompe la página entera en silencio** — sin excepción en el servidor, sin test rojo,
sin nada en el log. Así que se comprobó aparte:

```
node --check sobre el bloque <script> de web.PAGINA  ->  SINTAXIS OK
```

Queda anotado como algo que debería ser una comprobación del `pre-push`, no un paso que alguien
recuerde: **la disciplina no es un mecanismo**.

## Verificación

| Cifra | Comando |
|---|---|
| **183 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| JS sin errores de sintaxis + los 4 casos del título | `evidencias/0029-ruteo-nombre-agente/comprobaciones.txt` |

## Lo que queda

- `tools/coordinador_web.py` tiene su **propia** tabla de pasos con el mismo rótulo «Agente local».
  **No se tocó**: es uno de los scripts cuyo uso real el PM todavía no ha confirmado, y arreglar un
  rótulo en código que quizá se borre es trabajo perdido. Si se conserva, hereda este cambio.
- Al roadmap: comprobar la sintaxis del JS en línea desde el `pre-push`.
