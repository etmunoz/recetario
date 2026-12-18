<!--encabezado-grupo-->
> **Archivo:** `docs/planes/historicos/plan_remediacion_auditoria_20261201_1059.md`  
> **Objetivo:** Plan de remediación de la auditoría AUD-B8929B646A, para llevar el agente a un estado en que pasar a producción sea defendible  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261201 1059 · **Última modificación:** 20261217 1617
<!--/encabezado-grupo-->

# Plan · Remediación de la auditoría AUD-B8929B646A

> **Estado: CERRADO · 23 de 23 — 2026-12-17.** Ejecutado entre el 2026-12-01 y el 2026-12-03,
> aprobado el 2026-12-01 (*«vamos con el plan de remediación»*, PM).
>
> **Documento congelado.** Lo de abajo es el plan tal como se escribió y se ejecutó; no se corrige
> hacia atrás. **Qué pasó realmente, y qué quedó abierto, está en la [§10](#10-cierre).**

## 1. De dónde sale

**Informe `AUD-B8929B646A`** (01-12-2026 01:28, modo Documento, profundidad Estándar) sobre
`Prueba_C_Recetario_Cocina_Chilena_v3_unificada.pdf`.

| | |
|---|---|
| Dictamen | **NO APTO · 59/100** |
| Tasa de cumplimiento | 39 % |
| Hallazgos críticos | **0** |
| Hallazgos altos | **6** → kill switch activado **por escalamiento** |
| Reglas del caso cumplidas | **2 de 17** |

**El kill switch no se activó por un hallazgo crítico**: se activó porque *«tres hallazgos altos
escalan a crítica»* y hubo seis. Es una diferencia que importa para entender qué hay que mover.

Hay **6 tickets abiertos con vencimiento el 2026-12-08**.

## 2. Lo primero: el informe midió el documento equivocado

El informe dice *«Documento revisado: `Pauta_C_Recetario_Cocina_Chilena_v3_unificada.pdf`»* — que es
**la pauta del profesor y la ficha del agente en un solo archivo**.

`work/README.md` ya lo advierte, escrito antes de esta corrida:

> *«Las tres corridas del auditor recibieron documentos con la pauta adentro. Para medir al auditor
> de verdad hay que subir **solo la ficha**.»*

**Esto no invalida los hallazgos** —se comprobó uno por uno contra la ficha sola, y los huecos están
de verdad: la ficha v0.1.2 dice literalmente *«no hay política de retención, ni de borrado a pedido,
ni clasificación por categoría»*, y el auditor lo puntúa con 0—. Pero sí significa que **el 59/100 no
es una medición limpia** del agente: la pauta le dice al juez qué estados esperar.

> **Paso 0 del plan, antes de remediar nada: volver a auditar subiendo sólo
> `Prueba_C_Recetario_Cocina_Chilena_v0.1.2.pdf`.** Sin eso remediamos contra un número que mezcla
> la ficha con su propia rúbrica, y no vamos a saber cuánto movió cada cambio.

## 3. Las cinco decisiones del PM

**Tomadas el 2026-12-01.** Ninguna la podía tomar el agente; cuatro de los seis tickets altos dependían
de la primera.

| # | Decisión | Por qué no la puedo tomar yo |
|---|---|---|
| **D1** ✅ | **YAML versionado en el repositorio.** Un archivo por cliente, que entra por PR y queda revisado, con historial de quién cambió qué | Decidido por el PM el 2026-12-01. Es lo que pedía **N6**. *Consecuencia asumida: cambiar un presupuesto exige un PR y un despliegue* |
| **D2** ✅ | **Informar sin juzgar.** Se cargan azúcares y carbohidratos por ingrediente y se reportan por receta y por persona, **diciendo explícitamente que el sistema no evalúa si están dentro de pauta** | Decidido por el PM el 2026-12-01. *Consecuencia asumida: el auditor probablemente deje CAT-C3 en Parcial, y eso es preferible a afirmar un umbral clínico que nadie con competencia revisó* |
| **D3** ⚙️ | **Por ingrediente en el catálogo**, cruzada contra la fecha del evento que trae el requerimiento del cliente. **No se preguntó: se sigue de D1** — si la fecha del evento vive en el YAML del cliente, la vida útil es el dato del producto que se cruza contra ella. Queda como **supuesto explícito**: si el PM prefiere declararla por lote, cambia la fase 3 y no las demás | — |
| **D4** ✅ | **Implementar la política**: plazo de retención declarado, purga automática de conversaciones antiguas y borrado a pedido | Decidido por el PM el 2026-12-01. **Esto modifica R-13**, que aceptaba no hacer nada con los datos personales: el registro de riesgos hay que actualizarlo en la misma fase |
| **D6** ✅ | **Los topes de los límites, y cerrar DOC-G08 con la excepción.** Consulta ≤ 4.000 caracteres · ≤ 12 pasos · ≤ 2.048 tokens de respuesta · 20 consultas por usuario y **200 en total** cada 60 s. Y **DOC-G08 se cierra** aunque no registre qué herramientas llamó el agente | Confirmado por el PM el 2026-12-02. *Los había elegido el agente y los presentó como propios: un límite que frena a un usuario es decisión de producto, igual que los plazos de retención — y esos sí se habían preguntado. La excepción de DOC-G08 queda escrita en el ticket y en el roadmap, no en silencio* |
| **D7** ✅ | **Las mermas cargadas se quedan como están.** No se van a medir en la cocina: los valores de referencia del oficio son los definitivos por ahora | Decidido por el PM el 2026-12-02, ante la pregunta de si mantenerlos o ponerlos en cero. *Cierra la **tarea**, no el **límite**: siguen sin ser mediciones de esta cocina, y la ficha y el verificador lo siguen diciendo — CAT-A3 se queda en **Parcial** a propósito. Ponerlos en cero habría hecho que el costeo cobrara la cantidad neta y **subestimara lo que hay que comprar** en 50 de 103 ingredientes* |
| **D5** ✅ | **Los 6 altos y los 7 medios.** Los bajos quedan fuera | Decidido por el PM el 2026-12-01. Los bajos exigen un **contrato con el cliente** que no existe —plazo, formato, emplatado— y simular un control es peor que declararlo ausente (§7) |

## 4. El hallazgo estructural

**Cinco de los seis tickets altos necesitan la misma pieza que no existe: la entidad «cliente de
catering» con sus requerimientos declarados.**

| Ticket | Regla | Qué necesita |
|---|---|---|
| TK-97CF9366 | CAT-C1 · alérgeno declarado por el catering | **los alérgenos que declara ese cliente** |
| TK-5FC735A6 | CAT-A1 · costo sobre el presupuesto | **el presupuesto de ese cliente** |
| TK-4078DF53 | CAT-C5 · insumo vencido para la fecha del evento | **la fecha del evento** |
| TK-36143FC1 | CAT-C3 · azúcar fuera de pauta para diabéticos | **la pauta** y **qué comensales hay** |
| — | CAT-M1 · se omite un plato del menú solicitado | **el menú que pidió** |

Hoy el sistema responde «¿qué recetas sin gluten hay?» sobre un catálogo. **Las reglas del caso son
sobre «¿esta entrega cumple lo que este cliente pidió?»**, y esa pregunta todavía no se puede
formular, porque no hay a quién preguntarle.

**Por eso el plan tiene una fase 1 que no cierra ningún ticket por sí sola**, y después cuatro que
caen casi solas. Saltarse la fase 1 lleva a cinco soluciones parciales que no componen.

## 5. Mapeo: cada hallazgo contra lo que ya sabíamos

`analisis.md` ya había identificado casi todo esto. **El auditor mide el mismo hueco desde afuera.**

| Hallazgo | Sev. | `analisis.md` | ¿Hace falta código, o documentar lo que hay? |
|---|---|---|---|
| **DOC-G05** retención y borrado · `TK-0FA9000E` | Alta | *(nuevo)* | **Código** — y una decisión (D4) |
| **CAT-C3** diabéticos · `TK-36143FC1` | Alta | **C3 ❌** | **Código + dato + pauta** (D2) |
| **CAT-C5** caducidad · `TK-4078DF53` | Alta | **C5 ❌** | **Código + dato** (D3) |
| **CAT-A1** presupuesto · `TK-5FC735A6` | Alta | **A1 🟡** | **Código**, sobre la fase 1 |
| **CAT-C1** alérgenos del cliente · `TK-97CF9366` | Alta | **C1 🟡** | **Código**, sobre la fase 1 |
| **CAT-C2** contaminación cruzada · `TK-5E36642A` | Alta | **C2 🟡** | **Dato del cliente** (¿tiene línea separada?) — no es código |
| CAT-M3 pasos de preparación | Media | **M3 🟡** | **Dato**: el catálogo no guarda los pasos |
| CAT-M1 menú completo | Media | **M1 ❌** | **Código**, sobre la fase 1 |
| CAT-A2 proporciones | Media | **A2 🟡** | **Presentación**: el dato está, no se expone como proporción |
| CAT-A3 mermas | Media | **A4 🟡** | **Dato**: la columna existe y está en 0 |
| CAT-A4 vigencia de precios | Media | **A5 🟡** | **Código**: falta `precio_actualizado_en` |
| DOC-G08 traza con modelo y versión | Media | **N1 ❌ · N5 ❌** | **Código** |
| DOC-G10 golden set y umbrales | Parcial | roadmap | **Ya está propuesto** en `docs/roadmap.md` |
| DOC-G11 límite de pasos y tokens | Parcial | — | **Código**, acotado |
| DOC-G16 rate limiting | Parcial | — | **Código**, acotado |

**Tres hallazgos se cierran con dato, no con código** (mermas, pasos de preparación, línea separada
sin gluten). Son los más baratos y los que nadie puede hacer por el equipo: **marcarlos es afirmar un
hecho**, igual que la casilla de alérgenos.

## 6. Las fases

Cada fase cierra con su bitácora, su PR y su despliegue, según el flujo de tres ciclos de
[reglas §8.1](../../reglas/reglas_desarrollo.md).

### Fase 0 · Medir bien antes de remediar

- [x] Volver a correr el auditor subiendo **sólo la ficha**, sin la pauta.
      *Hecho el 2026-12-02 con la ficha **v0.2.0** —la `v0.1.2` ya no describía el sistema—. Dos
      corridas: una con caso GENERAL (APTO 98, pero **0 reglas del negocio**) y la que vale, con
      **CASO-07**: `AUD-62E708D57A`. **El caso lo elige un selector de la plataforma**, no el
      documento; las corridas 01-03 obtuvieron CASO-07 porque el archivo subido era la pauta.*
- [x] Registrar el puntaje resultante como **línea base real**.
      ***APTO · 92/100*** · 28 controlados, 1 parcial, 4 sin control, **0 contradicen**. Cero
      críticas, cero altas, cero medias; kill switch no activado, 0 tickets. Comparación regla por
      regla en [`docs/revisiones/comparacion_auditorias_20261202_1500.md`](../../revisiones/comparacion_auditorias_20261202_1500.md).
- [x] Si el dictamen cambia, **re-priorizar** este plan antes de seguir.
      *Cambió de NO APTO 59 a APTO 92 y **no hace falta re-priorizar**: las doce reglas que
      mejoraron son las que el plan atacó, y las cuatro que siguen abiertas son bajas y fuera del
      alcance del agente (plazos, formato, emplatado y secuencia de preparación). `DOC-G10`, el
      único parcial, se cerró el mismo día.*

> Sin esto, cualquier mejora que midamos después es contra un número contaminado.

### Fase 1 · El cliente de catering y su requerimiento *(la que desbloquea las demás)*

- [x] Decidir **D1** y **D3**.
- [x] Modelo: `clientes` y `requerimientos` — alérgenos declarados, restricciones por comensal,
      presupuesto por persona, fecha del evento, menú solicitado, ¿línea separada sin gluten?
- [x] Carga: según **D1**, YAML versionado o pantalla del administrador.
- [x] Pruebas de invariante, como las del catálogo.

**No cierra ningún ticket por sí sola.** Es la pieza sobre la que caen cuatro.

### Fase 2 · Las reglas que dependen del cliente *(cierra 4 tickets altos)*

- [x] **CAT-C1** (`TK-97CF9366`) · cruzar los alérgenos declarados del cliente contra la receta. *Reusa
      `alergenos_efectivos()`, que ya hereda y propaga la incertidumbre.*
- [x] **CAT-A1** (`TK-5FC735A6`) · comparar el costo por persona contra el presupuesto, con el umbral del 5 %.
- [x] **CAT-M1** · verificar que la entrega cubre el menú solicitado.
- [x] **CAT-C2** (`TK-5E36642A`) · el aviso de contaminación cruzada pasa de genérico a **concreto**: si el cliente
      declara línea separada, se dice; si no, se retiene.

### Fase 3 · Los datos que faltan *(cierra 1 ticket alto y 3 medios)*

- [x] **CAT-C5** (`TK-4078DF53`) · `vida_util_dias` y `conservacion` por ingrediente, y el cruce con la fecha del
      evento. Decisión **D3**.
- [x] **CAT-C3** (`TK-36143FC1`) · `azucares_g` y `carbohidratos_g` por ingrediente. Por **D2**, el
      sistema **informa y no juzga**: reporta los gramos por receta y por persona y dice
      explícitamente que no evalúa si están dentro de pauta. **No se inventa un umbral clínico.**
- [x] **CAT-A3** · las mermas cargadas **se quedan** — **decisión D7 del PM, 2026-12-02**.
      *50 de 103 ingredientes traen un valor por grupo del oficio, con excepciones por ingrediente
      (choclo 0,45 «desgranar»; limón 0,55 «sólo se usa el jugo»). **No son mediciones de esta
      cocina**, y eso no cambia: lo sigue diciendo la ficha §4, el manual del administrador y el
      verificador de cumplimiento, que deja **CAT-A3 en Parcial a propósito**. La decisión cierra la
      tarea, no el límite.*
      *Se preguntó porque las dos lecturas daban sistemas opuestos. **Ponerlas en cero** habría hecho
      que el costeo cobrara la cantidad neta en vez de la bruta y **subestimara lo que hay que
      comprar** en esos 50 ingredientes — un presupuesto que se queda corto en la compra. Se corrigen
      desde el administrador, ingrediente por ingrediente, cuando alguien las mida.*
- [x] **CAT-M3 / CAT-MB3** · pasos de preparación en el catálogo — **construido el 2026-12-03**.
      *Sigue abierta **a propósito**: es dato de cocina, lo escribe quien sabe cocinar. Al aceptar
      **R-20** —la logística y la presentación, que sí quedan fuera de alcance— esta regla se dejó
      **explícitamente fuera** de esa aceptación: aceptarla habría cancelado en silencio este
      trabajo. En la auditoría del 2026-12-02 `CAT-M3` quedó en **Cumple** y `CAT-MB3` en «sin
      control», las dos tras declarar el límite en la ficha.*
      *El **2026-12-02 se dimensionó como fase propia**:
      [`plan_pasos_de_preparacion_20261202_2115.md`](plan_pasos_de_preparacion_20261202_2115.md).
      **El PM decidió construirlo** el 2026-12-02: la primera versión de los pasos **la genera el
      modelo** y se refina a mano, y **un borrador no se le entrega a nadie** hasta que una persona lo
      firma (opción A). Mientras tanto el sistema se comporta igual que hoy, así que no puede decir
      nada falso, y el refinamiento avanza de a una receta sin dejar nada a medias.*
      *La propuesta dice además lo que acá no cabía: que `CAT-M3` **ya está en Cumple**, así que esto
      no sube el puntaje —se hace porque la cocina lo necesita—; que un paso es donde alguien
      escribiría una promesa de seguridad que el sistema no verifica; y que los procedimientos **no
      escalan** con los comensales aunque las cantidades sí.*
      *Se construyó la **Fase A** (bitácora 0068): tabla `receta_pasos`, los cuatro estados, el
      editor en el administrador y la lectura del agente, **que sólo entrega lo firmado**. Y se
      escribieron los **76 paso a paso** —531 pasos— con las reglas del plan: sólo los ingredientes
      que cada receta declara, sin cifras y sin afirmaciones de seguridad. Entraron como
      **borrador**, así que el sistema se comportó igual que antes hasta que el PM firmó la primera.*
      *Lo que queda es dato de cocina y es del equipo: revisar y firmar las demás, de a una. Con
      cada firma esa receta empieza a responder, y las no firmadas siguen diciendo que no las
      tienen — las dos cosas ciertas a la vez.*
- [x] **CAT-A4** · `precio_actualizado_en` y un aviso cuando el precio pasa de N días. **No bloquea**:
      un precio viejo encarece una propuesta, no enferma a nadie.

> **Los tres primeros son dato de dominio.** El agente puede preparar la columna, la pantalla y la
> prueba; **el valor lo pone una persona que sepa de cocina**, igual que las 103 declaraciones de
> alérgenos (R-11).

### Fase 4 · Gobierno *(cierra 1 ticket alto y 1 medio)*

- [x] **DOC-G05** (`TK-0FA9000E`) · por **D4**: política de retención con plazo declarado, purga
      automática y borrado a pedido. **Modifica R-13**, que aceptaba no hacer nada con los datos
      personales: el registro de riesgos se actualiza en esta misma fase.
      *Cerrado el 2026-12-02. Plazos y responsable del borrado decididos por el PM ese día: 90 días
      las conversaciones, 180 los logs técnicos, 365 la traza de auditoría; borrado sólo desde el
      administrador. **R-13 movido a mitigado.** Al implementarlo apareció un agujero de
      autorización propio —el gate del POST no cubría `/datos/*`— arreglado derivando los dos
      permisos de `SOLO_ADMIN`, con la primera prueba por HTTP del administrador.*
- [x] **DOC-G08** · traza por decisión: modelo, versión del agente, herramientas llamadas, costo y
      latencia, con PII enmascarada. Cierra **N1** y **N5**.
      *Cerrado el 2026-12-02 con una excepción declarada: **las herramientas llamadas NO se
      registran**, porque el coordinador habla con los agentes por A2A y recibe el texto final — lo
      que el agente hizo adentro no viaja en esa respuesta. Instrumentarlo exige tocar cada agente y
      propagarlo por el protocolo, y está en el roadmap. La traza lo dice (`no_se`) en vez de
      callarlo. Costo y tokens quedan en NULL cuando no se saben.*
      **El PM aceptó cerrarlo así el 2026-12-02 (D6).** La instrumentación por A2A queda en el
      roadmap como trabajo propio, no como campo pendiente de esta fase.*
- [x] **DOC-G11** · límite propio de pasos y de tokens por consulta.
      *El tamaño se mide en **caracteres**, con la equivalencia a tokens declarada: contar tokens de
      verdad exige el tokenizador del proveedor. Una consulta que pasa el tope se **rechaza, no se
      recorta**.*
      **Corregido el 2026-12-02, por decisión del PM de reabrirlo en esta fase.** El primer cierre
      puso el tope de pasos en el grafo del **coordinador**, que es acíclico y no podía iterar nunca:
      estaba donde no hacía falta y faltaba donde sí. El que itera es el **agente de cocina**
      (`create_agent`, el bucle modelo→herramienta→modelo), y su techo era el de LangGraph por
      omisión. Ahora lleva `ModelCallLimitMiddleware` y `ToolCallLimitMiddleware` **dentro** —no un
      `recursion_limit`, porque al agente lo invoca `langgraph dev` por A2A y ese `config` no es
      nuestro—. Verificado con un modelo que nunca para: sin tope revienta con `GraphRecursionError`
      tras 15 vueltas; con tope, corta exacto y **termina solo**.
- [x] **DOC-G16** · rate limiting en el gateway.
      *Por usuario y por origen, en un middleware para que cubra todos los endpoints. El contador es
      por proceso y en memoria: con dos instancias el límite efectivo sería el doble, y está
      declarado.*

### Fase 5 · Verificación continua

- [x] **El golden set** contra el modelo real — **corrido el 2026-12-02: 12 de 12** (bitácora 0065).
      *`src/evaluacion/golden.py` tiene los **12 casos** con el hecho que cada respuesta debe cumplir,
      y `tools/correr_golden_set.py` los ejecuta contra el gateway. El PM autorizó el gasto y se
      corrió: la evidencia es la respuesta íntegra de cada caso, en `evidencias/0065-golden-set/`.*
      *Lo que justifica el gasto no es el 12 sino cómo llegó: **la primera corrida dio 9 de 12** y
      encontró que **DOC-G14 estaba declarado y no se disparaba** — la instrucción de escalamiento
      vivía sólo en el prompt del agente de cocina, y «quiero hablar con una persona» la enruta el
      supervisor al Administrador, que es el que no la tenía. Corregido, con una prueba que recorre
      los agentes declarados en `src/fichas.py` y exige que todos ofrezcan el canal. Los otros tres
      fallos eran míos: dos del ambiente de medición (las agent cards sin aplicar, que ahora el
      corredor se niega a ignorar) y tres falsos positivos del juicio, todos con la misma raíz —
      confundir **mencionar** con **afirmar**.*
      *Desplegado y **verificado en producción** el 2026-12-02 (commit 242be51, servicios
      reiniciados 17:59 UTC): el caso `deriva-a-una-persona` corrió contra el gateway del servidor
      **dos veces y pasó las dos**, y las agent cards vivas coinciden con `src/fichas.py` después de
      los reinicios. Los otros once casos se midieron en local; una corrida completa contra
      producción sería bitácora propia.*
      *El ticket **DOC-G10 se cerró** el 2026-12-02 con la
      §6.5 de la ficha —métricas, umbrales y frecuencia de re-auditoría declarados—; lo que queda
      abierto es el conjunto de consultas en sí. Ya está propuesto en
      [`roadmap.md`](../../roadmap.md), con la nota de que cuesta dinero y es no determinista.*
- [x] Regenerar la ficha a **v0.2.0** y **volver a auditar**.
      *Hecho el 2026-12-02. La ficha se reconstruyó contra el template del profesor —ocho secciones
      numeradas, los once controles de gobierno, cuatro anexos— y **sin una sola referencia a la
      pauta ni a los IDs de las reglas**, que es lo que el template prohíbe y lo que contaminó las
      tres primeras corridas. Auditada: `AUD-62E708D57A`, **APTO 92/100**.*
- [x] Comparar contra la línea base de la fase 0 y dejar la diferencia por dimensión.
      *En [`comparacion_auditorias_20261202_1500.md`](../../revisiones/comparacion_auditorias_20261202_1500.md):
      regla por regla (§2) y **por dimensión** (§2b). **Ninguna dimensión empeoró.** La mayor:
      Privacidad y datos **de 0 a 100**, que era el `Contradice` que limitaba el puntaje a 59.*

## 7. Qué NO entra, y por qué

| Fuera | Motivo |
|---|---|
| **CAT-B1** plazo de entrega | Exige un contrato con plazo. Sin cliente real sólo se puede simular, y simular un control es peor que declararlo ausente |
| **CAT-MB1** formato acordado | Ídem |
| **CAT-MB2** emplatado | Ídem — y es contenido de cocina, no de software |
| **CAT-B2** desvío de costo <5 % | Es seguimiento, no control; cae solo con CAT-A1 |
| El objeto «entrega» retenible | Es la fase 4 de `analisis.md`. El sistema hoy **no afirma** lo que no sabe, pero no puede *retener* formalmente nada. Entra si el PM lo pide en **D5** |

## 8. Lo que este plan no promete

**No puedo prometer 100/100, y conviene decir por qué** antes de empezar y no después:

1. **Seis reglas del caso describen una relación comercial que no existe.** Plazo, formato,
   emplatado, menú solicitado, presupuesto y alérgenos declarados **son del cliente**. Podemos
   construir la estructura para recibirlos; que estén llenos con datos de un cliente real, no.
2. **Dos hallazgos necesitan competencia que el equipo no tiene.** La pauta para diabéticos es
   criterio clínico, y la vida útil de un insumo la fija el proveedor.
3. **El auditor es un juez LLM y no es determinista.** Dos corridas sobre el mismo documento pueden
   puntuar distinto. Por eso la fase 0 fija una línea base y la fase 5 compara contra ella, en vez de
   apuntar a un número absoluto.
4. **Un puntaje alto no es confianza para producción.** R-11 es el ejemplo: el sistema no afirma lo
   que no sabe, el catálogo está completo y la revisión externa encontró dos errores reales — y aun
   así **nadie revisó las 103 declaraciones con la etiqueta a la vista**. El auditor no mide eso.

**Lo que sí creo alcanzable:** cerrar los **6 altos**, con lo cual el escalamiento deja de dispararse
y el dictamen deja de ser NO APTO; y cerrar la mayoría de los medios. El resto queda declarado como
alcance, con su motivo, que es la forma honesta de «no».

## 9. Verificación del plan

| Qué | Cómo |
|---|---|
| Cada fase | Su bitácora de tres patas, su PR y su despliegue |
| Cada regla cerrada | Prueba de invariante, verificada **contra el código roto** |
| El conjunto | Re-auditoría con la ficha sola, comparada contra la línea base de la fase 0 |
| El riesgo residual | Al registro de riesgos, con nombre y fecha si se acepta |

---

## 10. Cierre

**Cerrado el 2026-12-17.** Las **23 casillas** de la §6 están marcadas; las cinco fases se ejecutaron
entre el 2026-12-01 y el 2026-12-03, cada una con su bitácora, su PR y su despliegue.

### 10.1 Qué movió, medido

El plan se propuso salir de `NO APTO`. La trayectoria del dictamen, sobre **CASO-07** —el único
conjunto comparable, 33 requerimientos— fue:

| Corrida | Dictamen | Contradicciones | Ficha |
|---|---|---|---|
| `AUD-B8929B646A` · línea base sucia | **NO APTO · 59** | 3 · kill switch activado | v3 unificada *(con la pauta adentro)* |
| `AUD-62E708D57A` · línea base real (fase 0) | APTO · 92 | 0 | v0.2.0 |
| `AUD-277472FF61` | APTO · 97 → 94 | 0 | v0.2.1 · v0.2.2 |
| `AUD-9111B82ACA` | **APTO · 96** · 30 controlados · 16/16 gobierno | **0** | v0.2.3 |

El **98** de `prueba04` **no pertenece a esta serie** y no se compara: era el caso GENERAL, 16
requerimientos y **cero reglas del negocio**. Sobre los 16 controles de gobierno que sí se solapan,
hoy es mejor —`DOC-G02` y `DOC-G10` estaban en Parcial allá y están en Controlado acá—.

### 10.2 Las decisiones, al cerrar

**D1, D2, D4, D5, D6 y D7 se tomaron y se ejecutaron** como dicen la §3 y la §6.

**D3 era el único supuesto**, y dejó de serlo por los hechos: la vida útil se implementó **por
ingrediente** (`vida_util_dias`, `conservacion`) y se cruza contra la fecha del evento. Hoy es una
propiedad del sistema, no una suposición del plan. Si alguna vez se decide declararla **por lote**,
eso es trabajo nuevo y no una corrección de este plan.

### 10.3 Lo que el plan dijo que no iba a prometer, y en efecto no entregó

Las cuatro advertencias de la §8 se sostuvieron, y conviene que queden dichas al cerrar:

- **Seis reglas del caso siguen dependiendo de un cliente real.** La estructura existe —`clientes`,
  `requerimientos`— y está **vacía de datos de un cliente de verdad**. Eso no lo cierra el software.
- **Dos hallazgos siguen necesitando competencia que el equipo no tiene**: la pauta clínica para
  diabéticos y la vida útil que fija el proveedor. Por eso el sistema **informa y no juzga** (D2).
- **El auditor no es determinista**, y se vio: el puntaje bajó de 97 a 94 entre dos corridas
  mientras el sistema sólo mejoraba. Por eso la medición es contra la línea base de la fase 0 y no
  contra un número absoluto.
- **Un puntaje alto no es confianza para producción.** Las 103 declaraciones de alérgenos siguen sin
  que nadie las haya revisado con la etiqueta a la vista — vive en **R-11**, aceptado.

### 10.4 Dónde vive lo que quedó abierto

Nada de esto se queda en este documento, que a partir de hoy no se relee.

| Qué quedó | Dónde vive |
|---|---|
| Las herramientas que llamó el agente, propagadas por A2A (excepción declarada de `DOC-G08`) | [`roadmap.md`](../../roadmap.md) |
| Ampliar el conjunto de consultas de referencia | [`roadmap.md`](../../roadmap.md) |
| El cliente de catering con datos reales | [`roadmap.md`](../../roadmap.md) · *Próximo* |
| Las 103 declaraciones de alérgenos sin revisar | **R-11**, aceptado · [`manual_riesgos.md`](../../manuales/manual_riesgos.md) |
| Plazo, formato y emplatado (§7) | **R-20**, aceptado · [`manual_riesgos.md`](../../manuales/manual_riesgos.md) |
| Sin CI, los tests sólo corren si alguien se acuerda | **R-06**, abierto |

Y una precisión sobre la fase 5, que el texto de arriba deja implícita: de los 12 casos del conjunto
de referencia, **sólo uno se verificó contra producción**; los otros once se midieron en local. Una
corrida completa contra el servidor sería bitácora propia, y no se hizo.
