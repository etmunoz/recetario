<!--encabezado-grupo-->
> **Archivo:** `docs/adopcion_ingenieria.md`
> **Objetivo:** Registro de la adopción del manual de ingeniería en el Recetario — diagnóstico y secuencia
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2015 · **Última modificación:** 20261129 2015
<!--/encabezado-grupo-->

# Adopción del manual de ingeniería — Recetario para Servicios de Catering

**Diagnóstico:** 2026-11-29 20:15 (America/Santiago)
**Rasgos del proyecto:** interfaz web (3 sitios) · base de datos relacional (PostgreSQL) ·
**máquina compartida con otros proyectos en producción** · componentes con LLM (Gemini) · fuentes de
datos externas · portado con original de referencia (`tarea_2_curso_2`) · multiusuario (6 cuentas,
roles admin/user) · datos personales (correos; y alergias de comensales en el alcance futuro).
**No** usa contenedores. **Sí** tiene aplicación desplegable: está en producción.

**Tamaño:** 79 archivos Python, 11.564 líneas, 23 commits desde el 27-nov-2026.

> Este diagnóstico se hizo **leyendo y midiendo**; no modificó nada salvo crear este archivo. No se
> corrieron las herramientas de auditoría del repositorio central: eso es trabajo del paso 7.

## Brecha medida

| Área | Estado | Evidencia |
|---|---|---|
| Puerta de entrada | **parcial** | `AGENTS.md` existe (130 líneas) y es bueno, pero **no apunta a las reglas ni al manual central**: sus únicos enlaces son `README.md`, `docs/ARQUITECTURA.md` y `deploy/README-RECETARIO.md`. `CLAUDE.md` no existe |
| Reglas | **falta** | No hay `docs/reglas/reglas_desarrollo.md`. `convenciones.md` cubre encabezados, bitácora, commits e idioma, pero **no declara stack, arquitectura de módulos, proceso ni Definition of Done** (0 menciones de cada uno). No hay constitución ni especificación del sistema |
| Documentación | **parcial** | 5 `.md` en la raíz, 5 en `docs/`, 2 en `deploy/`. Sin carpeta de históricos. **Sin salidas generadas versionadas** ✓. El `README.md` **no tiene índice** de la documentación |
| Hoja de ruta | **parcial** | Existe, pero **repartida en tres**: `plan_scaffold_20261127_1135.md` §8, `docs/MEJORAS_FUTURAS.md` y `analisis.md` §9. Ninguna es la fuente única |
| Manuales | **falta** | **0 de los 8 del núcleo** existen como manual. Sus funciones están repartidas: usuario/técnico en `README.md`, `LEAME.txt` y `AGENTS.md`; despliegue en `deploy/README-RECETARIO.md` + `CHECKLIST-ACTIVACION.md`; técnico en `docs/ARQUITECTURA.md` y los dos ADR |
| Higiene · hooks | **falta** | `core.hooksPath` sin configurar, **0 hooks propios**. `ingenieria.rutas-prohibidas` **sin declarar** |
| Higiene · secretos | **cumple** | **0 credenciales o entornos versionados**; `src/api/claves.py` y `tools/resetear_clave.py` coinciden solo por la palabra «clave» (verificado uno por uno). **0 artefactos generados** versionados. `credenciales/` ignorada y verificada |
| Pruebas | **cumple** | 16 archivos de test, **151 pasan / 10 se saltan**, corrida real. Hermética por construcción: `tests/conftest.py` vacía `PG_DSN` para toda la suite |
| CI | **falta** | **No existe `.github/workflows/`.** Nada corre la suite antes de integrar |
| Linter / tipos / seguridad | **falta** | Ni `ruff`, ni `mypy`, ni `bandit`, ni `pip-audit` declarados |
| Seguridad · documentos | **falta** | Sin modelo de amenaza y sin registro de riesgos |
| Seguridad · autorización | **parcial** | La matriz de roles está documentada en `README.md` y `AGENTS.md` (admin edita todo; user edita el catálogo), pero no como documento de seguridad |
| Seguridad · qué dispara el LLM | **parcial** | `AGENTS.md` lo acota (guardrails de entrada/salida, correo solo a la allowlist, nunca auto-envío), pero no está declarado como superficie en un documento de seguridad |

## Hallazgos, por severidad

### Bloquean trabajo seguro

1. **Sin hooks, nada impide que un secreto entre al historial.** El proyecto maneja claves de API, de
   base de datos y de buzón de correo, y hoy mismo se generaron credenciales para dos personas. El
   riesgo no es teórico: durante esta misma sesión el script de despliegue **iba a subir la carpeta
   `credenciales/` al servidor**, y se detectó a mano, no por una barrera. Un secreto que entra al
   historial hay que rotarlo aunque se borre después.
2. **Sin CI, los 151 tests solo corren si alguien se acuerda.** La suite es buena y rápida (4 s) y
   hermética; no tener quién la ejecute antes de integrar desperdicia lo que ya está construido.
3. **`ingenieria.rutas-prohibidas` sin declarar**, ni siquiera como `ninguna`.

### Cuestan tiempo cada vez

4. **La puerta de entrada no lleva a las reglas.** `AGENTS.md` es sólido, pero quien llega no
   encuentra `convenciones.md` ni el manual central desde ahí. Las reglas que no se encuentran no se
   cumplen.
5. **Las reglas están a medias.** Lo que `convenciones.md` declara está bien y es específico; lo que
   falta es lo estructural: stack, arquitectura de módulos, proceso y Definition of Done.
6. **La hoja de ruta está en tres documentos.** Para saber qué viene hay que leer `plan_scaffold_20261127_1135.md`,
   `roadmap.md` y `analisis.md`.
7. **El `README.md` no indexa la documentación**: hay que recorrer `docs/` para saber qué existe.
8. **`tools/aplicar_encabezados.py` daña archivos** —reemplaza el `Objetivo:` escrito a mano por uno
   genérico y borra líneas— así que la herramienta que debería hacer cumplir la regla de encabezados
   **no se puede usar**. Documentado en `resultados/0002` §8.

### Deuda declarable

9. **0 de 8 manuales del núcleo.** Para un proyecto de curso de 23 commits sería aceptable con motivo
   escrito — pero ver más abajo: el análisis del punto 6 cambia eso para dos de ellos.
10. **Sin linter ni verificador de tipos.** El código es consistente en estilo, pero nada lo verifica.
11. **`tests/test_tarea2.py` conserva el nombre del proyecto de origen**, no del actual.

## Lo que el análisis del punto 6 cambia en esta adopción

El [`analisis.md`](../analisis.md) (registro 0004) contrasta el sistema con el punto 6 de la
arquitectura del Agente Auditor. No es un documento más: **reordena tres pasos de esta secuencia**.

- **Paso 8 · seguridad — deja de ser deuda declarable.** El punto 6 clasifica como *crítico* todo lo
  que «puede dañar a las personas»: alérgenos, restricciones dietarias, caducidad. Eso convierte al
  modelo de amenaza y al registro de riesgos en **requisitos del producto**, no en buenas prácticas.
  Los cinco riesgos críticos del análisis (C1-C5) son el contenido natural de ese registro.
- **Paso 6 · manuales — dos dejan de ser opcionales.** El punto 6 exige un **formato de entrega
  acordado con cada cliente** y un flujo de tickets con plazo de cierre: eso es el manual de
  integración y el de resolución de problemas, por requerimiento del negocio.
- **Paso 3 · reglas — media especificación ya está escrita.** El análisis dejó **39 requerimientos
  con identificador** (C1-C5, A1-A5, M1-M3, B1-B2, V1-V3, N1-N9, D1-D7, E1-E5), distinguiendo lo
  cumplido de lo ausente. Es exactamente la forma que pide la especificación del sistema; falta
  separar lo **decidido** por el PM de lo **observado**.

## Propuestas al manual central

*(Se completa durante la adopción, a medida que aparezca cada aprendizaje. El paso 9 las filtra.)*

- **Candidata, del registro 0002:** cuando varios proyectos comparten una instancia de base de datos,
  el aislamiento por rol y base **no alcanza**; hace falta un **esquema propio** fijado por conexión.
  Este proyecto lo aprendió por un incidente: una corrida de tests con un `.env` heredado escribió
  cuatro tablas en el `public` de otro proyecto.
- **Candidata, del mismo registro:** la suite debe ser hermética **por construcción** (un fixture
  `autouse` que neutralice la conexión real), no por disciplina de quien escribe cada test.

## Lo que NO se va a tocar, y por qué

- **El encabezado de grupo en cada archivo** (`convenciones.md` §1). Es un requisito del curso, no una
  convención negociable. Se mantiene aunque el estándar no lo pida.
- **La bitácora de tres patas** (`prompts_ejecutados/` · `resultados/` · `evidencias/`). Es **más**
  estricta que el estándar y el PM la declaró obligatoria. Se conserva tal cual.
- **`analisis.md` en la raíz** en vez de bajo `docs/`. Decisión explícita del PM.
- **`LEAME.txt` en texto plano.** Es para entrega del curso; convive con el `README.md`. El PM pidió
  **declararlo** en el README para que nadie lo edite creyendo que es la fuente.

  > **`ARQUITECTURA.txt` se eliminó en el paso 5** (2026-11-29), por decisión del PM: *«hay que dejar
  > uno»*. Era la cuarta copia de la arquitectura —README, `docs/ARQUITECTURA.md`, `AGENTS.md` y
  > ella— y la más propensa a quedar vieja, porque la regla 9 de `AGENTS.md` solo obliga a actualizar
  > `docs/ARQUITECTURA.md`. Antes de borrarla se comprobó que **las 26 piezas que nombraba están en
  > `docs/ARQUITECTURA.md`**, así que no se perdió contenido; y su propósito —ver el sistema sin
  > renderizador— lo cubre el diagrama ASCII que el README conserva.

## Paso 2 · Higiene — qué se encontró y qué quedó pendiente

**Secretos: el repositorio está limpio.** Ni en el árbol ni en los 25 commits del historial hay un
secreto real. Lo único que coincide con los patrones son plantillas (`cambia-esta-clave`,
`la-clave-rotada`), documentación enmascarada con `***`, y la clave falsa
una clave falsa con prefijo `AIzaSy…` con la que los tests verifican que el guardrail **redacta**
claves. El único archivo de entorno que estuvo versionado alguna vez es `.env.example`.

**Hooks instalados y probados.** `core.hooksPath` apunta a `.githooks/` (versionada, se revisa como
código), con `pre-commit`, `pre-push` y `post-commit` en `100755` en el índice. Se agregó
`.gitattributes` para fijar los finales de línea en el repositorio. El hook de secretos **se probó
intentando commitear**, con cuatro señuelos y una clave inventada: nombre sensible, nombre neutro
(regla por forma), clave suelta en un documento, y un archivo en Latin-1. **Los cuatro frenados.**

**`compila` daba verde en el vacío** y se corrigió: `compileall` sobre carpetas inexistentes tiene
éxito, así que la comprobación protegía solo en apariencia. Ahora responde «no sé».

**Declarado:** `ingenieria.rutas-prohibidas = "credenciales, logs, data"` y `ingenieria.revisor`
apuntando al revisor del manual.

### Pendiente de decidir

1. **gitleaks no está instalado.** Intenta correr por Docker, que no está levantado, y el hook lo
   avisa: *«gitleaks no miró nada: había N bytes agregados y escaneó 0»*. Hoy protege **un solo
   motor**, el revisor del manual — que frenó los cuatro señuelos, así que la cobertura es real, pero
   es un motor y no dos. Decisión del PM: instalarlo (`brew install gitleaks`) o aceptar un motor con
   el motivo escrito.
2. **El borde declarado del revisor:** una clave **sin prefijo publicado y con nombre neutro** pasa.
   Y la `API_KEY` de este proyecto tiene exactamente esa forma: 44 caracteres aleatorios sin prefijo.
   Si alguna vez se adopta un prefijo propio, se declara con `ingenieria.prefijos-secretos`.
3. **Cinco scripts sin consumidor**, anotados para el paso 7 y **no borrados**: `tools/exportar_pdf.py`,
   `tools/guardar_evidencias.py`, `tools/probar_gemini.py`, `tools/qa_entrega.py`, `tools/txt_a_png.py`.
4. **Sin linter ni verificador de tipos**, así que `.githooks/comprobaciones` declara solo lo que el
   proyecto tiene de verdad: compila, pruebas, modos de los hooks y bitácora completa. No se declaran
   comprobaciones de herramientas inexistentes: devolverían «no sé» y eso no protege, solo parece.

## Paso 3 · Reglas — decisiones donde la plantilla y el proyecto se contradecían

Se creó [`docs/reglas/reglas_desarrollo.md`](reglas/reglas_desarrollo.md) (488 líneas, sin huecos),
más el borrador de la especificación y la constitución **con preguntas, sin principios inventados**.

**Tres divergencias deliberadas respecto de la plantilla**, conservando lo del proyecto con su motivo:

1. **Encabezado de archivos.** La plantilla pide siete campos (con `Autor`, `Proyecto`, `Entorno`); el
   proyecto usa el **encabezado de grupo del curso** (cinco campos), que es requisito de la entrega y
   además se **ve al renderizar** en Markdown. Gana el del proyecto.
2. **Planes y walkthroughs.** La plantilla pide `docs/planes/` y `docs/revisiones/`; el proyecto usa la
   **bitácora de tres patas** —prompt, resultado y evidencia— que cumple lo mismo y agrega la prueba,
   que el manual no exige. Es **más** estricta. Gana la del proyecto, y `docs/planes/` queda declarada
   como «no se construye», con su motivo en la tabla de módulos.
3. **Flujo de trabajo.** La plantilla ofrece *trunk-based*; el PM decidió **todo por pull request**.
   Queda escrito en §8 con su consecuencia: **hoy no hay CI**, así que el PR es una puerta de revisión
   humana y no automática.

**Cuatro brechas marcadas 🚧 en vez de afirmarse**, porque el documento no puede mentir:

- **No existe módulo de configuración central**: 59 lecturas de `os.environ` en 18 módulos.
- **No hay linter, tipos ni análisis de seguridad** (§2.2).
- **`tools/aplicar_encabezados.py` daña archivos**, así que la convención de encabezados **no tiene
  mecanismo que la verifique** (§4.1).
- **Los precios del catálogo no llevan fecha de actualización**, que el punto 6 exige (Anexo F).

**Bloques condicionales conservados:** A (web), B (base relacional), D (máquina compartida), E (LLM),
F (fuentes externas). **Borrados:** contenedores, escritorio y librería/CLI por no aplicar, y
**«portado con original de referencia»** porque el proyecto *deriva* de `tarea_2_curso_2` pero el
original no es un diseño cerrado que haya que reproducir: se podó y se evolucionó. Aplicar ese bloque
habría impuesto reglas falsas.

## Paso 4 · Estructura — qué se movió y qué quedó declarado

**Cuatro movimientos, todos con `git mv` al 100 % de similitud** (historia preservada):

| De | A | Por qué |
|---|---|---|
| `PLAN.md` | `docs/planes/historicos/plan_scaffold_20261127_1135.md` | Plan **cerrado**: 5 casillas, las 5 marcadas |
| `docs/MEJORAS_FUTURAS.md` | [`docs/roadmap.md`](roadmap.md) | Era la hoja de ruta con otro nombre; se reestructuró con la plantilla y se sembró con `PLAN` §8 y el §9 de `analisis.md` |
| `CONVENCIONES.md` | [`docs/reglas/convenciones.md`](reglas/convenciones.md) | Es normativo; lo normativo va bajo `docs/reglas/` |
| *(dentro del plan)* | `respuestas/` → `resultados/` | Puntero vivo roto del renombre |

**Referencias:** 19 documentos vivos revisados, **0 enlaces rotos**. Dos no los cubrió el reemplazo
automático —un enlace con prefijo `docs/` y la nueva profundidad de `convenciones.md`— y se
corrigieron a mano.

**La bitácora del curso NO se tocó.** Seis registros citan `PLAN.md` y `MEJORAS_FUTURAS.md` en su ruta
original: dicen lo que era cierto cuando se escribieron, y corregirlos los convertiría en una
reconstrucción. **Equivalencia, anotada una sola vez:** `PLAN.md` → `docs/planes/historicos/plan_scaffold_20261127_1135.md`
y `docs/MEJORAS_FUTURAS.md` → `docs/roadmap.md`, ambos el 2026-11-30.

### Carpetas ausentes — las cuatro aplican

> **Corrección de un error de la propuesta inicial.** Se había declarado que `docs/revisiones/` «no se
> usa porque su función la cumple `resultados/`». **Es falso y el PM lo corrigió:** un *walkthrough*
> cierra un **plan**; un *resultado* cierra un **prompt** de la bitácora del curso. Son mecanismos
> distintos y mezclarlos corrompe la entrega. La misma confusión estaba en las reglas §10.1 y se
> corrigió ahí también.

| Carpeta | Estado | Costo de no tenerla hoy |
|---|---|---|
| `docs/planes/` (activa) | Existe con `historicos/`; la activa, vacía | Ninguno **hoy**, porque no hay trabajo en curso. El primer trabajo de varias sesiones —«el cliente de catering», *Próximo* de la hoja de ruta— **necesita su plan**, y empezarlo sin él es el riesgo |
| `docs/revisiones/` | No se usa todavía | No hay planes cerrados bajo este régimen. Se crea con el primer walkthrough; el paso 7 además deja ahí la auditoría de código |
| `docs/manuales/` | La crea el paso 6 | — |
| `docs/referencias/` | La crea el paso 7 | — |

**Ninguna se creó vacía:** una carpeta vacía promete contenido que no existe.

**Salidas generadas en `docs/`:** cero. Nada que sacar.

### Dos hallazgos de este paso

1. **El comando `ingenieria` está roto en esta máquina, para todos los proyectos.** El lanzador global
   apunta al Python de anaconda (3.9.13) y **no hay ningún Python ≥3.10 fuera de los venv**; al menos
   seis herramientas del manual usan sintaxis que lo exige. **No se tocó** porque es software
   compartido con los otros proyectos: en este proyecto se invocan con `.venv/bin/python <ruta>`, que
   funciona. La reparación —`brew install python@3.12` y reinstalar— la decide el PM.
2. **`docs/APRENDIZAJES.md` (33 entradas) y las reglas §11.1 (8 trampas) se solapan** en cuatro temas.
   No se fusionaron: §11.1 es normativo y solo lleva trampas **con mecanismo**; APRENDIZAJES es la guía
   práctica. Se agregó un puntero para que no diverjan, y la resolución real es del **paso 6**, donde
   APRENDIZAJES es candidato a *manual de resolución de problemas*.

## Paso 6 · Manuales — qué se movió, qué se escribió y qué queda como hueco

**Antes:** cero manuales. `auditoria_manuales` lo dijo así: *«ninguna auditoría miró un solo manual.
No es un verde: es un “no sé” sobre este proyecto»*.

**Movidos con `git mv`** (renombres puros, la historia se preserva):

| De | A | Por qué |
|---|---|---|
| `docs/ARQUITECTURA.md` | `docs/manuales/manual_tecnico.md` | contestaba *«¿cómo está construido y por qué así?»*, que es el manual técnico |
| `deploy/README-RECETARIO.md` | `docs/manuales/manual_despliegue.md` | contestaba *«¿cómo lo pongo en producción?»* |

**Partido en dos**, porque contestaba **dos** preguntas de dos audiencias: del manual de despliegue se
extrajo lo operativo del día a día —actualizar, reiniciar, detener— y nació
`manual_administrador.md`, que además documenta lo que no estaba en ninguna parte: el sitio de
administración, usuarios y claves, el monitor, dónde viven los secretos y cómo dejar el sistema limpio
para una demostración.

**Escritos** (los tres tenían contenido real y ninguna casa):

- **`manual_agentes.md`** — cubre el hueco que este diagnóstico marcó: *no estaba declarado qué puede
  disparar el modelo*. Inventaría las **10 herramientas** (5 por agente), marca que **solo una
  escribe** (`recordar_preferencias`, tres campos del perfil del propio usuario) y enumera lo que el
  modelo **no** puede provocar y qué lo impide.
- **`manual_resolucion_problemas.md`** — por síntoma. **Todas las entradas salen de una falla que ya
  ocurrió**; no hay casos hipotéticos.
- **`manual_usuario.md`** — lo pide la constitución §3: Gustavo, Fabio y Ezequiel tienen que poder
  decir *«funciona»* sin leer código, y eso no estaba escrito en ninguna parte.

**Tres huecos declarados, no improvisados:**

| Manual | Por qué no está |
|---|---|
| `manual_seguridad` | lo escribe el **paso 8**, que es donde se hace el modelo de amenaza. Escribirlo antes sería afirmar sin haber medido |
| `manual_riesgos` | igual: paso 8 |
| `manual_integracion` | **nadie integra el sistema desde afuera.** El gateway tiene API, pero su único cliente es el BFF de este mismo proyecto, y está descrito en el manual técnico |

**`deploy/CHECKLIST-ACTIVACION.md` se queda donde está**, junto a los units de systemd: es un
**artefacto operativo** que se va marcando mientras se activa, no un documento que contesta una
pregunta. El manual de despliegue lo enlaza y dice por qué vive ahí.

**`docs/APRENDIZAJES.md` no es un manual del núcleo** y se conserva tal cual: contesta *«¿qué conviene
saber antes de empezar a trabajar acá?»*, que no es ninguna de las ocho preguntas, y ya tenía escrita
su frontera contra las reglas §11.1.

**Medición final:** `auditoria_manuales` → *los manuales están dentro de la línea base*. Encontró dos
cosas que yo no habría visto: un enlace cuyo texto nombraba una ruta y apuntaba a otra, y una nota
histórica que escribía como ruta viva un archivo que ya no existe.

## Paso 7 · Auditoría — 11 hallazgos, 7 de confianza alta

**No se limpió nada.** Auditar no es reparar; el reporte completo está en
[`docs/revisiones/auditoria_codigo_20261130_0030.md`](revisiones/auditoria_codigo_20261130_0030.md).

| Herramienta | Resultado |
|---|---|
| `referencias_cruzadas.py` | 884 objetos · 5211 aristas · **24 declarados** + **10 nuevos** |
| `mapa_aplicacion.py` | 9 endpoints · 6 capacidades · verifica en **las dos direcciones** |

**Se probó sin configuración primero**, como la plantilla exige, y la autodetección acierta: no se
declaró `[scan]`. 884 objetos sobre 78 `.py` y 54 `.md` es plausible — *cero sobre nada no es cero*.

**Los dos falsos positivos peligrosos**, declarados con su motivo: los **dos `graph.py`** (que
`langgraph.json` carga **por cadena**, y borrarlos rompe el sistema entero) y los **14 métodos
`do_GET`/`do_POST`/`log_message`** (que invoca `ThreadingHTTPServer`, y borrarlos deja los tres
sitios sin responder). El riesgo de esta auditoría no era que faltara un hallazgo: era que alguien
actuara sobre uno de estos.

**Los hallazgos, por severidad:**

| # | Qué | Confianza |
|---|---|---|
| **F1** | **`web.py` no usa `sesion.py`** y reimplementa su mecánica completa: `MAX_FALLOS`, `VENTANA_FALLOS`, `SESION_TTL`, almacén y cookie. `monitor.py` la usa 3 veces, `admin.py` 4, `web.py` **0**. Los valores coinciden hoy; **cambiar la política en `sesion.py` no afectaría al chat** | alta |
| **F2** | `COOKIE_CHAT` muerta por consecuencia de F1 | alta |
| **F3** | `_resolver` superada por `_buscar_receta` en la migración a PostgreSQL | alta |
| **F4** | `modo_demo` muerta **y falla hacia el lado permisivo**: devuelve `True` —sin exigencia de token— si no hay tokens configurados. Tarea del paso 8 | alta |
| **F5** | `guardar_nombre` sin uso | alta |
| **F6** | `ejemplo_mcp_langgraph.py` + `consultar_meteosource`: **vestigio del agente de meteorología podado** | alta |
| **F7** | `analisis.md` E4 cita `_resolver()`, que ya no corre. El veredicto ❌ sigue correcto; la cita no | alta |
| — | 4 módulos de `tools/` huérfanos, sin documentación viva de cómo correrlos | media |

> **F6 es la tercera aparición de un resto de los proyectos de origen** después de declarar la
> desvinculación completa (las otras: `tools/monitor_puente.py` y `tests/test_tarea2.py`, las dos
> encontradas **en la VPS** por el aviso del paso 6). El patrón: la desvinculación se verificó
> buscando lo que se sabía que existía, no barriendo el árbol.

**El límite resultó ser un hallazgo: el reporte borró 5 de sus propios hallazgos.** Al correr la
herramienta **después** de escribir el reporte, los 7 `huerfano` pasaron a **0** y dos declaraciones
quedaron sin hallazgo. La causa, verificada: la única mención nueva de esos módulos es el propio
reporte, y **una mención en un documento cuenta como referencia**. Eso contesta el *«no sé»* que esta
auditoría había dejado: los cuatro scripts del paso 2 nunca salieron como huérfanos porque
`docs/adopcion_ingenieria.md` los nombra desde el paso 0 — no era el `__main__`, era la documentación.

> **Lo que hay que recordar:** la cifra de huérfanos se toma de una corrida hecha **antes** de
> documentar. Las 7 del reporte son esa corrida; los 0 de ahora **no** significan que se resolvió. Y
> las dos declaraciones de `graph.py` se borraron porque la herramienta las pedía, pero **su motivo
> quedó como aviso en `referencias_cruzadas.toml`**: si la documentación deja de mencionarlos, el
> hallazgo vuelve **sin declarar**, y es el más peligroso del reporte.

**La comprobación del hook sigue apagada**, y el motivo ya no es la calibración: con 10 hallazgos
nuevos la herramienta sale con 1 y frenaría cada push por algo que nadie decidió. Se enciende cuando
estén resueltos o declarados.

## Secuencia de adopción

- [x] 0. Diagnóstico — *2026-11-29*
- [x] 1. `puntero` — *2026-11-29*
- [x] 2. `higiene` — *2026-11-29*
- [x] 3. `reglas` — *2026-11-29*
- [x] 4. `estructura` — *2026-11-30*
- [x] 5. `readme-proyecto` — *2026-11-29*
- [x] 6. `manuales` — *2026-11-29*
- [x] 7. `auditoria` — *2026-11-30*
- [x] 8. `seguridad` — *2026-11-30*
- [ ] 9. `cierre`
