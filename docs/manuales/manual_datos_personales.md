<!--encabezado-grupo-->
> **Archivo:** `docs/manuales/manual_datos_personales.md`  
> **Objetivo:** Manual de datos personales — qué se guarda de las personas, cuánto tiempo y cómo se borra  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261202 1130 · **Última modificación:** 20261202 1130
<!--/encabezado-grupo-->

# Manual de datos personales — Recetario para Servicios de Catering

**Proyecto:** `etmunoz/recetario`
**Autor:** Fabio Durán · Gustavo Reyes · Ezequiel Muñoz
**Audiencia:** quien administra el sistema y tiene que responder por lo que guarda de las personas.
**Contesta:** ¿qué se guarda de las personas, cuánto tiempo, y cómo se borra?
**Fecha de creación:** 2026-12-02
**Última actualización:** 2026-12-02 — nace con la implementación de `DOC-G05` (decisión **D4** del PM).

---

## Lo primero, porque cambia cómo leer todo lo demás

> **No usar con datos reales de personas.**

Que exista una política de retención **no** vuelve al sistema apto para datos reales. No hay cifrado
en reposo, no hay contrato de tratamiento, la base vive en una instancia **compartida** con otros
proyectos, y el enmascarado de datos personales del gateway es una red, no una garantía. Lo que esta
política resuelve es otra cosa: que **un dato que entró por error no se quede para siempre**, y que se
pueda borrar lo de una persona cuando lo pide.

Está en el [`README.md`](../../README.md) y en el [`manual_usuario.md`](manual_usuario.md), y sigue
vigente. Es la parte de **R-13** que no se mitigó.

## De dónde sale esta política

| | |
|---|---|
| **Hallazgo** | `DOC-G05` (`TK-0FA9000E`), **alto**, auditoría AUD-2E9A9EA757 |
| **Decisión** | **D4** del [plan de remediación](../planes/historicos/plan_remediacion_auditoria_20261201_1059.md): *implementar* la política, no aceptar el riesgo |
| **Quién decidió** | Ezequiel Muñoz (PM), 2026-12-01; los plazos y el responsable del borrado, el 2026-12-02 |
| **Riesgo que modifica** | **R-13**, que estaba *aceptado*, pasa a *mitigado* — ver [`manual_riesgos.md`](manual_riesgos.md) |

## Qué se guarda de las personas

**Dieciséis tablas en siete almacenes**, y no se tratan igual porque no guardan lo mismo. Las que
tienen algo de una persona son éstas:

| Tabla | Qué hay ahí de una persona |
|---|---|
| `conversaciones` | **lo que escribió** y lo que el sistema le respondió. Es lo que de verdad puede contener un dato personal |
| `perfiles` | el nombre con que quiere que se le hable, su idioma, su saludo |
| `eventos` | su **traza**: cuándo entró, qué cambió, qué borró |
| `accesos` | log técnico del gateway: ruta, método, status. No lleva contenido |
| `despachos` | a qué dirección se despachó qué, y si salió |
| `destinatarios` | la **allowlist** del correo: a quién puede escribirle el sistema |
| `trazas` | la **decisión** que tomó el sistema en cada consulta suya: qué agente, cuánto tardó, cuántos tokens. **No el texto** de la pregunta: sólo su largo y una huella con sal |
| `usuarios` | su **cuenta** del login |
| `pausas` | quién pausó o reactivó un agente, y con qué acta |

**Los plazos no se repiten acá**, a propósito: los declara `src/memoria/retencion.py` y se leen
corriendo

```bash
.venv/bin/python tools/purgar_datos_antiguos.py --plazos
```

Un manual que copia los números se desincroniza del código, y el síntoma es un manual que afirma un
plazo que el sistema no aplica. Lo que sí vale escribir es **el criterio**:

- **Lo que puede llevar un dato personal se guarda el plazo más corto.** Son las conversaciones.
- **La traza de auditoría se guarda el más largo.** Es lo que permite responder *«¿quién hizo
  esto?»*, y es lo último que conviene perder. Hay una prueba que falla si alguien invierte los dos
  plazos.
- **Lo que es estado actual no tiene plazo.** `perfiles` y `destinatarios` no son histórico: son el
  nombre con que alguien quiere que se le hable y a quién puede escribirle el sistema. Borrarlos por
  antigüedad le quitaría a alguien su configuración por no haber entrado en tres meses, y dejaría de
  despachar correo sin que nadie lo hubiera pedido. **Se borran a pedido, no por el calendario.**

> **Un punto ciego que duró un día, y vale contarlo.** Hasta el 2026-12-02 la política miraba **un
> almacén de siete**: sólo el de la memoria conversacional. La prueba de *«toda tabla tiene plazo
> decidido»* estaba en verde, y lo estaba de verdad — para las seis tablas que miraba. `trazas`,
> `usuarios`, `pausas`, `config`, `estado` y las cinco del catálogo estaban fuera del alcance del
> control. **El defecto no estaba en una tabla olvidada: estaba en el alcance de quien controlaba.**
> Ahora las tablas se derivan de los `_ddl` de todos los almacenes declarados en `ALMACENES`, y hay
> una prueba que **escanea `src/` buscando `Almacen(`** y falla si aparece uno que no esté declarado.
>
> Las once tablas que se decidieron ese día quedaron **todas** en `SIN_PLAZO`, y el patrón es el
> mismo: **son estado actual, no histórico.** Una tabla de estado purgada por antigüedad no «libera
> espacio»: borra la clave de Gemini, deja a alguien sin cuenta, o —la peor— hace que un agente
> **pausado** se lea como activo. Cada una lleva su motivo escrito, y hay una prueba que falla si un
> motivo es demasiado corto para ser uno: *«ídem: el catálogo de recetas»* no pasó.

## Cómo se borra lo viejo: solo

Lo hace el timer `recetario-purga.timer`, **todos los días**, sin que nadie se acuerde:

```bash
sudo systemctl status recetario-purga.timer     # cuándo corrió y cuándo corre
sudo systemctl list-timers 'recetario-*'
```

Dos detalles que no son decorativos:

- **`Persistent=true`**: si el servidor estuvo apagado a la hora prevista, la purga corre al
  arrancar en vez de saltarse el día. Una purga que se saltea no es una política.
- **La unidad `recetario-purga.service` no declara `WantedBy=`**, así que no la arranca el boot y
  **el script de despliegue no la ofrece para reiniciar**. Es deliberado: un
  `systemctl restart recetario-purga` **ejecutaría la purga**, y ese comando está pensado para
  copiarse y pegarse. El script lista sólo las unidades de arranque permanente, decidiéndolo por el
  contenido de cada unidad y no por su nombre.

Para adelantarla a mano hay dos vías. La de la pantalla está más abajo; por línea de comandos:

```bash
.venv/bin/python tools/purgar_datos_antiguos.py            # qué se iría — NO borra
.venv/bin/python tools/purgar_datos_antiguos.py --aplicar   # borra
```

**Sin `--aplicar` no borra nada**, y lo dice en la salida. Una herramienta que borra por omisión no se
puede usar para mirar.

## Por qué es lícito tratar estos datos, y cómo se comprueba quién pide

**Base de licitud: ejecución de un contrato.** El tratamiento se apoya en el **contrato de adhesión**
que el cliente de catering acepta al suscribirse a la plataforma. No es consentimiento suelto ni
interés legítimo: **lo que se guarda es lo necesario para prestar el servicio contratado**, y eso es
lo que fija el límite de la minimización — no una preferencia de diseño.

**Verificación de identidad: antes de ejecutar nada, y fuera de la aplicación.** Quien ejerce un
derecho acredita su identidad ante el Delegado de Protección de Datos por un procedimiento **externo
al sistema**; recién después un administrador ejecuta la operación desde la pestaña **Datos**.

> **Por qué fuera y no dentro.** Una sesión abierta acredita que alguien es *un usuario*, no que sea
> **el titular de los datos que pide borrar**. Y el borrado se lleva la traza de auditoría: es
> irreversible. Un paso humano, antes de tocar nada, es lo que impide que una suplantación destruya
> los datos de otra persona — y es más barato que cualquier mecanismo que pudiéramos construir
> adentro.

## Quién responde por esto: el Delegado de Protección de Datos

**Ezequiel Muñoz** · `ezequiel@etmk.cl`

Es la vía **formal** para ejercer los derechos que la ley reconoce sobre los datos personales:
**acceso** (saber qué hay), **rectificación** (corregirlo), **supresión** (que se borre),
**oposición** (que se deje de usar) y **portabilidad** (recibir una copia).

Tres cosas que conviene tener claras:

- **Va separado del buzón general** (`recetario@etmk.cl`). Un reclamo de datos personales no entra
  por el mismo lugar que una duda sobre una receta, y la ley distingue.
- **El agente lo entrega cuando se lo preguntan.** Está en el prompt de la recepción, leído de
  `src/config/contacto.py` para que no pueda quedar desactualizado en dos lugares.
- **Su dirección está exenta del enmascarado de correos**, igual que el buzón del proyecto. Si no lo
  estuviera, el guardrail la convertiría en `[CORREO]` y la persona se quedaría sin poder ejercer su
  derecho — que es exactamente lo que estuvo a punto de pasar con el buzón de derivación.

## Cómo se borra lo de una persona: a pedido

En la pestaña **Datos** del administrador (`:8813`), que **exige rol admin**. Ahí se ve, por cada
persona de la que haya algo guardado, cuántas filas hay y en qué tablas, y se borra con un botón que
pide confirmación.

Tres cosas que conviene tener claras antes de apretarlo:

1. **Se lleva su traza de auditoría.** Es lo que pidió D4 —*borrado a pedido*— y tiene un costo: se
   pierde el registro de qué hizo esa persona. Lo que sobrevive es **el hecho del borrado**: quién lo
   ejecutó, sobre quién y cuántas filas queda en `eventos`.
2. **No borra la cuenta del login.** Dar de baja a alguien es **otro** pedido, y se hace en la pestaña
   Usuarios. Si el borrado de datos diera también de baja, un pedido de borrado terminaría dejando a
   la persona sin poder entrar.
3. **No toca la allowlist del correo.** No es un dato de la persona que se borra: es a quién puede
   escribirle el sistema.

**La lista de personas sale de los datos, no del padrón de cuentas.** Importa: quien fue dado de baja
desaparece de la pestaña Usuarios pero sus conversaciones y su perfil siguen ahí, y es **la persona
más probable que pida el borrado**. En la pantalla aparece con la marca `sin cuenta`.

Por línea de comandos:

```bash
.venv/bin/python tools/purgar_datos_antiguos.py --usuario ana              # qué hay — NO borra
.venv/bin/python tools/purgar_datos_antiguos.py --usuario ana --aplicar    # borra
```

## Qué impide que esta política se pierda

No es la disciplina de acordarse, que no es un mecanismo:

| Control | Qué impide |
|---|---|
| `tablas_sin_decidir()` + su prueba | Que alguien agregue una tabla y sus datos queden fuera de la política **en silencio**. La lista de tablas se deriva del DDL |
| La prueba de los plazos relativos | Que se invierta el criterio y se guarde más tiempo lo sensible que la traza |
| La prueba de que mirar la pantalla no borra | Que un diagnóstico se convierta en una intervención |
| `SOLO_ADMIN` + la prueba por HTTP | Que una sección nueva del administrador quede sin permiso. Ver abajo |
| `recetario-purga.timer` | Que la purga dependa de que alguien la corra |

## Lo que apareció al implementar esto

Un **agujero de autorización**, propio y no de la auditoría. El permiso del `POST` del administrador
se gobernaba con una lista de prefijos escrita a mano —`/usuarios/`, `/pausas/`, `/config`— al lado de
la lista de páginas del `GET`. Al agregar la sección `/datos` **quedó fuera**: un usuario logueado
**sin rol admin** podía borrar los datos de otra persona armando el `POST` a mano. Ocultar la pestaña
nunca fue el control.

Los dos permisos ahora derivan de una sola tupla, `SOLO_ADMIN`, y hay una prueba **por HTTP** —la
primera del administrador— que arma ese pedido con una sesión sin rol y exige **403**. Se verificó
revirtiendo el arreglo: con el gate viejo, `/datos/purgar` y `/datos/borrar` devuelven **200**.

Está escrito en [`manual_riesgos.md`](manual_riesgos.md) dentro de R-13 y en
[`docs/APRENDIZAJES.md`](../APRENDIZAJES.md).

## Dónde sigue esto

- [`manual_riesgos.md`](manual_riesgos.md) — ¿qué puede salir mal, qué se hizo y qué sigue abierto? **R-13** vive ahí.
- [`manual_seguridad.md`](manual_seguridad.md) — ¿es seguro, y cómo se verifica que lo sigue siendo?
- [`manual_administrador.md`](manual_administrador.md) — ¿cómo lo configuro y opero día a día? La pestaña **Datos**, paso a paso.
- [`manual_tecnico.md`](manual_tecnico.md) — ¿cómo está construido? El módulo de retención y el timer.
