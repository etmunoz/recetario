<!--encabezado-grupo-->
> **Archivo:** `docs/requerimientos/constitucion.md`
> **Objetivo:** Los principios del Recetario — PENDIENTE: contiene las preguntas al PM, no principios
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2320 · **Última modificación:** 20261129 2320
<!--/encabezado-grupo-->

# Constitución de `Recetario para Servicios de Catering`

> [!CAUTION]
> **🚧 Este documento todavía no existe como constitución.** Lo que sigue son **preguntas al PM**, sin
> responder.
>
> **Un principio que inventa un agente es una preferencia del agente con autoridad de constitución**, y
> por eso acá no hay ninguno escrito. Cuando el PM conteste, las respuestas se pasan en limpio con el
> molde del manual central y este aviso se borra.

La constitución es lo que **nada de lo que venga después puede contradecir**: ni la especificación, ni
las reglas de desarrollo, ni un plan. La cambia solo el PM. Cada principio dice **cuándo se rompe y
cómo se nota** — un principio que no se puede ver roto no es un principio, es una buena intención.

---

## Preguntas al PM

### 1. ¿En qué idioma tiene que entender todo quien use el sistema?

Hoy **todo** está en español de Chile: el código, la interfaz, los mensajes de error, los correos y la
documentación. ¿Es un principio —y entonces una pantalla en inglés es un defecto— o es una
circunstancia del curso que podría cambiar?

### 2. ¿Qué tan simple tiene que ser, y a costa de qué?

El sistema muestra en vivo la ruta del coordinador, y eso cuesta pantalla y complejidad. ¿Es un
principio que **nada sea una caja negra**, aunque el resultado sea correcto? ¿Y cuando «más eficiente»
choque con «más entendible para quien nunca lo vio», qué gana?

### 3. ¿Quién tiene que poder decir «funciona» sin leer código?

Hoy lo verifican quienes lo construyeron. ¿Debe poder hacerlo el evaluador del curso? ¿Una empresa de
catering? La respuesta cambia qué cuenta como terminado.

### 4. ¿Cómo se tratan los datos de las personas?

Hoy se guardan correos, nombres de usuario y preferencias. **El punto 6 incorpora datos de salud** —
alergias y restricciones dietarias de los comensales—, que son de otra categoría. ¿Qué principio rige:
se recoge lo mínimo, se declara antes de recoger, se puede borrar a pedido?

### 5. ¿Qué pasa cuando el sistema no sabe?

Hoy, ante una pregunta fuera de su dominio, responde que no tiene un agente para eso en vez de
inventar. ¿Es un principio —**nunca inventar, siempre declarar el límite**— que valga también para los
costos, las calorías y los alérgenos? Es el que más pesa frente al auditor: ahí, **no saber y decirlo**
es distinto de equivocarse, pero **callarlo** se clasifica igual que violar la regla.

### 6. ¿Qué nunca puede pasar, aunque todo lo demás falle?

Pensado para escribirlo como una sola frase. Candidatos que se desprenden de cómo está construido hoy,
para aceptar, descartar o reemplazar:

- Que una receta llegue a un catering con un alérgeno que esa población declaró.
- Que el sistema escriba en la base de datos de otro proyecto.
- Que un secreto entre al repositorio.
- Que una caída de la base deje a alguien fuera **o** le degrade la clave.

### 7. ¿Hasta dónde llega la autonomía de los agentes?

Hoy el modelo **propone** un correo y la persona lo dispara; el correo solo va a direcciones
registradas. ¿Es un principio que **ninguna acción con efecto fuera del sistema ocurra sin una persona
que la pida**? ¿Vale también para el futuro kill switch y para los tickets del auditor?

---

## Excepciones

*(Se llena solo cuando el PM apruebe una excepción a un principio, con su motivo y su fecha.)*

| Fecha | Principio | Excepción aprobada | Motivo |
|---|---|---|---|

## Historial

| Fecha | Cambio |
|---|---|
| 2026-11-29 | Documento creado **con preguntas, sin principios**. Ningún principio fue escrito por un agente. |
