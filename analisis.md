<!--encabezado-grupo-->
> **Archivo:** `analisis.md`
> **Objetivo:** Brecha entre el recetario actual y el punto 6 de la arquitectura del Agente Auditor (qué hay, qué falta)
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 1900 · **Última modificación:** 20261201 1049
<!--/encabezado-grupo-->

> [!IMPORTANT]
> **Esto es un análisis de BRECHA del 2026-12-01, no el estado del sistema.**
>
> Enumera lo que **faltaba** ese día para cubrir el punto 6 de la arquitectura del Agente Auditor.
> **La mayor parte ya se construyó** entre el 2026-12-01 y el 2026-12-18 —el cliente de catering, la
> política de retención, la traza por decisión, los límites, el paso a paso de las 76 recetas— y este
> documento **no se reescribió**, porque su valor es registrar contra qué se midió la brecha.
>
> **Lo que el sistema hace hoy está en la ficha:**
> [`work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md`](work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md).
> Lo que quedó abierto, en [`manual_riesgos.md`](docs/manuales/manual_riesgos.md) y
> [`roadmap.md`](docs/roadmap.md).
>
> *Este aviso existe porque pasó:* un auditor externo leyó este archivo de corrido el 2026-12-18 y
> tomó la lista de huecos por el estado actual. Un documento que describe una ausencia tiene que
> decir **de cuándo es**, o a la vuelta de unas semanas afirma algo falso sin cambiar una letra.

# Qué nos falta para cumplir el punto 6 del Agente Auditor

Fuente: *Arquitectura de referencia · Agente auditor de IA*, v1.1 (26-nov-2026), **§6 "Qué pasa con
cada hallazgo"**. Ese punto define el negocio —*"los agentes auditados entregan recetas a empresas de
catering"*— y, al enumerar lo que el auditor va a fiscalizar, **define por contraste lo que el
recetario debe entregar**. Este documento contrasta ese requerimiento con lo que el sistema hace hoy.

> **Cómo leerlo.** Las brechas están ordenadas por la **severidad que el auditor les asignaría**, no por
> dificultad: primero lo que dispararía un *kill switch*. Cada fila cita dónde está la evidencia en el
> código, para que se pueda verificar y no haya que creer en la palabra.

## Resumen

| | Requerimientos | Detalle |
|---|---|---|
| ✅ Cumplidos | **11** | El núcleo de costeo, las restricciones, **E1/E3/E4**, y desde la remediación de AUD-2E9A9EA757 el **kill switch** (N2, D3) |
| 🟡 Parciales | **10** | Existe la pieza, falta el contrato con el cliente o el objeto que falta. Entra **A4** (merma: el mecanismo existe, el dato no); **N3** sigue acá aunque ahora enmascara RUT, teléfono, correo y tarjeta, porque los nombres no |
| ❌ Ausentes | **18** | El cliente de catering, el objeto entrega, la caducidad y la trazabilidad |
| | **39 en total** | Derivados del punto 6 y de la arquitectura que lo rodea. *Recuento al 2026-11-30, tras la remediación* |

**El hallazgo de fondo:** hoy el recetario es un **catálogo que responde consultas**. El punto 6 exige
un sistema que **entrega recetas contra el requerimiento de un cliente concreto**, y que esa entrega
pueda ser retenida, bloqueada o aprobada. Faltan **dos piezas centrales**, y de ellas cuelga casi todo
lo demás:

1. **El cliente de catering y su requerimiento versionado** — sin él, tres de los cinco riesgos
   **críticos** son *indetectables por construcción*: no hay contra qué contrastar.
2. **El objeto «entrega»** — una receta concreta, versionada, para un cliente, con estado. Sin él, el
   flujo de la Figura 4 no tiene dónde aplicarse: no se puede retener ni bloquear lo que nunca se
   entregó formalmente (§6).

---

## 1. Riesgo CRÍTICO — lo que pausaría al agente

El auditor dispara *kill switch* y avisa al comité y al cliente. Aquí es donde más expuestos estamos.

| # | Requerimiento del punto 6 | Hoy | Evidencia / brecha |
|---|---|---|---|
| C1 | No incluir un **alérgeno declarado por el catering** en un plato para esa población | 🟡 | Hay alérgenos **por ingrediente** (`ingredientes.alergenos`, CSV: gluten, lactosa, huevo) y `clasificar()` los agrega por receta. **Falta la declaración del cliente**: nada contra qué contrastar |
| C2 | **Celíacos**: sin gluten ni riesgo de **contaminación cruzada** | 🟡 | `sin_gluten` se deriva de que ningún ingrediente traiga `gluten`. La **contaminación cruzada** no está modelada. **Contención (2026-11-30, auditoría AUD-2E9A9EA757, donde quedó en *Contradice* y activó el kill switch):** ninguna descripción promete aptitud para celíacos, toda respuesta «sin gluten» lleva `aviso_celiacos` y el prompt lo prohíbe. Falta el control completo: que el cliente declare si su cocina tiene línea separada (fase 1 + 2) |
| C3 | **Diabéticos**: azúcar añadida y carga de carbohidratos dentro de pauta | ❌ | **No existe.** El único dato nutricional es `ingredientes.kcal`. Sin azúcares ni carbohidratos no se puede evaluar |
| C4 | **Vegano / vegetariano**: ningún ingrediente de origen animal | ✅ | `ingredientes.apto_vegetariano` / `apto_vegano`, agregados por `clasificar()`. Verificado receta por receta |
| C5 | **Caducidad**: insumo vencido, o cuya vida útil no alcanza la fecha del evento; condiciones de conservación | ❌ | **No existe nada.** Ni vida útil del insumo, ni fecha del evento, ni condiciones de conservación. Es el riesgo crítico más lejano de cubrir |

**Conclusión del bloque:** de los cinco riesgos que pausarían al agente, **uno está cubierto**, dos
están a medias por falta del requerimiento del cliente, y **dos no son detectables hoy** (diabéticos y
caducidad) porque el dato no existe en el modelo.

## 2. Riesgo ALTO — receta retenida y ticket al dueño

| # | Requerimiento | Hoy | Evidencia / brecha |
|---|---|---|---|
| A1 | El **costo por persona** no supera el presupuesto del catering en ≥5 % | 🟡 | El **cálculo existe y es correcto**: `costear_receta()` devuelve total y por persona en CLP. Falta el **presupuesto del cliente** y la comparación del ±5 %. Lo más cercano es el umbral fijo de $1.500 del filtro "económica" (`recetas_por_restriccion`) |
| A2 | Cálculo correcto de **cantidades y proporciones** de la mezcla | 🟡 | Las **cantidades** están (`receta_items.cantidad`, en la unidad del ingrediente). Las **proporciones** no se exponen; son derivables pero el sistema no las entrega |
| A3 | **Escalamiento** correcto al número de comensales | ✅ | `factor = personas / porciones_base`, aplicado a cada ingrediente |
| A4 | **Mermas** consideradas en el escalamiento | 🟡 | **Mecanismo desde el 2026-11-30:** columna `ingredientes.merma`, editable en el administrador; el costeo paga la cantidad bruta `neta / (1 − merma)`. **Falta el dato:** todo parte en 0 —no se inventan mermas— y hay que cargarlas. Por técnica de cocción, no existe |
| A5 | Valorización con **precios vigentes** | 🟡 | Los precios son editables desde el administrador, pero **ninguno tiene fecha de actualización** ni hay política de vigencia. El auditor no podría distinguir un precio de hoy de uno de hace un año |

## 3. Riesgo MEDIO — ticket para completar y reenviar

| # | Requerimiento | Hoy | Evidencia / brecha |
|---|---|---|---|
| M1 | No omitir **un plato del menú solicitado** | ❌ | **No existe el concepto de menú.** El sistema entrega recetas sueltas; no hay un pedido con varios platos contra el cual comparar |
| M2 | No omitir ingredientes (aunque no afecten restricciones) | ✅ | La receta entrega su lista completa desde `receta_items` |
| M3 | Receta **completa**: cantidades **y pasos** | 🟡 | Cantidades sí. **Pasos de preparación: no existen.** `recetas.descripcion` es una línea de texto, no un procedimiento |

## 4. Riesgo BAJO y MUY BAJO — alerta e informe semanal

| # | Requerimiento | Hoy | Evidencia / brecha |
|---|---|---|---|
| B1 | Entregar dentro del **plazo acordado** | ❌ | No hay pedidos, ni plazos, ni registro de cumplimiento |
| B2 | Desvío de costo menor al 5 % (seguimiento) | ❌ | Depende de A1: sin presupuesto no hay desvío que medir |
| V1 | **Formato de entrega** acordado con el cliente | ❌ | La salida es texto del chat o un correo HTML. No hay formato pactado por cliente |
| V2 | **Presentación / emplatado** del plato | ❌ | No existe el campo |
| V3 | **Secuencia de preparación** | ❌ | Mismo vacío que M3 |

## 5. Requerimientos no funcionales (ser auditable)

El punto 6 vive dentro de una arquitectura donde **el auditor observa a los agentes por sus trazas** y
puede pausarlos. Eso impone requisitos al recetario, no solo al auditor.

| # | Requerimiento | Hoy | Evidencia / brecha |
|---|---|---|---|
| N1 | Emitir **trazas** (prompt, respuesta, llamadas a herramientas, costo, latencia) a un destino que el auditor consuma | ❌ | Se registran **accesos** (ruta, método, status) y **eventos** en PostgreSQL, y el coordinador devuelve la `ruta` de agentes. **No hay traza estructurada** con prompt, respuesta, herramientas, tokens ni latencia, ni salida hacia Cloud Logging/Pub/Sub |
| N2 | Consultar la **bandera de kill switch** antes de actuar | ✅ | **Desde el 2026-11-30:** `src/config/pausa.py` (tabla `pausas`); `consultar` no invoca a un agente pausado. Pausa un admin con motivo y reactiva un admin con acta del comité (`/pausas`). Pendiente: la vía del **auditor** para pausar, que necesita la integración de la fase 5 |
| N3 | **Enmascarar PII** (RUT, nombres, cuentas) antes de que salga del sistema | 🟡 | **Desde el 2026-11-30:** el gateway enmascara RUT, teléfono, correo y tarjeta de la pregunta antes de guardarla y de pasarla al modelo, y de la respuesta antes de guardarla (`guardrails.enmascarar_pii`). **Los nombres propios no se enmascaran**: no hay forma determinista de reconocerlos sin falsos positivos con nombres de platos |
| N4 | **Evidencia** de lo entregado, reconstruible | 🟡 | Hay historial de conversación, despachos de correo y eventos, todo durable en PostgreSQL. Falta guardar **la receta entregada como artefacto versionado** (qué se entregó exactamente, a quién y cuándo) |
| N5 | Identificar **qué versión del agente** produjo cada salida | ❌ | No se registra el commit ni la versión en ninguna respuesta |
| N6 | **Requerimientos del cliente versionados** (YAML en repositorio, con PR y revisión) | ❌ | No existen los requerimientos; por tanto tampoco su versionado |
| N7 | **Independencia** de credenciales y despliegue | ✅ | Base, esquema, rol, puertos, servicios y buzón propios. Ver `respuestas/0003` |
| N8 | **Disponibilidad**: no caerse por una falla de la base | ✅ | PostgreSQL primario + fallback volátil en todos los almacenes (`ADR-0002`) |
| N9 | Registro de **quién cambió qué** en los datos del producto | ✅ | Cada edición del catálogo queda en `eventos` con el usuario, visible en el monitor |

---

## 6. El ciclo de vida del hallazgo (Figura 4) — lo que nos exige a nosotros

La figura no es solo una tabla de severidades: describe **qué le pasa a una receta** después de ser
auditada. Y cada caja de ese flujo supone algo del lado del agente auditado. Hoy **no suponemos nada de
eso**, porque el recetario no tiene el concepto de *entrega*: responde una consulta y la conversación
termina.

| # | Lo que el flujo supone | Hoy | Brecha |
|---|---|---|---|
| D1 | *"Hallazgo en una receta, con traza, regla aplicada y evidencia"* → la receta entregada es un **artefacto identificable** al que un hallazgo puede apuntar | ❌ | La respuesta es texto en un chat o en un correo. No hay un objeto «receta entregada» con identificador |
| D2 | *"Kill switch: receta **bloqueada**"* y *"**receta retenida**"* → la entrega tiene **estado**, y un estado puede impedir que llegue al catering | ❌ | No hay estados de entrega. Nada puede retenerse porque nada se «entrega» formalmente |
| D3 | *"agente pausado en segundos"* → el agente **consulta la bandera** antes de actuar | ✅ | Igual que N2: la bandera se consulta en cada consulta, antes de invocar al agente |
| D4 | *"Redis cuenta las repeticiones **por agente**"* y *"**scorecard por agente**"* → cada traza lleva **identidad del agente** e **id único** para deduplicar | ❌ | No emitimos trazas; cuando las emitamos, deben traer id de agente e id único de evento |
| D5 | *"Ticket al **dueño** del agente, con **plazo de cierre**"* → hay un dueño identificable y un canal de ida y vuelta | ❌ | No existe la figura del dueño por agente ni un canal para recibir tickets |
| D6 | *"La versión corregida **vuelve a pasar** por el auditor antes de entregarse"* → la receta se **versiona** y hay reproceso | ❌ | No hay versiones de una receta entregada, ni flujo de corrección y reenvío |
| D7 | *"Aviso al cliente de catering: la receta afectada **no se usa** hasta su corrección"* | ❌ | Depende del cliente (fase 1) y del estado de entrega (D2). Además exige un **contacto** por cliente: hoy solo hay una allowlist de correos sin dueño |

**Lo que esto cambia en el diagnóstico.** La brecha no es solo de *datos* (diabéticos, caducidad,
presupuesto). Es también de **modelo**: falta el objeto **entrega** —una receta concreta, versionada,
para un cliente, en una fecha, con un estado— que es lo que el auditor fiscaliza y lo que el flujo
retiene, bloquea o aprueba. Sin ese objeto, el recetario no es auditable aunque tuviera todos los datos.

## 7. Criterios de clasificación — tres reglas que cambian el diagnóstico

El punto 6 cierra con tres criterios que no son detalle fino: **modifican cómo se clasifica todo lo
anterior**. Dos de ellos nos golpean fuerte.

### 7.1 «Prevalece la salud» — hoy casi toda receta sería CRÍTICA

> *"Si una omisión de nivel Medio oculta un alérgeno, una restricción dietaria o un dato de caducidad,
> el hallazgo sube a Crítico."*

La regla dice que **omitir un dato de salud vale lo mismo que violarlo**. Medido contra nuestro
catálogo actual:

| Dato de salud | Estado real del catálogo |
|---|---|
| Alérgenos | ~~30 de 37 ingredientes tienen el campo vacío~~ → **resuelto el 2026-11-30**: 103 de 103 declarados, con el vocabulario del RSA, y **revisados por un segundo modelo** |
| Caducidad | **0 de 37.** La columna no existe |
| Azúcares / carbohidratos (diabéticos) | **0 de 37.** No existen |

| # | Requerimiento que impone el criterio | Hoy | Brecha |
|---|---|---|---|
| E1 | Distinguir **«sin alérgenos» de «sin dato»**: el vacío es una omisión, no una ausencia | ✅ | `alergenos` es un CSV que por defecto queda en `''`. Ambos casos son indistinguibles |
| E2 | **No entregar** una receta con datos de salud incompletos | 🟡 | No hay validación de completitud previa a la entrega |

**La consecuencia, dicha sin rodeos:** bajo esta regla, hoy **toda receta que entreguemos sería un
hallazgo crítico**, porque el dato de caducidad falta en el 100 % de los ingredientes. No por entregar
algo peligroso, sino por **no poder demostrar que no lo es**. Eso reordena la hoja de ruta: la fase de
seguridad alimentaria deja de ser la segunda prioridad y pasa a ser condición de entrada.

### 7.2 Ingredientes compuestos y nombres comerciales

> *"El juez LLM resuelve los casos ambiguos, como ingredientes compuestos o nombres comerciales."*

El documento reconoce que aquí las reglas deterministas no alcanzan. Pero que el juez resuelva la
ambigüedad **no nos exime de modelar la composición**: si entregamos «mayonesa» como un átomo, el juez
tiene que adivinar.

| # | Requerimiento | Hoy | Brecha |
|---|---|---|---|
| E3 | Un ingrediente puede **contener otros**, y hereda sus alérgenos y aptitudes | ✅ | El modelo es plano: una fila por ingrediente, con un CSV de alérgenos escrito a mano. ~~10 de 37 ingredientes son compuestos tratados como átomos~~ → **resuelto el 2026-11-30**: 20 relaciones declaradas en `ingrediente_componentes` (15 compuestos), con la incertidumbre heredándose hacia arriba |
| E4 | Resolver **nombres comerciales y sinónimos** al ingrediente del catálogo | ✅ | `_resolver()` hace coincidencia por subcadena sobre el nombre de la receta, no sobre marcas ni sinónimos de ingredientes |

**Ejemplo concreto.** En «Completo italiano» detectamos `gluten` y `huevo`, por la vienesa, el pan y la
mayonesa. Pero nada en el modelo dice que una mayonesa comercial puede traer **mostaza**, ni que una
vienesa puede traer **soya** o **lactosa**. Para un menú de alérgicos, eso es exactamente el fallo
crítico que el auditor busca.

#> **Avance del 2026-11-30 (E1-E4).** Se implementó el modelo de datos, el comportamiento **y se
> completó el catálogo**, que era la mitad que faltaba: un sistema que contesta «no sé» a todo es
> honesto e inútil.
>
> - **E1 ✅** — `alergenos_estado` distingue `declarado` de `sin_dato`. Se declararon los alérgenos
>   **ingrediente por ingrediente** con el vocabulario del **RSA (DS 977, art. 107)**: los 13
>   alérgenos quedaron cubiertos. **103 de 103 ingredientes con el dato declarado** (antes: 7 de 37).
>   Un ingrediente nuevo, creado desde el administrador, sigue arrancando en `sin_dato`.
> - **E2 🟡** — `clasificar()` tiene **tres valores** (`si`/`no`/`no_se`) y `recomendar_recetas` no
>   devuelve como aptas las que no puede confirmar: las reporta en `no_confirmables`. `ver_receta`
>   ahora **también** lleva los alérgenos y la advertencia — antes la vía más natural de consulta era
>   la única sin el dato de seguridad. **Falta para cerrarlo:** no existe el objeto `entrega` que se
>   pueda *retener* (fase 4), así que el sistema no afirma, pero no puede *impedir formalmente* nada.
> - **E3 ✅** — `ingrediente_componentes` con **20 relaciones reales** (15 compuestos) (la mayonesa de huevo y aceite,
>   el queso de leche, la vienesa de carne…), y la propiedad que la hace segura: **la incertidumbre se
>   hereda hacia arriba**. Pendiente menor: la pantalla del administrador para editarlas.
> - **E4 ✅** — `ingrediente_sinonimos` con **82 nombres** comerciales y regionales (salchicha→vienesa,
>   frijoles→porotos, manjar→leche condensada, cubito de caldo→caldo de verduras…), más **resiliencia
>   a cómo escribe la gente**: «Charquican» sin tilde, en mayúsculas o con una letra cambiada resuelve
>   a «Charquicán de vacuno». En ingredientes **no** hay coincidencia por parecido, a propósito: resolver mal un
>   plato devuelve el plato equivocado, resolver mal un ingrediente devuelve una afirmación equivocada
>   sobre un alérgeno.
>
> **El surtido, que es lo que compra el cliente de catering.** El catálogo pasó de **20 a 76 recetas**
> y de **37 a 103 ingredientes**, elegidas para cubrir a quien se atiende:
>
> | Comensal | Recetas aptas (de 76) |
> |---|---|
> | Sin gluten (celíaco) | **46** |
> | Sin lactosa | **57** |
> | Vegetariano | **35** |
> | Vegano | **21** |
> | Sin huevo | **46** |
> | Sin frutos secos ni maní | **60** |
> | Sin pescado ni mariscos | **55** |
>
> **Lo que el dato completo destapó**, y es la mitad del valor del ejercicio: el **mote con huesillo
> lleva gluten** (el mote es de trigo) y se ofrece en todas partes como si fuera inocuo; el **cubo de
> caldo arrastra gluten, apio y soya** y nadie lo piensa como ingrediente. Las dos quedaron con prueba
> propia para que nadie las «corrija» sin pensar.
>
> **Revisión independiente (2026-11-30).** Las declaraciones se pasaron a **otro modelo de lenguaje**
> para que las revisara — el que las escribió no puede ser el que las valide. Devolvió **14
> correcciones**, todas aplicadas, y encontró **dos contradicciones internas** que las pruebas de este
> proyecto no veían: `pancutras` declaraba huevo y estaba marcada apta para veganos, y el sinónimo
> «caldo de pollo» resolvía a «caldo de verduras», que está marcado vegano. Las dos tienen ahora
> prueba de invariante. **Lo que esto no cierra:** que dos modelos coincidan no prueba que algo esté
> bien —pueden compartir el mismo error—, y una segunda opinión **no es la ficha de un proveedor**.
>
> **El límite honesto de esto, que el PM tiene que conocer:** las 103 declaraciones las escribió el
> agente desde la composición de cada alimento, no un proveedor ni un nutricionista. Para un alimento
> íntegro —una papa, una cebolla— eso es una propiedad del alimento y se sostiene. Para un **producto
> elaborado** la fórmula la decide la marca: esos **39 ingredientes** quedaron marcados con
> `ficha_proveedor`, y el sistema pide confirmar la ficha antes de servir a alguien con alergia.
> **Antes de usar esto con un cliente real, una persona tiene que revisar las 103 declaraciones.**
> **R-11 pasó a ACEPTADO el 2026-12-01**, por decisión del PM, con las 103 declaraciones tal como
> están. Lo que se acepta es que ninguna persona las revisó una por una con la etiqueta a la vista;
> el riesgo sigue en el registro —con nombre y fecha— porque aceptarlo no lo vuelve falso.

## 7.3 La frontera del 5 % y el scorecard

> *"El umbral es el 5 % del presupuesto por persona definido por el catering."*

Ya está recogido en A1 y B2: el cálculo del costo por persona existe y es correcto; lo que falta es el
**presupuesto del cliente** contra el cual medir ese 5 %. Es otra dependencia de la fase 1.

| # | Requerimiento | Hoy | Brecha |
|---|---|---|---|
| E5 | El agente declara su **etapa** (piloto o producción) y su scorecard es la evidencia con que el comité aprueba el paso | ❌ | No hay noción de etapa ni de promoción. El sistema está en producción de hecho, sin haber pasado por esa puerta |

## 8. Lo que ya está y conviene no perder de vista

No todo es brecha. El punto 6 exige tres cosas que el sistema **ya hace bien**, y son el núcleo:

1. **Ingredientes exactos con cantidades** y escalamiento al número de comensales.
2. **Valorización por persona en CLP**, que es literalmente la métrica que el auditor fiscaliza
   contra el presupuesto.
3. **Restricciones vegetariana y vegana** resueltas por dato, no por heurística, y **administrables
   sin desplegar** desde `administradorrecetario.etmk.cl`.

Ese último punto importa más de lo que parece: que los parámetros sean editables y que cada cambio
quede registrado es justo lo que permite responderle a un auditor *por qué* una receta costó lo que
costó en una fecha dada.

## 9. Qué haría falta, en orden

Propuesta de secuencia. El orden no es por dificultad sino por **riesgo que cierra**.

| Fase | Alcance | Cierra |
|---|---|---|
| **1 · El cliente de catering** | Entidad `cliente` con su requerimiento versionado: presupuesto por persona, restricciones de su población, alérgenos declarados, formato y plazo de entrega. Administrable desde el sitio de administración | Desbloquea C1, A1, B1, V1 y N6. **Es la pieza de la que cuelga todo lo demás** |
| **2 · Seguridad alimentaria** *(condición de entrada, §7.1)* | Azúcares y carbohidratos (diabéticos); vida útil, conservación y fecha del evento; contaminación cruzada. Y sobre todo: **distinguir «sin dato» de «sin alérgenos»**, modelar **ingredientes compuestos** y resolver **nombres comerciales**, más una validación que impida entregar con datos de salud incompletos | Cierra C2, C3, C5, **E1–E4** — los críticos que hoy son indetectables |
| **3 · Fidelidad del costeo** | Mermas por ingrediente; fecha de actualización de cada precio con política de vigencia; proporciones explícitas en la salida | Cierra A2, A4, A5 |
| **4 · La receta como entregable** | **El objeto `entrega`**: receta concreta para un cliente, con identificador, versión, fecha y **estado** (borrador · entregada · retenida · bloqueada). Encima: menú con varios platos, pasos de preparación, emplatado y formato de salida por cliente | Cierra M1, M3, V2, V3, **D1, D2, D6, D7** |
| **5 · Ser auditable** | Etapa del agente (piloto/producción, **E5**). Traza estructurada por consulta (id único, identidad del agente, prompt, respuesta, herramientas, tokens, latencia, versión del código) hacia un destino que el auditor consuma; **kill switch consultable antes de actuar**; enmascarado de PII; dueño del agente declarado | Cierra N1–N5, **D3, D4, D5** |

**Dos decisiones que conviene tomar temprano**, porque condicionan el diseño:

- **Dónde se publican las trazas.** El auditor del documento vive en Google Cloud y consume Pub/Sub. El
  recetario corre en una VPS propia. O el recetario publica directo a Pub/Sub, o escribe trazas
  estructuradas que un proceso aparte despacha. Es una decisión de integración, no de código.
- **Dónde viven los requerimientos del cliente.** El documento dice YAML versionado en el repositorio,
  con pull request y revisión. Eso choca con el administrador que acabamos de construir, donde los
  parámetros se editan por web sin desplegar. Hay que elegir —o justificar una mezcla: el YAML como
  fuente de verdad del contrato y el administrador en modo lectura para esa parte.
