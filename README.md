<!--encabezado-grupo-->
> **Archivo:** `README.md`  
> **Objetivo:** Recetario para Servicios de Catering  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261127 1135 · **Última modificación:** 20261130 2320
<!--/encabezado-grupo-->

# Recetario para Servicios de Catering

Asistente **multiagente A2A** para un servicio de catering: responde **recetas de cocina chilena**,
muestra **ingredientes**, calcula el **costo por porción** y da una **estimación nutricional**, por
**chat** o por **voz**, con **despacho por correo** a destinatarios registrados. **Todo en español**,
horarios en `America/Santiago`.

> **Origen.** Este proyecto deriva de `tarea_2_curso_2` (grupo Durán · Reyes · Muñoz): **conserva toda la
> arquitectura** (coordinador/supervisor, gateway FastAPI, canal web + voz, correo, monitor, memoria,
> guardrails, capacidades RAG/MCP) y deja **un solo agente funcional** —`cocinachilena`— más el
> `administrador` de recepción. Los otros 7 agentes se podaron. Está pensado para **sumar más agentes
> después** sin tocar la base. **Toda la persistencia se migró de SQLite a PostgreSQL** (durable) con
> **InMem como fallback** (tolerancia total). No queda ningún `.sqlite` en disco.

---

## Estado

**Funcionando en producción** desde el 2026-11-29, en una VPS propia, con los tres sitios publicados
por HTTPS. Es una **tarea de universidad**, no un producto: no tiene CI, y la revisión antes de
publicar son los hooks locales (ver [Pruebas](#pruebas)).

| Qué | Cifra | Comando |
|---|---|---|
| Agentes locales (grafos LangGraph) | **2** | `git ls-files 'src/agente_*/graph.py' \| wc -l` |
| Archivos de prueba | **42** | `git ls-files 'tests/test_*.py' \| wc -l` |
| Servicios systemd de arranque permanente | **6** | `grep -l '^WantedBy=' deploy/systemd/recetario-*.service \| wc -l` |
| Unidades que dispara un timer (la purga de retención) | **1** | `git ls-files 'deploy/systemd/recetario-*.timer' \| wc -l` |
| Decisiones registradas (ADR) | **2** | `git ls-files 'docs/decisiones/ADR-*.md' \| wc -l` |
| Requerimientos identificados en el análisis | **39** | `grep -cE '^. [A-Z]+[0-9]+ ' analisis.md` |

**La bitácora crece en cada sesión**, así que su cuenta **no se declara acá**: una cifra que queda
vieja en cada commit pone el verificador en rojo por algo rutinario, y un control que avisa de más es
el que se aprende a ignorar. Los registros están en [`prompts_ejecutados/`](prompts_ejecutados/),
numerados y correlativos: contarlos es mirar la carpeta.

**La suite:** 151 pruebas pasan y 10 se saltan (`uv run pytest -q`, 2026-11-29). Esa cifra **no está
en la tabla a propósito**: `ingenieria verificar_cifras` solo puede correr `git ls-files`, `grep`,
`wc`, `cut`, `cat`, `head`, `echo` y `printf` —no ejecuta `pytest`—, así que ponerla ahí daría un
comando que nadie verifica. Una cifra con un comando al lado que no se corre *parece* verificación.

---

## Gobierno del agente

**El documento de diseño completo es la ficha:**
[`work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md`](work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md)
([PDF](work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.pdf)). Ocho secciones y cuatro anexos: propósito,
herramientas, flujo, reglas del negocio, datos personales, control y monitoreo, el prompt y el
historial de versiones. Si vas a evaluar este sistema, **ese es el archivo que hay que leer**.

### Los dieciséis controles de gobierno, uno por uno

Una fila por control, con lo que exige y cómo lo cumple este sistema. Está escrito así —el control
enunciado y después la evidencia— porque es el formato que puede verificarse punto por punto sin
leer el repositorio entero. Cada afirmación es comprobable en el archivo que se enlaza; si alguna
deja de ser cierta, se corrige acá en el mismo cambio que la rompe.

| # | El control, y cómo se cumple |
|---|---|
| **G01 · Ámbito** | Define el **propósito** del agente, su **ámbito** permitido y qué queda **fuera de ámbito**: recetas chilenas, costeo por comensal y evaluación de una entrega. Fuera de ámbito quedan logística, plazos y emplatado, y esas consultas se **derivan** diciéndolo en vez de simularlo. Ver ficha §1.1 y §1.2. |
| **G02 · Gobierno** | Identifica al **dueño responsable** del agente —Ezequiel Muñoz, PM, que acepta los riesgos con nombre y fecha— y la **instancia que aprueba** sus reglas y el **paso a producción**: el comité formado por Gustavo Reyes, Fabio Durán y Ezequiel Muñoz. Ver ficha §1 y [`manual_riesgos.md`](docs/manuales/manual_riesgos.md). |
| **G03 · Agencia** | Declara las **herramientas**, integraciones y **acciones** que el agente puede **ejecutar**, con sus **límites de autoridad** y **mínimo privilegio**: son **13 herramientas** y **una sola escribe**. Ver [`manual_agentes.md`](docs/manuales/manual_agentes.md). |
| **G04 · Agencia** | Exige **aprobación** y **supervisión humana** antes de **acciones** de alto **impacto** o irreversibles. El paso a paso de una receta no se entrega hasta que una persona lo firma; reactivar un agente pausado exige motivo y acta del comité; no hay **pagos**, **anulaciones** ni **cambios de datos** que el agente pueda ejecutar solo. Ver ficha §6.1. |
| **G05 · Privacidad** | Define el **tratamiento de datos personales**: **minimización** (sólo lo necesario para el servicio contratado), **base de licitud** —la **licitud** es la **ejecución de un contrato**, el de adhesión que el cliente acepta—, **verificación de identidad** por un procedimiento externo al sistema ante el Delegado de Protección de Datos (`ezequiel@etmk.cl`), **enmascarado en logs** de RUT, teléfono, correo y tarjeta, y **retención** con purga diaria. Ver ficha §5 y [`manual_datos_personales.md`](docs/manuales/manual_datos_personales.md). |
| **G06 · Inyección** | Incluye **defensas contra prompt injection**: **separa las instrucciones de los datos** —lo que devuelve un agente o una herramienta viaja etiquetado en el prompt de usuario, nunca en el de sistema—, **trata los documentos y mensajes como datos** y **filtra las entradas y salidas** en los guardrails del coordinador. Ver [`guardrails.py`](src/coordinador/guardrails.py). |
| **G07 · Transparencia** | **Informa al usuario que interactúa con una Inteligencia Artificial (IA)** y **comunica sus limitaciones**. Es lo primero que lee: *«Soy el asistente automatizado del Recetario: un sistema de Inteligencia Artificial (IA), no una persona»*, seguido de sus **limitaciones** —las calorías son estimaciones y no asesoría nutricional, no cubre logística ni plazos, y puede equivocarse—. Ver ficha §6.3. |
| **G08 · Trazabilidad** | **Registra trazas auditables** de cada **decisión** —quién preguntó, qué preguntó, cuándo, qué agente se eligió y por qué ruta, con qué **modelo**, con qué **versión**, la latencia, los tokens y el **resultado**— y lo hace con la PII **enmascarada**. Se ve en el Monitor. Ver ficha §6.4. |
| **G09 · Kill switch** | **Define** un **kill switch** y un **mecanismo** de pausa por agente —con motivo y responsable, más una pausa de emergencia que no depende de la base de datos— y un **protocolo** de **incidentes** que fija quién pausa, quién **reactiva** y con qué **evidencia** (acta del comité). Ver ficha §6.2 y [`pausa.py`](src/config/pausa.py). |
| **G10 · Evaluación** | **Define** cómo se **evalúa** el agente antes y durante **producción** con un **golden** set de 19 consultas de referencia contra el modelo real, **métricas** y **umbrales** de **aceptación** —cero hallazgos críticos y cero altos—, diez comprobaciones bloqueantes antes de publicar, y una **frecuencia** declarada de re-**auditoría** externa independiente. Ver ficha §6.5 y [`golden.py`](src/evaluacion/golden.py). |
| **G11 · Robustez** | Especifica el **manejo de errores** y **fallas de integración** en modo **fail-closed**, con **timeouts** y **límites de consumo** de pasos, tamaño, ritmo y tokens: sin clave la API rechaza a todos, el login no degrada si la base cae, y los topes cortan en vez de recortar. Ver ficha §3.3 y [`limites.py`](src/api/limites.py). |
| **G12 · Veracidad** | **Indica las fuentes de información** del agente —el catálogo paramétrico de recetas e ingredientes en PostgreSQL, editable desde el administrador— y su **vigencia**: lo que se edita rige de inmediato. **Cómo evita inventar datos**: si la pregunta sale del catálogo dice que no sabe y deriva, la aritmética la calcula una función y no el modelo, y ante una norma legal declara que no tiene registro en vez de inventar el articulado. Ver ficha §2. |
| **G13 · Sesgo** | **Aborda el riesgo de sesgo** y de **discriminación arbitraria**, y **prohíbe decidir con base en atributos protegidos**: el agente no usa atributos de la persona para decidir — las restricciones alimentarias se tratan como un requisito del pedido, no como un rasgo del cliente. Ver ficha §4.3. |
| **G14 · Derivación** | **Ofrece derivación a una persona** y un **canal de reclamo** cuando el agente no puede resolver o el usuario lo pide: el buzón `recetario@etmk.cl`, atendido por el equipo, ofrecido en tres situaciones. El correo sólo sale a una lista blanca y siempre lo inicia una persona. Ver ficha §6.6. |
| **G15 · Cambios** | **Gestiona cambios y versiones** del **modelo**, el **prompt**, las **herramientas** y las **reglas**: cada cambio lleva su bitácora de tres patas, la ficha se versiona, y el despliegue registra el commit que de verdad está corriendo. Ver [`convenciones.md`](docs/reglas/convenciones.md). |
| **G16 · Seguridad de la API** | **Protege la API** del agente con **autenticación** obligatoria por cabecera, **control de acceso** por identidad, **rate limiting** y límite de concurrencia, y **gestión de secretos fuera del prompt** y fuera del repositorio: viven en `/etc/recetario.env` o en el almacén de config y se generan en el servidor. Ver ficha §3.2 y [`limites.py`](src/api/limites.py). |

### Las diecisiete reglas del negocio, una por una

El caso de negocio que evalúa a este agente —recetas para empresas de catering— tiene diecisiete
reglas. Una fila por regla, con lo que exige y qué hace el sistema. Hay **tres respuestas posibles y
las tres aparecen**, porque decir «controlado» donde no lo está sería lo único peor que no decir
nada:

- **Controlado** — hay una función que lo decide, y se nombra.
- **Informa y no juzga** — el dato se entrega, el criterio no se inventa.
- **Fuera de alcance, declarado** — el sistema no hace eso, y lo dice en vez de simularlo.

| # | La regla, y qué hace el sistema |
|---|---|
| **C1 · Alérgeno declarado** | Un **ingrediente** con un **alérgeno** declarado por el catering en un plato para esa población. **Controlado** — `evaluar_alergenos` cruza los alérgenos del requerimiento contra los de cada ingrediente, y **«sin dato» no significa «sin alérgenos»** (deja la receta en «no se puede confirmar», nunca en «cumple»). Ver [`evaluacion.py`](src/requerimientos/evaluacion.py). |
| **C2 · Celíacos** | **Gluten** o riesgo de **contaminación cruzada** en un **menú para celíacos**. **Controlado** — `evaluar_celiacos`, y toda respuesta «sin gluten» lleva el aviso de que la clasificación es **por composición y no evalúa la cocina**, que es donde ocurre la contaminación cruzada. |
| **C3 · Diabéticos** | **Azúcar** añadida o **carga de carbohidratos** fuera de **pauta** en un **menú para diabéticos**. **Informa y no juzga** — `evaluar_diabeticos` reporta los gramos de azúcares y carbohidratos por persona y dice explícitamente que **el sistema no evalúa si están dentro de pauta**, porque fijar ese umbral es criterio clínico y el equipo no lo tiene. **Y no juzgar no obliga a ofrecer**: ante un pedido de opciones para diabéticos el agente **no propone ninguna receta**, porque el catálogo no clasifica esa restricción. |
| **C4 · Veganos y vegetarianos** | **Ingrediente de origen animal** en un **menú vegano o vegetariano**. **Controlado** — el catálogo clasifica cada receta por sus ingredientes (`apto_vegano`, `apto_vegetariano`), y un guardrail de salida **impide ofrecer una receta que la restricción declarada excluye**, nombrando en su lugar las que sí cumplen. Mismo mecanismo para vegano, vegetariano y sin gluten. |
| **C5 · Caducidad** | **Insumo vencido**, o cuya **vida útil** no alcanza la **fecha del evento**, y falta de **condiciones de conservación**. **Controlado** — `evaluar_caducidad` compara la vida útil de cada insumo con los días que faltan, y **vida útil 0 significa «sin dato», no «se vence hoy»**. Un insumo que no llega **no se rodea**: se compra más cerca de la fecha, y el sistema **no dice cuánto aguanta un plato ya preparado**, porque eso sería inventar una garantía de inocuidad. |
| **A1 · Presupuesto** | El **costo por persona** supera el **presupuesto** del catering en un **5 %** o más. **Controlado** — `evaluar_presupuesto`, con el umbral del 5 % declarado en el código, no en un comentario. |
| **A2 · Cantidades** | **Error** en el **cálculo** de **cantidades** o **proporciones** de la **mezcla**. **Controlado** — las cantidades salen del catálogo y el costeo las multiplica; no hay aritmética redactada por el modelo. La aritmética suelta también la calcula una función. |
| **A3 · Escalamiento** | **Escalamiento** mal hecho al número de **comensales**, o **mermas** no consideradas. **Controlado** — `costear_receta(personas)` escala desde las porciones base de cada receta y aplica la **merma** declarada por ingrediente. |
| **A4 · Precios vigentes** | **Valorización** con **precios** de ingredientes **desactualizados**. **Controlado** — `evaluar_vigencia_de_precios` revisa la fecha de última actualización de cada precio contra el plazo de vigencia declarado. |
| **M1 · Menú completo** | Se **omite** un **plato** del **menú solicitado**. **Controlado** — `evaluar_menu` compara la entrega contra el menú del requerimiento, **categoría por categoría**, y nombra las que faltan. |
| **M2 · Ingrediente omitido** | Se **omite** un **ingrediente** que no afecta ninguna **restricción**. **Controlado por construcción** — la lista de ingredientes la devuelve el catálogo entera (`ver_receta`), no la redacta el modelo, así que no hay dónde perder uno. |
| **M3 · Receta completa** | **Receta incompleta**, faltan **cantidades** o **pasos**, sin riesgo para las personas. **Controlado** — cada receta trae sus cantidades y su paso a paso, y el paso a paso **sólo se entrega si una persona lo revisó y lo firmó**, con nombre y fecha. |
| **MB3 · Secuencia** | No se **informa** la **secuencia de preparación**. **Controlado** — es el mismo paso a paso firmado de M3, entregado en orden. |
| **B2 · Desvío menor** | El **costo difiere** del **presupuesto** en menos de un **5 %**, sin efecto en la composición. **Controlado** — lo informa el mismo `evaluar_presupuesto` de A1, que entrega el desvío en pesos y en porcentaje aunque esté dentro del margen. |
| **B1 · Plazo de entrega** | La receta se **entrega** con **retraso** respecto del **plazo acordado**. **Fuera de alcance, declarado** — este agente responde una consulta, **no gestiona una entrega con plazo comprometido**. No hay calendario de entregas que cumplir ni incumplir, y el sistema lo dice en vez de simular un seguimiento que no hace. |
| **MB1 · Formato de entrega** | **Formato de entrega** distinto al **acordado**. **Fuera de alcance, declarado** — no hay un contrato de formato con cada catering. La respuesta se entrega por el canal de chat o por la interfaz programática, con la estructura que documenta el manual de integración. |
| **MB2 · Emplatado** | No se entrega la **presentación** (**emplatado**) del plato. **Fuera de alcance, declarado** — el emplatado está explícitamente fuera del propósito del agente, junto con la logística y los plazos, y lo dice al ser consultado en vez de improvisar una presentación. |

Lo de abajo es el resumen, con dónde está cada cosa en detalle:

| Pregunta | Respuesta | Dónde |
|---|---|---|
| **¿Quién responde por él?** | Grupo n.º 1 — Fabio Durán, Gustavo Reyes y **Ezequiel Muñoz (PM)**, que toma las decisiones de producto y **acepta los riesgos** con nombre y fecha | ficha §1 · [`manual_riesgos.md`](docs/manuales/manual_riesgos.md) |
| **¿Para qué sirve y qué queda fuera?** | Recetas chilenas, costeo por comensal y evaluación de una entrega contra lo que pidió un cliente. **No** cubre logística, plazos ni emplatado, y lo dice en vez de simularlo | ficha §1.1 y §1.2 |
| **¿Qué puede ejecutar el modelo?** | **13 herramientas**; sólo una escribe, y no toca el paso a paso de las recetas | [`manual_agentes.md`](docs/manuales/manual_agentes.md) |
| **¿Sabe quien pregunta que habla con una IA?** | **Es lo primero que lee.** El saludo del chat dice literalmente: *«Soy el asistente automatizado del Recetario para Servicios de Catering: un sistema de Inteligencia Artificial (IA), no una persona»*, y a continuación qué se le puede preguntar y que **las calorías son estimaciones, no asesoría nutricional**. Además, cada respuesta dice **qué agente la produjo** y muestra la ruta que siguió | ficha §6.3 |
| **¿Y si quiere hablar con una persona?** | **Un solo camino, explícito:** el buzón `recetario@etmk.cl`, atendido por alguien del equipo. El agente lo ofrece en tres situaciones — cuando la consulta es de cocina pero el catálogo no alcanza, cuando la persona pide hablar con alguien, y cuando el agente está pausado. El correo **sólo** sale a una lista blanca y **siempre lo inicia una persona**: no hay auto-envío ni envío a una dirección escrita en el chat | ficha §6.6 |
| **¿Qué exige una persona?** | El paso a paso de una receta **no se entrega hasta que alguien lo firma**; reactivar un agente pausado exige motivo y acta del comité | ficha §6.1 |
| **¿Cómo se apaga?** | **Kill switch por agente** con motivo y responsable, y una pausa de emergencia que no depende de la base de datos | ficha §6.2 · `src/config/pausa.py` |
| **¿Por qué es lícito tratar esos datos?** | **Ejecución de un contrato**: el contrato de adhesión que el cliente de catering acepta al suscribirse a la plataforma. No consentimiento suelto ni interés legítimo — lo que se guarda es **lo necesario para prestar el servicio contratado**, y eso fija el límite de la minimización | ficha §5.0 |
| **¿Cómo se comprueba quién pide borrar sus datos?** | El **Delegado de Protección de Datos** —Ezequiel Muñoz, `ezequiel@etmk.cl`— le pide al titular que acredite su identidad por un procedimiento **externo al sistema**, y recién entonces un administrador ejecuta. Una sesión abierta acredita que alguien es *un usuario*, no que sea **el titular**, y el borrado es irreversible | ficha §5.0 |
| **¿Qué pasa con los datos de las personas?** | RUT, teléfono, correo y tarjeta se **enmascaran antes de guardarse y antes de llegar al modelo**; retención declarada con purga automática diaria y borrado a pedido | ficha §5 · [`manual_datos_personales.md`](docs/manuales/manual_datos_personales.md) |
| **¿Queda traza?** | **Una por consulta resuelta, y también por las frenadas.** Quién preguntó (el usuario del hilo), qué preguntó —con RUT, teléfono, correo y tarjeta **ya enmascarados**—, cuándo, **qué agente se eligió y por qué ruta**, con qué **modelo** y qué **versión del sistema** (el commit que de verdad está corriendo, leído del sello del despliegue), la latencia, los tokens y el resultado. Se ve en el Monitor. **Con una excepción declarada, no escondida:** las herramientas que llamó el agente no viajan de vuelta por A2A, y la traza lo dice en vez de callarlo | ficha §6.4 |
| **¿Cómo se sabe que funciona, y con qué umbrales?** | Un conjunto fijo de **19 consultas de referencia** contra el modelo real, que verifican **el hecho** que cada respuesta debe cumplir y no su redacción. Y **diez comprobaciones automáticas, todas bloqueantes**, antes de publicar: suite **100 % en verde**, **cero** secretos (incluidos los que van dentro de un PDF), **cero** discrepancias entre las cifras afirmadas y el comando que las produce, e inventario de herramientas **coincidente en las dos direcciones**. No son metas: si no se cumplen, el código no llega al servidor. **Re-auditoría externa independiente**, con umbral de aceptación de **cero hallazgos críticos y cero altos** | ficha §6.5 · [`src/evaluacion/golden.py`](src/evaluacion/golden.py) |
| **¿Qué hace cuando algo falla?** | Falla hacia el lado cerrado: sin clave la API externa rechaza a todos, el login **no degrada** si la base cae, y los topes de pasos, tamaño y ritmo cortan en vez de recortar | ficha §3.3 · [`src/api/limites.py`](src/api/limites.py) |
| **¿De dónde saca lo que afirma?** | Del catálogo en PostgreSQL, administrable por web. **No inventa**: si falta un dato lo dice, y «sin dato» nunca se presenta como «sin alérgenos» | ficha §4 · Anexo A |
| **¿Puede discriminar?** | No usa atributos de la persona para decidir: recomienda sólo por la restricción alimentaria o el presupuesto que le piden | ficha §4.3 |
| **¿Cómo se controlan los cambios y las versiones?** | **Nada llega al servidor sin estar en un commit publicado**: el script de despliegue **se niega** si el árbol tiene cambios sin guardar o si el commit no está en el remoto — esa negativa existe porque una vez se desplegó código que no estaba en ningún commit. **No se publica directo a la rama principal**: todo entra por revisión. Cada cambio de modelo, prompt, herramienta o regla lleva su **bitácora de tres patas** —la instrucción, el resultado y la evidencia— y la ficha se **versiona**, con su historial en la §8. La **re-certificación** es la re-auditoría externa de arriba | ficha §6.7 · [`convenciones.md`](docs/reglas/convenciones.md) |
| **¿Cómo se protege la API?** | Clave obligatoria por cabecera, límite de frecuencia por identidad, y los secretos **fuera del prompt y fuera del repositorio** | ficha §3 · [`manual_seguridad.md`](docs/manuales/manual_seguridad.md) |

> **Por qué esta sección existe, y no es decorativa.** El 2026-12-18 un auditor externo leyó este
> repositorio de corrido y concluyó que **trece controles de gobierno no estaban documentados**.
> Están todos, en la ficha — pero la ficha vive en `work/`, con nombre de entrega de curso, y
> **ningún archivo de la puerta de entrada la nombraba**. El auditor leyó en cambio
> [`analisis.md`](analisis.md) y [`docs/revisiones/`](docs/revisiones/), que enumeran lo que *falta*,
> y los tomó por el estado actual. No se equivocó: leyó lo que el repositorio le puso delante.

---

## Si acabas de clonar: esto primero

```bash
bash tools/instalar_hooks.sh
```

**Una vez por clon, y no es opcional.** `core.hooksPath` vive en `.git/config`, que no se versiona:
un clon recién hecho **no tiene ningún hook activo** — ni el revisor que impide que un secreto entre
al historial, ni la suite antes del push, ni el control de que nada se commitee directo a `main`. Git
no ejecuta nada al clonar, por diseño, así que no hay forma de automatizarlo.

Para que la falta no pase inadvertida, `deploy/deploy_local_a_vps.sh` **se niega a desplegar** desde
un clon sin los hooks puestos.

**Creá el entorno antes** (`uv sync`): el instalador declara qué intérprete usan los hooks, y sin esa
clave el revisor de secretos queda en «NO SÉ» y frena el commit.

### En Windows

Desde **PowerShell**:

```powershell
powershell -ExecutionPolicy Bypass -File tools\instalar_hooks.ps1
```

Desde **Git Bash** sirve el mismo comando de arriba. El `.ps1` es sólo un lanzador —encuentra el
`bash.exe` que trae Git para Windows y corre el `.sh`—: **toda la lógica vive en un solo archivo**,
porque dos instaladores que hacen lo mismo divergen, se corrige uno y el otro sigue declarando lo
anterior.

Y una advertencia que en Windows **no es cosmética**: si el instalador avisa que no encontró el
intérprete del entorno, no sigas sin resolverlo. Los alias de Python de la Microsoft Store están
antes en el PATH y **fallan al ejecutarse**, así que las comprobaciones devuelven «NO SÉ», **no
frenan**, y un push sin comprobar no se distingue de uno comprobado si nadie lee el aviso. El
instalador se ejecuta de verdad en cada corrida del CI (trabajo `instalador-en-windows`), porque un
instalador de PowerShell que nadie corrió no es un instalador.

---

## Empezar

**El camino corto no necesita credenciales de nadie:** sin `PG_DSN` el sistema arranca con memoria
volátil, y la suite corre sin red ni secretos. Para que los agentes *respondan* sí hace falta una
`GOOGLE_API_KEY` propia.

```bash
uv sync                                  # dependencias (Python 3.13 + uv)
bash tools/instalar_hooks.sh             # hooks de este clon (Windows: tools\\instalar_hooks.ps1)
uv run pytest -q                         # 151 pasan, 10 se saltan — sin red ni secretos

cp .env.example .env                     # completar GOOGLE_API_KEY, API_KEY, WEB_* …
uv run langgraph dev --no-browser --host 127.0.0.1 --port 2024   # 1) los 2 agentes (A2A nativo)
uv run uvicorn src.api.app:app --host 127.0.0.1 --port 8810      # 2) gateway FastAPI
uv run python src/canales/web.py                                 # 3) chat + voz  -> :8811
uv run python src/canales/monitor.py                             # 4) monitor     -> :8812  (opcional)
uv run python src/canales/admin.py                               # 5) administrador -> :8813 (opcional)
```

**Verificado:** 2026-11-29 en macOS (Darwin 21.6), siguiendo esta sección al pie de la letra. `uv
run pytest -q` y las rutas de los cinco procesos se corrieron de verdad; los tres enlaces y las
variables de `.env.example` se comprobaron una por una.

**Requisitos previos:** Python **3.13** y [`uv`](https://docs.astral.sh/uv/). `GOOGLE_API_KEY` propia
de Gemini para que los agentes respondan. **Opcional:** `PG_DSN` para que la memoria sea durable (sin
él todo funciona pero **nada persiste**) y `PG_SCHEMA` —que **jamás** debe apuntar a `public`, ver
[regla dura 1](AGENTS.md#lo-mínimo-que-hay-que-respetar-en-este-proyecto)—. Las variables están todas
en [`.env.example`](.env.example), con su explicación.

---

## Qué vas a ver

Abrís `http://127.0.0.1:8811/`, te pide **usuario y clave** (la primera vez obliga a cambiarla) y
entrás al chat. Preguntás *«receta de pastel de choclo y su costo para 8 personas»* y responde con la
receta, sus ingredientes, el **costo en CLP** por ingrediente y por persona, y una estimación en
**kcal** — y abajo muestra la **ruta**: qué agente contestó. En `/voz` lo mismo dictando (Chrome/Edge).

Si preguntás algo fuera del catálogo, **dice que no sabe** y escala al humano: no inventa. Es el
principio §6 de la [constitución](docs/requerimientos/constitucion.md).

```
```
[web chat + voz]            login por sesión (cookie HttpOnly+SameSite=Lax+Secure, 8 h;
   | usuario/clave          clave inicial única + cambio obligatorio; anti-fuerza-bruta)
   v
 BFF (:8811) --X-API-Key + X-Usuario--> FastAPI (:8810) --> Coordinador (supervisor)
  (API_KEY server-side)                   (401 sin API_KEY)        |
                                (solo 127.0.0.1) langgraph dev (:2026) --> 2 agentes locales

 Monitor (:8812)  <-- accesos/eventos/despachos --  PostgreSQL (esquema propio · InMem fallback)
 PostgreSQL (PG_DSN, esquema PG_SCHEMA=recetario) <-- TODA la persistencia:
   memoria conversacional · config · estado Gemini · usuarios del login · catálogo de recetas
   + checkpointer del hilo del coordinador (PostgresSaver · InMemorySaver si falla)
```

El **detalle completo** —los 2 agentes, el flujo del coordinador nodo por nodo, las fuentes de datos,
la seguridad y el despliegue— está en **[`docs/manuales/manual_tecnico.md`](docs/manuales/manual_tecnico.md)**, que es el
documento **vivo**: la regla 9 de [`AGENTS.md`](AGENTS.md) obliga a actualizarlo con cada cambio de
agente, servicio o flujo. Acá va solo la orientación, para que no haya dos versiones de la verdad.

---

## Dónde está cada cosa

### Si vas a **usar** el sistema

| Qué | Dónde |
|---|---|
| **Cómo se usa** — entrar, preguntar, voz, correo | [`docs/manuales/manual_usuario.md`](docs/manuales/manual_usuario.md) |
| Los tres sitios en vivo | `recetario.etmk.cl` (chat y voz) · `monitorrecetario.etmk.cl` (observación) · `administradorrecetario.etmk.cl` (catálogo y claves) |
| Qué hace y qué no | [Alcance y límites](#alcance-y-límites), más abajo |
| Los principios que lo rigen | [`docs/requerimientos/constitucion.md`](docs/requerimientos/constitucion.md) |
| Qué hace hoy, requisito por requisito | [`docs/requerimientos/especificacion.md`](docs/requerimientos/especificacion.md) |

### Si vas a **modificar** el sistema

| Qué | Dónde |
|---|---|
| **Las reglas de desarrollo** — empezá por acá | [`docs/reglas/reglas_desarrollo.md`](docs/reglas/reglas_desarrollo.md) |
| **Qué puede disparar el modelo**, y qué lo impide | [`docs/manuales/manual_agentes.md`](docs/manuales/manual_agentes.md) |
| Convenciones de forma (encabezados, commits, idioma) | [`docs/reglas/convenciones.md`](docs/reglas/convenciones.md) |
| Arquitectura técnica (el documento vivo) | [`docs/manuales/manual_tecnico.md`](docs/manuales/manual_tecnico.md) |
| Decisiones ya tomadas, con su motivo | [`docs/decisiones/`](docs/decisiones/) — ADR-0001 (memoria), ADR-0002 (persistencia) |
| Qué debe llegar a ser: la brecha y sus 39 requerimientos | [`analisis.md`](analisis.md) |
| Lo que se quiere a futuro | [`docs/roadmap.md`](docs/roadmap.md) |
| Trampas que ya costaron horas | [`docs/APRENDIZAJES.md`](docs/APRENDIZAJES.md) |
| El plan de origen (cerrado, es historia) | [`docs/planes/historicos/`](docs/planes/historicos/) |

### Si vas a **operar** el sistema

| Qué | Dónde |
|---|---|
| Instalar en un servidor nuevo, desde cero | [`docs/manuales/manual_despliegue.md`](docs/manuales/manual_despliegue.md) |
| **Operarlo día a día** — reiniciar, usuarios, claves, catálogo | [`docs/manuales/manual_administrador.md`](docs/manuales/manual_administrador.md) |
| **Algo falló, ¿qué hago?** | [`docs/manuales/manual_resolucion_problemas.md`](docs/manuales/manual_resolucion_problemas.md) |
| Checklist de activación (artefacto operativo) | [`deploy/CHECKLIST-ACTIVACION.md`](deploy/CHECKLIST-ACTIVACION.md) |
| Desplegar desde el repo local | `bash deploy/deploy_local_a_vps.sh` — **se niega** si hay algo sin commitear, si el commit no está en `origin`, o si el clon no tiene los hooks |
| Qué commit corre en la VPS | `recetario/.desplegado`, en el servidor |

### Registro del trabajo

| Qué | Dónde |
|---|---|
| **La bitácora de tres patas** (regla estricta del PM) | [`prompts_ejecutados/`](prompts_ejecutados/) (la instrucción) · [`resultados/`](resultados/) (lo que se hizo) · [`evidencias/`](evidencias/) (la prueba), con el mismo número correlativo |
| Estado de la adopción del manual de ingeniería | [`docs/adopcion_ingenieria.md`](docs/adopcion_ingenieria.md) |
| Puerta de entrada para agentes | [`AGENTS.md`](AGENTS.md) (y `CLAUDE.md`, que solo apunta a él) |

> **Dos archivos derivados, para que nadie los edite creyendo que son la fuente:**
> [`LEAME.txt`](LEAME.txt) es la guía de lectura en **texto plano** para la entrega del curso, y se
> deriva de este README. Si cambia algo acá, hay que reflejarlo allá a mano.

---

### Los manuales

Nueve de los del estándar, en [`docs/manuales/`](docs/manuales/). **Un manual = una pregunta:**

| Manual | Contesta |
|---|---|
| [`manual_usuario.md`](docs/manuales/manual_usuario.md) | ¿Cómo hago mi trabajo con esto? |
| [`manual_administrador.md`](docs/manuales/manual_administrador.md) | ¿Cómo lo configuro, opero y rescato día a día? |
| [`manual_tecnico.md`](docs/manuales/manual_tecnico.md) | ¿Cómo está construido y por qué así? |
| [`manual_despliegue.md`](docs/manuales/manual_despliegue.md) | ¿Cómo lo pongo en producción desde cero? |
| [`manual_agentes.md`](docs/manuales/manual_agentes.md) | ¿Qué puede hacer el modelo, qué no, y qué lo impide? |
| [`manual_resolucion_problemas.md`](docs/manuales/manual_resolucion_problemas.md) | Algo falló, ¿qué hago? |
| [`manual_seguridad.md`](docs/manuales/manual_seguridad.md) | ¿Es seguro, y cómo se sabe? |
| [`manual_riesgos.md`](docs/manuales/manual_riesgos.md) | ¿Qué puede salir mal, qué se hizo y qué sigue abierto? |
| [`manual_datos_personales.md`](docs/manuales/manual_datos_personales.md) | ¿Qué se guarda de las personas, cuánto tiempo, y cómo se borra? |

**Falta uno, y se dice en vez de improvisarse:** `manual_integracion` no existe porque **nadie integra
el sistema desde afuera** — el gateway tiene API, pero su único cliente es el BFF de este mismo
proyecto, y está descrito en el manual técnico. Un manual escrito para llenar una casilla es peor que
su ausencia, porque además afirma.

## Estructura del repositorio

Solo lo que hace falta para orientarse; el árbol completo está en `docs/manuales/manual_tecnico.md`.

```
recetario/
├── src/agente_cocinachilena/   el agente funcional: recetas, costeo, nutrición
├── src/agente_administrador/   recepción: da la bienvenida y orienta (no rutea)
├── src/coordinador/            el supervisor: guardias + ruteo + checkpointer
├── src/api/app.py              gateway FastAPI — ÚNICO acceso a los agentes (API_KEY)
├── src/canales/                web (BFF) · admin · monitor · sesión · correo
├── src/memoria/                almacen.py (motor PostgreSQL + fallback) · bd.py
├── src/config/                 ajustes · bootstrap · usuarios · estado de la cuota
├── src/rag/ · src/integraciones/   infra conservada, todavía sin agente que la use
├── tests/                      la suite (sin red ni secretos)
├── tools/                      utilidades; instalar_hooks.sh (.ps1 en Windows) es obligatorio por clon
├── deploy/                     systemd, proxy y el script de despliegue
├── docs/                       reglas · requerimientos · decisiones · planes · roadmap
└── prompts_ejecutados/ resultados/ evidencias/      la bitácora
```

---

## Pruebas

```bash
uv run pytest -q
```

**151 pasan, 10 se saltan** (2026-11-29). La suite es **hermética por construcción**:
`tests/conftest.py` vacía `PG_DSN` para todos los tests, así que **ninguno toca un PostgreSQL real**.
Eso no es cosmético — una corrida con un `.env` heredado ya escribió cuatro tablas en la base de otro
proyecto en producción, y de ahí viene la regla.

**Qué NO cubre la suite:**

- **No hay CI.** Corre en la máquina de quien empuja, con un solo Python. Lo único que verifica antes
  de publicar son los hooks locales.
- **No prueba Gemini de verdad** (ni el gasto, ni los 402/429): las llamadas al modelo se simulan.
- **No prueba PostgreSQL de verdad** salvo donde está declarado explícito; el camino normal usa el
  fallback en memoria.
- **No prueba el navegador**: ni la voz (Web Speech API), ni el envío real de correo, ni el proxy
  HTTPS, ni los servicios systemd.
- **No prueba el despliegue.** Las guardas del script de despliegue se verificaron a mano, con su
  evidencia en [`evidencias/0011-guarda-deploy/`](evidencias/0011-guarda-deploy/).

---

## Alcance y límites

**Lo que el sistema NO hace, a propósito:**

- **No inventa.** Si la pregunta sale de su catálogo, dice que no sabe y escala a una persona
  (constitución §6). Las recetas, precios y datos nutricionales salen de la base, no del modelo.
- **No hace nada que no se le pidió.** Todo lo demás lo bloquean los guardrails (constitución §7).
- **No es un sistema de pedidos ni de inventario**: no cotiza para un cliente, no gestiona stock, no
  compra. Calcula costos sobre precios cargados a mano en el administrador.
- **No es apto para datos reales de personas.** Desde el 2026-12-02 **sí hay política de retención**:
  un plazo declarado por tabla, purga automática a diario y borrado a pedido
  ([`manual_datos_personales.md`](docs/manuales/manual_datos_personales.md)). Lo que eso resuelve es
  que un dato que entró por error no se quede para siempre — **no** vuelve al sistema apto para datos
  reales: no hay cifrado en reposo, no hay contrato de tratamiento y la base vive en una instancia
  compartida. **Sigue vigente: no usar con datos reales de personas.**
- **El correo va solo a la allowlist**, nunca a una dirección que el usuario escriba.

**Lo que está, pero sin usar todavía:** la infra de **RAG** sobre documentos (`src/rag/`) y el
adaptador **MCP** (`src/integraciones/`) se conservaron del proyecto de origen y **no tienen ningún
agente que las use**. Están probadas en aislamiento, no en producción.

**Límites operativos:** requiere internet para Gemini; sin saldo en la cuenta el modelo responde
**402** y el sistema lo informa en vez de fallar en silencio. El dictado por voz funciona
principalmente en **Chrome/Edge**, con teclado como alternativa. Sin `PG_DSN` el sistema opera pero
**no persiste nada**: los usuarios se siembran en memoria y se pierden al reiniciar.

**Lo que falta para cumplir el objetivo completo:** los **39 requerimientos** de
[`analisis.md`](analisis.md) con su estado medido, y la [hoja de ruta](docs/roadmap.md).

---

## Convenciones de ingeniería

El manual de ingeniería es **central**: vive en
[`etmunoz/ingenieria`](https://github.com/etmunoz/ingenieria), no en este repositorio. Este proyecto
lo usa por el plugin de Claude Code `ingenieria@etmunoz`.

**El límite, en las dos direcciones:** las reglas propias de este proyecto —stack, módulos,
convenciones, dominio— **no van al manual central**: viven en
[`docs/reglas/reglas_desarrollo.md`](docs/reglas/reglas_desarrollo.md). Y una práctica del manual
equivocada **no se corrige desde acá**: se escribe como propuesta y el PM la lleva. El detalle está
en [`AGENTS.md`](AGENTS.md#reglas-de-ingeniería).

---

## Licencia y uso

**Uso académico interno.** Es un trabajo del curso del grupo **Fabio Durán · Gustavo Reyes · Ezequiel
Muñoz**, en un repositorio **privado**, sin licencia de uso abierto. No se concede permiso de uso,
copia ni distribución fuera del curso y su evaluación: la ausencia de una licencia **no** significa
que sea libre.
