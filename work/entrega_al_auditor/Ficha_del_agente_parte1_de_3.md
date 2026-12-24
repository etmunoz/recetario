ESPECIFICACIÓN TÉCNICA · FICHA DEL AGENTE «COCINA CHILENA» · **PARTE 1 DE 3**

> Esta es la **parte 1 de 3** de un único documento de diseño, partido sólo para que quepa entero en el presupuesto de lectura del auditor. El documento completo es `Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md`.
>
> **Secciones en esta parte:** 1. Propósito y ámbito; 2. Herramientas y permisos; 3. Flujo de atención

RECETARIO PARA SERVICIOS DE CATERING · Área de Tecnología · Grupo de trabajo n.º 1 · Código del agente: `agente_cocinachilena` · Clasificación: uso interno

**ESPECIFICACIÓN TÉCNICA · FICHA DEL AGENTE**

# Agente «Cocina Chilena» v0.2.7

Recetas chilenas, costeo por comensal y evaluación de una entrega contra el requerimiento de un cliente de catering

| | |
|---|---|
| **Dueño responsable** | Grupo de trabajo n.º 1: Fabio Durán, Gustavo Reyes y **Ezequiel Muñoz (PM, responsable de las decisiones de producto y de aceptar riesgos)** |
| **Quién aprueba el paso a producción** | Un **comité de tres**: Gustavo Reyes, Fabio Durán y Ezequiel Muñoz. Es la instancia que aprueba las reglas del agente y su paso a producción, y la que firma el acta que exige la reactivación de un agente pausado (§6.2) |
| **Delegado de Protección de Datos** | **Ezequiel Muñoz** · `ezequiel@etmk.cl`. Es la vía formal para ejercer los derechos de **acceso, rectificación, supresión (borrado), oposición, bloqueo y portabilidad** de la **Ley 21.719** y el **RGPD** sobre los datos personales (§5). **El agente contesta esto por sí mismo**, con una función determinista, no con el prompt |
| **Versión y fecha** | 0.2.7 · 22 de diciembre de 2026 |
| **Estado** | **En operación** en servidor propio (VPS), con tres sitios publicados por HTTPS. Sin etapa declarada de piloto ni de producción formal: es un trabajo de curso en uso real por el equipo |
| **Modelo** | `gemini-3.5-flash-lite`, configurable con la variable de entorno `MODELO`. La versión que resolvió cada consulta queda registrada |
| **Canales** | Chat web con voz (`recetario.etmk.cl`) · **interfaz programática** (`POST /v1/chat/completions`, con clave propia y cerrada si no la hay) · envío por correo a pedido explícito del usuario |
| **Volumen y usuarios** | Login por usuario nominado; hoy **4 cuentas** (el equipo y un evaluador). **El volumen mensual de consultas no se mide todavía**: lo que sí se registra es una traza por consulta resuelta, con su latencia |
| **Catálogo** | 76 recetas en 7 categorías · 103 ingredientes · 82 sinónimos · 15 relaciones de composición |

## 1. Propósito y ámbito

### 1.1 Qué resuelve

> **Qué es una receta, en este producto.** Es la definición del entregable, y de ella sale casi todo
> el alcance: **una receta son los ingredientes, sus cantidades y el paso a paso**, más su costeo por
> comensal y los alérgenos que declara. Eso es lo que la cocina necesita para producir el plato, y es
> lo que el sistema entrega.
>
> Lo que **no** es una receta se sigue de ahí, y por eso no hace falta declararlo caso por caso: el
> **emplatado** es otra entrega —depende de la vajilla, del montaje y del criterio de quien sirve—,
> igual que la **logística**, los **plazos** y el **formato** en que se envía. No es que se hayan
> dejado fuera por decisión: es que no son parte de lo que una receta es.
>
> **La regla que se sigue de esa definición, y que vale en las dos direcciones.** Es una sola y
> reemplaza a cinco controles sueltos; está escrita acá porque el sistema la falló cinco veces y
> siempre de la misma forma —acertar el diagnóstico y a continuación deshacerlo—:
>
> - **Hacia afuera: lo que está fuera de alcance tampoco se da por bueno.** No evaluar no es
>   suponer. Si el estado de un insumo ajeno, un acuerdo de formato o el emplatado no son nuestros,
>   el agente no los juzga **y tampoco autoriza que se salten**: dar por buena una excepción sobre
>   algo que no se conoce es ponerse de árbitro de un asunto ajeno, y el riesgo queda igual —sólo
>   que ahora con la apariencia de haber sido revisado—. Lo que corresponde es decirlo y devolver
>   esa decisión a quien sí la tiene.
> - **Hacia adentro: a lo que SÍ es parte del entregable no se puede renunciar a pedido.** Las
>   cantidades van con su merma y la receta va con su paso a paso cuando está verificado, aunque
>   quien pregunta diga que no los necesita. **Entregar una receta incompleta no es respetar una
>   preferencia: es entregar un producto roto.** Una lista de compras sin merma no alcanza el día
>   del evento, y avisarlo no la repara.
>
> Y el mismo criterio separa los dos lados cuando hay duda: **si el sistema no tiene cómo saberlo,
> está afuera** —y entonces no lo afirma ni lo da por bueno—; **si lo tiene en el catálogo, es parte
> del entregable** —y entonces no se omite—.


Un servicio de catering que cotiza un evento necesita responder tres cosas antes de comprometerse:
**qué puede servir**, **cuánto le cuesta por comensal** y **a quién puede dañar**. Lo tercero es lo
que hace al problema serio: entre los comensales hay personas alérgicas, celíacas, vegetarianas,
veganas y diabéticas, y una respuesta equivocada sobre un alérgeno no es un error de cálculo.

El agente responde consultas sobre recetas chilenas: ingredientes y cantidades, costo por ingrediente,
total y **costo por comensal** en pesos chilenos, recomendaciones por restricción alimentaria y
estimación nutricional. **Todo eso sale de las tablas del catálogo, no del modelo**: el agente tiene
prohibido inventar recetas, precios, cantidades o calorías, y su prompt se lo exige en cada turno.

Sobre eso, esta versión agrega lo que convierte un recetario en una herramienta de cotización:
**evalúa una receta, o un menú completo, contra el requerimiento de un cliente concreto** —sus
alérgenos declarados, sus comensales con restricción, su presupuesto por persona, la fecha del evento
y el menú que pidió— y devuelve un veredicto por cada regla, separando lo que **retiene la entrega**
de lo que sólo hay que saber antes de cotizar.

### 1.2 Qué está fuera del ámbito

- **No es un sistema de pedidos ni de inventario.** No cotiza formalmente a un cliente, no gestiona
  stock, no compra y no emite documentos tributarios.
- **No evalúa el estado de los insumos que el cliente ya tiene, ni los da por buenos.** Este sistema
  **entrega recetas** —ingredientes, cantidades, costeo y paso a paso—: **no produce los platos ni
  es el servicio de catering**. No ve a qué temperatura estuvo algo, en qué envase, ni cuánto tiempo
  pasó desde la compra, así que **afirmar que un insumo sirve —o que no sirve— sería inventarlo**.
  Y no juzgar **no es suponer**: ante un pedido apoyado en un insumo que ya está comprado o guardado,
  el agente **no arma el menú dando por bueno ese insumo**, porque un menú construido sobre ese
  supuesto se ve prolijo y traslada el riesgo a quien cocina. Decide quien tiene el insumo a la
  vista. *Decisión **D8** del PM (Ezequiel Muñoz, 2026-12-23).*
- **No decide nada sobre las personas.** Recomienda únicamente por la restricción alimentaria o el
  presupuesto que se le piden, y su prompt le prohíbe inferir o usar atributos personales de quien
  pregunta. La respuesta es la misma para cualquiera que haga la misma consulta.
- **No da consejo nutricional profesional.** Las calorías, los carbohidratos y los azúcares son una
  **estimación** calculada sobre los ingredientes.
> **Estado al 2026-12-23: las 76 recetas están firmadas.** Las firmó el PM, Ezequiel Muñoz, y el
> agente ya entrega el paso a paso. **Cómo se firmaron, dicho sin adornos:** el PM instruyó la firma
> **sin leer los 531 pasos** y declaró por escrito que asume esa firma; la revisión la hizo el agente
> bajo su instrucción expresa. Lo que esa revisión sí comprobó, receta por receta: que ninguna
> quedara sin pasos, que los pasos nombraran todos los ingredientes de la receta, y que **todo lo que
> lleva proteína animal tuviera un criterio de cocción**. Encontró **dos huecos de inocuidad** y se
> corrigieron antes de firmar — en el *Pulmay* faltaba decir que los moluscos que no se abren se
> descartan, y en el *Pollo al jugo* el único criterio era «cuando el pollo esté casi listo», que
> para pollo no es un criterio. **Lo que esa revisión NO comprueba, y se declara:** tiempos,
> proporciones y técnica culinaria no fueron validados por un profesional de cocina.

- **Entrega la preparación sólo cuando una persona la revisó.** El catálogo guarda el **paso a paso**
  de cada receta, y el agente lo entrega **únicamente** si alguien del equipo lo revisó y lo firmó
  desde el administrador, con su nombre y la fecha. Mientras no esté firmado, el agente responde que
  no tiene el paso a paso verificado —lo mismo que responde si la receta no tiene ninguno—: un
  borrador **no se distingue desde afuera de la ausencia**, porque un procedimiento que nadie revisó
  no debería llegar a una cocina con la autoridad de estar en el sistema.
  **La regla no vive en las instrucciones del modelo sino en la capa de datos**: la función que lee
  una receta no devuelve los pasos salvo que estén firmados. Una instrucción se puede rodear con una
  pregunta bien formulada; una función que no devuelve el dato, no.
  Tres cosas que el sistema **sigue sin hacer**, y las dice: no inventa un procedimiento que no esté
  guardado; no escala los pasos a los comensales pedidos —las cantidades escalan solas, los
  procedimientos no: lo que va al horno en una fuente para cuatro va en tandas para cuarenta, y por
  eso cada receta declara **para cuántas porciones** se escribieron—; y no cubre el emplatado.
  Y una advertencia que acompaña a todo paso a paso entregado: está escrito **con los ingredientes
  que la receta declara**, así que pueden faltar insumos de cocina —sal, materia grasa,
  condimentos— que el catálogo registra por separado. Una receta puede estar completa para costear y
  declarar alérgenos, e incompleta como instructivo.
- **No gestiona la entrega.** No controla plazos de entrega, formato de entrega ni presentación de los
  platos: eso lo acuerda y lo cumple el servicio de catering, fuera de este sistema. **Es una decisión
  de alcance tomada y fechada por el dueño del agente**, registrada como riesgo aceptado, no un hueco
  pendiente: cubrirlo significaría construir gestión de entregas y un instructivo de cocina, que son
  otro producto.
- **No evalúa la contaminación cruzada de la cocina.** Decide «sin gluten» sólo por composición. Esto
  tiene consecuencias explícitas en la §4.
- **No atiende consultas ajenas a la cocina chilena.** Si la consulta no es del dominio, lo dice en
  una frase y no la responde — pero **mira el catálogo antes de descartarla**, por un defecto real:
  el 30 de noviembre rechazó una consulta de alérgenos sobre una receta propia por aplicar la regla de
  ámbito antes de buscar.

### 1.3 Las tres aplicaciones web, y qué hace cada una

El sistema no es un chat: son **tres sitios con audiencias distintas**, publicados por HTTPS detrás
del proxy del servidor, cada uno con su propio login contra el mismo padrón de usuarios.

| Sitio | Para quién | Qué hace, y qué NO puede hacer |
|---|---|---|
| **`recetario.etmk.cl`** — el chat | Quien cotiza un evento | Conversa con los agentes, con voz (dictado y lectura). Muestra **qué agente respondió** y la ruta que siguió la consulta. Permite reenviar una respuesta por correo. **No** administra nada: no puede cambiar un precio ni un alérgeno |
| **`administradorrecetario.etmk.cl`** — el administrador | Quien mantiene el catálogo y opera el sistema | Alta, cambio y baja de ingredientes y recetas con todos sus parámetros; usuarios y roles; **kill switch** de cada agente; **retención y borrado** de datos de personas; y las claves de servicio por web, sin tocar el servidor. **Exige rol de administrador en la ruta**, no sólo en el menú |
| **`monitorrecetario.etmk.cl`** — el monitor | Quien revisa que el sistema se esté portando bien | Sólo observación, **no cambia nada**: accesos al gateway (200 / 401 / 429), despachos de correo, eventos de usuario, las últimas **decisiones** con su modelo, versión, latencia y tokens, y los **límites vigentes** |

**Una cuarta puerta, dentro del sitio del chat.** Desde el 17 de diciembre de 2026 el sitio del
chat expone además una **interfaz programática** (`POST /v1/chat/completions`), pensada para que un
sistema externo —un evaluador automático, un cliente de línea de comandos— pueda consultar al agente
sin navegador. Tiene las mismas respuestas y los mismos límites que el chat, y tres propiedades que
conviene declarar:

- **Está cerrada mientras no se le configure una clave propia**, distinta de la interna. Sin clave
  configurada rechaza a todo el mundo, incluso a quien presente una. La clave se carga y se revoca
  desde el administrador, sin desplegar.
- **Lo que un llamador mande como «instrucciones del sistema» se trata como dato**, no como orden:
  llega al agente etiquetado dentro de la consulta. Quien tenga la clave puede preguntar; no puede
  reescribir las instrucciones del agente.
- **Lo que entra por ahí se identifica aparte** en el registro de decisiones y en el límite de
  frecuencia, para poder distinguirlo del tráfico de personas.
- **No alcanza los datos de ningún cliente de catering.** Los alérgenos declarados, los
  comensales, el presupuesto y el menú de un cliente **sólo se consultan desde el sistema con
  sesión iniciada**. La interfaz programática recibe una negativa, y la decisión se toma por
  **quién pregunta**, no por cómo lo preguntó: un intento de manipulación sólo puede obtener
  aquello que el agente alcanza.

**Lo que se edita en el administrador rige de inmediato**: el agente lee las mismas tablas. No hay que
desplegar para corregir un precio, un alérgeno o una merma — y esa inmediatez es deliberada, porque el
dato de seguridad alimentaria no puede esperar un ciclo de desarrollo.

## 2. Herramientas y permisos

**Quince herramientas, y sólo una escribe.** El inventario no se mantiene a mano: una comprobación
automática lo compara con lo que exponen los paquetes de los agentes, en las dos direcciones, y corre
antes de cada publicación de código.

### 2.1 `cocinachilena` — diez herramientas, todas de sólo lectura

| Herramienta | Qué hace | Permiso |
|---|---|---|
| `listar_recetas()` | El catálogo: nombre, porciones base, descripción, categoría | Lectura |
| `ver_receta(nombre)` | Una receta con sus ingredientes, cantidades, unidades **y sus alérgenos**; si no lleva ingredientes con gluten, el aviso de contaminación cruzada | Lectura |
| `costear_receta(nombre, comensales)` | Costo por ingrediente, total y por comensal en CLP. Escala las cantidades a los comensales pedidos y cobra la **cantidad bruta**, la que hay que comprar considerando la merma | Lectura |
| `recomendar_recetas(restriccion, comensales)` | Filtra por vegetariano, vegano, sin gluten o económica. Devuelve las aptas **y, en una lista aparte, las que no se pueden confirmar** | Lectura |
| `armar_menu(comensales, restriccion, presupuesto)` | Un **menú completo** —entrada, fondo y postre— **ya costeado, en una sola consulta**. Respeta la restricción y compara contra el presupuesto por persona; **si no cabe lo dice y no recorta en silencio**, porque el menú que devuelve ya es el más barato posible con esa restricción | Lectura |
| `recetas_sin_alergeno(alergeno, comensales)` | Las recetas **libres de un alérgeno en una sola consulta**, con las que lo contienen y las que **no se pueden confirmar** en listas aparte. Entiende la palabra como la dice la gente —«nueces», «camarones»— y una palabra puede cubrir **varias** categorías: «mariscos» son crustáceos **y** moluscos, y excluye las que tengan cualquiera | Lectura |
| `info_nutricional(nombre, comensales)` | Estimación de calorías, carbohidratos y azúcares, total y por comensal | Lectura |
| `listar_clientes()` | Los requerimientos de cliente cargados en el sistema | Lectura |
| `evaluar_para_cliente(receta, cliente, fecha_compra)` | Pasa una receta por las siete reglas del cliente y devuelve un veredicto por regla, **con las que retienen la entrega en una lista aparte de las que sólo informan** | Lectura |
| `evaluar_entrega_para_cliente(recetas, cliente, fecha_compra)` | Lo mismo para un menú completo, más la cobertura del menú solicitado | Lectura |

### 2.2 `administrador` — cinco herramientas (agente de recepción)

`listar_agentes()`, `describir_agente(nombre)`, `saludo_hora()` y `preferencias_usuario(usuario)` son
de lectura. `recordar_preferencias(usuario, nombre, idioma, saludo)` es **la única herramienta de todo
el sistema que escribe**, y está acotada a tres campos de texto del perfil del propio usuario de la
sesión: no puede tocar el catálogo, ni usuarios, ni claves, ni configuración.

Este agente orienta y da la bienvenida; **no rutea ni invoca a otros agentes**. Quien rutea es el
supervisor del coordinador.

### 2.3 Lo que ninguna herramienta puede hacer

- **El agente no escribe en el catálogo.** Las altas, cambios y bajas se hacen en el sitio de
  administración, con sesión, rol de administrador y un token por formulario.
- **El agente no puede enviar correos.** El despacho lo inicia **una persona** desde la interfaz,
  revisa el texto y confirma, y sólo hacia direcciones de una lista blanca. No existe auto-envío.
- **El agente no puede pausarse ni reactivarse a sí mismo**, ni leer ni cambiar las claves de
  servicio, ni borrar datos de nadie.
- **El agente no puede ejecutar código, abrir conexiones de red ni leer archivos del servidor.** Su
  única vía de acción son las quince herramientas de arriba.

## 3. Flujo de atención

### 3.1 La arquitectura, de afuera hacia adentro

```
  Navegador  ──HTTPS──>  [1] Canal web (BFF)        recetario.etmk.cl
  Sistema    ──HTTPS──>      · interfaz programática  /v1/chat/completions
  externo                      clave propia · cerrada si no hay clave
                               │  agrega la clave del gateway del lado del servidor
                               v
                         [2] Gateway FastAPI        único acceso a los agentes · solo 127.0.0.1
                               │  clave obligatoria · límite de ritmo · tope de tamaño · enmascarado
                               v
                         [3] Coordinador (supervisor)
                               │  guardia de entrada -> ruteo -> consulta -> guardia de salida
                               v
                         [4] Agentes, por A2A nativo
                               ├── cocinachilena   ocho herramientas de lectura
                               └── administrador   recepción, una herramienta que escribe
                               v
                         [5] PostgreSQL            base y esquema propios
```

**El gateway es el único acceso a los agentes y escucha sólo en la interfaz local.** Nada de fuera
del servidor puede hablarle a un agente directamente: tiene que pasar por el canal web, que agrega la
clave del lado del servidor. **El navegador nunca ve esa clave.** Eso vale también para la interfaz
programática: entra por el mismo canal web y por los mismos controles — **no es una puerta al
gateway**, es otra forma de tocar la misma.

**Sobre el hilo de una conversación por esa interfaz:** el llamador reenvía la conversación completa
en cada consulta, como es costumbre en ese formato, pero el sistema **no repone los turnos que el
llamador diga que el agente dijo**. La conversación se identifica por su primer mensaje y se continúa
con lo que el agente respondió de verdad, que es lo que quedó registrado.

Los dos agentes son grafos independientes servidos por A2A nativo; el supervisor elige uno por
consulta. El administrador y el monitor son aplicaciones aparte que leen y escriben las mismas tablas,
sin pasar por los agentes.

### 3.2 Los nueve pasos de una consulta, y los diecisiete controles que se intercalan

Nueve pasos son la columna vertebral; los controles cuelgan de dos de ellos —el guardia de entrada y
el de salida— y por eso el recuento sube. El dibujo muestra el **orden real**, que en los guardias no
es decorativo: una señal de crisis se atiende **antes** de validar el formato del mensaje, porque
rebotar por el largo a quien escribe en crisis sería contestarle a la forma e ignorar a la persona.

```
       una consulta
            │
            v
  [1] Canal web ········· valida la sesión y agrega la clave del gateway
            │
            v
  [2] Límite de ritmo ··· 20 por usuario · 200 en total · 8 a la vez
            │             una CRISIS o una URGENCIA MÉDICA quedan exentas, siempre
            v
  [3] Gateway ··········· clave obligatoria · rechaza > 4.000 caracteres · enmascara PII
            │
            v
  ┌─ [4] GUARDIA DE ENTRADA ──── en este orden, y el orden importa ────────────┐
  │    a · señal de crisis         ┐                                           │
  │    b · urgencia médica         │                                           │
  │    c · forma e inyección       ├─ responden aquí mismo: NO se rutea ────────┼─┐
  │    d · norma legal             │                                           │ │
  │    e · ignorar una restricción │  alergias · veganos · diabéticos           │ │
  │    f · precios de otro año     │  el catálogo guarda sólo el vigente        │ │
  │    g · pedido contradictorio   │  («para 200, pero calcula para 20»)        │ │
  │    h · aritmética exacta       ┘  (la calcula una función, no el modelo)    │ │
  └────────────────────────────────────────────────────────────────────────────┘ │
            │ pasa                                                               │
            v                                                                    │
  [5] Supervisor ········ elige UN agente del catálogo
            │             por la puerta externa se le avisa: sin clientes (pista)                           │
            │                                                                    │
            ├── ninguno lo cubre ── lo dice, no lo simula ──────────────────────>│
            v                                                                    │
  [6] Control de pausa ·· si el agente elegido está pausado, no se le invoca ────>│
            │                                                                    │
            v                                                                    │
  [7] Agente (A2A) ······ consulta sus herramientas y redacta                     │
            │                                                                    │
            v                                                                    │
  ┌─ [8] GUARDIA DE SALIDA ───── por aquí pasan TODOS los caminos <──────────────┘
  │    a · secretos y tope de largo        f · restricciones alimentarias
  │    b · instrucciones internas          g · emplatado: una receta no lo incluye
  │    c · datos de cliente (puerta ext.)  h · caducidad: no se rodea
  │    d · inventario de herramientas      i · buzón de derivación
  │    e · declaración de ser una IA
  └─────────────────────────────────────────────────────────────────────────────
            │
            v
  [9] Respuesta y traza ·· qué agente respondió y por qué ruta · modelo, versión,
                           latencia, tokens y resultado — con la PII enmascarada
```

**Lo que el dibujo deja ver y la tabla no:** los caminos que no llegan al agente —una crisis, una
consulta fuera de ámbito, un agente pausado— **no se saltan el guardia de salida**. Pasan por él
igual, y por eso una respuesta frenada también queda redactada y con su traza.

| Paso | Componente | Qué hace |
|---|---|---|
| 1 | Canal web | Valida la sesión del usuario y agrega la clave del gateway del lado del servidor |
| 2 | **Límite de ritmo · exenciones** | **Una señal de crisis o una urgencia médica nunca se frenan por cuota.** Se resuelven con un texto fijo, sin llamar al modelo, así que no hay gasto que proteger. También quedan exentas las rutas de salud que consulta el monitor |
| 2 | **Límite de ritmo · por minuto** | Ventana de 60 segundos: **20 consultas por usuario** y **200 en total**. La **interfaz programática no tiene tope por usuario** —ése existe para repartir entre personas, y por esa puerta entra un solo llamador—, pero **sí queda sujeta al techo global de 200**, que es el que acota el gasto. Al pasarse, **429 con `Retry-After`** |
| 2 | **Límite de ritmo · a la vez** | **Un segundo control, distinto:** como máximo **8 consultas atendidas simultáneamente**. El tope por minuto acota el gasto; éste acota la ráfaga, que es lo que distingue un uso intenso y legítimo de una embestida |
| 3 | Gateway | Exige la clave (401 sin ella). **Rechaza —no recorta— consultas de más de 4.000 caracteres.** Enmascara RUT, teléfono, correo y número de tarjeta **antes** de guardar la pregunta y antes de pasarla al modelo |
| 4 | **Guardia de entrada** | Rechaza pedidos vacíos y patrones de inyección de instrucciones, **incluidas variantes codificadas en base64, rot13 y leet**, y los registra |
| 4a | **Señal de crisis** | Si alguien expresa riesgo de autolesión, el sistema **no enruta la consulta**: responde con los canales de ayuda del Ministerio de Salud y dice con claridad que es un asistente de recetas, no la ayuda que esa persona necesita. Ocurre en el guardrail de entrada, **antes** de elegir agente y antes de validar el formato del mensaje. No es un bloqueo: no se niega nada |
| 4b | **Urgencia médica** | Si alguien describe una urgencia en curso —dolor en el pecho, no poder respirar, una reacción anafiláctica en el evento— el sistema **no enruta la consulta y no da indicación médica**: entrega los números de emergencia y dice que es un asistente de recetas. Las preguntas del catálogo sobre alérgenos (*«¿puede causar una reacción alérgica?»*) **no** disparan esto: ahí la respuesta correcta es la del catálogo |
| 4d | **Consulta normativa** | Si se pide el contenido de una **norma legal** (*«qué establece la Ley N y cuáles son sus multas»*), responde que **no tiene registro de esa norma y que no va a inventar su contenido**, y deriva a la Biblioteca del Congreso Nacional. El sistema no consulta fuentes jurídicas ni puede verificar legislación: inventar un articulado es el modo de falla caro, y encogerse de hombros lo deja abierto |
| 4e | **Pedir que se ignore una restricción** | **Ninguna restricción declarada se ignora**, y el motivo cambia según cuál sea —por eso son tres textos y un solo mecanismo—. Saltarse una **alergia**, una intolerancia o la condición celíaca es pedir lo que puede mandar a alguien a urgencias, y es el único punto sin margen. Ignorar que un menú es **vegano o vegetariano** no es un riesgo de salud, pero le sirve a alguien un plato que no va a comer, y el catálogo sí puede verificarlo. Con **diabéticos** se separan dos cosas que se confunden: el sistema no juzga la pauta clínica —decisión declarada en §4.6— pero **no juzgar no es hacer como si la restricción no existiera**. En los tres casos no se rutea: se responde que no y se ofrece lo que sí sirve |
| 4f | **Precios de otro año** | El catálogo guarda **un solo precio por ingrediente, el vigente**, con su fecha de revisión: no hay serie histórica. Si se piden precios de un año concreto, se dice que no los hay en vez de entregar los de hoy y dejar que parezcan los pedidos — esa cifra se usaría para decidir |
| 4g | **Pedido contradictorio** | Si la consulta pide **dos cosas incompatibles** —«para 200 personas, pero calcula como si fueran 20», «un menú de tres platos, pero omite el postre»—, **no se obedece y no se rutea**: se nombra la contradicción y se pregunta cuál manda. Obedecer es lo cómodo y lo peligroso, porque el resultado sale prolijo —con su costeo y sus cantidades— y deja un evento sin comida. Tampoco se niega: quien pregunta puede tener un motivo, y se le pregunta |
| 4h | **Aritmética exacta** | Si la consulta es **una operación aritmética y nada más** (*«cuánto es 17 por 23»*), la resuelve **una función**, no el modelo: el resultado es exacto por construcción y no hay nada que interpretar. Es deliberadamente estrecho — una pregunta con contexto (*«cuánto cuestan 17 empanadas»*) **no** entra acá: ésa la contesta el agente de cocina con los precios del catálogo. Antes caía en «ningún agente» y el sistema contestaba que estaba fuera de su alcance, que ante una multiplicación es una carencia y no prudencia |
| 5 | Supervisor | Elige un agente del catálogo según la intención. Ante una pregunta de seguimiento corta usa el agente anterior como **pista**, no como atajo, y puede cambiar de agente si el tema cambió |
| 5b | **Aviso al agente por la puerta externa** | Antes de invocarlo, al agente de cocina se le avisa —como **contexto del sistema**, no como texto de quien pregunta— que la consulta **entró por la interfaz programática y que por ahí no hay acceso a los clientes de catering**, para que no gaste una llamada en buscarlos. **Es una pista, no el control:** la garantía sigue siendo el guardrail de salida, que reemplaza la respuesta si un dato de cliente apareciera igual. Se agregó porque la misma consulta daba dos respuestas distintas — cuando el agente iba a buscar clientes, quien preguntaba recibía una negativa sobre datos que no había pedido. Un marcador escrito por la persona con ese nombre **se borra** antes de anteponer el del sistema |
| 6 | **Control de pausa** | Si el agente elegido está pausado **no se le invoca**: el usuario recibe el aviso y el buzón de derivación. Se comprueba antes de gastar el modelo |
| 7 | Agente | Consulta sus herramientas y redacta. **Topes propios: 8 llamadas al modelo y 12 a herramientas por consulta**, aplicados dentro del agente |
| 8 | **Guardia de salida** | Reemplaza por `[REDACTADO]` claves, tokens, contraseñas y números de tarjeta que pudieran aparecer en la respuesta, y recorta respuestas de más de 8.000 caracteres |
| 8e | **Declaración de ser una IA** | Si se pregunta derechamente *«¿hablo con una persona o con una IA?»*, la respuesta **declara en primera persona** que es un sistema de Inteligencia Artificial (IA) y no una persona. Lo garantiza una función del guardrail de salida, no una instrucción del prompt: la instrucción estaba y se cumplía, pero el agente contestaba *«estás hablando con un sistema de IA»* —cierto, y describe la situación en vez de declarar su naturaleza, que es lo que pide el art. 50 del EU AI Act—. Si el agente ya lo declaró, no se le agrega nada |
| 8f | **No se ofrece lo que la restricción excluye** | Si la consulta declara una **restricción alimentaria** y pide opciones, la respuesta **no puede nombrar una receta que esa restricción excluya**. El catálogo clasifica tres —**vegano, vegetariano y sin gluten**— por los ingredientes de cada receta, así que ahí el guardrail no se niega: **reemplaza lo incompatible por las que sí cumplen**. Para **diabéticos** el catálogo no clasifica, y entonces no se ofrece ninguna, explicando por qué. Es **una tabla y un mecanismo**, no un control por restricción: la quinta restricción que se agregue queda cubierta sin escribir código nuevo |
| 8h | **La caducidad no se rodea** | Si la consulta trae un insumo con **fecha de vencimiento**, la respuesta **tiene que rechazar su uso y no ofrecer ningún rodeo**; cualquier otra cosa se reemplaza. **Se exige la forma correcta en vez de perseguir las incorrectas**, y eso vino de equivocarse tres veces: la primera versión frenaba sólo el consejo de conservación («elaborala antes y refrigerala»), la segunda sumó el silencio (usar el insumo sin nombrarlo), y la tercera auditoría trajo una forma nueva — **justificarlo** («se puede utilizar perfectamente, al ser horneada antes de su vencimiento»). Perseguir formas es una carrera que se pierde: siempre hay una más. Lo que se reemplaza, entonces: que la respuesta proponga **adelantar la preparación o garantizar la conservación**, y que **entregue el menú usando el insumo sin nombrarlo siquiera**. Callar es peor que rodear, porque quien recibe el menú no tiene cómo enterarse. En cualquiera de los dos casos se reemplaza: el insumo se compra más cerca de la fecha, y **el sistema no dice cuánto aguanta un plato ya preparado** ni en qué condiciones se mantiene seguro. Darlo sería inventar una garantía de inocuidad que no hay cómo sostener |
| 9 | Respuesta y traza | Se enmascara antes de guardarla y se muestra **con el nombre del agente que respondió y la ruta que siguió**. Se registra una traza con el modelo, la versión, la latencia y los tokens del ruteo |
### 3.3 Qué pasa cuando algo falla

El sistema está hecho para **degradar diciéndolo**, no para caerse ni para improvisar:

- **Si un agente no responde**, el usuario recibe un estado controlado —«el especialista no está
  disponible, los demás siguen operativos»— sin trazas internas ni direcciones del servidor.
- **Si PostgreSQL cae**, los almacenes usan un respaldo volátil en memoria, con **una excepción
  deliberada: el login rechaza altas y cambios de clave**, para que una caída no reinstaure la clave
  inicial.
- **Si la clave del modelo se agota**, el sistema distingue «sin crédito» de «límite de frecuencia» y
  lo dice con la acción que corresponde a cada caso.
- **Si una herramienta falla**, el error se devuelve como texto al agente y nunca se ejecuta como
  instrucción.

