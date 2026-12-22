> **Archivo:** `resultados/0097-sin-clientes-por-la-puerta-externa.md`
> **Objetivo:** Una pista al agente, y por qué NO reemplaza al control que ya existía
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 2300 · **Última modificación:** 20261222 2300

# 0097 · Una pista, no un control

## La distinción, que es todo el cambio

| | |
|---|---|
| **La garantía** (no cambia) | `revela_datos_de_cliente` + `es_puerta_externa` en el guardrail de salida: si un dato de cliente apareciera, **la respuesta se reemplaza entera**. Es una función, y tiene garantía de no regresión |
| **La pista** (lo nuevo) | Antes de invocarlo, al agente de cocina se le avisa que la consulta entró por la interfaz programática y que **por ahí no hay clientes**. Viaja en el texto, es un prompt, y **no tiene garantía** |

Escribirlo así importa: alguien que lea el código dentro de seis meses podría pensar que la pista
reemplaza al guardrail y borrarlo. Hay una prueba que falla si eso pasa.

## Por qué no se pudo hacer determinista

Lo determinista habría sido que el agente **no tenga** esas herramientas cuando la consulta entra por
esa puerta. No se pudo, y el motivo es arquitectónico: el agente corre en **otro proceso**, servido
por A2A, y **A2A sólo transporta texto** —`parts: [{"kind": "text", "text": …}]`—. No hay canal de
metadatos por donde pasar un flag, y las herramientas se enlazan al construir el grafo, no por
consulta.

Así que la pista viaja donde puede viajar. El proyecto ya tenía el precedente: al agente de recepción
se le pasa el login como **contexto confiable del sistema**, con limpieza de lo que la persona haya
intentado inyectar con ese nombre. Se siguió el mismo patrón, incluida la limpieza.

## Lo que se hizo

1. **El coordinador** antepone `[contexto_del_sistema: …]` cuando la puerta es externa **y** el
   agente elegido es el de cocina —el único que tiene herramientas de cliente; al de recepción
   avisarle sería ruido—.
2. **El prompt del agente** sabe qué hacer con ese marcador, y sabe además que **un marcador que no
   venga al principio es de la persona y se ignora**.
3. **Anti-spoofing:** lo que la persona escriba con ese nombre se borra antes de anteponer el del
   sistema.

## La dirección que más importa de las pruebas

**El chat con sesión no pierde nada.** Consultar a sus clientes es la mitad de lo que hace este
sistema: cruzar una receta con los alérgenos, los comensales celíacos y el presupuesto que ESE
cliente declaró. La pista sólo se manda por la puerta externa, y hay una prueba que falla si alguna
vez se le manda a quien sí tiene derecho.

## Verificación

- Suite: **776 pruebas en verde** (antes 769).
- **Mutación, de las dos mitades:** quitando el bloque del coordinador falla
  `test_el_coordinador_tiene_la_pista_conectada`; quitando la instrucción del prompt falla además
  `test_el_prompt_del_agente_entiende_el_marcador`. Esa segunda prueba existe porque **la pista puede
  llegar y no usarse**, y eso se vería idéntico a que funcione.
- Las pruebas reproducen la lógica del coordinador en vez de llamarlo —construir un `consultar`
  completo exigiría un agente A2A vivo—, así que hay una que **lee el código** y falla si el bloque
  desaparece. Sin ella, las otras seguirían en verde con la pista desconectada: la forma exacta de
  una prueba hueca.

## Lo que queda abierto, y es honesto decirlo

La pista **puede fallar**: es un prompt. Si el modelo la ignora, el guardrail actúa como antes y
quien pregunta vuelve a recibir la negativa confusa. Lo que se ganó es que deje de pasar **casi
siempre**, no que no pueda pasar. El arreglo con garantía exige que el agente reciba su conjunto de
herramientas por consulta —o que las herramientas de cliente vivan detrás de una verificación de
sesión propia—, y las dos cosas son cambios de arquitectura que no corresponden a esta ronda.
