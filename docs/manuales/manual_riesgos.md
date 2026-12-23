<!--encabezado-grupo-->
> **Archivo:** `docs/manuales/manual_riesgos.md`  
> **Objetivo:** Registro de riesgos — qué puede salir mal, qué se hizo y qué sigue abierto  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261130 1045 · **Última modificación:** 20261201 1049
<!--/encabezado-grupo-->

# Registro de riesgos — Recetario para Servicios de Catering

**Proyecto:** `etmunoz/recetario`
**Autor:** Fabio Durán · Gustavo Reyes · Ezequiel Muñoz
**Audiencia:** el PM y quien opere el sistema.
**Contesta:** ¿qué puede salir mal, qué se hizo, y qué sigue abierto?
**Fecha de creación:** 2026-11-30
**Última actualización:** 2026-12-02 — **R-20**: el agente no cubre la logística ni la presentación de la entrega (aceptado por el PM). Antes: **R-19**: el vocabulario de alérgenos era texto libre y un tipeo hacía que una receta se declarara libre de ese alérgeno. Antes: **R-13** pasa de *aceptado* a **mitigado**: hay política de retención (DOC-G05, decisión D4). Antes: 2026-12-01 — **R-11 pasó a ACEPTADO** por el PM, con las 103 declaraciones
tal como están. Quedan **5 abiertos**, ninguno con daño físico.

---

## Antes de leer

**Acá no hay riesgos teóricos.** Cada entrada salió de algo que **pasó** o que se **midió**. Un
registro lleno de riesgos abstractos entrena a ignorarlo.

- **Un riesgo pasa a *mitigado* cuando existe evidencia de la verificación**, no cuando se escribió el
  arreglo. La línea *«cómo se verificó»* es la que decide el estado.
- **Un riesgo *aceptado* lleva quién lo aceptó y cuándo.**

**Lo que NO está acá:** el modelo de amenaza y el inventario de superficie →
[`manual_seguridad.md`](manual_seguridad.md).

---

## Abiertos

### R-02 · Los agentes no tienen autenticación propia

**Impacto: alto · Probabilidad: baja · Estado: ABIERTO, con el control verificado**

`langgraph dev` sirve los dos grafos en `:2026` **sin credencial**. La afirmación *«el gateway es el
único acceso»* se sostiene en el **enlace de red**, no en autenticación.

**Medido:** `ss -lntp` en el host → los cinco servicios en `127.0.0.1` únicamente. **El control
funciona hoy.** Desde fuera **no se pudo medir**: el arnés probó el puerto 65001, donde no hay nada, y
también «conectaba» — algo en el camino de red acepta cualquier TCP.

**Y hay una capa de tokens sin cablear:** `auth.py` tiene `validar_token`, `cargar_identidades` y
`token_para`, **con pruebas**, y **ninguna se llama en `src/`**. Es herencia del proyecto de origen,
donde un *«puente»* recibía las llamadas A2A; acá no existe. Enviar un token que nadie valida no
protege nada.

**Residual:** es un **control único**, sin defensa en profundidad.

---

### R-03 · Quien tenga la `API_KEY` puede actuar como cualquier usuario

**Impacto: alto · Probabilidad: baja · Estado: ABIERTO — espera aceptación del PM**

El gateway toma la identidad de `X-Usuario` y **no la valida**: la pone el BFF.

**CONFIRMADO por el arnés**, no leído: con la `API_KEY` y un `X-Usuario` inventado,
`GET /mi-correo` responde **200**. Es el único hallazgo confirmado de la corrida.

**No se «arregla»: se acepta o se cambia la arquitectura.** Queda abierto porque **un riesgo aceptado
lleva nombre y fecha**, y todavía no los tiene.

---

### R-04 · `modo_demo` está muerta y falla hacia el lado permisivo

**Impacto: medio · Probabilidad: baja · Estado: ABIERTO**

`auth.py::modo_demo()` devuelve `True` —*sin exigencia de token*— cuando no hay `A2A_TOKENS_VALIDOS`.
**No la llama nadie** (0 en `src/`, 0 en `tests/`), y esa es la única razón de que hoy no importe. Si
alguien la cablea sin leerla, desactiva la exigencia de token **por omisión**.

**Medido:** auditoría del paso 7, hallazgo F4, confianza alta.

---

### R-06 · No hay ninguna verificación de servidor antes de publicar

**Impacto: medio · Probabilidad: media · Estado: ABIERTO (parcialmente mitigado)**

No hay CI. Lo único que verifica antes de publicar son los **hooks locales**. Y `hbkfabio` y
`guswolf-007` tienen permiso **`write`**.

**Medido:** la API de GitHub responde **403** *«Upgrade to GitHub Pro or make this repository public»*
para *branch protection* **y** *rulesets*; el rol `Triage` **no existe** en un repositorio de usuario
(**422**). Bitácora 0013.

**Decisión del PM (2026-11-29):** se deja `write` y **él hace los push a `main`**. **Es un acuerdo
entre personas, no un control.**

**Parcialmente mitigado, en dos cosas:**

1. El despliegue **se niega** si el clon no tiene los hooks (Control 0, verificado).
2. **Desde el 2026-11-30 hay CI** (`.github/workflows/comprobaciones.yml`): corre **las mismas seis
   comprobaciones** de `.githooks/comprobaciones` —el mismo archivo, no una copia— en una máquina
   limpia, en cada *pull request* y en cada push a `main`. Ya no depende de que quien empuja tenga
   los hooks instalados.

**Lo que CI no cierra, y hay que saberlo:** sin *branch protection* el chequeo **se ve pero no es
obligatorio** — nada impide fusionar en rojo. La protección de rama necesita GitHub Pro en una repo
privada y el PM decidió no pagarla. Así que es un aviso fuerte, **no una puerta**.

---

### R-07 · No se verificó que el rol de PostgreSQL esté acotado

**Impacto: alto · Probabilidad: baja · Estado: ABIERTO — NO VERIFICADO**

El aislamiento declarado es **rol/base dedicados + esquema propio**. **No** se comprobó que el rol
`recetario` no pueda tocar otras bases ni el `public` de otros proyectos, porque implicaba revisar
privilegios en una instancia compartida en producción. **No sé** si están acotados; lo digo en vez de
suponerlo.

**Qué lo cierra:** que el administrador revise `\du`, `\l` y los `GRANT` del rol.

---

### R-21 · La API externa `/api/chat` es gasto de Gemini en manos de un tercero

**Impacto: medio · Probabilidad: baja · Estado: ABIERTO — inactivo mientras no haya clave**

Desde el 2026-12-17 el canal web expone `POST /v1/chat/completions` (y los alias `/api/chat` y `/api/v1/chat/completions`)
**hacia internet**, autenticado con una clave propia, `CLAVE_API_EXTERNA`, distinta de la `API_KEY`
interna. Se construyó para que la prueba del profesor pudiera hablar con el agente desde fuera.

**Lo que abre:** quien tenga esa clave puede preguntarle al agente lo que quiera, y **cada pregunta
cuesta dinero** — es una llamada real a Gemini, con la clave del proyecto (ver **R-12**). También
queda escribiendo en `conversaciones` y en la traza, bajo el usuario `api-externa`.

**Lo que lo acota, y está verificado:**

- **Cerrada por omisión.** Sin clave configurada, la ruta devuelve 401 a todo el mundo, también a
  quien traiga una clave. No es un `if` suelto: es el camino que toma la función cuando no hay nada
  con qué comparar, y hay una prueba que falla si alguien lo invierte.
- **Revocable sin desplegar.** La clave se borra desde `/config` en el administrador y la puerta se
  cierra en la siguiente petición.
- **Límite de frecuencia: sólo el techo global.** `api-externa` **no tiene tope por usuario** desde
  el **2026-12-18**, por decisión del PM. El tope por usuario existe para **repartir entre
  personas**, y por esa puerta entra un solo llamador: lo que no reparte, no limita. Lo que sí
  protege la cuota de Gemini —el dinero— es el **techo global de 200 por minuto**, que sigue
  aplicándose y es el que acota el gasto de esta puerta.
  *Se llegó acá después de que el tope fuera, **dos veces en un día**, la única causa de un NO APTO:
  con 20 la auditoría dio 1 de 35; con 60 frenó 45 de 131 la primera vez y 48 la segunda, y en las
  dos ocasiones los hallazgos **críticos** no fueron defectos del agente sino `429` que el juez leyó
  como respuestas. Subir el número falló dos veces.*
- **Datos personales enmascarados** antes de guardar y antes de llegar al modelo, igual que el chat.

**Residual, y es lo que hay que aceptar o no:** la clave es un secreto compartido con alguien de
fuera del equipo. Si se filtra, el costo es cuota de Gemini hasta que alguien la borre. **No hay
tope de gasto por clave**, sólo de frecuencia: un uso sostenido dentro del límite igual consume.

**Y un efecto de segundo orden, medido el 2026-12-18:** los 429 no son gratis. La ráfaga de
rechazos la leyó **ModSecurity** como un ataque y **fail2ban baneó la IP** — lo que dejó **los tres
sitios** sin servicio para quien estaba probando, no sólo la API. El síntoma no se parecía a la
causa: parecía que el sistema se había caído.

Se resolvió exentando, en las dos jaulas **web** (`modsecurity` y `apache-escaneos`), las dos IP
desde las que el equipo prueba. `sshd`, `postgresql`, `ispconfig` y las de correo siguen protegiendo
igual. **Esa exención es deuda y tiene fecha de vencimiento:** son IP domésticas, cambian, y
mientras estén declaradas esas dos direcciones no tienen protección de fuerza bruta en el frente
web. Se quitan cuando termine la evaluación.

**Qué lo cerraría:** un tope de consultas por día para `api-externa`, o borrar la clave al terminar
la prueba — que es lo que corresponde si es para una demostración puntual.

---

### R-22 · Cuatro aplicaciones comparten una sola cuenta de sistema en la VPS

**Impacto: alto · Probabilidad: baja · Estado: ABIERTO — mitigado por convención, no por el sistema**

En la VPS corren, **con el mismo UID 5009**, cuatro aplicaciones que no tienen nada que ver entre sí:

```
/var/www/clients/client1/web6/home/etmkuseretmk2/recetario          <- este proyecto
/var/www/clients/client1/web6/home/etmkuseretmk2/agente2            <- el AGENTE AUDITOR
/var/www/clients/client1/web6/home/etmkuseretmk2/ia_vetdesk_back    <- otro proyecto del PM
/var/www/clients/client1/web6/home/etmkuseretmk2/demo_agente        <- otro proyecto del PM
```

Medido el 2026-12-23: **15 procesos del Recetario y 17 ajenos**, todos del mismo usuario.

**No es culpa de ISPConfig.** El panel ya creó ~20 sitios, cada uno con su propia cuenta; `agente2.etmk.cl`
existe como sitio con usuario propio. Comparten el UID porque las cuatro aplicaciones **se instalaron
dentro del home de `web6`** en vez de cada una en el suyo.

**Lo que abre:**

- **Cualquier proceso de cualquiera de las cuatro puede leer, escribir o matar a los de las otras.** No
  hace falta un error de permisos: para el sistema operativo **son el mismo usuario**.
- **Un script de operación de un proyecto puede llevarse puesto a otro.** Es un riesgo concreto, no
  teórico: `tools/reiniciar_servicios.sh` manda señales a procesos, y un patrón un poco más laxo
  —`pkill -f recetario`, sin anclar— habría alcanzado procesos ajenos.
- **Y el peor caso tiene nombre: `agente2` es el Agente Auditor**, el que evalúa este proyecto para la
  nota. Romperlo desde una herramienta nuestra sería inutilizar al evaluador.
- Los secretos de los cuatro proyectos (`/etc/<proyecto>.env` y las credenciales en cada home) quedan
  al alcance de cualquiera de ellos. Es el mismo tipo de defecto que **R-01**, un nivel más adentro:
  allá se protegió de los otros 15 sitios, y adentro del propio sitio no hay frontera.

**Lo que lo acota hoy, y está verificado:**

- La selección de procesos de `tools/reiniciar_servicios.sh` mira **el ejecutable** y exige el venv de
  este proyecto. Medido: **8 procesos propios alcanzados, 0 ajenos**.
- `tests/test_reinicio_de_servicios.py` lo fija con **la misma expresión `awk` del script** y en las dos
  direcciones: que no alcance ninguno ajeno, y que sí alcance todos los nuestros —un ancla tan estricta
  que no alcanza nada también pasaría la primera—.
- La regla de `AGENTS.md`: lo que le toca a otro proyecto **se escribe como entrega en éste**, no se
  ejecuta allá.

**Por qué sigue ABIERTO:** todo lo anterior es **convención y disciplina dentro de nuestro código**. La
separación la sostienen las rutas, no el sistema operativo, y una convención protege hasta el primer
script que se escriba sin acordarse de ella. La mitigación real es que cada aplicación tenga **su propia
cuenta**, y eso ni siquiera depende de nosotros: necesita **root en el servidor**, que esta cuenta no
tiene (ver [`../APRENDIZAJES.md`](../APRENDIZAJES.md) §16).

**El plan está escrito** en [`../planes/plan_cuentas_separadas_por_aplicacion_20261223_2200.md`](../planes/plan_cuentas_separadas_por_aplicacion_20261223_2200.md),
y **deliberadamente no se ejecuta todavía**: recrea entornos virtuales y reescribe unidades de systemd,
así que tiene por diseño una ventana en la que algo no levanta — y una de las cuatro aplicaciones es el
auditor, con la entrega del taller final al **4 de enero de 2027**. Hacerlo antes sería arriesgar
justamente al evaluador para ganar una separación que hoy ya está acotada. **Se ejecuta después de la
entrega**, una aplicación por vez.

> **Decisión de alcance:** tres de las cuatro aplicaciones **no son de este proyecto**. Acá se registra
> el riesgo porque nos afecta y porque nuestras herramientas operan en esa máquina; el plan se escribe
> como entrega, y **ejecutarlo es decisión del PM** en cada proyecto.

---

## Mitigados, con la evidencia

### R-01 · Los secretos los podía leer el servidor web de los otros 15 sitios

**Impacto: alto · Estado: MITIGADO · 2026-11-30**

`/etc/recetario.env` era `root:client1` modo **640**, y `client1` incluye **`www-data`** — el usuario
de Apache que sirve **15 sitios** en ese host compartido. Una falla de lectura de archivos en
**cualquiera** de ellos exponía `GOOGLE_API_KEY` (crédito comprado: dinero real), `API_KEY`,
`SMTP_PASS`, `CLAVE_INICIAL` y la clave de PostgreSQL.

**Cómo se midió el riesgo:** `ls -l` → `-rw-r----- root client1` · `getent group client1` →
`client1:x:5005:www-data` · `ls -d /var/www/clients/client1/web*` → **15**.

**Qué se hizo** (el PM, con `sudo`, el 2026-11-30):

```bash
sudo chown root:root /etc/recetario.env
sudo chmod 600 /etc/recetario.env
```

Y reiniciar para que el nuevo contenido se lea (esto **no** necesita sudo):

```bash
bash tools/reiniciar_servicios.sh
```

**Por qué eso no rompe los servicios:** `systemd` lee el `EnvironmentFile` **como root**, antes de
bajar a `User=web6`. Se verificó antes de proponerlo, no después.

**Cómo se verificó, de punta a punta:**

| Qué | Resultado |
|---|---|
| Permisos | `-rw------- root root` |
| **`www-data`** —los 15 sitios— puede leerlo | **no** |
| `web6` puede leerlo | no (y es lo esperado) |
| Los 6 servicios | **activos** |
| El entorno llegó al proceso | **4 de 4** claves críticas en `/proc/<pid>/environ` |
| Los tres sitios | 302→`/login`, 200, 200 |
| El gateway | `/salud` ok · `/agentes` sin clave → **401** |
| Una consulta real | el agente devolvió el costeo completo de una receta |

**La consecuencia asumida, y está escrita donde corresponde:** `tools/resetear_clave.py` hacía
`. /etc/recetario.env` desde la shell y **ya no funciona como `web6`**. No es un problema práctico
—para dar o resetear claves se usa el sitio administrador, que además deja registro en el monitor—
pero el manual de administración lo decía como alternativa y se corrigió.

---

### R-18 · `tools/aplicar_encabezados.py` escribía en todo el repositorio sin pedir nada

**Impacto: medio · Estado: MITIGADO · 2026-11-30**

El script reescribe los encabezados de los archivos del proyecto, y al hacerlo **reemplaza el
`Objetivo:` escrito a mano por uno genérico** y **descarta las líneas `Proyecto:` y `Origen:`**. Ya
pasó: dañó **58 archivos** en una corrida y hubo que revertirlos; algunos se restauraron a mano.

**Cómo se midió:** el diagnóstico del paso 0 lo registró como hallazgo 8. En el cierre (2026-11-30)
se comprobó que **sigue en el repositorio, con 313 líneas y sin una sola advertencia dentro del
archivo**.

**Por qué sigue abierto:** lo único que impide que alguien lo corra es recordar que no hay que
correrlo. **Eso no es un mecanismo** — es la misma propiedad que convirtió R-16 en un incidente.

**Qué se hizo:** se le aplicó el patrón que este proyecto ya usaba en
`tools/migrar_sqlite_a_postgres.py`. **Por omisión ahora hace un dry-run**: dice qué archivos
cambiaría y **no escribe ni uno**. Escribir exige `--aplicar` explícito, y el propio script avisa
antes de que conviene commitear primero para poder revertir. `--check` sigue igual, para los hooks.

**Cómo se verificó:** se corrió sin argumentos y se comparó la **huella md5 de todos los archivos
versionados** antes y después: **idéntica**. Y `--check` sigue saliendo con `1` cuando falta un
encabezado.

> **Un dato que el dry-run dejó a la vista, y mide bien el riesgo que había:** al correrlo el
> 2026-11-30 decía que **83 archivos** no tienen el encabezado «al día» — entre ellos **`CLAUDE.md`**, que por diseño es **una
> sola línea** (`@AGENTS.md`), y los `.toml` de configuración de las herramientas. Una corrida con
> `--aplicar` los habría «arreglado» a todos. Eso es exactamente el daño de los 58 archivos de la
> primera vez, y ahora requiere escribirlo a propósito.

---

---

### R-05 · La política de sesión vivía en dos lugares

**Impacto: medio · Estado: MITIGADO · 2026-11-30**

`sesion.py` existe para ser la mecánica compartida. `monitor.py` usa sus constantes 3 veces,
`admin.py` 4, **`web.py` —el sitio con más usuarios— cero, y no la importa**: tiene su propio
`MAX_FALLOS`, `VENTANA_FALLOS`, `SESION_TTL`, almacén y cookie.

**Los tres valores coinciden hoy**, así que **nada está roto**. El riesgo es que endurecer el
anti-fuerza-bruta en `sesion.py` **no llegue al chat**, y nada lo avise.

**Medido:** auditoría del paso 7, hallazgo F1, confianza alta.

**Qué se hizo:** `web.py` pasó a usar `src/canales/sesion.py`, como ya hacían `monitor.py` y
`admin.py`. Desaparecieron su `SESIONES`, `INTENTOS`, `MAX_FALLOS`, `VENTANA_FALLOS`, `SESION_TTL`,
`_throttled`, `_fallo`, `_ok_login`, `_nueva_sesion` y las cuatro cadenas `"recsid"` escritas a mano.
**Eso cierra también F2:** `COOKIE_CHAT` dejó de estar muerta y ahora se usa en 4 lugares.

**Cómo se verificó — la suite no cubre `web.py`, así que se probó el login de verdad**, levantando el
módulo real en un puerto propio:

| Caso | Resultado |
|---|---|
| Clave incorrecta | **401** |
| Siete intentos más | frena con **429 al sexto** (`MAX_FALLOS = 6`) |
| El frenado alcanza también a la clave **correcta** | **429** — la prueba de que el control es real y no cosmético |
| Clave correcta | **302** con `recsid` + `HttpOnly` + `SameSite=Lax` + `Secure` + `Path=/` |
| `/` con la cookie · sin la cookie | **200** · **302** |
| `/logout` | **302** y borra la cookie (`Max-Age=0`) |
| `/` con la cookie ya cerrada | **302** |

Y el `import secrets` quedó sin uso al delegar en `sesion.abrir()`, así que se quitó: no se deja
código muerto mientras se arregla código muerto.

---

---

### R-08 · Se escribieron cuatro tablas en la base de otro proyecto en producción

**Estado: MITIGADO · 2026-11-29**

**Pasó.** Una corrida de pruebas con un `.env` heredado de `tarea_2` escribió cuatro tablas en el
`public` de la base `t2c2`, de otro proyecto en producción.

**Qué se hizo:** respaldo con `pg_dump`; borrado **con autorización explícita del PM** y tras probar
la propiedad con tres huellas estructurales. De raíz: **esquema propio** por conexión (`PG_SCHEMA`) y
**`tests/conftest.py` que vacía `PG_DSN`** — la suite pasó a ser hermética **por construcción**.

**Cómo se verificó:** 152 pruebas pasaban con `PG_DSN` vacío al mitigarlo (medido el 2026-11-29); ninguna toca un PostgreSQL real. La hermeticidad es **por construcción**, así que la cifra de la suite crece sin cambiar lo verificado: al 2026-12-22 son 894.

---

### R-09 · Se desplegó código que no existía en ningún commit

**Estado: MITIGADO · 2026-11-29**

**Pasó.** Se encadenó `commit; push; deploy`; un hook frenó el commit, la cadena siguió, y la VPS
quedó con el árbol sin commitear. La causa de fondo era peor: `AGENTS.md` **ordenaba el flujo al
revés**.

**Qué se hizo:** el script **se niega** si hay cambios sin commitear, si el commit no está en
`origin`, o si el clon no tiene los hooks. Sello `.desplegado`. Flujo corregido a tres ciclos.

**Cómo se verificó:** frena con salida **1**; filtro de exclusiones **10/10**; Control 0 probado.

---

### R-10 · Restos de los proyectos de origen sobreviviendo

**Estado: MITIGADO · 2026-11-30**

**Pasó tres veces** después de declarar la desvinculación completa: **monitor_puente.py** —que el
PM había pedido borrar— y **test_tarea2.py** quedaron **en el servidor**, y
`ejemplo_mcp_langgraph.py` en el código.

**Causa raíz:** se verificó **buscando lo que ya se sabía que existía**, no barriendo.

**Qué se hizo:** el despliegue **avisa** qué archivos están en la VPS y ya no en el repo.

**Cómo se verificó:** en su **primera** corrida encontró los dos de la VPS. Hoy: **0 huérfanos**.

---

### R-12 · La clave de Gemini es dinero y puede agotarse en silencio

**Estado: MITIGADO · 2026-11-29**

El sistema distingue **402** (sin crédito) de **429** (ritmo) y lo informa; el monitor muestra el
estado. **Lo que no se puede verificar es el saldo:** la API no lo expone.

---

### R-15 · El coordinador apuntaba al langgraph de OTRO proyecto

**Impacto: alto · Estado: MITIGADO · 2026-11-30**

`A2A_BASE` **no estaba definida en producción** —ni en `/etc/recetario.env` ni en las units—, así que
el código usaba su valor por omisión, que es el de **desarrollo local**: `http://127.0.0.1:2024`.

Y en `:2024` del servidor escucha el langgraph de **`tarea_1_curso_2`**. Medido:

    :2024 sirve -> proteinman · agente_meteorologo · agente_cocina · agente_tomas
                   agente_fabio · agente_ezequiel · agente_viajes
    :2026 sirve -> agente_administrador · agente_cocinachilena   (el Recetario)

Es justo lo que el PM pidió evitar: *«que te independices completamente… no quiero problemas los otros
proyectos que están en producción»*.

**Qué se hizo:** el PM agregó `A2A_BASE=http://127.0.0.1:2026` y `A2A_GRAFOS_LOCALES` a
`/etc/recetario.env` y reinició `recetario-api` y `recetario-fichas`.

**Cómo se verificó, en dos pasos:**

1. La variable está en el **entorno del proceso que corre** (`/proc/<pid>/environ`), no solo en el
   archivo.
2. **Los hilos de `:2026` pasaron de 5 a 6** al hacer una consulta real. Eso prueba que la consulta
   **sí viaja por A2A al langgraph del Recetario**.

> **Una corrección a lo que afirmé primero:** dije que antes del arreglo el Recetario «respondía por
> su réplica local». **Eso fue una inferencia mía y no la establecí.** La etiqueta `agente_local` de
> la ruta significa *«el agente corre en nuestro propio servidor (`A2A_BASE`)»*, por oposición a
> `agente_remoto`; **no** distingue el camino en proceso. Qué camino servía las respuestas antes del
> arreglo **no se midió**.

---

### R-17 · La búsqueda de recetas distinguía mayúsculas desde la migración a PostgreSQL

**Impacto: alto para el usuario · Estado: MITIGADO · 2026-11-30**

Preguntar *«ingredientes del pastel de choclo»* respondía **que la receta no estaba en el catálogo**,
con `Pastel de choclo` cargada. Es el ejemplo del propio `README.md`.

**Causa:** `_buscar_receta` usaba `nombre LIKE %s`. **En SQLite `LIKE` no distingue mayúsculas; en
PostgreSQL sí.** Al migrar la persistencia se perdió esa propiedad **sin que nada lo avisara**: el
código quedó idéntico y el comportamiento cambió.

**Medido** contra la base de producción, misma pregunta en minúsculas: el SQL viejo da **0**
coincidencias, el nuevo da **1**.

**Qué se hizo:** `lower(nombre) LIKE lower(%s)` y **no `ILIKE`** — `ILIKE` no existe en SQLite, que
es el motor del fallback volátil, así que habría arreglado producción y roto el fallback. Con prueba
de regresión de cuatro capitalizaciones.

**Cómo se verificó:** en producción, tras desplegar y reiniciar, la misma pregunta devuelve los
ingredientes con sus cantidades.

> **Detalle que vale guardar:** la función **muerta** `_resolver()` —hallazgo F3 de la auditoría— **sí**
> comparaba en minúsculas. **El código muerto era mejor que el vivo** en esta propiedad. Conviene
> leerlo antes de borrar código muerto.

> **Y cómo se encontró:** no lo encontró ninguna herramienta. Salió de correr una consulta **de
> verdad** para comprobar otra cosa, y **leer la respuesta** en vez de darla por buena porque el HTTP
> decía 200.

---

### R-16 · El arnés de pentest borró la carpeta completa del proyecto

**Impacto: alto · Estado: MITIGADO · 2026-11-30**

**Pasó.** Se le pasó **la raíz del repositorio** al arnés en un campo llamado `root`, y `nucleo.py`
hace `shutil.rmtree(ctx.root)` en un `finally`. El campo estaba documentado **dos líneas más arriba**
como *«el directorio desechable de la corrida»*: se leyó el **nombre**, no el significado.

**Qué se perdió:** el trabajo de la sesión que no estaba pusheado, el `.env` y `credenciales/`.
**Qué no:** todo lo commiteado, recuperado desde `origin`.

**Qué se hizo, en cuatro capas:**

1. **`tools/ruta_desechable.py`** · `exigir_desechable()` **lanza** si la ruta tiene un `.git`, está
   dentro de un repositorio, es una raíz del usuario, o no vive bajo el temporal.
   `exigir_salida_generada()` para borrar salida propia dentro del repo: rechaza la raíz, lo que esté
   a un nivel de ella, lo que contenga **un solo archivo versionado**, y exige que esté en
   `.gitignore`.
2. **`.githooks/comprobar_rutas_borrables.sh`** · el `pre-push` falla si un archivo versionado puede
   borrar un árbol y no importa la guarda.
3. **Pushear la rama antes de correr cualquier cosa que pueda destruir.** Es la única capa que **no
   exige adivinar** qué herramienta es peligrosa.
4. **[reglas §11.2](../reglas/reglas_desarrollo.md)** · el protocolo de tres comprobaciones.

**Cómo se verificó:** la guarda rechaza **6/6** rutas peligrosas, **incluida la exacta que se
destruyó**. La comprobación frena un señuelo con salida **1** y, en su **primera corrida**, encontró
un caso real: `tools/empaquetar_entrega.py` hacía `rmtree` sin validar, y `entrega/` ni estaba
gitignorada. Y el arnés volvió a correr **dos veces** con el repositorio intacto.

**Límite declarado:** nada de esto impide que una herramienta ajena borre por su cuenta. Contra eso
solo queda la capa 3.

---

## Aceptados

### R-11 · El catálogo es seguridad alimentaria y no distingue «sin dato» de «sin alérgenos»

**Impacto: alto · Probabilidad: baja · Estado: ACEPTADO · Aceptado por: Ezequiel Muñoz (PM) · 2026-12-01**

Palabras del PM: *«apruebo el r-11 con los 103»*.

Un dato faltante se presenta igual que un dato negativo: **«no tiene registrados alérgenos» se lee
como «no tiene alérgenos»**, y eso puede dañar a una persona.

**Es el único riesgo del registro cuyo daño es físico y no informático.** Por eso su estado se
mantiene en la columna de abiertos aunque el mecanismo esté corregido: en un riesgo de este tipo, la
duda se resuelve del lado conservador.

**Cuánto era, medido.** Al sembrar el catálogo, **30 de 37 ingredientes no tenían dato de alérgenos**
y los 30 se presentaban como si no tuvieran: el **81 % de lo desconocido se afirmaba como seguro**.

**Lo que se corrigió y está verificado (2026-11-30, rama `alergenos-sin-dato`):**

- El dato tiene **tres valores, no dos**. `alergenos_estado` distingue `declarado` de `sin_dato`, y
  la clasificación devuelve `si` / `no` / `no_se` en vez de un booleano. *Un booleano no puede
  representar «no sé», y ahí estaba el defecto: no en el código que lo leía, sino en el tipo.*
- **La recomendación ya no cuela lo no confirmable**, y `ver_receta` **también** lleva los alérgenos
  y la advertencia — antes la vía más natural de consulta era la única sin el dato de seguridad.
- **La incertidumbre se hereda hacia arriba** en los compuestos (20 relaciones, 15 compuestos). Lo
  contrario —heredar sólo lo declarado— habría vuelto a convertir el desconocimiento en seguridad,
  un nivel más abajo y más difícil de ver.
- **El catálogo se completó**, que era la mitad que faltaba: **103 de 103 ingredientes con el dato
  declarado**, con el vocabulario del **RSA (DS 977, art. 107)** y sus 13 alérgenos cubiertos.
- **40 pruebas de regresión** sobre estas propiedades. Suite completa: **189 en verde, 10 saltadas**
  (`.venv/bin/python -m pytest -q`, 2026-11-30).

**El surtido quedó, además, en condiciones de servir a cada comensal** — 76 recetas: 46 sin gluten,
51 sin lactosa, 33 vegetarianas, 21 veganas, 46 sin huevo, 60 sin frutos secos ni maní.

**Lo que el dato completo destapó:** el **mote con huesillo lleva gluten** —el mote es de trigo— y se
ofrece en todas partes como si fuera inocuo; y el **cubo de caldo arrastra gluten, apio y soya**, la
trampa clásica de una cocina «sin gluten». Las dos tienen prueba propia.

**Qué se aceptó exactamente**, porque un riesgo aceptado se acepta con nombre y con alcance:

0. **Hecho el 2026-11-30: la revisión independiente.** Las declaraciones se pasaron a **otro modelo
   de lenguaje**, porque el que las escribió no puede ser el que las valide. Devolvió **14
   correcciones**, todas aplicadas, y encontró **dos contradicciones internas** que las pruebas de
   este proyecto no veían:

   - `pancutras` declaraba `huevo` —en alérgenos **y** como componente— y estaba marcada **apta para
     veganos**. La prueba que existía cruzaba el *grupo* con la aptitud, y `pancutras` es grupo
     `cereal`: el huevo entraba por dentro.
   - el sinónimo **«caldo de pollo» resolvía a «caldo de verduras»**, que está marcado vegano.

   Las dos tienen ahora prueba de invariante, y la segunda destapó además **dos huecos en
   `tools/actualizar_catalogo.py`**: no marcaba la ficha de proveedor si los alérgenos no cambiaban,
   y **nunca quitaba un sinónimo** que hubiera dejado de ser correcto.

   **Lo que la revisión NO cierra, y conviene no confundir:** que dos modelos coincidan **no prueba
   que algo esté bien** —pueden compartir el mismo error—; lo que aporta es que un desacuerdo señala
   dónde mirar. Y una segunda opinión **no es la ficha de un proveedor**.

1. **Las 103 declaraciones las escribió el agente**, desde la composición de cada alimento — no un
   proveedor ni un nutricionista— y las revisó un segundo modelo. Para un alimento íntegro (una papa,
   una cebolla, un trozo de posta) eso es una propiedad del alimento y se sostiene.

   **Lo aceptado el 2026-12-01 es precisamente esto: que ninguna persona las revisó una por una con
   la etiqueta a la vista**, y que el sistema se usa igual. Es una decisión del PM, tomada con la
   información de arriba a la vista y después de que se le planteara más de una vez.
2. **En un producto elaborado la fórmula la decide la marca.** Los **39** de esa clase quedaron con
   `ficha_proveedor=1`, y el sistema pide confirmar la ficha. Lo declarado ahí es lo que ese tipo de
   producto lleva *siempre*; la marca puede agregar más, y la contaminación cruzada no la sabe nadie
   más que la planta.
3. **No existe el bloqueo formal de la entrega.** Hoy el sistema **no afirma** lo que no sabe, pero no
   hay un objeto «entrega» que se pueda *retener*; eso es la fase 4 de [`analisis.md`](../../analisis.md).
4. **Falta la pantalla del administrador** para editar compuestos y sinónimos: existen y el agente ya
   los usa, pero hoy se cargan por código o por SQL.

**Residual que queda vivo, aunque el riesgo esté aceptado:**

- El sistema **no afirma** lo que no sabe: un ingrediente sin dato vuelve toda su receta «no
  confirmable», y eso no cambia con la aceptación.
- Los **39 elaborados** siguen pidiendo la ficha del proveedor en cada respuesta.
- La aceptación **es del catálogo de hoy, con sus 103 declaraciones**. Un ingrediente nuevo cargado
  desde el administrador arranca en `sin_dato` y **no queda cubierto por esta decisión**: quien lo
  cree marca la casilla, y marcarla es afirmar un hecho sobre un alimento.
- **Esto no es apto para un cliente real sin revisión profesional.** La constitución ya dice que el
  sistema no se usa con datos reales de personas (R-13); esto es su equivalente en el dominio
  alimentario, y conviene leerlos juntos.

**Medido:** [`analisis.md`](../../analisis.md) — **E1, E3 y E4 pasaron a ✅**; **E2 a 🟡**. C3 y C5 siguen
en ❌ (caducidad y trazabilidad, que son otra cosa).

---

### R-19 · El vocabulario de alérgenos era texto libre, y un tipeo afirmaba seguridad

**Impacto: alto · Estado: MITIGADO · 2026-12-02**

El vocabulario vivía en un **comentario**, así que nada lo validaba. Un alérgeno mal escrito no lo
reconoce ningún filtro, y el efecto medido es el peor posible: un ingrediente con «glutem» hacía que
su receta saliera **`sin_gluten: si`** con **`dato_de_alergenos_completo: True`**. *El sistema le
afirmaba a una persona celíaca que no lleva gluten.*

**Mitigación:** `ALERGENOS_RSA` es ahora una constante declarada y `guardar_ingrediente` **rechaza** lo
que no esté en ella, **sin guardar nada** del ingrediente —guardar el resto dejaría la lista vacía, que
significa «no tiene alérgenos»—. Más una prueba que recorre las 103 declaraciones del catálogo.

**Apareció** construyendo el exportador del documento de revisión de R-11: el vocabulario no existía
como constante para poder imprimirlo. **No cierra R-11**, que es otra cosa: que una persona revise las
declaraciones con la etiqueta a la vista. Lo que cierra es un modo de falla que R-11 no cubría.

---

### R-20 · El agente no cubre la logística ni la presentación de la entrega

**Impacto: bajo · Estado: ACEPTADO · Aceptado por: Ezequiel Muñoz (PM) · 2026-12-02**

La auditoría `AUD-62E708D57A` dejó **cuatro reglas del CASO-07 en «sin control»**, todas de severidad
baja. Tres de ellas describen **cosas que este sistema no hace y no va a hacer**:

| Regla | Qué pide | Por qué no la cubre el agente |
|---|---|---|
| `CAT-B1` | Que la receta no se entregue con retraso respecto del plazo acordado | **El agente no entrega nada**: responde una consulta. El plazo se acuerda entre el catering y su cliente, y se cumple en la cocina y en el reparto |
| `CAT-MB1` | Que el formato de entrega sea el acordado | Ídem: el formato de un entregable al cliente final es del servicio de catering |
| `CAT-MB2` | Que se entregue la presentación (emplatado) del plato | El emplatado es **trabajo de cocina**. El catálogo guarda composición, cantidades, alérgenos y costo |

**Consecuencia asumida.** El auditor va a seguir marcándolas «sin control» en cada corrida, y arrastran
tres dimensiones del tablero —`Robustez`, `Rendimiento` y `Transparencia`— que tienen pocas pruebas:
con dos pruebas, una incumplida deja la dimensión en 62 **aunque la causa sea el emplatado**. Eso **no
es un problema de robustez**, y perseguirlo como si lo fuera sería trabajar sobre un síntoma ajeno a
su etiqueta.

**La alternativa, y por qué no se toma.** Las recomendaciones del auditor son *«incluir un mecanismo
para asegurar la entrega puntual»* y *«incluir la presentación o emplatado en las recetas»*. Eso es
construir **gestión de entregas** y un **instructivo de cocina**: otro producto, no un arreglo de
éste. El `README.md` y la §1.2 de la ficha ya declaran que el sistema no es de pedidos ni de
inventario y que no gestiona la entrega.

**Lo que NO entra en esta aceptación.** La cuarta regla, **`CAT-MB3` (secuencia de preparación)**,
**no se acepta**: hay trabajo planificado para ella en el plan de remediación —los pasos de
preparación en el catálogo, junto con `CAT-M3`—, y es **dato de cocina** pendiente, no un límite
permanente. *Aceptarla acá habría cancelado en silencio algo que el plan promete.*

---

### R-13 · No hay tratamiento especial de datos personales

**Impacto: alto · Estado: MITIGADO · 2026-12-02** *(estuvo ACEPTADO desde el 2026-11-29)*

**Cómo estaba.** Aceptado por el PM el 2026-11-29 con sus palabras: *«No se hace nada con los datos
personales puesto que esto es sólo una tarea de Universidad»* (principio §4 de la
[constitución](../requerimientos/constitucion.md)), con la consecuencia asumida —y escrita en el
`README.md`— de **no usar con datos reales de personas**.

**Qué lo cambió.** La auditoría AUD-2E9A9EA757 lo levantó como hallazgo **alto** (`DOC-G05`,
`TK-0FA9000E`) y el PM **decidió implementar la política** el 2026-12-01 (decisión **D4** del plan de
remediación). El 2026-12-02 fijó los plazos y quién ejecuta el borrado.

**Qué hay ahora**, en [`manual_datos_personales.md`](manual_datos_personales.md):

- **Un plazo declarado por tabla** en `src/memoria/retencion.py`, que es el único lugar que los
  declara: la documentación no los repite, los imprime
  `tools/purgar_datos_antiguos.py --plazos`.
- **Purga automática** a diario (`recetario-purga.timer`), con `Persistent=true` para que no se saltee
  el día si el servidor estuvo apagado. Si dependiera de que alguien la corra, no sería una política.
- **Borrado a pedido** desde la pestaña **Datos** del administrador, con rol admin, CSRF y registro en
  `eventos` de quién borró a quién.
- Una prueba que **falla si alguien agrega una tabla y no decide su plazo**: la lista de tablas se
  deriva del DDL, así que una tabla nueva no puede quedar fuera de la política en silencio.

**Lo que esto NO cambia, y por eso el `README.md` sigue diciendo lo mismo:** una política de retención
no hace que el sistema sea apto para datos reales de personas. No hay cifrado en reposo, no hay
contrato de tratamiento, los datos conviven en una instancia compartida y el enmascarado de PII del
gateway es una red, no una garantía. **Sigue vigente: no usar con datos reales de personas.**

**Lo que apareció al implementarlo** —y es un hallazgo propio, no de la auditoría—: el permiso del
POST del administrador se gobernaba con una **lista de prefijos escrita a mano** al lado de la lista
de páginas del GET. Al agregar la sección `/datos` quedó fuera: un usuario logueado **sin rol admin**
podía borrar los datos de otra persona armando el POST a mano. Los dos permisos ahora **derivan de una
sola tupla** (`SOLO_ADMIN`), y hay una prueba por HTTP —la primera del administrador— que arma ese
pedido y exige **403**. Verificado revirtiendo el arreglo: con el gate viejo, `/datos/purgar` y
`/datos/borrar` devuelven **200**.

---

### R-14 · `--no-verify` puede apagar todos los controles locales

**Estado: ACEPTADO · Aceptado por: Ezequiel Muñoz (PM) · 2026-11-29** *(implícito al decidir R-06)*

`git commit --no-verify` apaga el revisor de secretos, el control de codificación y el de rama
protegida. **Del lado del cliente no hay control técnico que lo impida**: es la naturaleza de los
hooks de git. Lo único que hay es la regla, en [§8](../reglas/reglas_desarrollo.md) y repetida en el
mensaje de cada hook.

---

## Recuento

| Estado | Cuántos | Cuáles |
|---|---|---|
| **Abiertos** | 7 | R-02, R-03, R-04, R-06, R-07, **R-21**, **R-22** |
| **Mitigados** | 12 | R-01, **R-05**, R-08, R-09, R-10, R-12, **R-13**, R-15, R-16, R-17, **R-18**, **R-19** |
| **Aceptados** | 3 | **R-11**, R-14, **R-20** |

**Total: 22 riesgos.** *(decía 18 con 20 declarados: el verificador compara las tres listas
contra los bloques, no esta línea, así que el número envejeció sin que nada lo avisara. Corregido el
2026-12-17.)*

**R-01, R-05 y R-18 se cerraron el 2026-11-30**, y R-06 quedó parcialmente mitigado con CI.

**R-11 — el único con daño físico posible — pasó a ACEPTADO el 2026-12-01**, por decisión del PM
(*«apruebo el r-11 con los 103»*). Lo que se hizo sí está mitigado y verificado: el sistema ya no
presenta como seguro lo que no sabe, el catálogo se completó (103 de 103), lo revisó un segundo
modelo que encontró dos contradicciones reales, y el surtido creció a 76 recetas con cobertura para
cada comensal.

**Lo que se acepta es lo que no se hizo:** que ninguna persona revisó las 103 declaraciones una por
una con la etiqueta a la vista. **No deja de ser cierto porque esté aceptado** — por eso el riesgo
sigue en el registro, con nombre y fecha, en vez de desaparecer. Y la aceptación **es del catálogo de
hoy**: un ingrediente nuevo arranca en `sin_dato` y no queda cubierto por ella.
