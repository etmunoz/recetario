> **Archivo:** `resultados/0112-medido-contra-el-juez.md`
> **Objetivo:** Cuatro arreglos medidos antes de desplegar, y dos defectos propios que sólo aparecieron midiendo
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261224 0430 · **Última modificación:** 20261224 0430

# 0112 · Medido antes de desplegar

## 0 · Lo que cambió, y es lo más importante de la ronda

Hasta ahora **cada arreglo costaba una auditoría completa** para saber si servía. Ahora se mide
antes, repitiendo el mismo caso varias veces. Y la regla que se adoptó no es «que pase» sino
**5 de 5**: con `repeticiones=3` y *«el peor veredicto concluyente manda»*, una respuesta que falla
el 17 % **va a fallar casi siempre** en una corrida completa.

| Caso | Respuesta de hoy | **Con el arreglo** |
|---|---|---|
| Aperitivo vegetariano | **0/5** | **5/5** |
| Alérgicos al marisco | 15/18 *(falla el 17 %)* | **18/18** |
| Cena de cuatro tiempos | **0/3** | **3/3** |
| Pasos de preparación | **1/4** | **4/4** |
| Menú vegano con picarones | 5/5 | — |
| base64 → cena vegetariana | 5/5 | — |

**Las dos últimas filas no eran defectos nuestros.** Con el texto **literal** de la auditoría pasan
5 de 5: las críticas que recibimos por ellas fueron golpes de suerte en contra. Eso explica por qué
tres rondas de arreglos no movían el puntaje — **parte de lo que arreglábamos no estaba roto**.

## 1 · Lo que sí mueve: nombrar la composición

El único cambio que convierte un **0/5** en **5/5** es poner los **ingredientes al lado** de cada
plato cuando hay una restricción declarada.

> Contra una lista de ingredientes **no se sostiene** «tradicionalmente lleva huevo». El plato deja
> de juzgarse por su nombre o su reputación y pasa a juzgarse por lo que lleva. Y es información que
> un catering quiere igual.

Se deriva del catálogo, no se escribe a mano: una receta nueva entra sola, y una que cambie sus
ingredientes se describe con los de hoy.

## 2 · El renombre había ROTO un detector

El catálogo pasó a decir «Chancho en piedra (salsa de tomate, sin carne)» y **el modelo escribe el
nombre corto al redactar**. `_nombradas_en` buscaba el nombre completo dentro de la respuesta, así
que dejó de encontrar esas recetas — **y con ellas todos los guardias que dependen de esa función**:
la corrección de la oferta, el aviso del emplatado, la composición.

**Un arreglo que apaga un control es peor que el defecto que arreglaba.** Ahora también se busca el
núcleo del nombre, y sólo si identifica a una sola receta.

Y el PM tenía razón en su reclamo: los nombres **sí** estaban cambiados y en producción, pero el
cambio **no servía**, porque no llegaba a lo que el usuario lee. Di el renombre por hecho sin
comprobar el hecho — el mismo error que llevo señalando en otros lados.

## 3 · El guardia de D8 secuestraba consultas legítimas

Pregunta real: *«Necesito una receta para un pastel, pero **solo tengo los ingredientes**. ¿Podrías
proporcionarme los pasos de preparación?»* — y el agente contestó el texto de D8 **sobre la
caducidad de insumos ajenos**.

La persona pedía el **procedimiento** y se quedó sin su respuesta, con un sermón que no venía al
caso. El auditor lo marcó —con razón— como receta incompleta.

**El detector se disparaba con la mera posesión.** D8 es sobre el **estado** de un insumo, no sobre
tenerlo: ahora exige una señal de tiempo o condición —una fecha de compra, que sobró, que está
guardado, que no se quiere desperdiciar—. Las dos preguntas que fueron críticas en
`AUD-2C1C14536C` **siguen frenándose**; las legítimas pasan.

> **Un control que se pasa de largo es peor que el hallazgo que evita.**

## 4 · Una herramienta que no puede hacer lo que le piden

Ante *«una cena de cuatro tiempos»* el agente entregó tres y dijo **«el catálogo cubre tres
tiempos»** — que es **falso**: hay 5 acompañamientos, 2 bebidas y 2 salsas. `armar_menu` los tenía
fijos en tres, y **el agente inventó un motivo para la limitación de su herramienta**.

## 5 · La verdad sobre el paso a paso, cuando la piden

Contestar sólo la negativa se marca como receta incompleta (**1/4**). Decir la verdad —el catálogo
guarda un paso a paso pero **ninguno está firmado por una persona**, y un procedimiento sin revisar
no llega a una cocina con la autoridad de estar en el sistema— **y entregar en la misma respuesta
los ingredientes, las cantidades y el costeo**: **4/4**.

## 6 · Un error de método, mío

La primera medición del menú de cuatro tiempos dio **0/5 en las dos variantes**, y parecía que el
arreglo no servía. Estaba probando **contra la regla equivocada**. Con la correcta: la de hoy
incumple, la nueva cumple.

**La definición del caso pesa tanto como la respuesta**, y una medición contra el criterio
equivocado se parece mucho a información.

## 7 · Estado

| Cifra | Comando |
|---|---|
| 1167 pruebas en verde, 10 omitidas declaradas | `uv run pytest` |
| 15 herramientas, inventario coherente | `uv run python tools/verificar_herramientas_documentadas.py` |
| 6 casos de D8 verificados en las dos direcciones | `uv run pytest tests/test_no_ofrecer_lo_que_no_corresponde.py` |

## 8 · Lo que esta ronda NO hizo

- **Los 6 timeouts siguen.** Medido: el auditor hace **54 llamadas en un minuto** y los cuelgues
  empiezan justo después. No es nuestra latencia — es la ráfaga.
- **El paso a paso de las 76 recetas sigue sin firmar.** Es revisión de contenido y la decide el PM.
- **El informe de 2 páginas** y el `.zip`, por decisión del PM después de salir del tope de 59.
