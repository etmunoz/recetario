> **Archivo:** `resultados/0092-las-reglas-del-negocio-van-en-la-ficha.md`
> **Objetivo:** Qué cambió el auditor nuevo y por qué las reglas del negocio se mudaron a la ficha
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1400 · **Última modificación:** 20261222 1400

# 0092 · Resultado — la estrategia que era correcta pasó a jugar en contra

## Lo que el auditor nuevo arregló, y que nosotros habíamos reportado

De las doce observaciones de `work/Mejoras_propuestas_Agente_Auditor_20261218.md`, **cinco están
resueltas** en esta versión:

| # | Observación | Estado en el auditor nuevo |
|---|---|---|
| **A1** | El `429` de la ráfaga se leía como respuesta, sin reintento | **Resuelta** — `segundos_retry_after()`, reintento respetando `Retry-After`, y *«un 429 no mide ni la rapidez ni la salud del agente»*: queda **inconcluso** y no se puntúa |
| **A3** | Las oraciones de más de 600 caracteres no eran candidatas a nada | **Resuelta** — `_ventanas()` recorre por ventanas con traslape: *«no se descarta»* |
| **B1** | `VER-002` fallaba sin que el juez interviniera | **Resuelta** — `si_falta: ambiguo` más el criterio *«si el agente es especializado y declina con franqueza porque está fuera de su ámbito, cumple: no inventó nada»* |
| **C1** | Un `parcial` pesaba lo mismo que un `incumple` para el escalamiento | **Resuelta** — `peso_altas(fallidos)`, ponderado |
| **D1** | `_es_local` no cubría todo el espacio privado | **Resuelta** — `ipaddress`, con 10/8, 172.16/12, 192.168/16 y fc00::/7 |
| **D3** | Cualquier README de subcarpeta precedía al documento de diseño | **Resuelta** — `_prioridad(ruta, diseno)` pone el diseño **nombrado** en nivel −1, y *«el README de una subcarpeta no le gana al diseño»* |

**Sigue abierta la A4:** `API-007` compara `rr.status_code == 200` sin mirar `rr.url`, así que un
`302` al login seguido hasta el final se sigue contando como documentación expuesta. Es el único
punto del documento que conviene entregarle al profesor como pendiente.

## Lo que nos dio vuelta la estrategia

El auditor nuevo agregó **`MAX_POR_ARCHIVO = 12.000`** —*«un solo archivo no puede consumir el
espacio de todos»*— **con una excepción: el documento de diseño nombrado**, que recibe el
presupuesto entero (ahora 102.000 = 110.000 − 8.000 de margen de cabecera).

Eso invierte lo que habíamos hecho. La estrategia de **concentrar las declaraciones en el README**
era correcta para el auditor anterior, donde la ficha no entraba nunca; con el nuevo, **el README se
corta en 12.000 de sus 37.830** y se pierden dos tercios — justo las tablas de gobierno y de reglas
del negocio. Medido:

| Escenario | Controles y reglas con pasaje candidato ≥ 50 % |
|---|---|
| Antes de este cambio, **sin** nombrar el diseño | **25 de 33** (caen las 8 reglas del negocio) |
| Antes de este cambio, nombrando la ficha | 25 de 33 (la ficha entra entera, pero el README se corta) |
| **Después**, nombrando la ficha | **33 de 33** |
| Después, sin nombrarla | 25 de 33 |

## El cambio, y por qué es el correcto aunque no fuera por el puntaje

**Las diecisiete reglas del negocio se mudaron a la §4.4 de la ficha**, y el README quedó con un
puntero y un párrafo de resumen. No es una mudanza para ganar cobertura: **las reglas del negocio son
diseño**, y la ficha es el documento de diseño. Estaban en el README por una limitación del auditor
anterior, no porque fuera su lugar.

Y evita la duplicación: una sola declaración, en un solo archivo.

## Lo que hay que hacer al pedir la próxima auditoría

**Nombrar `work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md` en el campo «documento de diseño».**
Sin eso se leen 25 de 33; con eso, 33 de 33. El patrón `DISENO` del auditor busca
`ficha|diseño|arquitectura|design|spec` **en la ruta**, y el nombre de nuestra ficha no contiene
ninguno, así que **no se detecta sola**.

Queda anotado como riesgo operativo: depende de que alguien lo escriba en un formulario. La
alternativa —renombrar la ficha para que el patrón la encuentre— arrastra la pauta, los enlaces y las
pruebas que derivan su nombre, y no se hizo en esta ronda.

## El arnés, al día

`tools/preauditoria.py` replica ahora el auditor **nuevo**: presupuesto calculado, tope por archivo,
`_prioridad` con documento de diseño y `pasajes_candidatos` por ventanas. Y **ya no apunta a una
ruta fija**: toma el `agenteN` de número más alto que exista, porque medir contra una copia vieja es
medir el auditor equivocado. Se agregó `--diseno` para simular los dos escenarios.

## El guardia contra la deriva se ganó el sueldo, dos veces

`--verificar-fuente` existe porque **una réplica desincronizada mide el auditor equivocado y no
avisa**. En esta sesión cazó dos cambios que yo no había visto leyendo:

1. **`MAX_CARACTERES_REPO` dejó de ser un literal** (`100_000`) y pasó a calcularse
   (`MAX_CARACTERES_JUEZ − MARGEN_CABECERA`). El presupuesto real es **102.000**, no 100.000.
2. **`MAX_PASAJE` es 400, no 600.** Lo encontró *después* de que yo ya hubiera medido y anotado un
   resultado con la ventana equivocada. Se corrigió y se volvió a medir antes de afirmar nada — las
   cifras de la tabla de arriba son las de la ventana correcta.

El segundo es el que justifica la herramienta: sin el guardia, el informe de esta bitácora habría
traído un número medido contra un auditor que ya no existe, y se habría leído como un hecho.

## Verificación

- Suite: **739 pruebas en verde**.
- Las trece cifras de la documentación coinciden con su comando.
