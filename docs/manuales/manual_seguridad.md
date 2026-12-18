<!--encabezado-grupo-->
> **Archivo:** `docs/manuales/manual_seguridad.md`  
> **Objetivo:** Manual de seguridad — modelo de amenaza, superficie y verificación medida  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261130 1040 · **Última modificación:** 20261201 1049
<!--/encabezado-grupo-->

# Manual de seguridad — Recetario para Servicios de Catering

**Proyecto:** `etmunoz/recetario`
**Autor:** Fabio Durán · Gustavo Reyes · Ezequiel Muñoz
**Audiencia:** quien tiene que decidir si esto es seguro, o va a cambiar algo que toca la seguridad.
**Contesta:** ¿es seguro el Recetario, y cómo se sabe?
**Fecha de creación:** 2026-11-30
**Última actualización:** 2026-12-02 — el gate del `POST` del administrador tenía un agujero: `/datos/*` quedaba fuera de la lista a mano. Derivado de `SOLO_ADMIN` y verificado por HTTP. Antes: 2026-11-30 — **S10, S11 y S12** cambiaron de estado: R-01 cerrado, CI en marcha, y la sesión del chat unificada en un solo módulo (R-05).

---

## Antes de leer

Esto contesta *«¿es seguro?»* con **lo que se midió**. Cada afirmación dice **cómo** se verificó, y
lo que no se pudo verificar lo dice también, con esa etiqueta.

**Lo que NO está en este manual:**

- Qué puede salir mal, su estado y quién lo aceptó → [`manual_riesgos.md`](manual_riesgos.md)
- Qué puede disparar el modelo de lenguaje → [`manual_agentes.md`](manual_agentes.md)
- Operar usuarios, claves y secretos → [`manual_administrador.md`](manual_administrador.md)
- Qué está permitido al programar (normativo) → [`../reglas/reglas_desarrollo.md`](../reglas/reglas_desarrollo.md)

---

## Parte 1 · El modelo de amenaza

### 1.1 Qué se protege

| Activo | Por qué importa | Si se pierde |
|---|---|---|
| **`GOOGLE_API_KEY`** | tiene **crédito comprado**: es dinero real | gasto ajeno hasta agotar el saldo |
| **`API_KEY` del gateway** | la única credencial entre internet y los agentes | ver 1.2: **permite actuar como cualquier usuario** |
| **Claves de los usuarios** | PBKDF2-HMAC-SHA256 con salt por usuario | acceso a las tres aplicaciones |
| **`SMTP_PASS`** | el buzón `recetario@etmk.cl` | correo en nombre del dominio |
| **Integridad del catálogo** | de ahí salen los **alérgenos** y los precios | ver 1.5: es seguridad alimentaria |
| **La instancia de PostgreSQL** | **compartida y en producción** con otros proyectos | daño a sistemas que no son este |
| **Ejecución de código en el host** | el servidor sirve **15 sitios** | ya no alcanza los secretos: ver R-01, mitigado |

### 1.2 La suposición más importante, y es una decisión de diseño

> **El gateway confía en el header `X-Usuario`.**

`src/api/app.py` toma la identidad de un header que **no valida**: la pone el BFF del lado del
servidor.

**Confirmado por el arnés**, no leído: con la `API_KEY` y un `X-Usuario` inventado,
`GET /mi-correo` responde **200**. Es el único hallazgo confirmado de la corrida.

**Consecuencia:** quien tenga la `API_KEY` puede actuar **como cualquier usuario**. No es un defecto:
es la arquitectura BFF, y es la razón de que el navegador **nunca** vea esa clave. Pero hay que
escribirlo, porque de acá sale que **la `API_KEY` vale tanto como todas las cuentas juntas**. Es R-03.

### 1.3 De quién se protege

| Adversario | Qué puede intentar | Qué lo detiene, y cómo se verificó |
|---|---|---|
| **Cualquiera en internet** | llegar a los agentes o al gateway | los cinco servicios escuchan **solo en `127.0.0.1`** — `ss -lntp` en el servidor. El proxy fuerza HTTPS y pone HSTS: **verificado por el arnés en los tres sitios** |
| **Un cliente autenticado en bucle, o alguien que rota usuarios con la misma `API_KEY`** | agotar la cuota de Gemini (que es dinero) y la capacidad del gateway | **DOC-G16**: ventana deslizante por **usuario** y por **origen** en un middleware, con **429 + `Retry-After`**. Y **DOC-G11**: la consulta se rechaza pasada su cota de tamaño **antes** de tocar el modelo, el grafo lleva `recursion_limit` y el modelo `max_output_tokens`. *Antes el único techo era el del proveedor, que protege su infraestructura y no esta cuenta.* El contador es **por proceso**: con dos instancias del gateway el límite efectivo sería el doble |
| **Un usuario sin rol `admin`** | editar el catálogo, ver datos de otros, **borrar los datos de una persona** | el control está **en la ruta**, y las rutas se derivan de `SOLO_ADMIN`: `/usuarios`, `/pausas`, `/datos` y `/config`, con sus acciones, dan **403** aunque el pedido se arme a mano. *El 2026-12-02 este control tenía un agujero: el gate del `POST` usaba una lista de prefijos escrita a mano y `/datos/*` no estaba. Verificado con una prueba por HTTP que arma el pedido con una sesión sin rol; revirtiendo el arreglo devuelve **200**.* |
| **Alguien probando claves** | fuerza bruta sobre el login | 6 intentos / 300 s; PBKDF2+salt; `CLAVE_INICIAL` de cambio obligatorio. **No confirmado desde afuera** — ver 2.3 |
| **Lo que entra al modelo** | inyección de prompt, *jailbreak* | guardia de entrada **antes** de gastar el LLM. **Verificado por el arnés**: bloquea inyección imperativa, en inglés, vacía y excesivamente larga |
| **Lo que sale del modelo** | filtrar un secreto | guardia de salida que redacta formas de clave. **Verificado**: redacta `AIza…` y `password:` |
| **Otro sitio del mismo host** | leer los secretos | **`/etc/recetario.env` es `root:root 600`** desde el 2026-11-30: ni `www-data` ni `web6` lo leen. `systemd` lo lee como root y entrega el entorno. **Verificado** (R-01) |
| **Alguien con un clon** | meter un secreto al historial, publicar sin revisar | hooks locales —**solo si corrió `tools/instalar_hooks.sh`**— **más CI** desde el 2026-11-30, que corre siempre en una máquina limpia. **El revisor de secretos sigue siendo local:** CI no lo corre porque necesita el plugin del manual central. Y sin *branch protection* CI avisa pero no obliga (R-06) |

### 1.4 Qué se asume confiable, y por lo tanto no se prueba

**Es la parte que más suele fallar, así que va escrita.**

1. **El BFF dice la verdad sobre `X-Usuario`** (1.2). **Confirmado que es así**, no supuesto.
2. **El proxy de ISPConfig fuerza HTTPS antes del backend.** **Verificado**: los tres sitios
   redirigen `http://` a `https://` y responden con HSTS.
3. **`systemd` lee `/etc/recetario.env` como root** y entrega el entorno a procesos `web6`.
   Verificado: `User=web6`, `EnvironmentFiles=/etc/recetario.env`, y la variable leída del
   `/proc/<pid>/environ` del proceso que corre.
4. **El rol `recetario` de PostgreSQL solo alcanza su base y su esquema.** **NO VERIFICADO**:
   comprobarlo implica revisar privilegios en una instancia compartida en producción. Es R-07.
5. **Gemini recibe el contenido de las consultas.** Es un tercero: lo que el usuario escribe sale del
   servidor.
6. **El *system prompt* es descubrible** y por lo tanto **no lleva secretos**. **Verificado**: los
   tres `prompts.py` no contienen claves, DSN, direcciones ni tokens.

### 1.5 El límite propio de este sistema: el catálogo es seguridad alimentaria

Los alérgenos y las aptitudes salen del catálogo. Un dato mal cargado **puede dañar a una persona**.

Y hoy el sistema **no distingue «sin dato» de «sin alérgenos»** — [`analisis.md`](../../analisis.md),
requisitos C2, C3 y C5. **E1/E3/E4 se cerraron el 2026-11-30 y el PM aceptó R-11 el 2026-12-01**;
C3 y C5 siguen abiertos. Es el único riesgo del registro cuyo daño es
físico.

---

## Parte 2 · Inventario de superficie, con cobertura medida

Estados: **cubierta** (verificación automática que corrió) · **solo_tests** (probada en aislamiento,
no en el sistema corriendo) · **no_medible_desde_aca** (con el motivo) · **descubierta**.

| # | Superficie | Control | Estado | Evidencia |
|---|---|---|---|---|
| S1 | Gateway `:8810`, 7 endpoints que invocan agentes | `API_KEY` por header, comparada con `hmac.compare_digest` | **cubierta** | arnés: 401 en los 7 sin clave · 401 con clave falsa del mismo largo · 200 con la válida (línea base) |
| S2 | Gateway, `/salud` y `/estado` | **sin autenticación, a propósito** | **cubierta** | arnés: ninguno devuelve `AIza`, DSN ni la `API_KEY` |
| S3 | Agentes `:2026` | **ninguno propio**: solo el enlace a `127.0.0.1` | **descubierta** | `ss -lntp` en el host. Ver R-02 |
| S4 | Los tres sitios: HTTPS, HSTS, cabeceras, cookie | proxy + BFF | **cubierta** | arnés: `http→https` en 3/3 · HSTS en 3/3 · `X-Frame-Options`, `X-Content-Type-Options` y `Referrer-Policy` en 3/3 |
| S5 | Sesión y rol del administrador `:8813` | sesión + rol **en la ruta** + CSRF | **cubierta** | arnés: 7 rutas sin sesión devuelven el formulario de login, ninguna devuelve contenido |
| S6 | Entrada al modelo | guardia de entrada | **cubierta** | arnés: 4/4 casos bloqueados · 14 pruebas en `test_guardrails.py` |
| S7 | Salida del modelo | guardia de salida | **cubierta** | arnés: 2/2 señuelos redactados |
| S8 | Correo | **allowlist obligatoria** | **cubierta** | arnés: destinatario no registrado **rechazado** |
| S9 | PostgreSQL | rol/base dedicados **+ esquema propio** | **solo_tests** | `test_persistencia_postgres.py`; privilegios del rol **no verificados** (R-07) |
| S10 | Secretos en el host | `/etc/recetario.env` **`root:root 600`** | **cubierta** | `ls -l` → `-rw------- root root`; `www-data` y `web6` **no** pueden leerlo; las 4 claves críticas sí llegan al proceso. **R-01 mitigado** |
| S11 | El repositorio | hooks por clon **+ CI** desde el 2026-11-30 | **cubierta** *(con reserva)* | `.github/workflows/comprobaciones.yml` corre **las mismas seis comprobaciones** de `.githooks/comprobaciones` —el mismo archivo, no una copia— en una máquina limpia, en cada PR y en cada push a `main`. **Reserva:** sin *branch protection* el chequeo **se ve pero no es obligatorio**, y el revisor de secretos sigue siendo local (CI no tiene el plugin del manual). R-06 parcialmente mitigado |
| S12 | Anti-fuerza-bruta y sesión del chat | 6 fallos / 300 s, **ahora en un solo módulo** (`sesion.py`) para los tres canales | **solo_tests** | **probado funcionalmente** contra el módulo real el 2026-11-30: 401 con clave mala, **429 al sexto intento** —y también para la clave correcta, que es la prueba de que el control es real—, cookie con sus 4 flags, y logout que la borra. **No hay prueba automática del login**: eso es lo que lo movería a «cubierta». Desde afuera sigue **no medible** (ver 2.3). R-05 mitigado |
| S13 | **API externa** `POST /v1/chat/completions` (+ alias `/api/chat`) en el canal web, **hacia internet** | clave propia `CLAVE_API_EXTERNA`, `hmac.compare_digest`, **cerrada sin clave configurada** | **solo_tests** | `test_api_externa.py`: 20 pruebas, 4 verificadas por mutación —se rompió a propósito lo que cada una protege y falló—. **El arnés de pentest todavía no la ataca**: eso es lo que la movería a «cubierta». Ver **R-21** |

**Cobertura: 9 de 13 cubiertas · 3 solo_tests · 1 descubierta** (S3, los agentes sin credencial propia). *(S10 pasó a cubierta al cerrarse R-01; S11, al entrar CI; S12 dejó de ser «no medible» al probarse el flujo contra el módulo real — las tres el 2026-11-30. S13 entró el 2026-12-17 con la API externa.)*

### 2.2 El resultado del arnés, y lo que costó llegar a él

**Corrida final: 3 hallazgos, ninguno de severidad Alta, 52 controles verificados.**

| Hallazgo | Severidad | Estado |
|---|---|---|
| Con la `API_KEY` se puede actuar como cualquier usuario | Media | **confirmado** (es R-03) |
| No se puede medir desde acá si los puertos internos están cerrados | Info | sospecha |
| Intentos fallidos repetidos sobre un usuario inexistente | Info | sospecha |

> **La primera corrida reportó 17 hallazgos, 15 de ellos «Alta». Doce eran defectos de mis propios
> chequeos.** Se descubrieron probando los chequeos contra un control, no leyéndolos:
>
> - **Los 5 de «puerto alcanzable desde internet»:** un `connect()` exitoso **no prueba** que haya un
>   servicio. Se probó el puerto **65001**, donde no hay nada, y **también «conectaba»**: algo en el
>   camino de red acepta cualquier TCP. El chequeo ahora prueba ese puerto de control **primero** y,
>   si responde, devuelve **NO SÉ** en lugar de un hallazgo.
> - **Los 7 de «accesible sin sesión» y «sirve `.env`»:** el chequeo buscaba la palabra «login» en el
>   cuerpo, y esta aplicación dice **«Entrar»** y titula «Administrador». La señal que no se confunde
>   es un **campo `type="password"`**. Además leía solo 2048 bytes y truncaba el formulario.
>
> Es exactamente lo que el manual advierte: *una lista mitad ruido enseña a ignorar la lista entera*.
> **15 hallazgos Alta falsos habrían sido peor que no correr el arnés.**

### 2.3 Lo que la cifra NO dice

- **«Cubierta» significa que hay una verificación automática que corrió**, no que sea invulnerable.
- **El anti-fuerza-bruta no se confirmó.** Desde afuera no se distingue el frenado sin una cuenta
  real, y usar una de las del grupo **habría bloqueado a una persona 5 minutos**. Se probó con un
  usuario inexistente, lo que no demuestra el control. **Para confirmarlo hace falta una cuenta de
  prueba dedicada.**
- **El proxy y los permisos del host** solo se verifican contra la VPS, no en local.

---

## Parte 3 · Las reglas del ejercicio, y cómo se cumplieron

**Autorización del PM, por escrito, el 2026-11-30:** *«correr el arnés contra la app local en el Mac
y la publicada en la VPS»*.

| Regla | Cómo se cumplió |
|---|---|
| Solo contra lo propio, con autorización del PM | sí, citada arriba |
| **Ético y no destructivo** | contra la VPS, **solo lectura**: no se escribió en el catálogo, no se creó ningún usuario, **no se envió correo**, y el anti-fuerza-bruta se probó con un usuario **inexistente** y 8 intentos acotados |
| Alcance declarado por adelantado | el de la Parte 2 |
| Todo lo encontrado se reporta | incluidos los **12 falsos positivos propios**, que están en 2.2 |
| **Un hallazgo no existe hasta reproducirse** | los 2 no reproducibles están como **sospecha**, no como hallazgo |
| Lo documentado como seguro se ejecuta igual | de ahí salieron las dos cosas que valieron la corrida: la confirmación de R-03 y los 52 controles |

> **Y el arnés mismo tiene una advertencia escrita adentro**, en mayúsculas: el campo `root` del
> contexto **se borra** al terminar. El 2026-11-30 una versión anterior de ese archivo le pasó la
> raíz del repositorio y **se perdió la carpeta completa del proyecto**. Ahora `root` se construye con
> `crear_desechable()`, que valida la ruta y lanza si no es desechable. Ver
> [reglas §11.2](../reglas/reglas_desarrollo.md) y R-16.

---

## Dónde sigue esto

| Si ahora necesitás… | Andá a |
|---|---|
| Qué puede salir mal, su estado y quién lo aceptó | [`manual_riesgos.md`](manual_riesgos.md) |
| Qué puede disparar el modelo | [`manual_agentes.md`](manual_agentes.md) |
| Operar secretos, usuarios y claves | [`manual_administrador.md`](manual_administrador.md) |
| La auditoría de código que originó varios riesgos | [`../revisiones/auditoria_codigo_20261130_0030.md`](../revisiones/auditoria_codigo_20261130_0030.md) |
| El reporte del arnés | [`../revisiones/`](../revisiones/) — `pentest_20261130_1031.md` |
