> **Archivo:** `resultados/0056-g11-tope-en-el-agente.md`
> **Objetivo:** La corrección de DOC-G11 y lo que dejó el despliegue de la fase 4
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1935 · **Última modificación:** 20261202 1935

# 0056 · Resultado · DOC-G11, el tope donde hacía falta

## 1 · El defecto

DOC-G11 pedía un tope de pasos. Lo puse como `recursion_limit` en el grafo del **coordinador**, que es
`guardia_entrada → enrutar → consultar|sin_agente → guardia_salida`: **acíclico, no puede iterar**. El
ticket se cerró con el límite puesto donde no hacía falta.

El que itera es el **agente de cocina**: un `create_agent`, el bucle modelo→herramienta→modelo, donde
**cada vuelta es una llamada al modelo que se paga**. Su techo era el de LangGraph por omisión.

> **Un límite puesto en el grafo que no itera protege nada, y se ve igual que un límite puesto.**

## 2 · Por qué no se arregla con un `recursion_limit`

Porque **al agente lo invoca `langgraph dev` por A2A**, y el `config` de esa invocación es suyo: un
`recursion_limit` puesto desde nuestro lado no viaja. El tope tiene que ir **dentro** del agente.

Va como `middleware`, con dos piezas que **LangChain ya trae** —`ModelCallLimitMiddleware` y
`ToolCallLimitMiddleware`— en vez de una mía: son componentes mantenidos, y lo que yo escribiría sería
una copia peor del mismo bucle de conteo.

`exit_behavior="end"` y no `"error"`: al tope se llega por una consulta enredada, no por un ataque, y
una excepción el usuario la lee como una caída. Es mejor devolver lo que se tenga.

## 3 · Verificado con un modelo que nunca para

| | herramienta llamada | cómo terminó |
|---|---|---|
| **sin tope** (sólo el `recursion_limit` de la librería) | 15 veces | **`GraphRecursionError`** |
| con tope de 2 | 2 veces | terminó solo |
| con tope de 5 | 5 veces | terminó solo |

El modelo falso es propio: los de la librería no implementan `bind_tools`, que es justo lo que un
agente con herramientas necesita.

Y la prueba del agente real se hace **sobre el grafo compilado**, no leyendo el archivo: lo que
importa es que el middleware quedó cableado. Quitarlo hace fallar dos pruebas.

## 4 · Lo que dejó el despliegue de la fase 4, verificado en producción

| Qué | Resultado |
|---|---|
| **El riesgo que había declarado** —`max_output_tokens` sin probar contra el modelo real— | **cerrado**: el supervisor eligió `Agente de Cocina Chilena` y el costeo salió completo |
| Las mermas del catálogo, en uso real | *«32,73 unidades brutas, 45% de merma»*, *«1.384,62 g brutos, 35% de merma»* |
| La traza contra el PostgreSQL de producción | `version: d23b99c` —el commit desplegado—, modelo, elegido, resultado |
| **Los tokens** | **`None`**: el proveedor **no** manda `usage_metadata` por este camino |
| **La latencia** | **82.731 ms** |

### 4.1 · Los tokens no van a llegar por esta vía

La traza dice la verdad, y la consecuencia es que **el costo no se puede calcular**: declarar
`PRECIO_POR_MTOKEN_CLP` no serviría de nada mientras los tokens vengan en `None`. Hay que corregir lo
que el manual promete de ese campo, y queda pendiente decidir si se instrumenta de otra forma.

### 4.2 · Y 82 segundos

**Lo primero que midió la traza fue un problema que nadie sabía que existía.** No es una regresión:
**nunca se había medido**. El proxy del chat tiene 120 s de timeout, así que no corta — pero un
usuario ya se fue.

El sospechoso es el **arranque en frío**: `_coordinador()` construye el grafo en la primera consulta
—import diferido, pool de PostgreSQL, checkpointer— y el agente, en su propio servicio, paga lo suyo.
**Está medido una sola vez, y era justo la primera.** La medición que lo separa —tres consultas
seguidas con el servicio caliente— **queda pendiente**, y hasta tenerla no se puede afirmar la causa.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **393 pasan, 10 se saltan** |
| El bucle sin tope no termina | modelo que siempre pide herramienta | `GraphRecursionError` tras 15 vueltas |
| El tope corta exacto | topes de 2 y de 5 | 2 y 5 llamadas, termina solo |
| El agente real lo tiene | nodos del grafo **compilado** | los dos middlewares cableados |
| Quitarlo se nota | borrar el `middleware=[...]` | 2 pruebas fallan |

Evidencias en `evidencias/0056-g11-tope-en-el-agente/`.

## Lo que esto NO hizo

- **No está desplegado.** El tope del agente corre en `recetario-langgraph`, que hay que reiniciar.
- **No midió la latencia en caliente**, así que **no se puede afirmar que los 82 s sean arranque en
  frío**. Es la hipótesis, no el dato.
- **No precalienta el grafo al arrancar el servicio**, que es el arreglo si la hipótesis se confirma.
- **No resuelve los tokens en `None`**: sólo deja dicho que por este camino no van a llegar.
- **No revisó si el agente administrador necesita el mismo tope.** Tiene cinco herramientas y el
  mismo `create_agent`; no lo miré, y son dos afirmaciones distintas.
