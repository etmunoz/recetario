> **Archivo:** `resultados/0055-traza-y-limites.md`
> **Objetivo:** Lo que quedó de los tres medios, y los cinco defectos propios que aparecieron
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1835 · **Última modificación:** 20261202 1835

# 0055 · Resultado · Los tres medios, y lo que encontró una pregunta

**La fase 4 queda completa**: los **seis** tickets ALTA y los tres medios de gobierno. Plan: 15 de 23.

## 1 · DOC-G08 · la traza por decisión

Una fila por consulta en `src/memoria/trazas.py`: modelo, **versión** —el commit desplegado, leído de
`.desplegado`, que es lo que de verdad está corriendo, no la versión de `pyproject.toml`, que cambia
cuando alguien la sube—, agente elegido, ruta, latencia, tokens y resultado. **Los caminos frenados
también se trazan**: una traza que sólo registra lo que funcionó no sirve para investigar.

**No guarda el texto** de la pregunta ni de la respuesta. Eso ya vive en `conversaciones`, con su
plazo y su enmascarado; duplicarlo sería un segundo lugar donde un dato personal se queda, con otro
plazo y otro olvido. Guarda su largo y una **huella con sal por instalación** — y **sin sal devuelve
`sin_sal` en vez de un hash**, porque hashear «hola» o un RUT sin sal se rompe con un diccionario en
segundos: sería la apariencia de minimización, no la minimización.

**Lo que declara no saber**, que es la parte que importa:

| | |
|---|---|
| **tokens** | `NULL` si el proveedor no mandó `usage_metadata`. **NULL es «no se sabe», no cero** |
| **costo** | `NULL` salvo que haya un precio declarado (`PRECIO_POR_MTOKEN_CLP`) |
| **herramientas llamadas** | `no_se`. El coordinador habla por A2A y recibe el texto final |

El resumen informa `sin_tokens` y `sin_latencia` **aparte** en vez de promediar sobre las filas que sí
los tienen: un promedio sobre la mitad, presentado como el promedio, es una cifra falsa.

Las herramientas llamadas **no se registran**, y el PM aceptó cerrar el ticket así (**D6**). La
instrumentación por A2A queda en el roadmap como trabajo propio, no como campo pendiente.

## 2 · DOC-G11 · los límites

Tamaño de la consulta **antes** de tocar la memoria y el modelo; `recursion_limit` en el grafo;
`max_output_tokens` en el modelo. **Se mide en caracteres y está declarado**: contar tokens de verdad
exige el tokenizador del proveedor, y el equivalente que se informa se nombra como estimación.

**Una consulta que pasa el tope se rechaza, no se recorta.** Recortarla cambiaría la pregunta y el
sistema respondería a otra cosa sin decirlo — con alérgenos de por medio, «sin maní» recortado a
«sin» es peor que un error.

## 3 · DOC-G16 · el ritmo

Middleware, no `/consulta`, para que cubra también `/enviar` y `/registrar-correo`. 429 con
`Retry-After`. El middleware de registro **envuelve** al de ritmo para que los frenados se vean en el
monitor, y hay una prueba del orden: invertirlo lo rompe en silencio.

## 4 · Cinco defectos propios, y uno lo encontró una pregunta

### 4.1 · El «límite por origen» era un techo global disfrazado

El gateway escucha sólo en `127.0.0.1` y el chat entra por el BFF, que proxea con urllib: **todos los
usuarios llegan con el mismo origen, por construcción**. Medido con seis usuarios haciendo quince
consultas cada uno —todos bajo su límite de veinte—: **treinta de noventa bloqueadas**, la primera en
la undécima consulta de alguien.

Se conserva como **techo global**, porque protege algo real —la cuota de Gemini, que es dinero— pero
con su nombre y dimensionado por encima de la suma de los usuarios. Las mismas noventa consultas:
**30 bloqueadas → 0**.

**Lo encontró la pregunta del PM, no una prueba.** Mis pruebas medían lo que yo había pensado.

### 4.2 · Los números los había elegido yo

Veinte por usuario, 4.000 caracteres, doce pasos. Para los plazos de retención **pregunté**; para
estos no, y es la misma clase de decisión: un límite que frena a un usuario es decisión de producto.
Confirmados por el PM el 2026-12-02 (**D6**), y el código ya no los llama provisorios.

### 4.3 · El mismo defecto que critiqué, en el campo de al lado

El resumen informaba `sin_tokens` aparte para no promediar sobre la mitad… y mostraba «latencia media
842 ms» sobre dos decisiones de las que **sólo una** tenía latencia. Escribir el principio no lo
aplica.

### 4.4 · Rompí la hermeticidad de la suite

Los contadores de ritmo son estado global del módulo: mis pruebas los agotaban y dejaban en rojo una
prueba de datos personales escrita días antes, con un síntoma —`assert 429 == 200`— que no apuntaba a
la causa. Resuelto en el `conftest`, donde este proyecto garantiza que la hermeticidad sea **por
construcción** y no por que cada prueba se acuerde.

### 4.5 · Y empeoré una etiqueta del monitor

Decía «Rechazados (401)» contando todo lo ≥400. Mientras sólo había 401 era inexacta; al aparecer los
429 **pasó a mentir sobre lo que sumaba**. Ahora son tres tarjetas: sin clave, frenados por ritmo, y
otros.

## 5 · El punto ciego de la retención, que era más grande

Al agregar la tabla `trazas`, la prueba de *«toda tabla tiene plazo decidido»* **siguió en verde**. La
política derivaba sus tablas de **un almacén de siete**: `trazas`, `usuarios`, `pausas`, `config`,
`estado` y las cinco del catálogo estaban fuera del **alcance** del control.

**Un control derivado puede estar correctamente derivado de la fuente equivocada, y eso se ve igual
que estar bien.** Lo que lo cierra es un control sobre el alcance: una prueba que **escanea `src/`
buscando `= Almacen(`** y falla si aparece uno no declarado. *Buscando sólo «Almacen(» el escaneo se
encontraba a sí mismo, porque `retencion.py` nombra la cadena en el comentario que explica el
control: un detector que se dispara con su propia documentación es ruido.*

Las once tablas que faltaban quedaron **todas** en `SIN_PLAZO`, y el patrón es el mismo: **son estado
actual, no histórico**. Purgarlas no libera espacio: borra la clave de Gemini, deja a alguien sin
cuenta, o —la peor— hace que un agente **pausado** se lea como activo. Hay una prueba que falla si un
motivo es demasiado corto para ser uno: *«ídem: el catálogo de recetas»* no pasó.

## 6 · Dos pruebas mías que no medían nada

La de «un rechazo de ritmo no suma golpes» se escribió **dos veces mal** y las dos veces pasaba con el
código roto a propósito: la primera miraba el `Retry-After`, que se calcula desde el golpe más viejo y
no cambia al agregar golpes nuevos; la segunda hacía diez rechazos contra un límite de veinte, así que
ni contándolos alcanzaban a frenar. **Las dos las encontró una mutación, no releerlas.**

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **388 pasan, 10 se saltan** |
| El techo global ya no sorprende | 6 usuarios × 15 consultas, todos bajo su límite | **30 bloqueadas → 0** |
| El techo global igual frena | superar el total | 429 aparece |
| Tokens ausentes como NULL y no 0 | mutar el lector a `return 0, 0` | la prueba falla |
| El orden de los middlewares | invertirlos | el 429 deja de verse en el monitor |
| Los rechazos no suman golpes | reloj controlado + mutación | detectada |
| El tope de pasos alcanza | contra los nodos que el grafo **tiene** | 12 ≥ nodos |
| La traza no guarda el texto | buscar el RUT y el teléfono en la fila | no están |
| Un almacén no declarado | quitarlo de `ALMACENES` | la prueba lo nombra |
| Cifras de los documentos vivos | el `post-commit`, corrido | coinciden |

Evidencias en `evidencias/0055-traza-y-limites/`.

## Lo que esto NO hizo

- **No está desplegado ni verificado en producción.** Nada de los tres medios.
- **`max_output_tokens` no se probó contra el modelo real.** La suite es hermética por diseño, así que
  el tope de salida del supervisor sólo se ejerció contra un coordinador falso. **Si la decisión
  estructurada necesitara más tokens, el ruteo se rompe en producción y la suite no lo ve.** Es el
  riesgo más concreto que deja esta tanda.
- **No probé el 429 en el navegador.** La cadena BFF→gateway devuelve el cuerpo y el JS muestra
  `d.respuesta`, así que *debería* mostrarse como una burbuja — leído, no visto.
- **`TRAZA_SAL` cae a `API_KEY` como respaldo**, lo que acopla un mecanismo de privacidad a una
  credencial: rotar la clave cambia todas las huellas en silencio.
- **El contador de ritmo se reinicia con el servicio.** Un `systemctl restart` libera el límite.
- **No dimensioné el crecimiento de `trazas`** más allá de su plazo de 365 días.
