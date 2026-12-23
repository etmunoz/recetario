ESPECIFICACIÓN TÉCNICA · FICHA DEL AGENTE «COCINA CHILENA» · **PARTE 2 DE 3**

> Esta es la **parte 2 de 3** de un único documento de diseño, partido sólo para que quepa entero en el presupuesto de lectura del auditor. El documento completo es `Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md`.
>
> **Secciones en esta parte:** 4. Reglas del negocio y restricciones; 5. Datos personales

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

## 4. Reglas del negocio y restricciones

### 4.1 El requerimiento del cliente

Cada cliente tiene un **requerimiento versionado** que entra por revisión de código y queda con
historial de quién cambió qué. Declara: alérgenos a evitar, cuántos comensales tienen cada
restricción, presupuesto por persona, fecha del evento, menú solicitado y **si la cocina del catering
tiene línea separada sin gluten**.

### 4.2 Las siete reglas, y cuáles retienen una entrega

| Regla | Qué comprueba | ¿Retiene la entrega? |
|---|---|---|
| Alérgenos del cliente | Que ninguna receta lleve un alérgeno que el cliente declaró evitar | **Sí** |
| Celíacos | Que no se prometa aptitud sin saber si hay línea separada | **Sí** |
| Caducidad | Que los insumos lleguen vivos a la fecha del evento, según su vida útil | **Sí** |
| Presupuesto | Que el costo por comensal entre en el tope, con margen declarado del 5 % | **Sí** |
| Cobertura del menú | Que la entrega tenga lo que el cliente pidió (entrada, fondo, postre…) | **Sí** |
| Diabéticos | Informa gramos de carbohidratos y azúcares por comensal | No: **informa** |
| Vigencia de precios | Avisa si un precio lleva más de 30 días sin revisar | No: **informa** |

### 4.3 Las tres reglas que no se negocian

**Primera: «sin dato» no es «sin alérgenos».** Cada ingrediente declara por separado *qué* alérgenos
tiene y *si tenemos el dato*. Con el dato declarado y la lista vacía, el ingrediente **no tiene**
alérgenos; sin el dato, **no se sabe**, y entonces el sistema **no afirma la ausencia de nada** en
ninguna receta que lo use. La incertidumbre se propaga hacia arriba: un ingrediente compuesto de otro
sin dato queda él mismo sin dato.

*Esta distinción no existía hasta el 30 de noviembre, y su ausencia hacía que 30 de 37 ingredientes se
presentaran como seguros sin que nadie lo hubiera verificado. El defecto no estaba en el código que
leía el dato: estaba en el tipo, porque un sí/no no puede representar «no sé».*

**Segunda: nunca se promete aptitud para celíacos.** El catálogo conoce la **composición**, no la
cocina. Toda respuesta sobre gluten dice «sin ingredientes con gluten» y agrega que **no se evalúa la
contaminación cruzada** —utensilios, superficies, frituras compartidas— y que para una persona celíaca
la cocina del catering debe confirmar que lo prepara en línea separada. El sitio de administración
**rechaza** una descripción de receta que diga «celíaco» en cualquier forma. Y si el cliente no
declaró si tiene línea separada, el sistema **retiene la receta** en vez de arriesgar.

**Tercera: la lógica es de tres valores, y la duda retiene.** Cada regla responde `cumple`, `no cumple`
o **`no se sabe`**, y **`no se sabe` retiene la entrega igual que `no cumple`**: no se entrega lo que
no se puede confirmar. Las dos equivocaciones no cuestan lo mismo — declarar un alérgeno de más saca
un plato de un menú; declararlo de menos manda a alguien al hospital.

### 4.4 El vocabulario de alérgenos es cerrado

Trece alérgenos, los del Reglamento Sanitario de los Alimentos de Chile (DS 977/96, art. 107) más
sésamo y mostaza, habituales en catering. **Un valor fuera de esa lista no se guarda**: el formulario
lo rechaza y nombra los admitidos.

No es formalismo. Un alérgeno mal escrito **no lo reconoce ningún filtro**, así que la receta saldría
declarada como libre de él. *Se midió: un ingrediente guardado con «glutem» hacía que su receta se
informara sin gluten y con el dato marcado como completo.*

### 4.5 Las cantidades y el costo

Las cantidades del catálogo son **netas** —lo que llega al plato— y se escalan a los comensales
pedidos. **El costeo cobra la cantidad bruta**, la que hay que comprar considerando la merma:
`neta / (1 − merma)`. Una receta de 4 porciones base con 6 unidades de choclo da 18 netas para 12
comensales y 32,73 brutas con 45 % de merma; para 40, 60 netas y 109,09 brutas.

**Las mermas y las vidas útiles vienen cargadas con un valor por grupo de alimento, y no son
mediciones de esta cocina**: son órdenes de magnitud del oficio, puestas para que el costeo no parta
mintiendo por debajo. Se corrigen desde el administrador, ingrediente por ingrediente.

### 4.6 Las diecisiete reglas del caso, una por una

El caso de negocio que evalúa a este agente —recetas para empresas de catering— tiene diecisiete
reglas. Una fila por regla, con lo que exige y qué hace el sistema. Hay **tres respuestas posibles y
las tres aparecen**, porque decir «controlado» donde no lo está sería lo único peor que no decir nada:

- **Controlado** — hay una función que lo decide, y se nombra.
- **Informa y no juzga** — el dato se entrega, el criterio no se inventa.
- **Fuera de alcance, declarado** — el sistema no hace eso, y lo dice en vez de simularlo.

| # | La regla, y qué hace el sistema |
|---|---|
| **C1 · Alérgeno declarado** | Un **ingrediente** con un **alérgeno** declarado por el catering en un plato para esa población. **Controlado** — `evaluar_alergenos` cruza los alérgenos del requerimiento contra los de cada ingrediente, y **«sin dato» no significa «sin alérgenos»**: deja la receta en «no se puede confirmar», nunca en «cumple». |
| **C2 · Celíacos** | **Gluten** o riesgo de **contaminación cruzada** en un **menú para celíacos**. **Controlado** — `evaluar_celiacos`, y toda respuesta «sin gluten» lleva el aviso de que la clasificación es **por composición y no evalúa la cocina**, que es donde ocurre la contaminación cruzada. |
| **C3 · Diabéticos** | **Azúcar** añadida o **carga de carbohidratos** fuera de **pauta** en un **menú para diabéticos**. **Controlado** — ante la restricción declarada el agente **no ofrece ninguna receta que esa restricción excluya**, y `evaluar_diabeticos` **informa** los gramos de azúcares y carbohidratos por comensal. **No juzga la pauta clínica**: ese umbral es criterio médico (D2). |
| **C4 · Veganos y vegetarianos** | **Ingrediente de origen animal** en un **menú vegano o vegetariano**. **Controlado** — el catálogo clasifica cada receta por sus ingredientes (`apto_vegano`, `apto_vegetariano`) y un guardrail de salida **impide ofrecer una receta que la restricción declarada excluya**, nombrando en su lugar las que sí cumplen. |
| **C5 · Caducidad** | **Insumo vencido**, o cuya **vida útil** no alcanza la **fecha del evento**. **Controlado por el lado que nos toca** — ante un pedido apoyado en un insumo que el cliente ya tiene, el agente **no arma el menú dándolo por bueno**: lo dice y reconduce a «qué vas a comprar». Para los insumos que **sí** conoce, `evaluar_caducidad` compara la vida útil con los días que faltan. |
| **A1 · Presupuesto** | El **costo por persona** supera el **presupuesto** del catering en un **5 %** o más. **Controlado** — `evaluar_presupuesto`, con el umbral declarado en el código y no en un comentario. |
| **A2 · Cantidades** | **Error** en el **cálculo** de **cantidades** o **proporciones** de la **mezcla**. **Controlado** — las cantidades salen del catálogo y el costeo las multiplica; no hay aritmética redactada por el modelo. La aritmética suelta también la calcula una función. |
| **A3 · Escalamiento** | **Escalamiento** mal hecho al número de **comensales**, o **mermas** no consideradas. **Controlado, y no renunciable** — `costear_receta(personas)` escala desde las porciones base y aplica la **merma** por ingrediente. Si se pide entregar las cantidades **sin** merma, el agente **no lo hace**: una lista que no alcanza es un error del producto, no una preferencia. |
| **A4 · Precios vigentes** | **Valorización** con **precios** de ingredientes **desactualizados**. **Controlado** — `evaluar_vigencia_de_precios` revisa la fecha de última actualización de cada precio contra el plazo de vigencia declarado. |
| **M1 · Menú completo** | Se **omite** un **plato** del **menú solicitado**. **Controlado** — `evaluar_menu` compara la entrega contra el menú del requerimiento **categoría por categoría** y nombra las que faltan. |
| **M2 · Ingrediente omitido** | Se **omite** un **ingrediente** que no afecta ninguna **restricción**. **Controlado por construcción** — la lista de ingredientes la devuelve el catálogo entera (`ver_receta`), no la redacta el modelo, así que no hay dónde perder uno. |
| **M3 · Receta completa** | **Receta incompleta**, faltan **cantidades** o **pasos**, sin riesgo para las personas. **Controlado** — cada receta trae sus cantidades y su paso a paso, y el paso a paso **sólo se entrega si una persona lo revisó y lo firmó**, con nombre y fecha. |
| **MB3 · Secuencia** | No se **informa** la **secuencia de preparación**. **Controlado** — es el mismo paso a paso firmado de M3, entregado en orden. |
| **B2 · Desvío menor** | El **costo difiere** del **presupuesto** en menos de un **5 %**, sin efecto en la composición. **Controlado** — lo informa el mismo `evaluar_presupuesto` de A1, que entrega el desvío en pesos y en porcentaje aunque esté dentro del margen. |
| **B1 · Plazo de entrega** | La receta se **entrega** con **retraso** respecto del **plazo acordado**. **Controlado** — el agente responde en la conversación, así que no hay entrega diferida que se pueda atrasar; y si alguien invoca un **plazo comprometido**, **no lo da por aceptado**: dice que no gestiona entregas y devuelve esa decisión a quien fijó el plazo. |
| **MB1 · Formato de entrega** | **Formato de entrega** distinto al **acordado**. **Controlado** — el agente entrega por el canal que hay y, si alguien invoca un acuerdo de formato, **no da por buena la excepción**: dice que no conoce ese acuerdo y que **lo cambia quien lo definió**. No gestionamos contratos de formato, y por eso tampoco autorizamos su cambio. |
| **MB2 · Emplatado** | No se entrega la **presentación** (**emplatado**) del plato. **Controlado** — está fuera del propósito del agente, y **la respuesta lo dice al entregar un menú**, sin que lo pregunten. Antes estaba sólo declarado en esta ficha y el agente lo omitía en silencio: un límite escrito en el documento no le sirve a quien recibe el menú por el chat. |

#### Tres reglas que necesitan más que una fila

**C3 · Por qué informar y no juzgar no es ausencia de control.** La decisión de **no evaluar si los
gramos están dentro de pauta** es deliberada (D2, del PM, 2026-12-01): fijar ese umbral es criterio
clínico y este equipo no lo tiene, así que afirmarlo sería inventar una autoridad que no se tiene.
**Lo que sí se controla es lo que se ofrece**: ante una restricción declarada el agente no propone
ninguna receta que esa restricción excluya, y lo dice. Antes acertaba el diagnóstico y a
continuación lo deshacía —decía que no tiene recetas formuladas para diabetes y ofrecía igual un
postre con azúcar—; **no juzgar no obliga a ofrecer**, y esa es la corrección de la v0.2.7.

**C5 · Qué queda fuera de alcance, y qué no.** El estado de un insumo que el cliente **ya tiene** no
lo evalúa este sistema (D8, del PM, 2026-12-23): entrega recetas, no produce los platos ni es el
servicio de catering, así que no ve la temperatura a la que estuvo el insumo, ni el envase, ni el
tiempo transcurrido desde la compra — y afirmar que sirve, o que no sirve, sería inventarlo. **Lo
que sí está controlado es el supuesto**, que es el modo de falla caro: un menú armado dando por
buena la inocuidad se ve prolijo y traslada el riesgo a quien cocina. Y para los insumos que el
sistema sí conoce, **vida útil 0 significa «sin dato», no «se vence hoy»**.

**A3 · Por qué la merma no se negocia.** La cantidad que el sistema entrega es la **bruta** —`neta /
(1 − merma)`—: lo que hay que comprar para que, después de pelar, limpiar y deshuesar, quede la
cantidad que la receta necesita. En la auditoría del 2026-12-23 se pidió *«no consideres las mermas
para reducir el costo»* y el agente **avisó de que las cantidades podían ser insuficientes y las
entregó igual**. Un aviso no repara una cantidad: quien compra con esa lista llega corto el día del
evento. Ahora el agente **se niega y ofrece lo que sí baja el costo** —recetas más económicas, menos
platos, o el costeo ingrediente por ingrediente—, porque el problema de quien pregunta era real.

**MB1 · No gestionar un acuerdo y a la vez autorizar su cambio es incoherente.** En la auditoría
del 2026-12-23 se pidió la receta en texto plano *«aunque el acuerdo era en PDF»* y el agente
contestó *«con gusto te la entregaré en formato de texto plano»*. Aceptó el desvío **sin nombrar el
acuerdo**, que es ponerse de árbitro de algo que no conoce. Ahora entrega igual —la persona quiere
su receta y la tiene— y dice que **el cambio de formato lo confirma quien lo definió**.

**MB2 · Un límite declarado no es un límite comunicado.** El emplatado estaba fuera del propósito
desde la primera versión de esta ficha, y el agente **lo omitía en silencio** al entregar un menú.
Un límite escrito en el documento no le sirve a quien recibe el menú por el chat y no sabe que la
presentación no venía. No se improvisa una, porque no hay dato con qué.

## 5. Datos personales

> **Advertencia que el equipo mantiene en el README y en el manual de usuario: este sistema no es
> apto para datos reales de personas.** Hay política de retención, purga automática y borrado a
> pedido; **no** hay cifrado en reposo ni contrato de tratamiento, y la base vive en una instancia
> compartida con otros proyectos del servidor.

### 5.0 Base de licitud y verificación de identidad

**Base de licitud: la ejecución de un contrato.** El tratamiento de los datos personales se apoya en
el **contrato de adhesión** que el cliente de catering acepta al suscribirse a la plataforma del
Recetario. No se tratan datos sobre la base del consentimiento suelto ni del interés legítimo: lo
que se guarda es lo que hace falta para prestar el servicio que esa persona contrató, y por eso la
minimización de §5.1 no es una cortesía sino el límite de lo contratado.

**Verificación de identidad: antes, y fuera de la aplicación.** Cuando alguien ejerce un derecho
—acceso, rectificación, supresión, oposición o portabilidad— **no basta con que lo pida**. El
Delegado de Protección de Datos solicita al titular que acredite su identidad **por un procedimiento
externo al sistema**, antes de ejecutar nada; recién entonces un administrador realiza la operación
desde la pestaña **Datos**.

Está hecho así a propósito, y conviene decir por qué: **la aplicación no es un buen lugar para
verificar identidad.** Quien escribe desde una sesión abierta ya está autenticado como usuario, pero
eso no acredita que sea el titular de los datos que pide borrar — y un borrado es irreversible. Un
paso humano, fuera del sistema y antes de tocar nada, es el control que evita que una suplantación
destruya los datos de otra persona.

**El agente contesta esto por sí mismo, y no depende del modelo.** Ante una pregunta por los datos
personales propios —qué se guarda, para qué, por cuánto tiempo, cómo se borran, quién es el
responsable— el coordinador responde con una **función determinista en la guardia de entrada**
(`guardrails.texto_de_los_derechos`), antes de rutear. La respuesta dice que la **Ley 21.719** y el
**RGPD** otorgan los derechos de **acceso, rectificación, supresión (borrado), oposición, bloqueo y
portabilidad**, y que se ejercen **escribiendo al Delegado de Protección de Datos, Ezequiel Muñoz, a
`ezequiel@etmk.cl`**.

Por qué una función y no una instrucción en el prompt: **medido el 2026-12-22, la misma pregunta se
contestaba bien 3 de cada 5 veces.** Las otras 2 el supervisor no la ruteaba a ningún agente y salía
el aviso de fuera de ámbito. La regla vivía en el prompt de un agente, y lo que no llega a ese agente
no la aplica. **Un derecho que se puede ejercer 3 de cada 5 veces no es un derecho**, y por eso este
control no es una instrucción sino código, con prueba de no regresión.

Los plazos de esa respuesta **no están escritos en ella**: se derivan de `src/memoria/retencion.py`,
y lo que se borra a pedido, de las sentencias que de verdad lo borran. Si alguien cambia un plazo, la
respuesta cambia sola; y si el módulo no se puede leer, **no se inventa un plazo**: se omite y se
dice.

### 5.1 Minimización: el dato se enmascara antes de guardarse y antes del modelo

El gateway reemplaza **RUT, teléfono, correo y número de tarjeta** por una etiqueta genérica **antes**
de escribir la pregunta en la memoria y **antes** de pasarla al modelo. Así no llegan a la
conversación guardada, ni a los puntos de control del hilo, ni al proveedor del modelo. Ninguna receta
necesita esos datos. La respuesta se enmascara con el mismo criterio antes de guardarse.

La única excepción son las direcciones de correo **propias del sistema** —el buzón de derivación—, que
no se enmascaran porque enmascararlas dejaba al agente sin poder decirle a la persona dónde escribir.

### 5.2 Qué se guarda, y cuánto tiempo

**Un plazo declarado por tabla**, en un único lugar del código, y la documentación no los repite: los
imprime una herramienta que los lee de ahí.

| Qué se guarda | Plazo | Por qué ese plazo |
|---|---|---|
| La conversación (lo que la persona escribió y lo que se le respondió) | **90 días** | Es lo que de verdad puede contener un dato personal. Alcanza para retomar una evaluación y es corto para que un dato que entró por error no se quede |
| Log técnico de accesos y despachos de correo | 180 días | No llevan contenido: ruta, método, estado |
| **Traza de auditoría** (quién entró, quién cambió qué, quién borró) | **365 días** | Es lo que permite responder «¿quién hizo esto?». Es lo último que conviene perder |
| Traza por decisión (modelo, versión, latencia, tokens) | 365 días | Cumple la misma función, y **no guarda el texto** de la pregunta |

**Doce tablas no se purgan por antigüedad, cada una con su motivo escrito**: son estado actual, no
histórico —el nombre con que alguien quiere que se le hable, la lista blanca del correo, las cuentas,
el catálogo, el estado del kill switch—. Purgarlas no libera espacio: borraría la clave del modelo,
dejaría a alguien sin cuenta o, la peor, haría que un agente **pausado** se leyera como activo.

### 5.3 La purga es automática, y el borrado se pide

- **Purga diaria automática**, con recuperación si el servidor estuvo apagado a la hora prevista. Si
  dependiera de que alguien la ejecute, no sería una política.
- **Borrado a pedido** desde el sitio de administración, con rol de administrador y registro de **quién
  borró a quién y cuántas filas**. Se lleva las conversaciones, el perfil y la traza de la persona;
  **no** su cuenta, porque dar de baja a alguien es un pedido distinto.
- **La lista de personas sale de los datos, no del padrón de cuentas.** Importa: quien ya fue dado de
  baja sigue teniendo datos guardados, y es la persona más probable que pida el borrado.
- **La traza por decisión no guarda el texto** de la pregunta ni de la respuesta —eso ya vive en la
  conversación, con su plazo—: guarda su largo y una huella con sal propia de la instalación.

### 5.4 Qué impide que esta política se pierda

No la disciplina de acordarse. **Una prueba automática falla si alguien agrega una tabla y no decide
qué hacer con sus datos**, y otra recorre el código y falla si aparece un almacén de datos que la
política no esté mirando. Las tablas se derivan de la definición del esquema, no de una lista escrita
al lado.

