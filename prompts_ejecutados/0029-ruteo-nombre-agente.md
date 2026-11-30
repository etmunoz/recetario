> **Archivo:** `prompts_ejecutados/0029-ruteo-nombre-agente.md`
> **Objetivo:** Instrucción recibida — el paso del ruteo debe decir qué agente respondió, no dónde
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1456 · **Última modificación:** 20261130 1456

# 0029 · El ruteo nombra al agente

## Instrucción del PM

Mirando el panel «Ruteo del coordinador» tras verificar el despliegue:

> «ahí cuando en el ruteo dice agente_local, sería ideal que dijese el nombre del agente que lo
> satisface.»

## Contexto

El panel ya mostraba arriba **Agente elegido por el supervisor: Agente de Cocina Chilena**, pero el
paso de la traza decía `Agente local`, que describe **dónde** se resolvió la llamada —en el servidor
propio, por oposición a uno remoto— y no **quién** la respondió.

## Alcance

Sólo la presentación. **No se toca el contrato de `ruta`**: de sus valores dependen
`tools/coordinador_web.py` y una prueba de `tests/test_base.py`, y cambiarlos para mejorar un
rótulo sería romper un contrato por una etiqueta.
