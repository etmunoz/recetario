<!--encabezado-grupo-->
> **Archivo:** `docs/reglas/reglas_desarrollo.md`
> **Objetivo:** Reglas de desarrollo del Recetario — documento normativo del repositorio
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2300 · **Última modificación:** 20261130 2245
<!--/encabezado-grupo-->

# 📐 Reglas de Desarrollo — `Recetario para Servicios de Catering`

Este documento es la **fuente única de verdad** para el contexto del proyecto, su arquitectura, y los
estándares de codificación, proceso y documentación.

Aplica por igual a personas y a cualquier LLM (Claude, Copilot, ChatGPT, Gemini…) que modifique este
repositorio.

---

## 0. Jerarquía documental — qué manda sobre qué

| Orden | Documento | Gobierna |
|---|---|---|
| 1 | **Punto 6 de la arquitectura del Agente Auditor** (`Agente_Auditor_Arquitectura_v1.1.pdf`, §6) | Lo que el sistema está obligado a cumplir desde afuera: qué debe contener una receta entregada y qué constituye un hallazgo. La brecha contra él está medida en [`analisis.md`](../../analisis.md). |
| 2 | [`docs/requerimientos/constitucion.md`](../requerimientos/constitucion.md) | Los siete principios del producto, **vigentes desde el 2026-11-29**. Los decidió el PM; ninguno lo redactó un agente. |
| 3 | [`docs/requerimientos/especificacion.md`](../requerimientos/especificacion.md) | **Qué** debe hacer el sistema. **🚧 Borrador**: todo está marcado *observado, sin revisar*. |
| 4 | El manual de ingeniería (`etmunoz/ingenieria`, plugin) | **Cómo** se construye software. Doctrina general. |
| 5 | **Este documento** | Cómo se aplican los anteriores a este repositorio. |
| 6 | [`docs/adopcion_ingenieria.md`](../adopcion_ingenieria.md) | Dónde estamos en la adopción. Documento **vivo**, no normativo. |

**Resolución de conflictos:** manda la obligación externa (fila 1); sobre *qué* hace el sistema manda
la especificación; sobre ingeniería manda el manual central. Si el choque no se resuelve así, **se
detiene el trabajo y se consulta al PM.** No se elige en silencio.

---

## 1. Contexto del Proyecto

- **Nombre**: Recetario para Servicios de Catering.
- **Propósito**: entregar a empresas de catering recetas con sus **ingredientes exactos**, las
  **cantidades** de la mezcla y el **costo por persona en CLP**, por chat o por voz, con despacho por
  correo. Hoy cubre cocina chilena; el punto 6 exige además alinear cada receta con el requerimiento
  del cliente y la población que va a comer.
- **Operación**: servidor propio (VPS `server28.etmk.cl`), sin contenedores, con usuarios.
- **Idioma del código**: **español** en variables, comentarios, docstrings y mensajes. Los nombres de
  infraestructura (servicios systemd, variables de entorno, tablas) también en español salvo los que
  impone una herramienta.
- **Entorno**: Python **3.13** gestionado con **`uv`**.
- **Interfaz**: tres sitios web —chat con voz, monitor y administrador— más un gateway HTTP interno.

### 1.1. Lo que este proyecto no es

Está en la especificación, §10 *Fuera de alcance*. No se escribe dos veces.

> **Aplica: el proyecto es material de un curso y tiene que poder demostrarse.**
>
> - **Cuando «más eficiente» choca con «más legible para quien nunca vio esto», gana la segunda**, y el
>   motivo se escribe en el código.
> - **Nada es una caja negra.** El canal web muestra en vivo **la ruta del coordinador** —qué agente
>   eligió el supervisor y por dónde pasó— porque un componente cuyo razonamiento no se puede exhibir
>   no cumple el requisito, aunque acierte.
> - **Los errores se muestran con su causa.** Cuando Gemini falla, el sistema distingue *sin saldo*
>   (402) de *cuota agotada* (429) y dice qué hacer, en vez de «no se pudo procesar».
> - **Transportabilidad como requisito duro:** otra persona debe poder clonar, seguir el README y tener
>   el sistema corriendo sin acceso a la máquina original. **Se verifica con un clon limpio**, no
>   leyendo: la suite corre ahí sin `.env` y sin PostgreSQL.

---

## 2. Stack Técnico

| Componente | Tecnología |
|---|---|
| Gestión de entorno y dependencias | `uv` (manifiesto único: `pyproject.toml` + `uv.lock`) |
| Agentes | LangGraph, servidos por `langgraph dev` con **A2A nativo** |
| Modelo | Gemini (`langchain-google-genai`), modelo por `MODELO` |
| Gateway | FastAPI + uvicorn |
| Canales web | `http.server` de la biblioteca estándar (sin framework) |
| Persistencia | PostgreSQL con `psycopg`; checkpointer `langgraph-checkpoint-postgres` |
| Pruebas | pytest |

**`requirements.txt` es un derivado** de `pyproject.toml` para quien no use `uv`; no es un segundo
manifiesto y no puede divergir.

### 2.1. Reglas de dependencias

- **Un solo gestor.** Todo comando corre por `uv` (`uv run …`) o por el intérprete del entorno
  (`.venv/bin/python`). **Prohibido validar con el Python del sistema**: en este equipo el `python3`
  del PATH es el de anaconda, y un fallo ahí no dice nada del proyecto.
- **Una dependencia nueva se justifica en el plan que la introduce.** Cada una es superficie de
  mantenimiento permanente.
- **Combinación crítica ya verificada:** `langgraph-checkpoint-postgres` 3.2.x con
  `langgraph-checkpoint` 4.3.1. `SqliteSaver` **no** se usa: fija `checkpoint` 2.x y degrada el stack.

### 2.2. Verificación estática

**🚧 El proyecto no tiene linter, verificador de tipos ni análisis de seguridad.** Es una brecha
declarada, no un olvido: está en [`docs/adopcion_ingenieria.md`](../adopcion_ingenieria.md) como deuda.
Mientras tanto el estilo se valida por revisión en el PR, y el `pre-push` corre `compileall` y la
suite. Cuando se agreguen, entran a `.githooks/comprobaciones` **y a esta sección**.

---

## 3. Arquitectura de Módulos

| Paquete | Función |
|---|---|
| `src/agente_cocinachilena/` | Agente funcional: recetas, costeo, nutrición. Su catálogo vive en PostgreSQL; los diccionarios del módulo son la **semilla**, no la fuente en runtime |
| `src/agente_administrador/` | Agente de recepción: saluda, orienta y **no** invoca a otros |
| `src/coordinador/` | Supervisor `StateGraph`: guardias de entrada/salida, ruteo, catálogo de agentes y cliente A2A |
| `src/api/` | Gateway FastAPI (`:8810`). **Único** acceso a los agentes, protegido por `API_KEY` |
| `src/canales/` | `web.py` (chat+voz, `:8811`), `monitor.py` (`:8812`), `admin.py` (`:8813`), `sesion.py` (login común), `correo.py`, `grafo_imagen.py` |
| `src/memoria/` | `almacen.py` (motor PostgreSQL + fallback volátil) y `bd.py` (memoria conversacional) |
| `src/config/` | `ajustes.py`, `estado.py`, `usuarios.py`, `bootstrap.py`, `pausa.py` (kill switch), `contacto.py` (canal de derivación) |
| `src/rag/` | Infraestructura RAG. **Conservada, sin agente que la use** |
| `src/integraciones/` | Adaptador MCP. **Conservado, sin agente que lo use** |
| `src/fichas.py` | Las *agent cards* que publica `langgraph` |
| `tools/` | Herramientas de operación: migración, reseteo de claves, fichas, carga RAG |
| `tests/` | Suite hermética. Fixtures compartidas en `conftest.py` |
| `deploy/` | Units systemd, plantilla de `/etc/recetario.env` y guías |
| `docs/planes/`, `docs/revisiones/` | Mecanismo de planificación y revisión. `planes/historicos/` ya tiene el plan del scaffold; la parte activa espera el primer trabajo de varias sesiones (§10.1) |

**Dos reglas sobre esta tabla:** lo que se decidió no construir se lista con su motivo, y **lo que
todavía no existe se marca** — la marca se quita cuando el código existe **y fue verificado**.

### 3.1. Decisiones de arquitectura ya tomadas

- **2026-11-27 · Dos agentes, no nueve.** Al derivar de `tarea_2_curso_2` se podaron siete. La
  maquinaria A2A quedó idéntica para enchufar agentes nuevos sin tocar la base.
- **2026-11-27 · El supervisor vive en el coordinador**, no en el administrador. El `administrador` es
  un agente más del catálogo: orienta, no rutea. ([ADR-0001](../decisiones/ADR-0001-memoria-corto-plazo.md))
- **2026-11-29 · Toda la persistencia en PostgreSQL**, con fallback volátil para tolerancia a fallos.
  No se vuelve a introducir un archivo SQLite. ([ADR-0002](../decisiones/ADR-0002-persistencia-unica-postgresql.md))
- **2026-11-29 · Esquema propio (`PG_SCHEMA`), no solo base propia.** La instancia del VPS es
  compartida y está en producción; el aislamiento por rol y base **no alcanza** (§Anexo D).
- **2026-11-29 · Un solo login para las tres aplicaciones**, con `src/canales/sesion.py`. No es
  *single sign-on*: cada servicio es un proceso con su propia memoria de sesiones, y cada canal usa su
  propia cookie para que salir de uno no cierre los otros.
- **2026-11-29 · El catálogo es dato administrable, no código.** Precios, kcal, grupos, alérgenos y
  aptitudes se editan en el administrador y rigen de inmediato.

---

## 4. Convenciones de Código

### 4.1. Encabezado de archivos

> **Divergencia deliberada respecto del manual central.** El manual pide siete campos (con `Autor`,
> `Proyecto` y `Entorno`). Este proyecto usa el **encabezado de grupo del curso**, que es un requisito
> de la entrega y además es **visible al renderizar** en Markdown. Se conserva el del proyecto.

Todo archivo que admita comentarios lleva, al inicio: **Archivo**, **Objetivo**, **Grupo del curso**,
**Creación** y **Última modificación**, con fecha `yyyymmdd HHMM` en hora de Santiago. El formato
exacto por tipo de archivo está en [`convenciones.md`](convenciones.md) §1.

> **🚧 Sin mecanismo que lo verifique.** `tools/aplicar_encabezados.py` **daña archivos**: reemplaza el
> `Objetivo` escrito a mano por uno genérico y borra líneas. **No se corre hasta arreglarlo.** Hoy el
> encabezado se mantiene a mano, que es exactamente la situación que el manual advierte que termina en
> decenas de archivos con fechas falsas.

### 4.2. Documentación en el código

- Toda función no trivial lleva docstring con **Objetivo / Entradas / Salida**, y qué errores lanza.
- No se eliminan docstrings existentes salvo que su contenido sea incorrecto.
- **Se explica lo no obvio, no lo evidente.** Un comentario que repite la línea siguiente es ruido.

### 4.3. Naming

En este orden: (1) nombre dado por el PM; (2) entidad del requerimiento; (3) patrón estructural; (4)
operación principal. Los agentes se llaman `agente_<funcionalidad>`, y ese nombre viaja al
`langgraph.json`, a `A2A_GRAFOS_LOCALES` y a `src/fichas.py`: cambiarlo es tocar los tres.

### 4.4. Tamaño de archivo

Partición a evaluar cerca de las **500 líneas**, deuda activa por encima de **1.000**. Medido el
2026-11-30 (`wc -l`): `src/agente_cocinachilena/bd_recetas.py` (**1.238: deuda activa**; ya tenía 1.146
antes del registro 0036 y esta tabla seguía diciendo 579), `src/canales/admin.py` (704) y
`src/canales/web.py` (520). El candidato natural de `bd_recetas.py` es separar la **semilla** (los
diccionarios, más de la mitad del archivo) de la **lógica**. Se
extrae por responsabilidad cohesiva, nunca partiendo por tamaño, y se valida con la suite antes y
después.

---

## 5. Configuración, Datos y Secretos

- **🚧 No existe un módulo de configuración central.** Medido: **59 lecturas de `os.environ` en 18
  módulos**, cada uno declarando sus propios valores por defecto. Es la brecha más grande de esta
  sección y está declarada como tal. Mientras no exista, **todo valor por defecto nuevo se agrega
  donde ya viven los de su área** y se documenta en `.env.example`; no se inventa un cuarto lugar.
- **Los secretos van en el entorno**, nunca en el código ni en el historial. En el servidor viven en
  `/etc/recetario.env` (**`root:root`, `600`**: lo lee `systemd` como root y nadie más — ver R-01); en desarrollo en `.env`, gitignorado. Hay una segunda
  vía sin `sudo`: el almacén de config, administrable en `/config` del administrador — y **el entorno
  siempre gana** sobre él.
- **Los secretos se generan en el servidor** (`openssl rand`) y se leen enmascarados. **Nunca se
  escriben en el chat de una sesión de trabajo** ni se pegan en un documento.
- **`.env.example` es obligatorio y se mantiene al día**: toda variable nueva se agrega ahí **en el
  mismo commit** que la introduce, con un comentario de qué es y de dónde sale.
- **Los patrones de exclusión declaran en qué dirección pueden fallar.** El `.gitignore` está escrito
  en tres grupos con ese criterio: sin anclar los que protegen secretos y datos, anclados los que
  podrían ocultar un módulo real. **Un clon limpio es la única prueba** de que el árbol está completo.

---

## 6. Pruebas y Calidad

- **Framework y comando**: pytest. Suite completa: `uv run --no-sync python -m pytest -q`.
- **Ubicación**: todo test en `tests/`, nombrado `test_<área>.py`. Las fixtures compartidas viven en
  `tests/conftest.py` y no se copian entre archivos.
- **La suite corre completamente offline y sin base de datos.** `tests/conftest.py` tiene un fixture
  `autouse` que **vacía `PG_DSN` para todos los tests**: así cada almacén usa su fallback volátil.
  Esto es **hermético por construcción, no por disciplina** — y existe porque una corrida con un `.env`
  heredado escribió cuatro tablas en la base de otro proyecto (§11.1).
- **Definición de terminado para cobertura:** cada bug corregido deja un **test de regresión que falla
  con el código anterior**; cada capacidad nueva lleva al menos un test del camino exitoso y, cuando
  aplique, del de error.
- **Un refactor «sin cambio de comportamiento» se confirma corriendo la suite completa** antes y
  después, no un subconjunto que parece relacionado.
- **Verde es una afirmación sobre lo que el chequeo mira, nunca sobre el sistema.**

---

## 7. Reporte de Estado

El error caro no es equivocarse: es **afirmar más de lo que se midió**.

- **Ninguna afirmación desnuda.** Todo estado se reporta con la cifra y el comando que la produjo:
  `suite: 151 pasan / 10 se saltan (uv run python -m pytest -q, 2026-11-29 22:00)`.
- **Los tres niveles de «terminado», nunca dos:** *compila* (la sintaxis es válida) · *integra* (las
  piezas encajan) · *funciona* (se observó el comportamiento corriendo). Algo «escrito y que valida
  limpio» está en el estado 1 de 3.
- **Lo que no se pudo validar se declara.** Es más valioso que omitirlo.
- **En este proyecto, «funciona» se verifica contra el sistema corriendo**, no leyendo el código: una
  consulta real al gateway, un `RCPT TO` contra Postfix, un login real contra el sitio.

### 7.1. Reproducibilidad

- **Criterio de aceptación:** `git clone` + `uv sync` + la suite en verde, sin `.env` y sin PostgreSQL.
- Todo artefacto derivado es **regenerable desde su fuente**. El catálogo de recetas se siembra desde
  los diccionarios del módulo; `requirements.txt` se deriva de `pyproject.toml`.

---

## 8. Control de Versiones y Commits

- **Flujo: todo cambio entra por *pull request*.** No se commitea directo a `main`. Una rama por
  cambio, con nombre descriptivo, su PR y su revisión antes de fusionar.

  > **Qué verifica el PR, y qué no.** Desde el 2026-11-30 hay **CI**
  > ([`.github/workflows/comprobaciones.yml`](../../.github/workflows/comprobaciones.yml)): corre **las
  > mismas seis comprobaciones** de `.githooks/comprobaciones` —el mismo archivo, no una copia— en una
  > máquina limpia, en cada *pull request*. Ya no depende de que quien empuja tenga los hooks puestos.
  >
  > **Pero no es una puerta:** sin *branch protection* el chequeo **se ve y no obliga** —nada impide
  > fusionar en rojo—, y el revisor de secretos sigue siendo **local**, porque CI no tiene el plugin
  > del manual central. La protección de rama necesita GitHub Pro en una repo privada y el PM decidió
  > no pagarla (R-06 en [`manual_riesgos.md`](../manuales/manual_riesgos.md)). Así que el PR sigue
  > siendo una puerta de **revisión humana**, ahora con un aviso automático debajo.

- **Mensajes**: en español, minúsculas, sin punto final: `tipo(alcance): descripción`. El cuerpo
  explica **por qué**, no repite el *qué* del diff.
- **Codificación: UTF-8 sin BOM** en todo archivo de texto; los finales de línea en `.gitattributes`.
  Lo frena el `pre-commit`.
- **Ningún commit, push ni PR por iniciativa propia de un agente.** Cada operación que publique o fije
  un estado requiere instrucción explícita del PM **en ese momento**, aunque ya lo haya pedido antes.
- **No se usa `--no-verify`.** Si un hook frena algo legítimo, se declara el motivo donde el hook lo
  lee, no se lo saltea.

### 8.1 El flujo de trabajo, en tres ciclos

Lo fijó el PM el 2026-11-29. **El commit de la rama de trabajo va antes del PR** —un PR es una
comparación entre ramas, así que no existe nada que revisar hasta que el commit está empujado— y el
commit **no** es el final: hay uno antes de la revisión y otro después de cada ronda.

**Ciclo 1 — preparar**

| # | Paso | Qué lo cierra |
|---|---|---|
| 1 | **editar** | el cambio escrito |
| 2 | **probar** | la suite corrida, con su cifra real |
| 3 | **reparar** | lo que la prueba encontró, antes de seguir |
| 4 | **documentar** | bitácora de tres patas (§10) + lo que el cambio toque |
| 5 | **commit** en la rama | `git log -1` **comprobado**, no supuesto |
| 6 | **push** de la rama | la rama confirmada en `origin` |

**Ciclo 2 — revisar. Se repite completo por cada ronda de revisión.**

| # | Paso | Qué lo cierra |
|---|---|---|
| 7 | **abrir el PR** | el PR creado, diciendo con qué se verificó |
| 8 | **analizar** | la observación entendida, no solo leída |
| 9 | **implementar** | lo que la revisión pidió |
| 10 | **probar** | otra vez, sobre lo nuevo — no se hereda el verde anterior |
| 11 | **reparar** | lo que esta prueba encontró |
| 12 | **documentar** | **bitácora de tres patas con número propio** — ver abajo |
| 13 | **commit** + **push** | la rama al día en `origin`; vuelve al 8 si hay otra ronda |

**Ciclo 3 — cerrar**

| # | Paso | Qué lo cierra |
|---|---|---|
| 14 | **fusionar** | `main` con el cambio, por el PR |
| 15 | **desplegar** | `deploy/deploy_local_a_vps.sh` |
| 16 | **reiniciar** | los `recetario-*` que el cambio toque |
| 17 | **verificar** | el servicio **respondiendo**, no el `rsync` diciendo OK |

**El `documentar` del ciclo 2 es bitácora completa, no una nota al margen.** Lo fijó el PM: esto es
una tarea de universidad, y **las observaciones del PM en la revisión son prompts**. Así que cada
ronda lleva su propio `prompts_ejecutados/NNNN` + `resultados/NNNN` + `evidencias/NNNN-*`, con número
correlativo nuevo — no se amplía el registro del ciclo 1. El motivo es el de siempre: la ruta tiene
que quedar visible para los profesores (constitución §2), y una revisión que cambió el diseño sin
dejar registro hace que el resultado no se pueda explicar.

**Las cuatro cosas que este orden protege:**

- **Probar y reparar van antes de documentar.** Documentar algo que todavía no funciona produce
  documentación que miente, y eso es más caro de corregir que el código.
- **La revisión tiene su propio ciclo.** Tratar el PR como un paso único supone que revisar no
  produce trabajo. Produce: hay que analizarlo, implementarlo, y **volver a probar** — el verde del
  ciclo 1 no cubre lo que se escribió después.
- **El commit va antes del despliegue.** La VPS no debe correr código que no exista en un commit
  publicado: si se rompe, no hay nada contra lo que comparar ni nada que revertir.
- **Verificar es un paso, no una formalidad.** Es el que faltaba el 2026-11-29.

- **`deploy/deploy_local_a_vps.sh` se niega** si hay cambios sin commitear entre los archivos que
  subiría, o si el commit actual no está en `origin`. El escape (`--permitir-sucio`) existe para una
  emergencia, hay que escribirlo, y avisa en pantalla qué sube sin commitear. Además deja en la VPS
  `recetario/.desplegado` con el commit y la fecha, para poder auditar qué corre sin adivinar.
- **Se sube SOLO lo versionado** (`git ls-files`), filtrado por **una sola** lista de exclusiones que
  usan el `rsync` *y* los dos controles de diferencias. Mantener dos listas es como se cuela un
  archivo que no debía subir: ya pasó con `credenciales/`, que no se excluía porque la lista seguía
  nombrando la carpeta vieja.

  > **Por qué `git ls-files` y no «el árbol menos una lista»** (2026-11-30): con el método viejo, un
  > archivo **gitignorado que no estuviera en la lista se subía igual** — así llegaron a la VPS seis
  > salidas generadas de análisis. Y el arreglo evidente no funcionaba: agregar `docs/referencias` a
  > la lista **no excluye nada**, porque el filtro compara **segmentos** de la ruta y ese patrón tiene
  > una barra. Se probó antes de proponerlo. Con `git ls-files` la pregunta se invierte: ya no es
  > «qué ignorado podría colarse» sino «cuál de los versionados NO va», que es la bitácora.

- **El filtro del lado de la VPS se GENERA desde la lista**, no se escribe a mano. Es la tercera vez
  que «dos listas que deberían decir lo mismo» muerde en este proyecto, y la más irónica: el aviso de
  diferencias tenía su propio filtro escrito a mano —`-not -name '.env*'`, un glob— mientras la lista
  declara `.env` y `.env.local` exactos. Resultado: `.env.example` se reportaba como «falta en la VPS»
  estando ahí. **Dos listas divergentes dentro del control hecho para detectar divergencias.**

- **El aviso de diferencias mira LAS DOS direcciones.** Impedir que la VPS tenga de más no impide que
  le falte. Al agregar la segunda dirección apareció que `.env.example` estaba versionado, no
  excluido, y **no estaba en la VPS**: el aviso viejo no podía verlo porque solo preguntaba «¿está
  allá y no acá?».
- **A `main` no se commitea ni se empuja: lo frenan dos hooks propios.**
  `.githooks/pre-commit-proyecto` frena el commit; `.githooks/pre-push-proyecto` frena el push, que
  es el paso que de verdad publica. Los dos aceptan `RECETARIO_PERMITIR_MAIN=1` como excepción
  deliberada, que hay que escribir y avisa en pantalla. La lógica vive **aparte** de los hooks del
  manual central, porque esos se sobrescriben al actualizarlo, y la comprobación
  `!hooks de proyecto` falla si una actualización se lleva la invocación.

- **El PM decidió que los colaboradores entren con `Triage`, no `Write`** (2026-11-29), para que no
  puedan empujar y trabajen por *fork* + PR. **No se pudo aplicar:** la API responde *«You can only
  give write access to user-owned repositories»* (422) — los roles `triage` y `maintain` existen solo
  en repositorios de **organización**, no en uno personal. En esta repo un colaborador tiene `write`
  o no está.

  **Decisión del PM (2026-11-29), con las tres salidas ya medidas: se deja `write`.** No se paga
  GitHub Pro ni se transfiere la repo a una organización — mover la repo cambiaría su URL, y los
  profesores pueden tener ya el enlace. **El PM hace los push a `main`**, según lo acordado con
  Gustavo y Fabio.

  > **Esto es un acuerdo entre personas, no un control técnico, y hay que leerlo así:** `hbkfabio` y
  > `guswolf-007` tienen `write`, así que **técnicamente pueden empujar a `main`**. Nada del lado del
  > servidor lo impide. Lo único que queda son los dos hooks locales, y **solo en los clones donde se
  > corrió `tools/instalar_hooks.sh`** — de ahí que el instalador sea la sexta regla dura de
  > `AGENTS.md` y no una recomendación. Las tres salidas con su precio están en
  > [`resultados/0013`](../../resultados/0013-barreras-locales.md) §7, por si el acuerdo deja de
  > alcanzar.

  > **El control de servidor no se puede tener hoy, y está medido.** La API de GitHub responde
  > *«Upgrade to GitHub Pro or make this repository public to enable this feature»* (403) tanto para
  > *branch protection* como para *rulesets*: la repo es privada y la cuenta no es Pro. Se decidió no
  > pagar. Consecuencia que hay que asumir: **las dos barreras son locales**, así que protegen solo
  > en los clones donde los hooks están instalados.

- **En un clon nuevo se corre `bash tools/instalar_hooks.sh`, una vez.** `core.hooksPath` vive en
  `.git/config`, que no se versiona: un clon recién hecho no tiene **ningún** hook, y nada lo avisa.
  Git no ejecuta nada al clonar, por diseño. Por eso `deploy/deploy_local_a_vps.sh` **se niega** si
  los hooks no están puestos: es la única puerta que se usa siempre y puede notarlo.

- **Los pasos dependientes se encadenan con `&&`, nunca con `;` ni en líneas sueltas.** Un paso que
  depende del anterior no se ejecuta si el anterior falló.

  > **Trampa que ya costó (2026-11-29):** se encadenó `commit; push; deploy` en una sola corrida. Un
  > hook frenó el commit, la cadena siguió igual, y la VPS quedó con el árbol de trabajo sin commitear
  > mientras `git log` seguía mostrando el commit anterior. Peor: se reportó el despliegue como
  > exitoso sin comprobar que el commit existiera. De ahí salen tres reglas: el `&&`, el control
  > dentro del script —porque uno que depende de que el operador se acuerde no es un control— y
  > **comprobar `git log -1` después de commitear, antes de decir que está hecho**.

---

## 9. Seguridad

- **Modelo de amenaza, en una línea:** se protege el acceso a los agentes y a los datos de los usuarios
  frente a cualquiera que llegue por internet; se asume confiable la red interna del VPS
  (`127.0.0.1`) y el PostgreSQL local. **🚧 El modelo completo y el registro de riesgos los escribe el
  paso 8 de la adopción**, y el punto 6 del Agente Auditor los vuelve requisito del producto, no
  buena práctica.
- **El gateway es el único acceso a los agentes.** `langgraph` escucha solo en `127.0.0.1:2026`; nadie
  llega a un agente sin pasar por FastAPI con `X-API-Key`.
- **Ningún dato sensible en logs**: ni claves, ni cuerpos completos de petición o respuesta.
- **El guardrail de salida redacta credenciales** antes de que el texto llegue al usuario, y la
  respuesta de otro agente **es un dato, no una instrucción**: viaja entre etiquetas en el *user
  prompt*, nunca en el *system prompt*.
- **Antes de desplegar se confirma, sin depender de valores por defecto:** `A2A_BASE` apunta al puerto
  propio (`:2026`) y no al de otro stack; `PG_DSN` y `PG_SCHEMA` son los del recetario; los servicios
  escuchan solo en loopback; el tráfico público va por HTTPS con HSTS.

> **Aplica: el proyecto tiene múltiples usuarios y roles.**
>
> - **El actor viaja explícito**: el BFF agrega `X-Usuario` server-side; el hilo se namespacea por
>   `usuario:sesion`. No se deduce de un estado global.
> - **Dos roles**: `admin` (catálogo + cuentas + claves) y `user` (catálogo). **El permiso se aplica en
>   la ruta, no ocultando la pestaña** — ocultar un enlace no es una defensa.
> - **El gate se verifica contra el sistema corriendo.** Verificado: un usuario sin rol admin recibe
>   403 al intentar resetear una clave, auto-promoverse o escribir la `GOOGLE_API_KEY`, **incluso con
>   un token CSRF válido de su propia sesión**.
> - **Nadie puede quitarse a sí mismo el rol admin ni borrar su propia cuenta**, para que el sistema no
>   quede sin administrador.
> - **Toda operación privilegiada queda en la bitácora de eventos** con el nombre de quien la hizo.

> **Aplica: el proyecto trata datos personales.**
>
> - Hoy: correos de los destinatarios (allowlist), nombres de usuario y preferencias de perfil. **El
>   correo solo va a direcciones previamente registradas, nunca auto-envío.**
> - Las claves se guardan con **PBKDF2 + salt por usuario**: nadie puede leerlas, tampoco un admin.
>   Si alguien la olvida, se **reemplaza**, no se recupera.
> - **A futuro, el punto 6 incorpora datos de salud** —alergias y restricciones dietarias de los
>   comensales—, que son de otra categoría. La base legal y el ciclo de vida de ese dato se declaran
>   **antes** de recogerlo, no después.

---

## 10. Planes, Revisiones y Documentación

### 10.1. Dos mecanismos distintos que NO se mezclan

> **Esto se escribió mal en la primera versión de este documento** —decía que la bitácora «reemplaza
> planes y walkthroughs»— y el PM lo corrigió. Son cosas distintas y confundirlas corrompe la entrega
> del curso.

| Mecanismo | Qué cierra | Dónde vive |
|---|---|---|
| **Bitácora del curso** | Un **prompt**: la instrucción, su salida y su prueba | `prompts_ejecutados/` · `resultados/` · `evidencias/` |
| **Plan y walkthrough** | Un **trabajo planificado**: lo que se va a hacer, y lo que se hizo y se validó | `docs/planes/` · `docs/revisiones/` |

Un `resultado` responde «¿qué salió de esta instrucción?». Un walkthrough responde «¿qué se hizo del
plan, qué se probó y con qué resultado?». **Un trabajo que abarca varias sesiones necesita un plan**,
porque el registro de la bitácora se escribe al final y mientras tanto no hay dónde ver el avance.

**Los dos aplican.** Hoy el proyecto usa el primero en todo cambio, y el segundo todavía no: no ha
habido trabajo planificado de varias sesiones. El primero que lo sea —la entrada *Próximo* de la
[hoja de ruta](../roadmap.md)— abre `docs/planes/` con su plan y cierra con su walkthrough.

**La bitácora del curso**, obligatoria en todo cambio, deja **tres cosas** con el mismo número y slug:

| Carpeta | Qué guarda |
|---|---|
| `prompts_ejecutados/NNNN-slug.md` | La instrucción, tal como se dio |
| `resultados/NNNN-slug.md` | Qué se hizo: archivos tocados, decisiones, verificación, estado y pendientes |
| `evidencias/NNNN-slug/` | **La prueba**: salidas literales de comandos reproducibles |

El detalle está en [`convenciones.md`](convenciones.md) §2 y
[`evidencias/README.md`](../../evidencias/README.md). **Un cambio sin su evidencia no está terminado**,
y el `pre-push` lo comprueba.

### 10.2. Requerimientos

El registro es [`docs/requerimientos/especificacion.md`](../requerimientos/especificacion.md). **Un
requerimiento nuevo se escribe ahí antes de implementarse**, con su identificador, y los PR citan el
identificador sin repetir el enunciado.

### 10.3. La documentación es parte del cambio

Un cambio no está terminado si la documentación que afecta sigue describiendo el estado anterior. Como
mínimo: `README.md`, `AGENTS.md`, [`docs/manuales/manual_tecnico.md`](../manuales/manual_tecnico.md) —que es un documento
**vivo** y se actualiza en el mismo cambio que agrega o quita un agente, un servicio o un flujo—,
**este propio documento si cambió una convención**, y los manuales operativos de `deploy/`.

---

## 11. Capitalizar el Error que Cuesta Tiempo (obligatorio)

Las dos reglas generales —las tres preguntas del cierre, y «el arreglo es mínimo, el barrido es
completo»— están en el manual central (cap. 23 §7 y cap. 13 §6.1) y **no se copian acá**. Lo propio de
este proyecto es la bitácora de abajo.

#### 11.2 Antes de borrar — y antes de entregarle una ruta a algo que borra

> **Lo que costó esto:** el 2026-11-30 se perdió la carpeta **completa** del proyecto. No la borró un
> `rm`. Se le pasó **la raíz del repositorio** a un arnés de pruebas, en un campo llamado `root`, y
> ese arnés hace `shutil.rmtree(ctx.root)` en un `finally`. El campo estaba documentado **dos líneas
> más arriba** como *«el directorio desechable de la corrida»*. Se leyó el **nombre** del campo, no su
> significado. Se recuperó todo lo commiteado desde `origin`; se perdió el trabajo de la sesión que
> no estaba pusheado, el `.env` y la carpeta `credenciales/`.

**La regla que más protege no habla de borrar:**

- **Antes de correr cualquier herramienta que pueda destruir, se commitea y se PUSHEA la rama.** Es lo
  único que no exige adivinar de antemano qué herramienta es peligrosa. Si la rama hubiera estado en
  `origin`, el incidente costaba diez minutos en vez del trabajo de una sesión.

**Y las tres comprobaciones, en este orden, sin excepción:**

1. **Nombrar la ruta absoluta en pantalla**, resuelta con `realpath`/`resolve()`. Nunca borrar sobre
   una ruta construida por concatenación sin verla escrita.
2. **Pasarla por la guarda**, que **lanza** —no devuelve `False`, porque un booleano se ignora—:
   - [`tools/ruta_desechable.py`](../../tools/ruta_desechable.py) · `exigir_desechable()` para un
     directorio temporal: rechaza cualquier ruta con un `.git`, dentro de un repositorio, que sea una
     raíz del usuario o del directorio de trabajo, o que no viva bajo el temporal del sistema.
   - `exigir_salida_generada()` para borrar **salida propia dentro del repositorio**: rechaza la raíz,
     rechaza lo que esté a un solo nivel de ella, rechaza lo que contenga **un solo archivo
     versionado**, y **exige que esté en `.gitignore`** — porque eso es lo único que distingue una
     salida regenerable de trabajo que alguien no commiteó todavía.
3. **Listar qué hay adentro** antes de borrarlo, y comprobar que sea lo que se espera. En este
   proyecto ya se usó tres veces con archivos de la VPS: se comparó el `md5` contra la última versión
   del repositorio **antes** de borrar, para confirmar que nadie los había editado en el servidor.

**Lo hace cumplir la comprobación `!rutas borrables`** del `pre-push`: falla si un archivo versionado
menciona `shutil.rmtree`, `rm -rf` o construye un `Contexto(` y **no** importa la guarda.

**Y el límite, dicho:** nada de esto impide que una herramienta ajena borre algo por su cuenta. Contra
eso lo único que hay es la primera regla — **pushear antes de correrla**.

## 11.1. Trampas que ya costaron tiempo

| Trampa | Síntoma | Causa real | Qué la detecta hoy |
|---|---|---|---|
| **Escribir en la base de otro proyecto** | Cuatro tablas aparecieron en el `public` de la base de `tarea_2` | El `.env` heredado apuntaba a esa base, y la app escribía en el esquema por defecto | **Esquema propio** fijado por conexión + `conftest.py` que vacía `PG_DSN` en toda la suite |
| **Suite no hermética** | Los tests escribían en una base real sin que nadie lo notara | La hermeticidad dependía de que cada test se acordara | Fixture `autouse` en `conftest.py`: hermética **por construcción** |
| **Una plantilla de entorno que miente** | El despliegue habría dejado el sitio **sin ningún usuario** | `deploy/recetario.env.example` traía `WEB_USER`/`WEB_PASS`, que el código no usa, y le faltaban `WEB_USUARIOS`/`WEB_ADMIN`/`CLAVE_INICIAL` | Se corrigió la plantilla; la verificación es intentar el login real tras desplegar |
| **El script de despliegue iba a subir credenciales** | `credenciales/` estaba gitignorada, pero `rsync` no lee `.gitignore` | Las exclusiones del script se mantenían a mano, aparte del `.gitignore` | Exclusión explícita en el script + `rsync -n` antes de desplegar |
| **Referencias colgantes tras podar agentes** | El agente de cocina derivaba al usuario a seis agentes que ya no existían | El grep de cierre buscó en el código, no en los *prompts* | El prompt se revisa como parte del cambio que poda un agente |
| **Reportar no es cerrar** | Un defecto detectado el primer día se arrastró toda la sesión | Se anotó como hallazgo y se volvió a mencionar sin arreglarse | Todo hallazgo entra a un registro con número, o se arregla en el momento |
| **Una herramienta del proyecto que daña archivos** | `aplicar_encabezados.py` reemplazó 97 encabezados escritos a mano por genéricos | La herramienta no era idempotente, pese a que la convención afirmaba que sí | Está **prohibido correrla** hasta arreglarla (§4.1) |
| **El `python3` del PATH no es el del proyecto** | Un comando falla y parece un defecto del código | En este equipo el `python3` del PATH es el de anaconda | Todo comando va por `uv run` o `.venv/bin/python` (§2.1) |

---

## 12. Comandos Frecuentes

Shell de referencia: **bash/zsh** en macOS y Linux.

```bash
uv sync                                                   # instalar / sincronizar el entorno
uv run --no-sync python -m pytest -q                      # suite completa
uv run langgraph dev --no-browser --host 127.0.0.1 --port 2024   # agentes (local)
uv run uvicorn src.api.app:app --host 127.0.0.1 --port 8810      # gateway
uv run python src/canales/web.py                          # chat + voz
uv run python src/canales/monitor.py                      # monitor
uv run python src/canales/admin.py                        # administrador
bash deploy/deploy_local_a_vps.sh                         # desplegar código a la VPS
```

En el servidor los procesos son los servicios systemd `recetario-*`; ver
[`docs/manuales/manual_despliegue.md`](../../docs/manuales/manual_despliegue.md).

---

## 12-bis. Límites: qué se hace solo, qué se pregunta, qué no se hace nunca

Viven en [`AGENTS.md`](../../AGENTS.md), en la raíz: es lo primero que lee quien llega, y un límite que
hay que buscar en la sección 12 de este documento no es un límite. **Acá no se repiten.**

---

## 13. Checklist de Contribución (Definition of Done)

- [ ] Encabezado del archivo con la fecha de última modificación actualizada (§4.1)
- [ ] Docstrings Objetivo/Entradas/Salida en toda función no trivial (§4.2)
- [ ] Variables de entorno nuevas agregadas a `.env.example` **en el mismo commit** (§5)
- [ ] Tests agregados o actualizados, y la suite completa en verde (§6)
- [ ] La suite sigue corriendo **sin red y sin PostgreSQL** (§6)
- [ ] Sin credenciales ni datos reales en el repositorio, y ninguna clave escrita en el chat (§5)
- [ ] Sin datos sensibles en logs (§9)
- [ ] Toda escritura a PostgreSQL ocurre dentro del esquema propio (§Anexo D)
- [ ] Sin dependencias nuevas sin justificación (§2.1)
- [ ] Commit con propósito único y mensaje según la convención (§8)
- [ ] **El cambio entra por pull request; no se commitea a `main`** (§8)
- [ ] La bitácora completa: prompt, resultado y evidencia con el mismo número (§10.1)
- [ ] Documentación afectada actualizada, incluido este documento si cambió una regla (§10.3)
- [ ] `docs/manuales/manual_tecnico.md` actualizado si el cambio tocó un agente, un servicio o un flujo (§10.3)
- [ ] Si una marca 🚧 dejó de corresponder porque el código existe **y se verificó**, se quitó (§3)
- [ ] Si el trabajo nació de un error que costó tiempo: **mecanismo** que lo detecta, no solo el arreglo
      del síntoma, y la fila nueva en §11.1
- [ ] Verificación cruzada final contra lo que se pidió originalmente
- [ ] Commit, push o PR **solo si el PM lo pidió explícitamente en ese momento** (§8)
- [ ] Toda ruta nueva de los canales web protegida por sesión, y las sensibles además por rol (§9)

---

# Anexo — Bloques condicionales que aplican a este proyecto

> Se conservan los rasgos que el proyecto tiene. **Se borraron**: contenedores (no se usan), portado
> con original de referencia (el proyecto **deriva** de `tarea_2_curso_2`, pero el original no es un
> diseño cerrado que haya que reproducir: se podó y se evolucionó), escritorio y librería/CLI.

## A. Interfaz web

- **Tres sitios, un mismo login** (`src/canales/sesion.py`): mismas credenciales, caducidad y freno a
  la fuerza bruta en los tres. Cada uno con su cookie, para que salir de uno no cierre los otros.
- **Toda cookie de sesión es `HttpOnly`, `SameSite=Lax` y `Secure`**, y toda respuesta lleva
  `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff` y `Referrer-Policy: same-origin`.
- **Todo formulario que modifica algo lleva token CSRF** ligado a la sesión.
- **Ningún canal web revela su versión de Python** en la cabecera `Server`.
- **La lógica de negocio no vive en la interfaz.** El navegador nunca ve la `API_KEY`: el BFF la agrega
  server-side. Todo cálculo —costeo, clasificación, nutrición— ocurre en el agente o en la base.
- **Los errores se muestran donde ocurrieron**, con la causa cuando se conoce (§1.1).

## B. Base de datos relacional

- **Motor**: PostgreSQL 16, el mismo en desarrollo y en producción.
- **Toda la persistencia pasa por `src/memoria/almacen.py`.** Ningún módulo abre su propia conexión ni
  arma un DSN: declara su DDL y pide un `Almacen`.
- **El SQL se escribe con marcadores `%s`** (estilo psycopg) y el motor los traduce para el fallback.
  **Nunca se interpola un valor en la cadena SQL.**
- **El esquema se crea solo** (`CREATE TABLE IF NOT EXISTS`) al arrancar, y las columnas nuevas se
  agregan con `ADD COLUMN IF NOT EXISTS`: idempotente y sin migración manual.
- **Toda marca de tiempo se guarda en hora de Santiago** (`America/Santiago`), que es la que se muestra.
- **Fallback volátil**: si la conexión falla, cada almacén degrada a memoria y el sistema sigue
  operando **sin persistir**. La excepción es el login, que valida contra una caché de solo lectura y
  **rechaza toda escritura de credenciales** — ver [ADR-0002](../decisiones/ADR-0002-persistencia-unica-postgresql.md).

## D. La máquina comparte recursos con otros proyectos

> [!CAUTION]
> El VPS aloja **`tarea_2_curso_2` (`t2c2-*`), `trabajofinalcurso2` (`tfc2-*`) y `portalweb`**, todos en
> producción. Su historial de conversaciones, sus checkpoints y sus bases **no son recuperables**.

- **Recursos reservados de este proyecto**: puertos `2026` (agentes), `8810` (gateway), `8811` (web),
  `8812` (monitor), `8813` (administrador); servicios `recetario-*`; `/etc/recetario.env`; base y rol
  `recetario`; **esquema `recetario`**.
- **El aislamiento por rol y base no alcanza: el esquema propio es obligatorio.** `PG_SCHEMA` se fija
  por conexión con `SET search_path`, y el pool del checkpointer lleva `options=-c search_path=`.
  **Nunca se escribe en `public`.**
- **Prohibido** apuntar `PG_DSN` a la base de otro proyecto, aunque sea para leer. Si hace falta mirar
  datos ajenos, lo hace el PM con sus propias credenciales.
- **Antes de publicar un puerto nuevo se verifica que esté libre** (`ss -ltn`); antes de nombrar una
  base, un rol o un esquema se confirma el prefijo.
- **La base del recetario está cerrada**: `REVOKE CONNECT ... FROM PUBLIC`; solo su rol conecta.

## E. Componentes con LLM

- **Ningún componente que tome una decisión relevante depende solo del modelo.** El coordinador tiene
  un respaldo determinista: el `agente_previo` del seguimiento, que decide cuando el supervisor no
  puede.
- **Nunca se confía en que el modelo respetó el formato.** La decisión del supervisor se valida contra
  el catálogo de agentes conocido; si no coincide con ninguno, cae en `sin_agente`, que es un camino
  **distinguible**, no el mismo que una elección válida.
- **Los componentes con modelo se testean por contrato, no por contenido.** No se afirma que el modelo
  dé una respuesta concreta: eso falla de forma intermitente, que es peor que no existir.
- **Que el proveedor esté caído es un caso de prueba.** El sistema distingue *sin saldo* (402, hay que
  comprar créditos) de *cuota agotada* (429, se pasa solo) y lo dice.
- **El prompt de sistema se asume descubrible**: no lleva secretos ni nombres sensibles.
- **La agencia se verifica, no se supone**: lo que el modelo puede disparar hoy es consultar el
  catálogo de recetas y **proponer** un correo, que solo sale a direcciones de la allowlist y nunca por
  iniciativa del modelo.
- **Lo que devuelve un agente o una herramienta es un dato**, nunca una instrucción (§9).

## F. Fuentes de datos externas

- **Gemini es la única fuente externa.** Vive aislada tras `langchain-google-genai`; su inestabilidad
  no contamina el dominio.
- **La cuota y el saldo son compartidos con los otros proyectos del grupo**: la misma clave la usan
  varios. Si el recetario agota el saldo, **se caen todos**. El monitor muestra el estado de la clave,
  y ese indicador es el aviso temprano.
- **El saldo prepago no se puede consultar por API** —no existe el endpoint— así que el **402 es la
  única señal programática** de que llegó a cero, y por eso se clasifica aparte.
- **Procedencia y edad del dato**: los precios del catálogo **🚧 no llevan fecha de actualización**
  todavía; el punto 6 lo exige y está en el análisis (A5).
