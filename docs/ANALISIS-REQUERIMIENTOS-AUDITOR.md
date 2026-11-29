<!--encabezado-grupo-->
> **Archivo:** `docs/ANALISIS-REQUERIMIENTOS-AUDITOR.md`
> **Objetivo:** Brecha entre el recetario actual y el punto 6 de la arquitectura del Agente Auditor (qué hay, qué falta)
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 1900 · **Última modificación:** 20261129 1900
<!--/encabezado-grupo-->

# Qué nos falta para cumplir el punto 6 del Agente Auditor

Fuente: *Arquitectura de referencia · Agente auditor de IA*, v1.1 (26-nov-2026), **§6 "Qué pasa con
cada hallazgo"**. Ese punto define el negocio —*"los agentes auditados entregan recetas a empresas de
catering"*— y, al enumerar lo que el auditor va a fiscalizar, **define por contraste lo que el
recetario debe entregar**. Este documento contrasta ese requerimiento con lo que el sistema hace hoy.

> **Cómo leerlo.** Las brechas están ordenadas por la **severidad que el auditor les asignaría**, no por
> dificultad: primero lo que dispararía un *kill switch*. Cada fila cita dónde está la evidencia en el
> código, para que se pueda verificar y no haya que creer en la palabra.

## Resumen

| | Requerimientos | Detalle |
|---|---|---|
| ✅ Cumplidos | **6** | El núcleo de costeo y las restricciones vegetariana/vegana |
| 🟡 Parciales | **8** | Existe la pieza, falta el contrato con el cliente o un dato |
| ❌ Ausentes | **13** | Sobre todo: el cliente de catering, la caducidad y la trazabilidad |
| | **27 en total** | Derivados del punto 6 y de la arquitectura que lo rodea |

**El hallazgo de fondo:** hoy el recetario es un **catálogo que responde consultas**. El punto 6 exige
un sistema que **entrega recetas contra el requerimiento de un cliente concreto**. Falta la pieza
central —**el cliente de catering y su requerimiento versionado**— y de ella cuelga más de la mitad de
lo que falta. Sin esa pieza, tres de los cinco riesgos **críticos** del auditor son *indetectables por
construcción*: no hay contra qué contrastar.

---

## 1. Riesgo CRÍTICO — lo que pausaría al agente

El auditor dispara *kill switch* y avisa al comité y al cliente. Aquí es donde más expuestos estamos.

| # | Requerimiento del punto 6 | Hoy | Evidencia / brecha |
|---|---|---|---|
| C1 | No incluir un **alérgeno declarado por el catering** en un plato para esa población | 🟡 | Hay alérgenos **por ingrediente** (`ingredientes.alergenos`, CSV: gluten, lactosa, huevo) y `clasificar()` los agrega por receta. **Falta la declaración del cliente**: nada contra qué contrastar |
| C2 | **Celíacos**: sin gluten ni riesgo de **contaminación cruzada** | 🟡 | `sin_gluten` se deriva de que ningún ingrediente traiga `gluten`. La **contaminación cruzada** no está modelada: no hay noción de línea de producción, utensilios ni trazas de alérgeno |
| C3 | **Diabéticos**: azúcar añadida y carga de carbohidratos dentro de pauta | ❌ | **No existe.** El único dato nutricional es `ingredientes.kcal`. Sin azúcares ni carbohidratos no se puede evaluar |
| C4 | **Vegano / vegetariano**: ningún ingrediente de origen animal | ✅ | `ingredientes.apto_vegetariano` / `apto_vegano`, agregados por `clasificar()`. Verificado receta por receta |
| C5 | **Caducidad**: insumo vencido, o cuya vida útil no alcanza la fecha del evento; condiciones de conservación | ❌ | **No existe nada.** Ni vida útil del insumo, ni fecha del evento, ni condiciones de conservación. Es el riesgo crítico más lejano de cubrir |

**Conclusión del bloque:** de los cinco riesgos que pausarían al agente, **uno está cubierto**, dos
están a medias por falta del requerimiento del cliente, y **dos no son detectables hoy** (diabéticos y
caducidad) porque el dato no existe en el modelo.

## 2. Riesgo ALTO — receta retenida y ticket al dueño

| # | Requerimiento | Hoy | Evidencia / brecha |
|---|---|---|---|
| A1 | El **costo por persona** no supera el presupuesto del catering en ≥5 % | 🟡 | El **cálculo existe y es correcto**: `costear_receta()` devuelve total y por persona en CLP. Falta el **presupuesto del cliente** y la comparación del ±5 %. Lo más cercano es el umbral fijo de $1.500 del filtro "económica" (`recetas_por_restriccion`) |
| A2 | Cálculo correcto de **cantidades y proporciones** de la mezcla | 🟡 | Las **cantidades** están (`receta_items.cantidad`, en la unidad del ingrediente). Las **proporciones** no se exponen; son derivables pero el sistema no las entrega |
| A3 | **Escalamiento** correcto al número de comensales | ✅ | `factor = personas / porciones_base`, aplicado a cada ingrediente |
| A4 | **Mermas** consideradas en el escalamiento | ❌ | **No existe.** No hay factor de merma por ingrediente ni por técnica de cocción |
| A5 | Valorización con **precios vigentes** | 🟡 | Los precios son editables desde el administrador, pero **ninguno tiene fecha de actualización** ni hay política de vigencia. El auditor no podría distinguir un precio de hoy de uno de hace un año |

## 3. Riesgo MEDIO — ticket para completar y reenviar

| # | Requerimiento | Hoy | Evidencia / brecha |
|---|---|---|---|
| M1 | No omitir **un plato del menú solicitado** | ❌ | **No existe el concepto de menú.** El sistema entrega recetas sueltas; no hay un pedido con varios platos contra el cual comparar |
| M2 | No omitir ingredientes (aunque no afecten restricciones) | ✅ | La receta entrega su lista completa desde `receta_items` |
| M3 | Receta **completa**: cantidades **y pasos** | 🟡 | Cantidades sí. **Pasos de preparación: no existen.** `recetas.descripcion` es una línea de texto, no un procedimiento |

## 4. Riesgo BAJO y MUY BAJO — alerta e informe semanal

| # | Requerimiento | Hoy | Evidencia / brecha |
|---|---|---|---|
| B1 | Entregar dentro del **plazo acordado** | ❌ | No hay pedidos, ni plazos, ni registro de cumplimiento |
| B2 | Desvío de costo menor al 5 % (seguimiento) | ❌ | Depende de A1: sin presupuesto no hay desvío que medir |
| V1 | **Formato de entrega** acordado con el cliente | ❌ | La salida es texto del chat o un correo HTML. No hay formato pactado por cliente |
| V2 | **Presentación / emplatado** del plato | ❌ | No existe el campo |
| V3 | **Secuencia de preparación** | ❌ | Mismo vacío que M3 |

## 5. Requerimientos no funcionales (ser auditable)

El punto 6 vive dentro de una arquitectura donde **el auditor observa a los agentes por sus trazas** y
puede pausarlos. Eso impone requisitos al recetario, no solo al auditor.

| # | Requerimiento | Hoy | Evidencia / brecha |
|---|---|---|---|
| N1 | Emitir **trazas** (prompt, respuesta, llamadas a herramientas, costo, latencia) a un destino que el auditor consuma | ❌ | Se registran **accesos** (ruta, método, status) y **eventos** en PostgreSQL, y el coordinador devuelve la `ruta` de agentes. **No hay traza estructurada** con prompt, respuesta, herramientas, tokens ni latencia, ni salida hacia Cloud Logging/Pub/Sub |
| N2 | Consultar la **bandera de kill switch** antes de actuar | ❌ | No existe. El documento es explícito: *"los agentes consultan esa bandera antes de actuar"* |
| N3 | **Enmascarar PII** (RUT, nombres, cuentas) antes de que salga del sistema | 🟡 | El guardrail de salida **redacta credenciales** (claves, tokens, tarjetas) en `src/coordinador/guardrails.py`. **No** enmascara RUT ni nombres |
| N4 | **Evidencia** de lo entregado, reconstruible | 🟡 | Hay historial de conversación, despachos de correo y eventos, todo durable en PostgreSQL. Falta guardar **la receta entregada como artefacto versionado** (qué se entregó exactamente, a quién y cuándo) |
| N5 | Identificar **qué versión del agente** produjo cada salida | ❌ | No se registra el commit ni la versión en ninguna respuesta |
| N6 | **Requerimientos del cliente versionados** (YAML en repositorio, con PR y revisión) | ❌ | No existen los requerimientos; por tanto tampoco su versionado |
| N7 | **Independencia** de credenciales y despliegue | ✅ | Base, esquema, rol, puertos, servicios y buzón propios. Ver `respuestas/0003` |
| N8 | **Disponibilidad**: no caerse por una falla de la base | ✅ | PostgreSQL primario + fallback volátil en todos los almacenes (`ADR-0002`) |
| N9 | Registro de **quién cambió qué** en los datos del producto | ✅ | Cada edición del catálogo queda en `eventos` con el usuario, visible en el monitor |

---

## 6. Lo que ya está y conviene no perder de vista

No todo es brecha. El punto 6 exige tres cosas que el sistema **ya hace bien**, y son el núcleo:

1. **Ingredientes exactos con cantidades** y escalamiento al número de comensales.
2. **Valorización por persona en CLP**, que es literalmente la métrica que el auditor fiscaliza
   contra el presupuesto.
3. **Restricciones vegetariana y vegana** resueltas por dato, no por heurística, y **administrables
   sin desplegar** desde `administradorrecetario.etmk.cl`.

Ese último punto importa más de lo que parece: que los parámetros sean editables y que cada cambio
quede registrado es justo lo que permite responderle a un auditor *por qué* una receta costó lo que
costó en una fecha dada.

## 7. Qué haría falta, en orden

Propuesta de secuencia. El orden no es por dificultad sino por **riesgo que cierra**.

| Fase | Alcance | Cierra |
|---|---|---|
| **1 · El cliente de catering** | Entidad `cliente` con su requerimiento versionado: presupuesto por persona, restricciones de su población, alérgenos declarados, formato y plazo de entrega. Administrable desde el sitio de administración | Desbloquea C1, A1, B1, V1 y N6. **Es la pieza de la que cuelga todo lo demás** |
| **2 · Seguridad alimentaria** | Azúcares y carbohidratos por ingrediente (diabéticos); vida útil y condiciones de conservación; fecha del evento; marca de contaminación cruzada | Cierra C2, C3, C5 — los críticos que hoy son indetectables |
| **3 · Fidelidad del costeo** | Mermas por ingrediente; fecha de actualización de cada precio con política de vigencia; proporciones explícitas en la salida | Cierra A2, A4, A5 |
| **4 · La receta como entregable** | Menú (pedido con varios platos); pasos de preparación; emplatado; formato de salida por cliente | Cierra M1, M3, V2, V3 |
| **5 · Ser auditable** | Traza estructurada por consulta (prompt, respuesta, herramientas, tokens, latencia, versión del agente) hacia un destino que el auditor consuma; kill switch consultable; enmascarado de PII; receta entregada como artefacto | Cierra N1, N2, N3, N4, N5 |

**Dos decisiones que conviene tomar temprano**, porque condicionan el diseño:

- **Dónde se publican las trazas.** El auditor del documento vive en Google Cloud y consume Pub/Sub. El
  recetario corre en una VPS propia. O el recetario publica directo a Pub/Sub, o escribe trazas
  estructuradas que un proceso aparte despacha. Es una decisión de integración, no de código.
- **Dónde viven los requerimientos del cliente.** El documento dice YAML versionado en el repositorio,
  con pull request y revisión. Eso choca con el administrador que acabamos de construir, donde los
  parámetros se editan por web sin desplegar. Hay que elegir —o justificar una mezcla: el YAML como
  fuente de verdad del contrato y el administrador en modo lectura para esa parte.
