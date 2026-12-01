<!--encabezado-grupo-->
> **Archivo:** `docs/requerimientos/constitucion.md`
> **Objetivo:** Los principios del Recetario — lo que nada de lo que venga después puede contradecir
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2320 · **Última modificación:** 20261201 1049
<!--/encabezado-grupo-->

# Constitución de `Recetario para Servicios de Catering`

* **Estado:** vigente · **Decidida por:** Ezequiel Muñoz (PM) · **Fecha:** 2026-11-29
* **La cambia solo el PM.** Ni la especificación, ni las reglas de desarrollo, ni un plan pueden
  contradecirla. Lo que la contradiga no se hace, salvo excepción aprobada en la tabla del final.

> **Procedencia.** Estos siete principios son las respuestas del PM a siete preguntas, pasadas en
> limpio. **Ninguno lo redactó un agente por su cuenta**: el del §6 se propuso y el PM lo aceptó, y el
> del §4 se registró tal como el PM lo decidió, después de que el agente planteara una redacción
> alternativa que el PM descartó.

---

## 1. Todo en español

El sistema se entiende completo en **español**: la interfaz, los mensajes de error, los correos, el
código y la documentación.

- **Se rompe cuando** aparece una pantalla, un mensaje o un comentario en otro idioma.
- **Se nota** usando el sistema: cualquier texto que el usuario vea en otro idioma es un defecto, no
  una excepción tolerable.

## 2. Nada es una caja negra

La ruta tiene que ser **visible y clara**, porque los profesores la evalúan mirándola. El sistema
muestra, por cada consulta, qué agente eligió el supervisor y por dónde pasó.

- **Se rompe cuando** un componente produce un resultado correcto pero no se puede exhibir cómo
  llegó a él.
- **Se nota** cuando hay que leer código o logs para explicar una respuesta.
- **Cuando «más eficiente» choca con «más entendible para quien nunca lo vio», gana lo segundo**, y el
  motivo se escribe en el código.

## 3. Quién dice «funciona»

Lo dicen **Gustavo, Fabio y Ezequiel**, los tres, sin leer código: usando el sistema.

- **Se rompe cuando** algo se da por terminado porque pasa los tests pero ninguno de los tres lo usó.
- **Se nota** en el reporte de estado: si solo dice «la suite está verde», está en el nivel 1 de 3
  (ver reglas de desarrollo §7).

## 4. Los datos personales no reciben tratamiento especial

**Decisión del PM:** este es un trabajo de universidad; los datos personales se tratan **como cualquier
otro dato del sistema**. No hay política de retención, ni de borrado a pedido, ni clasificación por
categoría.

- **Alcance de la decisión:** los datos que el sistema guarda **hoy** — correo, nombre de usuario y
  preferencias de perfil. Las claves siguen con PBKDF2 y salt porque eso es una regla de ingeniería
  (`reglas_desarrollo.md` §9), no un tratamiento especial del dato.
- **Cuándo deja de aplicar:** el punto 6 del Agente Auditor incorpora **alergias y restricciones
  dietarias de los comensales**. Ese dato no existe todavía en el sistema; **cuando entre, esta
  decisión se vuelve a tomar**, porque fue tomada sobre otros datos.

## 5. Decir que no sabe, y escalar

Ante algo que no puede responder, el sistema **dice que no sabe y escala al humano** — a Gustavo,
Fabio o Ezequiel. No inventa y no adivina.

- **Se rompe cuando** completa un vacío con algo plausible en vez de declararlo.
- **Se nota** comparando la respuesta con lo que el sistema tenía disponible.
- Vale igual para recetas, costos, calorías y alérgenos.

## 6. Nunca presentar como cierto algo que no se puede respaldar

**El sistema nunca presenta como cierto algo que no puede respaldar con su catálogo.**

- **Se rompe cuando** inventa una receta, un precio o una caloría — y también **cuando afirma que algo
  *no tiene* un alérgeno si lo que pasa es que el dato falta**.
- **Se nota** comparando la respuesta contra la base: si afirma lo que no está ahí, se rompió.
- **Estaba roto y medido (2026-11-27):** 30 de 37 ingredientes tenían el campo de alérgenos vacío,
  y el modelo no distinguía «no tiene» de «no lo sabemos». **Resuelto el 2026-11-30**: el dato tiene
  tres valores, el catálogo quedó completo (88 de 88) y el sistema no afirma lo que no sabe. Queda
  pendiente que una persona revise las **103** declaraciones: las escribió el agente y las revisó un
  segundo modelo. **El PM aceptó ese riesgo el 2026-12-01** (R-11), con el sistema tal como está.
  fase 2 de esa hoja de ruta.

## 7. El agente no hace nada fuera de lo que se le pidió

**Todo lo que no esté dentro de lo que se le pide, se bloquea.** Ninguna acción con efecto fuera del
sistema ocurre sin que una persona la pida.

- **Se rompe cuando** el agente dispara algo por iniciativa propia: un correo, una escritura, una
  llamada a un tercero.
- **Se nota** en la bitácora de eventos: toda acción con efecto tiene que poder atribuirse a una
  persona que la pidió.
- Vale también para lo que viene: el **kill switch** y los **tickets** del Agente Auditor.

---

## Excepciones

*(Vacía. Se llena solo cuando el PM apruebe una excepción a un principio, con su motivo y su fecha.)*

| Fecha | Principio | Excepción aprobada | Motivo |
|---|---|---|---|

## Historial

| Fecha | Cambio |
|---|---|
| 2026-11-29 | Documento creado con las preguntas al PM, sin principios. |
| 2026-11-29 | **Siete principios establecidos** con las respuestas del PM. El §6 se propuso y fue aceptado; el §4 quedó como el PM lo decidió, descartando la redacción alternativa que propuso el agente. |
