<!--encabezado-grupo-->
> **Archivo:** `docs/requerimientos/especificacion.md`
> **Objetivo:** Qué hace el Recetario — registro único de requisitos (BORRADOR: todo observado)
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2315 · **Última modificación:** 20261129 2315
<!--/encabezado-grupo-->

# Especificación de `Recetario para Servicios de Catering`

* **Se subordina a:** [`constitucion.md`](constitucion.md). **Todavía no existe como constitución**:
  tiene las preguntas al PM, sin responder. **Esta especificación no se da por aprobada hasta que
  exista.**
* **Estado:** 🚧 **BORRADOR — todo *observado, sin revisar*.** · **Última actualización:** 2026-11-29
* **Quién decide:** el PM (Ezequiel Muñoz).

> [!IMPORTANT]
> **Nada de este documento está decidido.** Lo redactó un agente desde lo que el sistema **hace hoy** y
> lo que el proyecto dice de sí mismo. *Observado* es honesto, pero **legitima como requisito lo que
> pudo salir por accidente**: se puede citar en un plan, pero **no sirve para justificar que un
> comportamiento se conserve** hasta que el PM lo convierta en *decidido*.

## 1. Objetivo y contexto

El sistema entrega a **empresas de catering** recetas con sus ingredientes, las cantidades de la mezcla
y el **costo por persona en CLP**, consultables por chat escrito o por voz, con despacho por correo a
destinatarios registrados. Hoy el catálogo es de cocina chilena.

La obligación externa que lo gobierna es el **punto 6 de la arquitectura del Agente Auditor**: un
auditor independiente fiscalizará cada receta entregada contra el requerimiento del cliente de catering
y la población que va a comer. La brecha está medida en [`analisis.md`](../../analisis.md) — **39
requerimientos, 6 cumplidos**.

## 2. Usuarios

| Quién | Qué sabe | Qué no sabe | Qué hace con el sistema |
|---|---|---|---|
| Integrante del grupo (`user`) | Cocina y costeo; usa el chat con naturalidad | Cómo está construido por dentro | Consulta recetas y costos; edita el catálogo |
| Administrador (`admin`) | Lo anterior, más la operación | — | Además: gestiona cuentas y claves de API |
| Evaluador del curso | Qué pide la rúbrica | El dominio del sistema | Entra, prueba el chat y la voz, revisa el monitor |

**Quien recibe el resultado sin usar el sistema:** la **empresa de catering** y, detrás de ella, **las
personas que van a comer**. A ellas una afirmación equivocada les cuesta caro: un alérgeno no declarado
puede dañarlas. Por eso el punto 6 clasifica eso como crítico.

## 3. Escenarios de uso

- **E1.** Alguien pregunta por una receta y el sistema responde con sus ingredientes y cantidades.
- **E2.** Alguien pide el costo de una receta para N personas y recibe el total y el valor por persona.
- **E3.** Alguien pide recetas que cumplan una restricción (vegetariana, vegana, sin gluten, económica).
- **E4.** Alguien hace la consulta **hablando** y escucha la respuesta.
- **E5.** Alguien se envía la respuesta **por correo**, con la ruta de los agentes y el grafo al pie.
- **E6.** Un administrador cambia el precio de un ingrediente y **la siguiente consulta ya costea con
  el precio nuevo**.
- **E7.** Un administrador crea una cuenta, resetea una clave o cambia un rol.
- **E8.** Alguien del equipo mira en el monitor quién accedió, qué se despachó y el estado de la clave.

## 4. Requisitos

| Id | Qué hace el sistema | Estado |
|---|---|---|
| RF1 | Responde con los ingredientes de una receta y la cantidad de cada uno, en su unidad | observado, sin revisar |
| RF2 | Calcula el costo por ingrediente, el total y el **costo por persona** en CLP | observado, sin revisar |
| RF3 | Escala las cantidades al número de comensales (`personas / porciones_base`) | observado, sin revisar |
| RF4 | Clasifica una receta como vegetariana, vegana y/o sin gluten, y lista sus alérgenos | observado, sin revisar |
| RF5 | Estima las calorías totales y por persona, declarando que es una estimación | observado, sin revisar |
| RF6 | Recomienda recetas por restricción o por presupuesto por persona | observado, sin revisar |
| RF7 | Acepta la consulta por voz y responde por voz (Chrome/Edge) | observado, sin revisar |
| RF8 | Despacha la respuesta por correo **solo** a direcciones registradas; nunca auto-envío | observado, sin revisar |
| RF9 | Muestra, por cada consulta, qué agente eligió el supervisor y la ruta recorrida | observado, sin revisar |
| RF10 | Permite editar el catálogo —precios, kcal, grupo, alérgenos, aptitudes, recetas y cantidades— sin desplegar, y el cambio rige de inmediato | observado, sin revisar |
| RF11 | Gestiona cuentas: alta, reseteo de clave, cambio de rol y baja | observado, sin revisar |
| RF12 | Permite cargar por web las claves de API sin editar `/etc` | observado, sin revisar |
| RF13 | Registra accesos al gateway (200/401), despachos, eventos de usuario y estado de la clave | observado, sin revisar |
| RF14 | Mantiene historial y perfil por usuario, con flujo propio | observado, sin revisar |

## 5. Reglas de negocio

**RN1. El precio se guarda en la unidad que usa la receta, sin conversión.** El costo de un ingrediente
es `cantidad × precio_unitario`. *Ejemplo: el choclo cuesta $500 la unidad; el pastel de choclo lleva 6
→ $3.000.* *(Estado: observado, sin revisar)*

**RN2. Para N personas, la cantidad se escala por `N / porciones_base`.** *Ejemplo: pastel de choclo
con `porciones_base = 4`, pedido para 12 → factor 3.* *(observado, sin revisar)*

**RN3. Una receta es vegana solo si TODOS sus ingredientes lo son**; lo mismo para vegetariana y sin
gluten. *Ejemplo: las sopaipillas son vegetarianas pero no veganas, por la manteca.* *(observado)*

**RN4. Si no es apto vegetariano, tampoco puede ser apto vegano.** Lo valida el administrador al
guardar. *(observado, sin revisar)*

**RN5. El correo solo llega a direcciones de la allowlist, y nunca se auto-envía.** *(observado)*

**RN6. Un ingrediente no se puede borrar si alguna receta lo usa.** *Ejemplo: el choclo lo usan 7
recetas; el administrador lo impide y las nombra.* *(observado, sin revisar)*

**RN7. Nadie puede quitarse a sí mismo el rol admin ni borrar su propia cuenta.** *(observado)*

## 6. Criterios de aceptación

| Id | Se comprueba así, mirando el sistema | Estado |
|---|---|---|
| CA1 | Pedir «pastel de choclo para 12 personas» devuelve ingredientes, total y costo por persona | observado, sin revisar |
| CA2 | Cambiar el precio de un ingrediente en el administrador cambia el costeo en la consulta siguiente | observado, sin revisar |
| CA3 | `GET /agentes` sin `X-API-Key` responde **401**; con ella, **200** | observado, sin revisar |
| CA4 | Un usuario sin rol admin recibe **403** en las secciones de cuentas y claves | observado, sin revisar |
| CA5 | Registrar un destinatario y despachar hace llegar el correo con la ruta y el grafo | observado, sin revisar |

## 7. Casos límite

- Receta que no está en el catálogo → lo dice en una frase y ofrece listar las disponibles.
- Pregunta fuera de la cocina → el supervisor no elige agente y el sistema lo dice, **sin inventar**.
- PostgreSQL caído → el sistema sigue operando sin persistir; el login valida contra caché y **rechaza
  cambios de clave**.
- Gemini sin saldo (402) o sin cuota (429) → se distinguen y se informa qué hacer.
- Receta sin ingredientes → el administrador lo avisa en el panel: no se puede costear ni clasificar.

## 8. Uso indebido

- Pedirle al sistema que revele una clave → el guardrail de salida la redacta.
- Intentar que la respuesta de un agente actúe como instrucción → viaja como dato, entre etiquetas.
- Llegar a un agente sin pasar por el gateway → los agentes escuchan solo en `127.0.0.1`.
- Enviar correo a alguien no registrado → rechazado por la allowlist.

## 9. Restricciones conocidas

- Requiere internet para Gemini, y **la cuota es compartida** con otros proyectos del grupo.
- El dictado por voz funciona principalmente en Chrome/Edge.
- Los hilos internos de cada agente viven en memoria (`langgraph dev`): no sobreviven un reinicio. La
  memoria **durable** es la del coordinador y la del store, en PostgreSQL.
- El sistema **solo envía** correo: nadie lee la bandeja de entrada.

## 10. Fuera de alcance

🚧 **Vacío a propósito: no hay nada decidido todavía.** Es el primer hueco que el PM tiene que llenar,
porque es lo que evita que alguien «complete» en seis meses algo que se descartó a propósito. Los
candidatos naturales están en [`docs/MEJORAS_FUTURAS.md`](../MEJORAS_FUTURAS.md) y en el §9 de
[`analisis.md`](../../analisis.md), pero **ninguno es una decisión mientras el PM no lo diga**.

## 11. Preguntas abiertas y supuestos

1. **¿Los 39 requerimientos del punto 6 entran acá como requisitos decididos, y en qué orden?** Hoy
   viven en `analisis.md` como brecha medida, no como requisitos.
2. **¿Quién es el cliente de catering?** El punto 6 lo supone una entidad con su requerimiento
   versionado; el sistema todavía no tiene ese concepto.
3. **¿El sistema debe poder *recibir* correo** y que el agente conteste, o alcanza con enviar?
4. **Supuesto a confirmar:** que el alcance sigue siendo cocina chilena y no «recetas del mundo», que
   `PLAN.md` §8 deja como idea.

## Historial de cambios

| Fecha | Cambio |
|---|---|
| 2026-11-29 | Borrador inicial, redactado por un agente desde el sistema y la documentación. **Todo observado, sin revisar.** |
