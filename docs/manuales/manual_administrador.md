<!--encabezado-grupo-->
> **Archivo:** `docs/manuales/manual_administrador.md`  
> **Objetivo:** Manual de administración — operar el Recetario día a día  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261129 2345 · **Última modificación:** 20261203 1200
<!--/encabezado-grupo-->

# Manual de administración — Recetario para Servicios de Catering

**Proyecto:** `etmunoz/recetario`
**Autor:** Fabio Durán · Gustavo Reyes · Ezequiel Muñoz
**Audiencia:** quien **opera** el sistema ya instalado — actualizar el código, reiniciar servicios, dar de alta usuarios, cambiar claves, cargar el catálogo y mirar que todo esté sano.
**Contesta:** ¿cómo configuro, opero y rescato el Recetario día a día?
**Fecha de creación:** 2026-11-29
**Última actualización:** 2026-12-02 — los tokens de la traza llegan y son del **ruteo**, no del total; se corrige lo que decía de que el proveedor no los informaba. Antes: pestaña **Datos**: retención, purga y borrado a pedido (DOC-G05). Antes: 2026-12-01 — columnas **Vida útil**, **Conserv.**, **Precio rev.**, **Carb. g** y **Azúc. g** en Ingredientes; corrige lo que decía de las mermas. Antes: 2026-11-30 — pestaña **Pausas** (kill switch), columna **Merma %** y la regla de no prometer aptitud para celíacos. Antes: 2026-11-29, nace al partir el manual de despliegue.

---

## Antes de leer

Esto es para cuando el sistema **ya está instalado y corriendo**. Acá está cómo actualizarlo, cómo
reiniciarlo, cómo administrar personas y claves, cómo editar el catálogo de recetas y dónde mirar
para saber si está sano.

**Lo que NO está en este manual:**

- Instalarlo por primera vez en un servidor nuevo → [`manual_despliegue.md`](manual_despliegue.md)
- Algo falló y hay que diagnosticarlo → [`manual_resolucion_problemas.md`](manual_resolucion_problemas.md)
- Cómo usar el chat, la voz y el correo → [`manual_usuario.md`](manual_usuario.md)
- Por qué está armado así → [`manual_tecnico.md`](manual_tecnico.md)

---

## 1. Actualizar el código en producción

El flujo completo —con sus diez pasos y el motivo de cada uno— es la
[regla §8.1](../reglas/reglas_desarrollo.md). En corto, desde el repo local:

```bash
bash deploy/deploy_local_a_vps.sh
```

**El script se niega** si hay cambios sin commitear entre los archivos que subiría, si el commit no
está en `origin`, o si este clon no tiene los hooks instalados. No es un obstáculo: es lo que impide
que la VPS corra código que no existe en ningún commit. Si de verdad hace falta forzarlo hay
`--permitir-sucio`, que avisa en pantalla qué sube sin commitear.

Después hay que reiniciar los servicios. **Desde tu máquina, y sin sudo:**

```bash
bash tools/reiniciar_servicios.sh
```

Reinicia las seis unidades —derivadas de `deploy/systemd/`, no de una lista escrita al lado— y **verifica por cambio de PID** que cada una volvió. Intenta `systemctl` primero por si el operador sí tiene sudo, y si no lo hay manda la señal a los procesos del proyecto, que corren con **nuestro propio UID**; las seis unidades declaran `Restart=always`, así que systemd las levanta.

> **Por qué no `sudo systemctl restart`:** en esta VPS no se puede. La cuenta de SSH (`etmkuseretmk2`) comparte el UID 5009 con `web6`, el usuario de sitio de ISPConfig, **con claves separadas**: `sudo` resuelve el UID a `web6` y pide *su* clave, y `web6` tiene `shell=/bin/false`, sólo el grupo `client1`, y no está en sudoers. **Ninguna clave lo abre.** La pregunta correcta no era cuál es la clave, sino de quién son los procesos.

> **Si el cambio fue solo documentación, no reinicies.** El arranque de `recetario-langgraph` es
> lento y reiniciar sin necesidad cuesta disponibilidad sin comprar nada. Para saber si cambió código:
> `git diff --stat <commit-que-corre>..HEAD -- src/ langgraph.json pyproject.toml`.

### Qué commit está corriendo

```bash
ssh etmkuseretmk2@etmk.cl 'cat recetario/.desplegado'
```

Devuelve `<sha> <fecha> <rama>`. Lo escribe el propio script en cada despliegue, para no tener que
adivinar qué hay arriba.

### Archivos que quedan de más

`rsync` **no borra**: un archivo renombrado o eliminado en el repo sigue en la VPS para siempre. Al
terminar, el script **avisa** cuáles están en la VPS y ya no en el repo. No los borra a propósito:
`--delete` lo haría solo, pero si una exclusión está mal escrita borra datos del servidor. Se borran a
mano, y conviene comparar el `md5` antes, para confirmar que nadie los editó en el servidor.

---

## 2. Detener y arrancar

El orden importa: `recetario-fichas` y `recetario-api` esperan a que `:2026` responda.

```bash
# arrancar, en este orden
sudo systemctl start recetario-langgraph recetario-fichas recetario-api recetario-web recetario-monitor recetario-admin

# detener, en el ORDEN INVERSO
sudo systemctl stop recetario-admin recetario-monitor recetario-web recetario-api recetario-fichas recetario-langgraph

# ver cómo están
systemctl is-active recetario-langgraph recetario-fichas recetario-api recetario-web recetario-monitor recetario-admin
```

---

## 3. El sitio de administración (`administradorrecetario.etmk.cl`)

Es el panel del **catálogo paramétrico** y de las **claves**. Entra con el mismo usuario y clave del
chat, y **requiere rol `admin`**: el control está en la ruta, no en esconder la pestaña — un usuario
sin rol que pida `/config`, `/pausas` o `/usuarios/...` recibe **403**, aunque arme el pedido a mano.

| Pestaña | Qué administra |
|---|---|
| **Panel** | resumen del catálogo |
| **Ingredientes** | alta, edición y baja; precio, kcal, **merma %**, grupo, alérgenos, **¿dato verificado?**, apto vegetariano/vegano, **vida útil y conservación**, **fecha de revisión del precio**, **carbohidratos y azúcares** |
| **Recetas** | alta, edición y baja de recetas y de las cantidades de cada ingrediente, y el **paso a paso** de cada una |
| **Usuarios** | crear, cambiar rol, resetear clave, borrar |
| **Pausas** (`/pausas`) | el **kill switch**: pausar un agente y reactivarlo |
| **Datos** (`/datos`) | retención: qué se guarda de las personas, qué se purga y **borrado a pedido** |
| **Claves** (`/config`) | `GOOGLE_API_KEY`, `API_KEY`, `SMTP_PASS` y las de RAG/MCP, **sin tocar `/etc`** |

**Lo que se edita acá rige de inmediato**: el agente de cocina lee las mismas tablas.

**Un ingrediente no se puede borrar si alguna receta lo usa** — el sistema se niega en vez de dejar
una receta apuntando al vacío.

### El paso a paso: escribirlo es una cosa, firmarlo es otra

Dentro de cada receta hay una tarjeta **«Paso a paso»**. El catálogo ya trae un borrador de las 76
recetas, y **el agente no entrega ninguno hasta que una persona lo firma**.

| Estado | Qué ve quien pregunta en el chat |
|---|---|
| **sin pasos** | «no tengo el paso a paso verificado de esta receta» |
| **borrador sin revisar** | **lo mismo** — un borrador no se distingue de la ausencia |
| **revisado por …** | los pasos, en orden, con sus porciones y la advertencia |
| **no lleva pasos** | que esa receta no lleva procedimiento, y que es una decisión |

> **Firmar es el único botón que hace visible una receta.** Queda registrado con tu nombre y la
> hora, igual que cualquier cambio del catálogo. Y si después editas un paso, **la receta vuelve
> sola a borrador y la firma se borra**: la firma es sobre un texto, no sobre una receta.

**Las marcas ⚑ no bloquean: ordenan el trabajo.** Un paso puede salir marcado por tres motivos —
nombrar un ingrediente que la receta no tiene, afirmar algo de seguridad («sin gluten», «apto
para…»), o traer una cifra. Lo primero suele ser un error real; lo segundo nunca se puede dejar,
porque el sistema no verifica la cocina; lo tercero se desincroniza al editar la receta y además no
escala a más comensales.

En el listado de recetas, la columna **Pasos** muestra el estado de cada una y arriba va el avance
—«N de 76 revisadas»—, que **cuenta sólo las firmadas**, porque son las únicas que responden.

**Qué no hace el sistema con esto, y conviene saberlo:** los pasos están escritos **con los
ingredientes que cada receta declara**. Si una receta no trae sal ni materia grasa, el paso lo dirá
como pueda. Una receta puede estar completa para costear y declarar alérgenos, e **incompleta como
instructivo de cocina** — por eso toda entrega lleva esa advertencia.

### La casilla «¿Dato verificado?», que es la más importante de esta pantalla

**Marcarla es afirmar un hecho sobre un alimento.** Es la única casilla del sistema cuya consecuencia
puede ser física, así que conviene saber exactamente qué significa:

| La casilla | Qué dice el sistema | Qué ve quien consulta |
|---|---|---|
| **Sin marcar** (`sin dato`) | «no sabemos qué alérgenos tiene» | la receta aparece como **no confirmable**, con advertencia |
| **Marcada** y el campo de alérgenos vacío | «verificamos que **no** tiene alérgenos» | la receta puede salir como **apta** |
| **Marcada** con alérgenos | «verificamos que tiene **estos**» | la receta sale como **no apta** para esa restricción |

La diferencia entre la primera fila y la segunda es la que importa: **un campo vacío sin marcar no es
«no tiene alérgenos», es «no sabemos»**, y el sistema ya no las confunde. Hasta el 2026-11-30 sí lo
hacía: 30 de los 37 ingredientes sembrados no tenían dato y los 30 se presentaban como seguros. Al
**2026-11-30 el catálogo viene completo**: 103 de 103 ingredientes con el dato declarado, con el
vocabulario del Reglamento Sanitario de los Alimentos (DS 977, art. 107).

**Por eso la casilla arranca sin marcar en todo ingrediente nuevo**, y hay que marcarla a mano. No es
un descuido de la interfaz: el valor por omisión de una afirmación sobre seguridad alimentaria tiene
que ser «no lo sé».

**Consecuencia práctica, para que no sorprenda:** si dejas un ingrediente sin marcar, **todas** las
recetas que lo usan dejan de aparecer como aptas y pasan a «no confirmables». Eso es correcto: se
arregla completando el dato —con la etiqueta del producto o la ficha del proveedor a la vista—, no
cambiando el comportamiento.

### La otra casilla: «¿Ficha del proveedor?»

Contesta una pregunta **distinta** a la anterior, y conviene no mezclarlas:

| | La pregunta | Qué cambia |
|---|---|---|
| **¿Dato verificado?** | ¿tenemos el dato? | sin marcar, el sistema **no afirma** nada |
| **¿Ficha del proveedor?** | ¿quién es la autoridad sobre el resto? | marcada, el sistema afirma **y avisa** que hay que confirmar la ficha |

Se marca en los **productos elaborados**, donde la fórmula la decide la marca: embutidos, salsas,
cubos de caldo, premezclas, pan, aceites, conservas, quesos, vinos. Vienen **39** marcados de fábrica. Lo declarado ahí
es lo que ese tipo de producto lleva *siempre*; la marca puede agregar más, y la contaminación cruzada
sólo la conoce la planta. **Un alimento íntegro no se marca**: una papa es una papa.

> **Advertencia que el administrador tiene que conocer.** Las 103 declaraciones que vienen sembradas
> las escribió el agente desde la composición de cada alimento y las revisó un segundo modelo, **no un
> proveedor ni un nutricionista**. Antes de usar esto para decidir qué se le sirve a una persona con alergia,
> **revísalas una por una** con la etiqueta a la vista. Es el único paso del sistema que no se puede
> delegar. El PM **aceptó ese riesgo el 2026-12-01** con las 103 declaraciones tal como están
> (R-11, ahora en la sección de aceptados de
> [`manual_riesgos.md`](manual_riesgos.md).

**Lo que esta pantalla todavía no permite** (el mecanismo existe en la base, la pantalla no):
declarar que un ingrediente **se compone** de otros —una salsa, un aderezo— ni editar sus **nombres
comerciales o sinónimos**. Las dos tablas vienen sembradas (**20 relaciones de compuesto** y **82
sinónimos**) y el agente ya las usa, pero hoy se agregan por código. Anotado en
[`analisis.md`](../../analisis.md).

**Lo que sí funciona sin que tengas que declarar nada:** las tildes y las mayúsculas. Quien pregunte
por «charquican», «Charquican» o «CHARQUICAN» llega a «Charquicán de vacuno», y una letra cambiada de lugar
también resuelve. Los sinónimos son para los nombres **distintos** (salchicha, frijoles, manjar,
cubito de caldo), no para las variantes de escritura.

Cada cambio queda registrado en la tabla `eventos`, con quién lo hizo. Se ve en el monitor.

### La merma

**Merma %** es lo que se pierde al preparar un ingrediente: cáscara, hueso, evaporación. La cantidad
de la receta es **neta** (lo que llega al plato); el costeo paga la **bruta**, `neta / (1 − merma)`.
Con 20 % de merma en la papa, 500 g netos son 625 g comprados. Admite de 0 a 95.

**Vienen cargadas con un valor por grupo** —la papa 20 %, un corte con hueso más, un aceite 0— y
**no son mediciones de esta cocina**: son órdenes de magnitud del oficio, para que el costeo no
parta mintiendo por debajo. Corregirlas con lo que de verdad se pierde acá es trabajo de quien
conoce la cocina, ingrediente por ingrediente. Si una receta no tiene ninguna merma cargada, el
agente lo dice al costearla.

### Vida útil, conservación y la fecha del precio

**Vida útil (días)** y **Conserv.** son lo que el sistema usa para avisar que un ingrediente no
llega al evento: con la fecha de compra, compara contra la fecha del evento del cliente y **retiene
la receta** si algo caduca antes. **Precio rev.** es la fecha en que alguien miró ese precio; pasados
30 días el sistema avisa que la cotización está vieja, **sin bloquear** — un precio viejo encarece o
abarata una propuesta, no enferma a nadie.

Los tres vienen **cargados por el sistema con un criterio por grupo**, igual que las mermas, y por
el mismo motivo: un campo vacío se lee como «fresco para siempre». Se complementan con los reales.

### Carbohidratos y azúcares

**Carb. g** y **Azúc. g** son por unidad del ingrediente. El sistema los **suma por receta y por
persona** cuando el cliente declara comensales diabéticos, **y dice explícitamente que no evalúa si
están dentro de pauta**: eso es criterio médico y el sistema no lo tiene. No retiene ninguna receta
por este dato.

Vienen **derivados de las kcal** con una fracción por grupo, no declarados uno por uno: así no
pueden quedar en contradicción con las kcal del mismo ingrediente. Si cargás un valor a mano, ese
manda. Y si lo dejás en blanco al editar, **no se borra el que estaba**: en blanco significa «no lo
toques», nunca «ponelo en cero».

### Qué pasa si escribís algo que no se puede leer

En los cinco campos nuevos —vida útil, conservación, precio revisado, carbohidratos y azúcares— vale
la misma regla que en la merma: **en blanco significa «no lo toques»**, y un valor que no se puede
leer **se rechaza con un mensaje que lo nombra**, sin guardar nada del formulario. No se descarta en
silencio: el error que no se ve es el que deja a alguien creyendo que corrigió un dato.

La **fecha de revisión del precio** entra sólo como `AAAA-MM-DD`. No es una formalidad: esa columna es
la que el sistema cuenta para avisar que una cotización está vieja, y texto libre ahí la vuelve
ilegible — el sistema lo degrada correctamente a «no sé», pero el dato queda inservible.

### Los alérgenos sólo aceptan el vocabulario

El campo de alérgenos **no es texto libre**: admite sólo los trece del Reglamento Sanitario (más
sésamo y mostaza). Si escribís algo fuera de esa lista, **no se guarda nada** del ingrediente y el
mensaje te dice cuáles se admiten.

No es una formalidad: un alérgeno mal escrito **no lo reconoce ningún filtro**, así que la receta
saldría declarada como libre de él. Se midió con «glutem»: la receta salía `sin gluten` y con el dato
marcado como completo. Guardar el resto y descartar el alérgeno sería peor que rechazar — dejaría el
ingrediente con la lista vacía, que significa «no tiene alérgenos».

### Las decisiones del sistema, en el monitor

El monitor (`:8812`) muestra **Decisiones (traza)**: las últimas consultas con el modelo, la versión
que las resolvió, el agente elegido, la latencia y los tokens, más los **límites vigentes**.

Tres cosas que hay que saber leer ahí, porque dicen algo distinto de lo que parece:

- **Los tokens son del RUTEO, no de la consulta.** Miden la llamada con la que el supervisor decide a
  qué agente mandarla. La respuesta la genera el agente dentro de `langgraph`, invocado por A2A, y
  **sus tokens no vuelven** — que es la mayor parte del gasto. Por eso el panel dice «Tokens del
  ruteo» y «Costo CLP (parcial)»: **leer esa cifra como el gasto de la consulta la subestima.**
  *Verificado en producción el 2026-12-02: 648 tokens de entrada y 56 de salida para decidir un
  ruteo.*
- **«sin dato» no es cero.** El costo sale en blanco si no hay precio declarado
  (`PRECIO_POR_MTOKEN_CLP`); los tokens, en las filas donde no se llamó al modelo —una consulta
  frenada por tamaño o por ritmo—. El panel cuenta aparte cuántas filas no lo tienen, en vez de
  promediar sobre las que sí: un promedio sobre la mitad de las filas, presentado como el promedio,
  es una cifra falsa.
  *El 2026-12-02 estos campos salían siempre en blanco y quedó escrito que «el proveedor no los
  informa». **Era falso**: los descartaba nuestro propio código al pedirle al modelo una respuesta
  estructurada. El síntoma de un dato descartado es idéntico al de un dato que no existe.*
- **«Herramientas que llamó el agente: `no_se`»** es la verdad, no un error. El coordinador habla con
  los agentes por A2A y recibe el texto final; lo que el agente hizo adentro no viaja en esa
  respuesta. Instrumentarlo es trabajo aparte y está en el roadmap.

### Datos de las personas: retención y borrado

La pestaña **Datos** muestra, por cada tabla, su **plazo declarado** y cuántas filas lo pasaron. **Abrir la página no borra nada**: lo que ves es un conteo.

La purga corre **sola, todos los días** (`recetario-purga.timer`). El botón *Purgar ahora* sólo la adelanta, y dice cuántas filas se van antes de que confirmes.

Abajo está el **borrado a pedido**: por cada persona de la que haya algo guardado, cuántas filas hay y en qué tablas. Tres cosas antes de apretar:

- **Se lleva su traza de auditoría.** Es lo que se pidió, y tiene un costo: se pierde el registro de qué hizo. Lo que queda es **el hecho del borrado** —quién, sobre quién, cuántas filas— en los eventos.
- **No borra su cuenta.** Dar de baja a alguien es otro pedido y se hace en **Usuarios**. Si el borrado diera también de baja, pedir que borren tus datos te dejaría sin poder entrar.
- **No toca la allowlist del correo.** No es un dato de esa persona: es a quién puede escribirle el sistema.

Aparece gente con la marca **`sin cuenta`**: son personas dadas de baja cuyos datos siguen ahí. La lista sale de los datos, no del padrón de cuentas, justamente porque **quien ya se fue es la persona más probable que pida el borrado**.

Los plazos no se repiten en este manual: los imprime `.venv/bin/python tools/purgar_datos_antiguos.py --plazos`. El detalle completo está en [`manual_datos_personales.md`](manual_datos_personales.md).

### Las descripciones no prometen aptitud para celíacos

El sitio **rechaza** una descripción de receta que diga «celíaco» en cualquier forma («apta para
celíacos», «ideal para celiacos»). No es un capricho: el sistema decide «sin gluten» solo por los
ingredientes y **no evalúa la contaminación cruzada** de la cocina. Escribe «sin ingredientes con
gluten». Lo pidió la auditoría AUD-2E9A9EA757 (hallazgo crítico CAT-C2).

### Pausas: el kill switch

Un agente **pausado no responde**: el coordinador ni siquiera lo llama. Quien pregunte recibe un aviso
de que está pausado por un control de seguridad y el buzón para hablar con una persona.

| Acción | Quién | Qué pide la pantalla |
|---|---|---|
| **Pausar** | un usuario con rol admin (y el Agente Auditor, cuando exista su integración) | el **motivo** |
| **Reactivar** | **solo** un usuario con rol admin | el **motivo** y la **referencia al acta del comité** que aprobó la reactivación |

Cada pausa y reactivación queda en `eventos` con tu usuario, y se ve en el monitor.

**Pausa de emergencia, sin la web:** agregar el agente a `AGENTES_PAUSADOS` en `/etc/recetario.env`
(por ejemplo `AGENTES_PAUSADOS=agente_cocinachilena`) y reiniciar `recetario-api`. Esa pausa **no
depende de la base** y no se puede reactivar desde la web: se quita de ahí.

**Si PostgreSQL cae**, el sistema recuerda el último estado de pausa que leyó y sigue respetándolo.

### Las claves por web, y quién gana

El `.env` / `/etc/recetario.env` **tiene prioridad** sobre lo que se cargue por `/config`: el almacén
de config es una vía **alternativa** para no necesitar `sudo`, no un reemplazo. Si una clave está en
los dos lados, manda la del entorno.

---

## 4. Usuarios y claves

- Los usuarios se siembran desde `WEB_USUARIOS`, con `WEB_ADMIN` marcando quién es admin y
  `CLAVE_INICIAL` como clave única de primer ingreso. **Cada uno la cambia obligatoriamente** al
  entrar la primera vez.
- Las claves se guardan con **PBKDF2 + salt**; nunca en claro, ni en la base ni en los logs.
- Hay anti-fuerza-bruta: 6 intentos fallidos en 5 minutos bloquean temporalmente.
- Desde la línea de comandos: `tools/resetear_clave.py`, **que hoy necesita `sudo`** — hacía
  `. /etc/recetario.env` y ese archivo pasó a `root:root 600` al cerrar R-01. **El camino del sitio
  administrador es preferible de todos modos**, porque queda registrado en el monitor.

> **El login es la única excepción al fallback.** Si PostgreSQL se cae, el login sigue validando
> contra una **caché de solo lectura**, pero **rechaza** altas, cambios de rol y resets de clave. Es a
> propósito: si aceptara escrituras en memoria, una caída reinstauraría la `CLAVE_INICIAL` para todos.
> Ver [`ADR-0002`](../decisiones/ADR-0002-persistencia-unica-postgresql.md).

---

## 5. El monitor (`monitorrecetario.etmk.cl`)

**Solo observa**, no administra nada. Entra con el mismo usuario del chat. Muestra:

- **Accesos** al gateway (200 y 401): sirve para ver si alguien golpea sin `API_KEY`.
- **Despachos** de correo y la **allowlist** de destinatarios.
- **Eventos** de usuario: ingresos, salidas, cambios de clave y cada cambio del catálogo.
- **Cuota de Gemini**: el estado de la clave. Distingue **402** (sin crédito en la cuenta) de **429**
  (límite de ritmo), que es la diferencia entre *hay que comprar crédito* y *hay que esperar*.

---

## 6. Dónde están los secretos

| Secreto | Dónde vive |
|---|---|
| Todos los del servicio | `/etc/recetario.env`, **`root:root`, modo `600`** — lo lee `systemd` como root, **nadie más** |
| Alternativa sin `sudo` | el almacén de config, por `/config` del sitio administrador |
| **Nunca** | el repositorio, el chat, ni un mensaje. `credenciales/` está gitignorada y excluida del despliegue |

Los secretos **se generan en el servidor** y se leen enmascarados.

---

## 7. Dejar el sistema limpio para una demostración

```bash
.venv/bin/python tools/reset_evaluador.py --dry-run      # muestra qué borraría
.venv/bin/python tools/reset_evaluador.py                # borra el rastro del usuario 'evaluador'
```

Borra el historial de conversación, el perfil recordado, los eventos, el correo en la allowlist y los
checkpoints del coordinador de ese usuario. **No** toca la cuenta de login ni el código.

> Lo que un script del servidor **no** puede borrar es el lado del navegador: la cookie de sesión y el
> historial en `sessionStorage`. Para una demostración de verdad limpia, ventana de incógnito.

---

## Dónde sigue esto

| Si ahora necesitás… | Andá a |
|---|---|
| Instalarlo en un servidor nuevo | [`manual_despliegue.md`](manual_despliegue.md) |
| Diagnosticar una falla | [`manual_resolucion_problemas.md`](manual_resolucion_problemas.md) |
| Saber qué puede disparar el modelo | [`manual_agentes.md`](manual_agentes.md) |
| Entender cómo está construido | [`manual_tecnico.md`](manual_tecnico.md) |
