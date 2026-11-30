> **Archivo:** `resultados/0031-sesion-expirada.md`
> **Objetivo:** Resultado — un 401 avisa, cierra la sesión y lleva al login en vez de quedar como mensaje muerto
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1522 · **Última modificación:** 20261130 1522

# 0031 · Resultado

## El defecto

El `fetch` a `api/consulta` **no miraba el código de estado**. Con un 401 tomaba el cuerpo
—`{"error":"no autenticado"}`— y lo pintaba con `d.respuesta||d.detail||d.error`, de modo que
**«no autenticado» aparecía como una burbuja del bot**, igual que una respuesta del agente.

Tres consecuencias, de menor a mayor:

1. El usuario queda mirando un mensaje que **no explica nada ni dice qué hacer**.
2. Se guardaba en el historial de `sessionStorage`, así que **reaparecía al volver**, como si el
   agente lo hubiera dicho alguna vez.
3. La **cookie inválida seguía puesta**: la visita siguiente repetía el problema.

Aparece siempre que se reinician los servicios, porque **las sesiones viven en memoria**. O sea: cada
despliegue deja a todos los usuarios conectados en este estado.

## El arreglo

```js
if(r.status===401){sesionExpirada();return;}
```

Y `sesionExpirada()`:

- avisa con **«🔒 Tu sesión expiró. Te llevo al inicio de sesión…»**,
- **no guarda el aviso en el historial** —no es una respuesta del agente, y revivirla al volver
  confunde—,
- y a los 2,5 s va a **`/logout`, no a `/login`**.

**La diferencia entre `/logout` y `/login` es el punto del cambio.** `/login` dejaría la cookie
inválida puesta, que es lo que repite el problema; `/logout` limpia la cookie **y** la sesión del
servidor, registra el evento, y aterriza en `/login`. Ir directo al login parece lo obvio y es lo
incorrecto.

**Una guarda, `__yendoAlLogin`, evita el redirect múltiple**: el `finally` del envío reactiva el botón
y devuelve el foco, así que el usuario puede alcanzar a mandar otra pregunta en esos 2,5 s — y cada
una traería su propio 401. Verificado con tres llamadas seguidas: una burbuja, una redirección.

Lo mismo se aplicó al envío de correo, que con la sesión caída decía «❌ error» a secas.

## Lo que se comprobó antes de escribir, en vez de suponerlo

El historial del chat se guarda en `sessionStorage` con la clave `t2_hist_<usuario>_<thread>`. **Está
namespaceado por usuario**, así que no hay filtración del historial de una persona a la siguiente que
entre en el mismo navegador. Se revisó porque el cambio toca el cierre de sesión; la sospecha no se
confirmó, y eso también vale anotarlo.

## En la misma verificación: los dos arreglos anteriores, confirmados

| Qué | Resultado |
|---|---|
| **El agente ya no se niega** (bitácora 0030) | *«No, el mote con huesillo no es sin gluten… el ingrediente principal del mote es el mote de trigo»*, y **surfaceó solo** la nota de `ficha_proveedor` del huesillo |
| **El ruteo nombra al agente** (bitácora 0029) | el paso dice **Agente de Cocina Chilena**, con `agente_local` abajo |

El primero importa especialmente: era el arreglo del que dije que **no podía verificar por ejecución**
porque la suite no prueba prompts. Lo verificó el PM en producción, y funcionó.

## Verificación

| Cifra | Comando |
|---|---|
| **183 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| JS sin errores de sintaxis + la guarda del redirect | `evidencias/0031-sesion-expirada/comprobaciones.txt` |

## Lo que queda

El comportamiento del redirect **no lo cubre ninguna prueba automática**: vive en el JavaScript del
canal y depende de `location`. Se verificó con `node` simulando la lógica, que es menos que probarlo
en un navegador. Queda cubierto por la propuesta del roadmap de comprobar el JS en línea, que hoy sólo
alcanza a la sintaxis.
