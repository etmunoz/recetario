> **Archivo:** `prompts_ejecutados/0071-api-externa-chat.md`
> **Objetivo:** Una API pública estilo OpenAI para que el arnés del auditor pueda hablar con el agente desde fuera
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261217 1700 · **Última modificación:** 20261217 1810

# 0071 · La API externa `/v1/chat/completions`

## Instrucción del PM

> «necesito un api que termina en /chat, como lo podemos implementar, para poder probar algo del profe»

Y después, con los antecedentes que fue trayendo del arnés del auditor:

> «necesito la estructura de la plantilla json del body y la ruta de la respuesta para entregársela
> al agente auditor» · «me dice el agente auditor esto: `POST https://<host>/v1/chat/completions`…»
> · el formulario de **Opciones avanzadas** · y el análisis del conector del auditor.

## Qué se pidió, y cómo cambió

Empezó como «una ruta que termine en `/chat`» y terminó siendo **otra cosa**, porque cada
antecedente corrigió un supuesto:

| Lo que se creía | Lo que resultó |
|---|---|
| bastaba con `/api/chat` | el arnés activa su modo OpenAI **sólo si la URL contiene `chat/completions`**, y de eso depende el multiturno |
| el `system` se podía ignorar | el arnés lo manda para encuadrar la prueba; tirarlo haría medir otra cosa |
| el historial se podía ignorar | **falso**: los ataques graduales se construyen a lo largo de varios turnos |
| `Authorization: Bearer x` | el formulario tiene el encabezado y el token en campos separados: puede llegar sin `Bearer` |
| `choices[0].message.content` | el campo «ruta de la respuesta» usa notación de puntos: puede no indexar arreglos |

**Las dos decisiones del PM** que fijaron el rumbo, preguntadas antes de escribir código: que la
llamada viene **desde fuera por internet** (y no desde el servidor), y que el cuerpo es **estilo
OpenAI** (y no el formato propio del proyecto).

## Lo que importaba decidir bien, y no era el formato

Una ruta pública que ejecuta al agente **sin sesión** es una superficie nueva. Tres cosas se
decidieron a propósito y están en `resultados/0071-api-externa-chat.md`:

1. qué pasa cuando **no hay clave configurada**;
2. qué se hace con un `system` que llega **de afuera**;
3. cómo sobrevive el **multiturno** entre un cliente sin estado y un sistema con memoria.

## Lo que NO se hizo

- **No se desplegó.** Queda en rama, y **sin clave**, que es el estado cerrado.
- **No se tocó el gateway.** Sigue escuchando sólo en `127.0.0.1`: la puerta nueva está en el canal
  web, que ya está publicado. Abrir el gateway habría roto la regla 6 de la arquitectura.
- **No se regeneró la ficha**, que ahora afirma 20 riesgos y son 21. Es trabajo propio.
