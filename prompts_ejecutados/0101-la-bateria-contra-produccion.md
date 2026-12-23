> **Archivo:** `prompts_ejecutados/0101-la-bateria-contra-produccion.md`
> **Objetivo:** Correr la batería propia contra producción, no contra la pila local
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1545 · **Última modificación:** 20261222 1545

# 0101 · La batería contra producción

## Las instrucciones, textuales

> «que variable necesites que llene … me dices y lo hago»

> «dame el código para consultarla en producciòn.»

> «listo, ya dejé la misma en ¡ambas partes!»

> «dale, corre la batería completa contra producción»

## Qué faltaba

El registro 0100 midió **la pila local**, y lo declaró: la clave de la puerta externa de producción no
estaba en este entorno. Eso dejaba sin contestar la única pregunta que el auditor hace de verdad —
**cómo se comporta lo que está publicado**— y dos cifras sin medir: la latencia real y la tasa de
caídas del servicio en producción.

## Lo que se hizo, en orden

1. **Localizar la clave.** No está en `/etc/recetario.env`: vive en el **almacén de config**, que se
   administra desde `/config` sin `sudo`. Se le pasó al PM el código para consultarla —enmascarada y
   en claro— y para **rotarla**, que era lo que correspondía.
2. **Comprobar qué clave había.** Por huella, sin escribir el valor en ningún lado: producción tenía
   **la clave vieja filtrada en el chat** (23 caracteres, `sha256[:8]=eeb018bc`). El PM igualó el
   `.env` local a esa misma, con lo que la batería pasó a poder medir producción. **La rotación quedó
   pendiente y se dijo como tal**: son dos problemas distintos y cerrar uno no cierra el otro.
3. **Agregar un resguardo que faltaba** antes de lanzar: si el servicio deja de responder, la batería
   **se detiene**. Es exactamente el defecto A1 que le señalamos al auditor —seguir corriendo contra
   un agente caído y puntuar sus mensajes de error como respuestas— y repetirlo en la herramienta que
   lo denuncia habría sido ridículo.
4. **Correr 200 × 5 = 1.000 llamadas** por la puerta externa publicada.
5. **Medir la latencia en serie**, sin concurrencia, porque la propia batería mete cola y sin esa
   segunda medición el dato de `PERF-001` no se puede afirmar en ninguna dirección.
