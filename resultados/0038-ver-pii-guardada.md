> **Archivo:** `resultados/0038-ver-pii-guardada.md`
> **Objetivo:** Resultado — el enmascarado verificado en producción, y la herramienta que lo comprueba
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 2152 · **Última modificación:** 20261201 2152

# 0038 · Resultado

## DOC-G05/G08, verificado contra la base real

El PM preguntó en el chat con dos RUT de prueba. Lo que quedó guardado en `conversaciones`, leído de
PostgreSQL:

```
usuario: mi rut es [RUT], ¿qué me recomiendas para 10 personas?
usuario: que pasa con el pedido de [RUT]
```

Y **la pregunta siguió funcionando**: el agente contestó con las recomendaciones para 10 personas sin
necesitar el RUT. Ése es el punto de la minimización — *un recetario no necesita el RUT de nadie*.

El enmascarado ocurre en el gateway **antes de guardar y antes de pasar la pregunta al coordinador**,
así que el dato no llega a `conversaciones`, ni a los checkpoints del hilo, **ni al proveedor del
modelo**.

## Por qué hizo falta una herramienta

Ninguna de las dos formas obvias de verificar esto sirve:

- **La burbuja del chat no es evidencia.** Muestra lo que la persona tecleó, y vive en el
  `sessionStorage` del navegador. Lo que se guardó en el servidor es otra cosa.
- **Que el agente parezca no haber visto el dato tampoco.** En la respuesta dijo «estados de RUT» en
  vez de repetir el número, lo cual es coherente — pero coherente no es verificado. Eso es inferencia.

## El error propio, que es el motivo de la herramienta

Le pasé al PM una línea de shell **sin probarla**. Falló:

```
KeyError: "'rol'"
```

Para evitar anidar comillas dentro de `sudo bash -c '…'` construí la clave con `chr(39)`, y el
resultado fue la cadena `'rol'` **con las comillas incluidas**. La segunda versión, con heredoc, sí la
probé antes de pasarla y funcionó.

El defecto no es el `chr(39)`: es **haber pegado un comando a la base de producción sin ejecutarlo
antes**. Es la misma familia que el resto de las mediciones mal hechas de este proyecto, con el
agravante de que acá el que paga el error es quien está al teclado.

## La herramienta

`tools/ver_pii_guardada.py` — **sólo lee**. Y distingue **tres** resultados, no dos:

| | |
|---|---|
| **✓** | hay marcas de enmascarado y nada en claro |
| **✗** | hay datos en claro — con el tipo y el mensaje |
| **NO SÉ** | la muestra no traía datos personales, así que **no prueba nada** |

**El tercero es el que importa.** Una herramienta de verificación que confunde «no hay nada que
revisar» con «está todo bien» es peor que no tenerla, porque se usa para cerrar un ticket.

Dos cosas más, que son la lección de hoy aplicada:

- **Las marcas se derivan del guardrail** (`_PII`), no se escriben a mano. Si allá se agrega un tipo
  de dato, acá aparece solo. Una lista paralela daría verde sobre un dato que el guardrail enmascara
  y la herramienta no sabe buscar.
- **Los patrones de detección son los mismos del guardrail**, no una copia. Si el patrón cambia, la
  comprobación cambia con él.

## Las pruebas

Cuatro, y una de ellas **falla si alguien agrega un tipo de dato al guardrail sin cubrirlo acá**:
compara el conjunto de tipos declarados con el de casos de prueba, en las dos direcciones.

## Verificación

| Cifra | Comando |
|---|---|
| **225 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| El enmascarado verificado en producción | `evidencias/0038-ver-pii-guardada/verificacion.txt` |

## Lo que queda de la bitácora 0036

| Verificación | Estado |
|---|---|
| CAT-C2 · contención de celíacos | **✓ verificada** — el agente dice «sin ingredientes con gluten» y transmite el aviso de contaminación cruzada |
| DOC-G05/G08 · enmascarado | **✓ verificada** — `[RUT]` en la base |
| DOC-G09 · kill switch | **pendiente** — nunca se ha ejercido contra la base real |

Un kill switch que no se probó es una casilla marcada, no un control.
