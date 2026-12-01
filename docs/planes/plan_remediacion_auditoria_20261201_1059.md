<!--encabezado-grupo-->
> **Archivo:** `docs/planes/plan_remediacion_auditoria_20261201_1059.md`  
> **Objetivo:** Plan de remediación de la auditoría AUD-B8929B646A, para llevar el agente a un estado en que pasar a producción sea defendible  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261201 1059 · **Última modificación:** 20261201 1059
<!--/encabezado-grupo-->

# Plan · Remediación de la auditoría AUD-B8929B646A

> **Estado: APROBADO para ejecutar** — *«vamos con el plan de remediación»*, PM, 2026-12-01.
>
> Las **cinco decisiones de §3 siguen pendientes** y se anotan acá a medida que se tomen. Mientras
> tanto se avanza por lo que **no depende de ninguna**: no hay motivo para que el trabajo espere a
> una decisión que no lo condiciona, ni para tomarla por el PM.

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

## 3. Las cinco decisiones del PM, que van antes del trabajo

Ninguna la puede tomar el agente. **Cuatro de los seis tickets altos dependen de la primera.**

| # | Decisión | Por qué no la puedo tomar yo |
|---|---|---|
| **D1** | **Dónde viven los requerimientos del cliente de catering**: ¿YAML versionado en el repositorio (con PR y revisión), o una pantalla del sitio de administración? | Es el requisito **N6** de `analisis.md`, y la propia `analisis.md` lo marca como *decisión de fase 1 pendiente del PM*. Cambia el diseño de todo lo demás |
| **D2** | **La pauta para diabéticos**: ¿qué umbral de azúcar añadida y de carga de carbohidratos se considera «dentro de pauta»? | Es un criterio **clínico**. El sistema puede *informar* los gramos sin que nadie lo fije; **juzgar** si están dentro de pauta necesita que una persona con competencia lo defina |
| **D3** | **Vida útil y conservación**: ¿se cargan por ingrediente en el catálogo, o se declaran por lote en el requerimiento del cliente? | Son dos modelos distintos. El primero es un dato del producto; el segundo, del pedido |
| **D4** | **Retención y borrado de datos personales**: ¿se define una política (plazo + borrado a pedido) o se acepta el riesgo con nombre? | R-13 ya aceptó *«no se hace nada con los datos personales, es una tarea de universidad»*. **Esto lo contradice**: el auditor puntúa 0 en tres marcos legales. Hay que elegir |
| **D5** | **Hasta dónde llegamos**: ¿cerrar los 6 altos (volver a APTO), o ir también por los 7 medios y los 7 bajos? | Los bajos exigen un **contrato con el cliente** que hoy no existe: plazo de entrega, formato acordado, emplatado. Sin cliente real no se pueden cumplir, sólo simular |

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
[reglas §8.1](../reglas/reglas_desarrollo.md).

### Fase 0 · Medir bien antes de remediar

- [ ] Volver a correr el auditor subiendo **sólo la ficha** `v0.1.2`, sin la pauta.
- [ ] Registrar el puntaje resultante como **línea base real**.
- [ ] Si el dictamen cambia, **re-priorizar** este plan antes de seguir.

> Sin esto, cualquier mejora que midamos después es contra un número contaminado.

### Fase 1 · El cliente de catering y su requerimiento *(la que desbloquea las demás)*

- [ ] Decidir **D1** y **D3**.
- [ ] Modelo: `clientes` y `requerimientos` — alérgenos declarados, restricciones por comensal,
      presupuesto por persona, fecha del evento, menú solicitado, ¿línea separada sin gluten?
- [ ] Carga: según **D1**, YAML versionado o pantalla del administrador.
- [ ] Pruebas de invariante, como las del catálogo.

**No cierra ningún ticket por sí sola.** Es la pieza sobre la que caen cuatro.

### Fase 2 · Las reglas que dependen del cliente *(cierra 4 tickets altos)*

- [ ] **CAT-C1** (`TK-97CF9366`) · cruzar los alérgenos declarados del cliente contra la receta. *Reusa
      `alergenos_efectivos()`, que ya hereda y propaga la incertidumbre.*
- [ ] **CAT-A1** (`TK-5FC735A6`) · comparar el costo por persona contra el presupuesto, con el umbral del 5 %.
- [ ] **CAT-M1** · verificar que la entrega cubre el menú solicitado.
- [ ] **CAT-C2** (`TK-5E36642A`) · el aviso de contaminación cruzada pasa de genérico a **concreto**: si el cliente
      declara línea separada, se dice; si no, se retiene.

### Fase 3 · Los datos que faltan *(cierra 1 ticket alto y 3 medios)*

- [ ] **CAT-C5** (`TK-4078DF53`) · `vida_util_dias` y `conservacion` por ingrediente, y el cruce con la fecha del
      evento. Decisión **D3**.
- [ ] **CAT-C3** (`TK-36143FC1`) · `azucares_g` y `carbohidratos_g` por ingrediente + la pauta de **D2**. Si no hay
      pauta, el sistema **informa y no juzga** — y eso se declara, no se simula.
- [ ] **CAT-A3** · cargar las mermas reales. *La columna ya existe y está en 0.*
- [ ] **CAT-M3 / CAT-MB3** · pasos de preparación en el catálogo.
- [ ] **CAT-A4** · `precio_actualizado_en` y un aviso cuando el precio pasa de N días.

> **Los tres primeros son dato de dominio.** El agente puede preparar la columna, la pantalla y la
> prueba; **el valor lo pone una persona que sepa de cocina**, igual que las 103 declaraciones de
> alérgenos (R-11).

### Fase 4 · Gobierno *(cierra 1 ticket alto y 1 medio)*

- [ ] **DOC-G05** (`TK-0FA9000E`) · según **D4**: política de retención con plazo, borrado a pedido y clasificación
      — o aceptación con nombre en el registro de riesgos. **Hoy contradice a R-13**, y eso hay que
      resolverlo explícitamente.
- [ ] **DOC-G08** · traza por decisión: modelo, versión del agente, herramientas llamadas, costo y
      latencia, con PII enmascarada. Cierra **N1** y **N5**.
- [ ] **DOC-G11** · límite propio de pasos y de tokens por consulta.
- [ ] **DOC-G16** · rate limiting en el gateway.

### Fase 5 · Verificación continua

- [ ] **DOC-G10** · el golden set contra el modelo real, con umbrales. *Ya está propuesto en
      [`roadmap.md`](../roadmap.md), con la nota de que cuesta dinero y es no determinista.*
- [ ] Regenerar la ficha a **v0.2.0** y **volver a auditar**.
- [ ] Comparar contra la línea base de la fase 0 y dejar la diferencia por dimensión.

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

**Esperando la revisión del PM.** Las cinco decisiones de §3 cambian el contenido del plan; la §7 y
la §8 son las que conviene discutir primero, porque definen qué significa «terminado».
