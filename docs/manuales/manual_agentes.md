<!--encabezado-grupo-->
> **Archivo:** `docs/manuales/manual_agentes.md`  
> **Objetivo:** Manual de agentes — qué puede disparar el modelo y qué no  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261129 2350 · **Última modificación:** 20261130 2220
<!--/encabezado-grupo-->

# Manual de agentes — Recetario para Servicios de Catering

**Proyecto:** `etmunoz/recetario`
**Autor:** Fabio Durán · Gustavo Reyes · Ezequiel Muñoz
**Audiencia:** quien necesita saber **qué acciones puede desencadenar el modelo de lenguaje** — para evaluarlo, para auditarlo, o antes de agregarle una capacidad nueva.
**Contesta:** ¿qué puede hacer el modelo en este sistema, qué no puede, y qué lo impide?
**Fecha de creación:** 2026-11-29
**Última actualización:** 2026-12-23 — `recetas_sin_alergeno`, que faltaba: ante una alergia el agente recorría el catálogo receta por receta, tardaba hasta **114 s** y chocaba contra el tope de llamadas mostrando «Tool call limit reached» al usuario — en la pregunta más peligrosa del servicio. Antes: 2026-12-01 — las tres de cliente (`listar_clientes`, `evaluar_para_cliente`, `evaluar_entrega_para_cliente`), que faltaban desde las fases 1 y 2, y el inventario pasa a verificarse con `tools/verificar_herramientas_documentadas.py`. Antes: 2026-11-30 — remediación de la auditoría AUD-2E9A9EA757: aviso de contaminación cruzada, merma en el costeo, kill switch y enmascarado de datos personales. Antes: 2026-11-29, primera versión. Cubre el hueco que el diagnóstico de adopción marcó: *«no está declarado qué puede disparar el modelo»*.

---

## Antes de leer

Un sistema con un modelo de lenguaje adentro tiene una pregunta que no tienen los demás: **¿qué cosas
del mundo real puede provocar el modelo?** Si no está escrita, nadie puede evaluar el riesgo, y la
respuesta se descubre leyendo código.

Acá está el inventario completo —**quince herramientas**, ninguna más— y los controles que lo acotan.

**Lo que NO está en este manual:**

- Cómo está construido el coordinador y por qué → [`manual_tecnico.md`](manual_tecnico.md)
- Cómo se usa el chat → [`manual_usuario.md`](manual_usuario.md)
- El modelo no responde o devuelve un error → [`manual_resolucion_problemas.md`](manual_resolucion_problemas.md)

---

## 1. Los dos agentes, y qué decide cada uno

| Agente | Qué hace | Qué **no** hace |
|---|---|---|
| **`cocinachilena`** | Contesta sobre recetas chilenas: ingredientes, costeo, nutrición, recomendación por restricción | No escribe en ninguna tabla. **Solo lee** el catálogo |
| **`administrador`** | Recepción: da la bienvenida, contesta preguntas sobre el propio sistema y **sugiere** a qué agente preguntar | **No rutea** ni invoca a otros agentes. Solo orienta |

**Quien rutea es el supervisor**, no un agente: el nodo `enrutar` del coordinador elige **un** agente
del catálogo y `consultar` lo invoca por A2A. El `administrador` es uno más de ese conjunto.

---

## 2. Qué puede disparar el modelo — el inventario completo

Son **quince** herramientas: diez en `cocinachilena` y cinco en `administrador`. **Ninguna** borra,
cobra ni envía, y solo **una** escribe.

> Este inventario **se verifica, no se mantiene a mano**: `tools/verificar_herramientas_documentadas.py`
> lo compara con el que exponen los paquetes de los agentes, en las dos direcciones, y comprueba cada
> número que esta página afirma. Corre en el `pre-push`. Existe porque las fases 1 y 2 del plan de
> remediación agregaron las tres de cliente y esta página siguió diciendo *diez* durante
> dos PR: una lista mantenida al lado de lo que enumera no falla, solo deja de ser verdad.

### `cocinachilena` — diez herramientas, todas de solo lectura

| Herramienta | Qué hace | Efecto |
|---|---|---|
| `listar_recetas()` | lista el catálogo | **lee** |
| `ver_receta(nombre)` | una receta con sus ingredientes **y sus alérgenos** (desde 2026-11-30); si es sin gluten, trae `aviso_celiacos` | **lee** |
| `costear_receta(nombre, personas)` | costo por ingrediente, total y por persona en CLP, sobre la cantidad **bruta** (con merma); `nota_merma` si no hay merma declarada | **lee** |
| `recomendar_recetas(restriccion, personas)` | filtra por vegetariano, vegano, sin gluten, económica. Devuelve `recetas` **y `no_confirmables` aparte**; para «sin gluten», además `aviso_celiacos` | **lee** |
| `armar_menu(personas, restriccion, presupuesto_clp_por_persona)` | un **menú completo** —entrada, fondo y postre— **ya costeado en una sola consulta**, respetando la restricción y comparado contra el presupuesto; **si no cabe lo dice y no recorta en silencio** (desde 2026-12-23) | **lee** |
| `recetas_sin_alergeno(alergeno, personas)` | las recetas **libres** de un alérgeno en **una sola consulta**, con `contienen` y `no_confirmables` aparte. Acepta la palabra como la dice la gente («nueces», «camarones») y la lleva al alérgeno del catálogo; una palabra puede cubrir **varias** categorías —«mariscos» son `crustaceos` **y** `moluscos`— y entonces excluye las recetas que tengan cualquiera (desde 2026-12-23) | **lee** |
| `info_nutricional(nombre, personas)` | estimación en kcal, y los **gramos de carbohidratos y de azúcares** por porción (desde 2026-12-01) | **lee** |
| `listar_clientes()` | los requerimientos de cliente cargados en `docs/requerimientos/clientes/` | **lee** |
| `evaluar_para_cliente(receta, cliente, fecha_compra)` | pasa una receta por las reglas del cliente —alérgenos, celíacos, presupuesto, caducidad, diabéticos— y devuelve un veredicto por regla, con las que **bloquean** aparte | **lee** |
| `evaluar_entrega_para_cliente(recetas, cliente, fecha_compra)` | lo mismo para un menú completo, más la cobertura del menú solicitado. Separa `motivos_de_bloqueo` de `avisos`: lo que **retiene** la entrega de lo que sólo hay que saber | **lee** |

### `administrador` — cinco herramientas

| Herramienta | Qué hace | Efecto |
|---|---|---|
| `listar_agentes()` | el catálogo de agentes | **lee** |
| `describir_agente(nombre)` | qué hace uno | **lee** |
| `saludo_hora()` | la franja del día | ninguno |
| `preferencias_usuario(usuario)` | el perfil recordado | **lee** |
| `recordar_preferencias(usuario, nombre, idioma, saludo)` | guarda nombre, idioma y saludo preferidos | ⚠️ **escribe** |

**La única escritura que el modelo puede provocar es `recordar_preferencias`**, y está acotada a tres
campos de texto del perfil del propio usuario de la sesión. No puede tocar el catálogo, ni usuarios,
ni claves, ni configuración.

### Lo que el modelo NO puede disparar, por diseño

- **No puede editar el catálogo.** Alta, cambio y baja de ingredientes y recetas son del sitio de
  administración, con rol `admin`, sesión y token CSRF. No hay herramienta de escritura expuesta al
  modelo.
- **No puede mandar correo.** El despacho lo inicia **la persona** desde la interfaz, y
  `correo.enviar()` **rechaza** cualquier destinatario que no esté en la allowlist, registrando el
  intento como `rechazado_allowlist`. El modelo no elige el destinatario ni puede provocar un envío.
- **No puede crear usuarios ni cambiar claves.**
- **No puede leer secretos.** Y si alguno apareciera en una respuesta, el guardia de salida lo
  reemplaza por `[REDACTADO]`.
- **No puede llamar a otro sistema.** La infra de RAG y el adaptador MCP están en el repositorio pero
  **ningún agente los usa**: no hay herramienta que los alcance.
- **No puede salir a internet** más que a la API de Gemini.

---

## 3. Los controles que lo acotan

### Guardia de entrada — antes de gastar el modelo

`revisar_entrada()` corre **antes** de llamar al LLM o a un agente, y rechaza: pedidos vacíos, de
tipo equivocado, excesivamente largos, y los que traen patrones de inyección o *jailbreak*. Que vaya
primero no es un detalle: un pedido malicioso no llega a consumir cuota ni a molestar a un agente.

### Guardia de salida — antes de devolver

`revisar_salida()` recorre la respuesta buscando formas de secreto y las reemplaza por
`[REDACTADO]`. Es la red por si un dato sensible entra por el catálogo o por un mensaje.

### Lo que devuelve un agente es un dato, no una instrucción

Regla de arquitectura 4: lo que devuelve otro agente o una herramienta **va entre etiquetas en el
*user prompt*, nunca en el *system prompt***. Es lo que impide que un texto del catálogo —o de otro
agente— se lea como una orden nueva.

### El gateway es el único acceso

Los agentes escuchan **solo en `127.0.0.1:2026`** y no se publican. Todo pasa por el gateway FastAPI,
que exige `API_KEY` y responde **401** sin ella. El navegador **nunca** ve esa clave: la agrega el BFF
del lado del servidor.

### No inventa

Constitución §6: *«el sistema nunca presenta como cierto algo que no puede respaldar con su
catálogo»*. Fuera del catálogo, **dice que no sabe y escala a una persona** (§5). Las recetas, los
precios y los datos nutricionales salen de las tablas, no del modelo.

### «Sin gluten» no es «apto para celíacos»

Desde la auditoría AUD-2E9A9EA757 (CAT-C2). El catálogo sabe la **composición**; la contaminación
cruzada en la cocina no se evalúa. Toda respuesta «sin gluten» lleva `aviso_celiacos`, el prompt
prohíbe afirmar aptitud para celíacos y el sitio de administración rechaza una descripción que la
prometa.

### Kill switch

Antes de invocar a un agente, `consultar` revisa si está **pausado** (`src/config/pausa.py`). Si lo
está, no lo llama: responde que está pausado y deriva a una persona. Pausa un usuario con rol admin
desde `/pausas` del administrador, con **motivo**; reactiva solo un admin, con **motivo y referencia al
acta del comité**. Todo queda en `eventos`. El modelo **no** puede pausar ni reactivar nada.

### Datos personales: el modelo no los ve

El gateway enmascara RUT, teléfono, correo y número de tarjeta **antes** de pasar la pregunta al
coordinador. El modelo recibe `[RUT]`, `[TELÉFONO]`, `[CORREO]` o `[TARJETA]`: ninguna receta los
necesita, y así no llegan al proveedor del modelo ni quedan guardados.

### Derivación a una persona

Si el agente de cocina no puede responder con el catálogo, ofrece escribir al buzón del proyecto
(`CORREO_DERIVACION`, ver `src/config/contacto.py`). El saludo del chat lo dice desde el comienzo,
junto con que el asistente es un sistema con inteligencia artificial.

### Nada fuera de lo pedido

Constitución §7: lo que no esté dentro de lo que se le pide, se bloquea.

---

## 4. Antes de agregarle una capacidad al modelo

Cada herramienta nueva amplía lo que el modelo puede provocar. Antes de sumar una:

1. **Escribí su efecto** en la tabla de arriba — `lee`, `escribe`, `envía`, `cobra`. Si no se puede
   clasificar en una palabra, probablemente hace dos cosas y conviene partirla.
2. **Si escribe, mandá o gaste**, decí explícitamente quién autoriza y cómo se revierte.
3. **Actualizá [`manual_tecnico.md`](manual_tecnico.md)** en el mismo cambio — lo exige la regla 9 de
   [`AGENTS.md`](../../AGENTS.md).
4. **Agregá una prueba** de que el guardia de entrada sigue frenando lo que debe frenar.

---

## Dónde sigue esto

| Si ahora necesitás… | Andá a |
|---|---|
| Entender el coordinador nodo por nodo | [`manual_tecnico.md`](manual_tecnico.md) |
| Los principios que rigen al sistema | [`../requerimientos/constitucion.md`](../requerimientos/constitucion.md) |
| Operar usuarios, claves y catálogo | [`manual_administrador.md`](manual_administrador.md) |
| El modelo falla o no responde | [`manual_resolucion_problemas.md`](manual_resolucion_problemas.md) |
