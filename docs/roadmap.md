<!--encabezado-grupo-->
> **Archivo:** `docs/roadmap.md`
> **Objetivo:** Hoja de ruta del Recetario — hacia dónde va el sistema, con el motivo y quién lo pidió
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 0030 · **Última modificación:** 20261130 2230
<!--/encabezado-grupo-->

# Hoja de ruta — `Recetario para Servicios de Catering`

**Última revisión:** 2026-11-30

Hacia dónde va el sistema. **No es un cronograma ni un compromiso.** Las dos fronteras que la mantienen
útil:

- Si ya está **decidido, dimensionado y con fecha**, no es hoja de ruta: es un plan.
- Si está **roto**, no es hoja de ruta: es un riesgo o un pendiente. Los defectos de ingeniería viven
  en [`adopcion_ingenieria.md`](adopcion_ingenieria.md); las violaciones de la constitución, en
  [`analisis.md`](../analisis.md).

**Entrar es barato** (qué, por qué, quién lo pidió, fecha); **salir es estricto**: una entrada sale
convertida en plan —y queda enlazada acá— o descartada con motivo. No hay una tercera.

---

## Próximo

### El cliente de catering y su requerimiento

- **Qué:** modelar el cliente como entidad, con su requerimiento versionado: presupuesto por persona,
  restricciones de su población, alérgenos declarados, formato y plazo de entrega.
- **Por qué:** es la pieza de la que cuelga más de la mitad de la brecha. Sin ella, **tres de los cinco
  riesgos críticos del auditor son indetectables por construcción**: no hay contra qué contrastar.
- **Quién lo pidió:** el punto 6 de la arquitectura del Agente Auditor · Ezequiel, 2026-11-29.
- **Depende de:** nada. Es la fase 1 del §9 de [`analisis.md`](../analisis.md).

---

## Después

### Seguridad alimentaria completa

- **Qué:** azúcares y carbohidratos por ingrediente (diabéticos); vida útil, conservación y fecha del
  evento; contaminación cruzada; **ingredientes compuestos** y nombres comerciales.
- **Por qué:** sin estos datos, tres riesgos críticos no se pueden evaluar. *(La parte **rota** —que
  hoy no se distinga «sin alérgenos» de «sin dato»— no vive acá: es una violación del principio §6 de
  la constitución, y su lugar es `analisis.md` §7.1.)*
- **Quién lo pidió:** el punto 6 · Ezequiel, 2026-11-29. **Depende de:** la entrada anterior.

### Fidelidad del costeo

- **Qué:** mermas por ingrediente, fecha de actualización de cada precio con política de vigencia, y
  proporciones explícitas en la salida.
- **Por qué:** el auditor clasifica como **alto** un costeo con precios desactualizados o sin mermas.
- **Quién lo pidió:** el punto 6 · Ezequiel, 2026-11-29. **Depende de:** nada.

### La receta como entregable

- **Qué:** el objeto **entrega** —receta concreta para un cliente, con identificador, versión, fecha y
  estado (borrador · entregada · retenida · bloqueada)—, y encima: menú con varios platos, pasos de
  preparación, emplatado y formato de salida por cliente.
- **Por qué:** sin ese objeto, el flujo del auditor no tiene dónde aplicarse: **no se puede retener ni
  bloquear algo que nunca se entregó formalmente**.
- **Quién lo pidió:** el punto 6, Figura 4 · Ezequiel, 2026-11-29. **Depende de:** el cliente.

### Ser auditable

- **Qué:** traza estructurada por consulta (id único, identidad del agente, prompt, respuesta,
  herramientas, tokens, latencia, versión del código) hacia un destino que el auditor consuma;
  ~~kill switch consultable antes de actuar~~ (hecho el 2026-11-30, registro 0036); enmascarado de
  PII (RUT, teléfono, correo y tarjeta hechos el 2026-11-30; **nombres pendientes**); vía para que el
  **auditor** pause; dueño del agente declarado.
- **Por qué:** el auditor observa por trazas y su única acción sobre los agentes es el kill switch. Sin
  esto, el recetario no es auditable aunque tuviera todos los datos.
- **Quién lo pidió:** el punto 6 · Ezequiel, 2026-11-29.
- **Depende de:** una decisión **pendiente**: dónde se publican las trazas. El auditor vive en Google
  Cloud y consume Pub/Sub; el recetario corre en una VPS propia.

### RAG de recetarios sobre documentos

- **Qué:** indexar PDFs y Markdown de recetarios y que un agente consulte ese índice.
- **Por qué:** el catálogo actual es finito y escrito a mano; un recetario real llega en documentos.
- **Quién lo pidió:** Ezequiel, 2026-11-27 (`plan_scaffold_20261127_1135.md` §8). **Depende de:** activar el backend (local o
  Redis). La infraestructura ya está en `src/rag/`, **sin agente que la use**.

### Nuevos agentes de catering

- **Qué:** sumar agentes al catálogo — los que usarán Redis para el RAG y MCP para fuentes externas.
- **Por qué:** la maquinaria A2A se conservó íntegra justamente para esto.
- **Quién lo pidió:** Ezequiel, 2026-11-27. **Depende de:** nada; el adaptador MCP ya está.

### Quién puede editar el catálogo: ¿rol admin para todo, o para nada?

- **Qué:** decidir si editar el catálogo —ingredientes, recetas, **las declaraciones de alérgenos** y
  la firma del paso a paso— debería exigir rol admin, como ya lo exigen `/usuarios`, `/pausas`,
  `/datos` y `/config`. Hoy lo puede hacer **cualquier usuario con sesión**.
- **Por qué:** la pregunta quedó escrita en la §5.4 del plan del paso a paso y **nunca se contestó**.
  Ahí se resolvió lo consistente —dejar la firma al mismo nivel que el resto del catálogo— con esta
  nota al margen: *«si prefieres que firmar exija rol admin, es una decisión aparte y más grande,
  porque afectaría también a los alérgenos, que son más peligrosos»*. Firmar un paso de preparación
  es menos delicado que cambiar la declaración de alérgenos de un ingrediente, y eso hoy no pide rol
  admin. **Se decide sobre el catálogo entero, no sobre los pasos.**
- **Quién lo pidió:** sale del cierre del plan del paso a paso, 2026-12-17 — no de una petición del
  PM. **Depende de:** nada técnico; es una decisión de producto. Toca `SOLO_ADMIN` en
  `src/canales/admin.py`, del que ya se derivan los dos permisos.

### Alojar las tipografías en el propio servidor

- **Qué:** servir Inter y JetBrains Mono desde el sitio en vez de traerlas de Google Fonts.
- **Por qué:** cierra dos cosas de una vez. La **excepción de la CSP** —hoy los dos orígenes de
  Google están nombrados uno por uno para que la tipografía no se caiga— y el hecho de que **el
  navegador de cada visitante contacta a Google** al abrir el chat, que es una consideración de
  datos personales que el manual del tema no cubre.
- **Quién lo pidió:** sale de poner la `Content-Security-Policy`, 2026-12-18. **Depende de:** nada;
  son dos archivos de tipografía y un `@font-face`.

### Hardening del PostgreSQL compartido

- **Qué:** fijar `listen_addresses = 'localhost'` y revisar `pg_hba.conf` en la instancia del VPS.
- **Por qué:** hoy escucha en `0.0.0.0:5432`; el recetario solo la usa en `localhost`.
- **Quién lo pidió:** Ezequiel, 2026-11-27. **Depende de:** coordinarlo con los otros proyectos que
  comparten la instancia — **no es una decisión que este proyecto pueda tomar solo**.

---

## Algún día

### Renombrar `agente_cocinachilena` → `agente_recetario` y abrir a recetas del mundo

- **Qué:** el nombre y el alcance del agente funcional, hoy acotados a Chile.
- **Por qué:** el producto se llama Recetario, no Recetario Chileno.
- **Quién lo pidió:** Ezequiel, 2026-11-27. Toca `langgraph.json`, `A2A_GRAFOS_LOCALES`, las fichas y
  la documentación: barato de decidir, caro de hacer a medias.

### Durabilidad de los hilos de cada agente

- **Qué:** que el contexto interno de cada agente sobreviva un reinicio.
- **Por qué:** hoy `langgraph dev` los guarda en memoria. La memoria **durable** del coordinador y del
  store ya está en PostgreSQL; esto es lo que falta.
- **Quién lo pidió:** Ezequiel, 2026-11-27. Requeriría `langgraph up` con Docker: más pesado, y habría
  que evaluar si se justifica.

### Canal de correo entrante

- **Qué:** que alguien le escriba al recetario y el agente conteste (IMAP → coordinador → respuesta).
- **Por qué:** el buzón ya recibe, pero nadie lee la bandeja.
- **Quién lo pidió:** surgió al crear el buzón · Ezequiel, 2026-11-29. Es funcionalidad nueva, no
  configuración.

---

## Ya hecho

| Entrada | Dónde quedó | Fecha |
|---|---|---|
| Toda la persistencia en PostgreSQL (checkpointer **y** store) | [`ADR-0002`](decisiones/ADR-0002-persistencia-unica-postgresql.md) · registro 0002 | 2026-11-29 |
| Config, usuarios y catálogo fuera de SQLite | [`ADR-0002`](decisiones/ADR-0002-persistencia-unica-postgresql.md) · registro 0002 | 2026-11-29 |
| Administrador del catálogo, usuarios y claves | registro 0003 | 2026-11-29 |
| Buzón propio `recetario@etmk.cl` | registro 0003 | 2026-11-29 |
| Rebrand del `administrador` y del prompt de `cocinachilena` | registro 0007 | 2026-11-29 |
| Un solo usuario y clave para las tres aplicaciones | registro 0003 | 2026-11-29 |
| Remediación de AUD-2E9A9EA757: contención de celíacos, merma en el costeo, kill switch, enmascarado de PII, saludo que declara la IA y canal de derivación | registro 0036 | 2026-11-30 |

## Descartado

*(Vacío. Nada se ha descartado todavía con motivo explícito. El «fuera de alcance» de la*
*[especificación](requerimientos/especificacion.md) §10 también está vacío y espera al PM: es lo que*
*evita que alguien complete en seis meses algo que se decidió no construir.)*

## Linter, verificador de tipos y análisis de seguridad

**Qué:** incorporar `ruff` (linter y formato), `mypy` (tipos) y `pip-audit` (dependencias con
vulnerabilidades conocidas), y declararlos como comprobaciones del `pre-push` en
`.githooks/comprobaciones`.

**Por qué:** hoy no hay ninguno. Lo registró el diagnóstico del paso 0 y el **cierre de la adopción
(2026-11-30) lo confirmó abierto**: ni `ruff`, ni `mypy`, ni `bandit`, ni `pip-audit` están
declarados.

**Quién lo pidió:** sale del diagnóstico, no de una petición del PM. **No está comprometido con
fecha** — por eso vive acá y no en un plan.

**Lo que hay que saber antes de empezar:** las reglas (§ comprobaciones) dicen que **no se declaran
comprobaciones de herramientas que no existen**, porque devolverían `NO SÉ` y eso no protege, solo
parece. Así que el orden es: instalar, calibrar sobre el código que ya hay —un linter recién puesto
sobre un proyecto existente reporta cientos de avisos—, y **recién entonces** declararlo en el hook.

## Una comprobación que ate el esquema de la base al manual técnico

**Qué:** una comprobación de `pre-push` que falle si el diff toca el DDL del proyecto —las listas
`_ddl()` y `_COLS_NUEVAS` de `src/agente_cocinachilena/bd_recetas.py`, `src/memoria/`, `src/config/`—
y **no** toca `docs/manuales/manual_tecnico.md`.

**Por qué:** la **regla 9 de `AGENTS.md`** ya pide actualizar el manual técnico en el mismo cambio que
modifica una fuente de datos. El 2026-11-30 **no se cumplió**, en el PR 14: se agregó la columna
`ficha_proveedor` y se sembraron dos tablas nuevas, y el manual siguió describiendo el catálogo como
«tablas recetas/ingredientes/items» hasta que una revisión posterior lo notó (bitácora 0026). **Nada
lo detectó, porque la regla sólo está escrita.** Una regla que depende de que alguien se acuerde se
incumple; la disciplina no es un mecanismo.

**Quién lo pidió:** sale de la propia deuda del 2026-11-30, no de una petición del PM.

**Lo que hay que saber antes de empezar:** la comprobación es **heurística, y hay que decidir en qué
dirección falla**. Un `git diff --name-only` contra `origin/main` es barato y no tiene falsos
negativos relevantes, pero sí **falsos positivos**: renombrar una variable dentro de `_ddl()` no
cambia el esquema y pediría tocar el manual igual. Una comprobación mitad ruido enseña a ignorar el
hook entero, así que conviene que el mensaje ofrezca la salida explícita —una variable de entorno con
motivo, como las que ya usan los hooks de rama— en vez de obligar a `--no-verify`, que apaga **todos**
los controles.

**Candidata a subir al manual central:** la forma general —*una regla documental que no tiene
comprobación se incumple, y el control barato es atar los dos archivos por el diff*— es
independiente de este dominio. Va con la plantilla `propuesta_al_manual.md`.

## Pruebas de los caminos que sólo existen contra una base poblada

**Qué:** un puñado de pruebas que siembren el catálogo y **vuelvan a arrancar sin `forzar`**, para
cubrir el código que corre únicamente cuando la base ya tiene datos: `_rellenar_parametros()`,
`_actualizar_esquema()` y los `ON CONFLICT` del CRUD.

**Por qué:** la suite siembra siempre con `forzar=True`, que vacía y repuebla. Todo lo que sólo corre
contra una base poblada **no se ejecuta nunca en las pruebas**, y 180 en verde no dicen nada sobre
él. Es código que sólo corre en producción.

Ya costó dos veces:

1. **2026-11-30** — `_rellenar_parametros()` desempacaba 5 nombres de una tupla de 6: cualquier fila
   con `grupo='otro'` y `kcal=0` reventaba el catálogo entero en el arranque del servicio, y se
   alcanzaba con los valores por omisión del formulario de alta del administrador. Latente desde el
   cambio de E1. Lo encontró preguntarse qué pasaría al arrancar contra la base real, no una prueba.
2. **2026-11-30** — el `LIKE` sensible a mayúsculas: en SQLite (el fallback) `LIKE` no distingue
   mayúsculas y en PostgreSQL sí, así que la búsqueda insensible se perdió en silencio al migrar y la
   suite, hermética sobre SQLite, seguía en verde.

**Quién lo pidió:** sale de los dos defectos, no de una petición del PM.

**Lo que hay que saber antes de empezar:** la regla 2 de `AGENTS.md` es dura —*ningún test toca un
PostgreSQL real*— y no se negocia. Estas pruebas van sobre el fallback InMem igual que el resto; lo
que cambia no es el motor, es **dejar de vaciar la base antes de cada una**. La diferencia de dialecto
entre los dos motores es otro problema y no se arregla con esto.

## Comprobar la sintaxis del JavaScript en línea

**Qué:** una comprobación de `pre-push` que extraiga los bloques `<script>` de las páginas servidas
desde Python (`src/canales/web.py`, `monitor.py`, `admin.py`) y les corra `node --check`.

**Por qué:** ese JavaScript vive en cadenas dentro de archivos `.py`. `pytest` no lo mira, el servidor
no lo evalúa, y **un error de sintaxis rompe la página entera en silencio**: sin excepción, sin test
rojo, sin línea en el log. Hoy la única defensa es acordarse de correr `node --check` a mano, y la
disciplina no es un mecanismo.

**Quién lo pidió:** sale de un cambio de presentación del 2026-11-30 (bitácora 0029), donde la
comprobación se hizo a mano justamente porque no existía.

**Lo que hay que saber antes de empezar:** la comprobación **no puede dar `NO SÉ` en silencio**. Si
`node` no está en la máquina —y no es una dependencia del proyecto— el hook tiene que decirlo en vez
de pasar en verde, que es el modo de falla que enseña a ignorar el hook entero. Y extraer el bloque
con una expresión regular sobre el `.py` es frágil: conviene importar el módulo y leer la constante
de la página, que es lo que se sirve de verdad.

## Un juego de consultas contra el modelo real, para los cambios de prompt

**Qué:** una decena de preguntas con su respuesta esperada —*«¿el mote con huesillo es sin gluten?»* →
debe decir que **no**; *«qué lleva el charquican»* → debe encontrar **Charquicán de vacuno**; una pregunta
genuinamente fuera de alcance → debe rechazarse— corridas contra el modelo real, a mano, antes de
desplegar un cambio que toque un `prompts.py`.

**Por qué:** las reglas del prompt **no tienen ninguna comprobación**. Ni la suite, ni CI, ni los
hooks miran ahí. El 2026-11-30 el agente contestó *«Eso no es de cocina chilena»* a una consulta de
alérgeno sobre una receta de su propio catálogo: el dato estaba bien, la herramienta devolvía la
respuesta correcta, y el defecto vivía en una frase del prompt que nadie podía ver fallar. **Lo
encontró el PM probando a mano en producción**, que es el peor lugar para encontrarlo.

**Quién lo pidió:** sale de ese defecto (bitácora 0030), no de una petición del PM.

> **Construido el 2026-12-02** (bitácora 0064): `src/evaluacion/golden.py` con **12 casos** y
> `tools/correr_golden_set.py` para ejecutarlos. **Corrido el mismo día** (bitácora 0065): la primera
> corrida dio **9 de 12** y encontró que DOC-G14 estaba declarado y no se disparaba; corregido eso y
> tres falsos positivos del propio juicio, quedó en **12 de 12**. Lo que sigue abajo describía el
> trabajo antes de hacerlo y se conserva porque explica los dos costos que lo vuelven una decisión.

**Lo que hay que saber antes de empezar:** esto **cuesta dinero** —son llamadas reales a Gemini— y es
**no determinista**: la misma pregunta puede dar dos redacciones distintas. Así que no puede ser una
comprobación del `pre-push` que falle por una palabra: se verifica el **hecho** (¿dijo que no es sin
gluten?), no el texto. Y conviene que lo dispare una persona, no un hook, para que el gasto sea una
decisión y no un efecto secundario de hacer push.

## Una prueba de punta a punta del administrador (POST por HTTP)

**Qué:** ejercer los formularios de `src/canales/admin.py` por HTTP —con cookie de sesión y token
CSRF—, no llamando a la función que el handler invoca.

**Por qué:** es el hueco que dejó pasar el defecto del `_rellenar_parametros`, que reventaba sólo
desde el formulario porque la suite nunca corría ese camino, y el que volvió a aparecer en la revisión
del PR #37: un `<input>` en blanco manda `""` y nunca `None`, y toda la lógica de «None significa no
lo toques» estaba escrita contra `None`. Las dos veces el defecto vivía **entre** el handler y la
función, que es el único lugar que ninguna de las dos pruebas mira.

**Quién lo pidió:** el agente, en la revisión del PR #37 (2026-12-01). Sale de
`resultados/0049-revision-pr37.md`, sección «Lo que esta ronda NO hizo».

**Y lo que falta medir con el mismo criterio:** los formularios de recetas, cantidades y usuarios. No
hay motivo para sospechar de ellos, pero tampoco se midieron — son dos afirmaciones distintas.

## Qué herramientas llamó el agente, propagado por A2A

**Qué:** que la traza por decisión (`src/memoria/trazas.py`, DOC-G08) pueda decir **qué `@tool` llamó
el agente y cuántas veces**, no sólo a qué agente se derivó.

**Por qué no está:** el coordinador invoca a los agentes por **A2A** y recibe el texto final. Lo que
el agente hizo adentro —qué herramienta, cuántas iteraciones— no viaja en esa respuesta. Registrarlo
exige instrumentar cada agente y agregar ese dato al protocolo, y eso toca los dos paquetes de agentes
y el transporte. Es un trabajo propio, no un campo que falte.

**Lo que hay mientras tanto:** la traza **dice que no lo sabe** (`herramientas_llamadas: no_se`) en el
resumen y en el monitor, en vez de callarlo. Una traza que calla lo que no sabe se lee como si lo
supiera.

**Quién lo pidió:** el hallazgo **DOC-G08** de la auditoría AUD-2E9A9EA757 lo pide explícitamente. Se
cerró el ticket con la excepción declarada y escrita en el plan, no en silencio.
