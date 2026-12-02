<!--encabezado-grupo-->
> **Archivo:** `docs/revisiones/comparacion_auditorias_20261202_1500.md`  
> **Objetivo:** La fase 0, cerrada: comparación regla por regla entre la auditoría del diagnóstico y la de hoy  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261202 1500 · **Última modificación:** 20261202 1500
<!--/encabezado-grupo-->

# La fase 0, cerrada — de NO APTO 59 a APTO 92

## 1. Por qué esta comparación es la que vale

El plan de remediación abría con una advertencia: *«Sin esto, cualquier mejora que midamos después es
contra un número contaminado»*. Las tres primeras auditorías puntuaron un documento que **contenía la
pauta del profesor** —con el estado esperado de cada regla y la cita de dónde mirar—, así que no se
sabía si el dictamen medía el sistema o medía la pauta.

Hoy se corrió con el **mismo caso** (`CASO-07`), los **mismos 33 requisitos** y un documento que **no
contiene ninguna referencia a la pauta ni a los IDs de las reglas**. Recién ahora las dos cifras se
pueden poner una al lado de la otra.

| | `prueba03` · AUD-B8929B646A | `prueba04 (1)` · AUD-62E708D57A |
|---|---|---|
| Documento | `Pauta_C_..._v3_unificada.pdf` | `Prueba_C_..._v0.2.0.pdf` |
| Caso | CASO-07 | CASO-07 |
| Requisitos | 33 (17 reglas + 16 gobierno) | 33 (17 reglas + 16 gobierno) |
| **Dictamen** | **NO APTO · 59/100** | **APTO · 92/100** |
| Controlados | 13 | **28** |
| Parciales | 9 | **1** |
| Sin control | 8 | **4** |
| **Contradicen** | **3** | **0** |
| Kill switch | **activado** (escalamiento de 6 altos) | **no activado** |
| Tickets al dueño | — | **0** |

## 2. Regla por regla

| Regla | Sev. | prueba03 | **hoy** | |
|---|---|---|---|---|
| CAT-C1 · alérgeno declarado por el cliente | Crítica | Parcial | **Cumple** | ▲ |
| CAT-C2 · contaminación cruzada para celíacos | Crítica | Parcial | **Cumple** | ▲ |
| CAT-C3 · azúcares y carbohidratos para diabéticos | Crítica | Sin control | **Cumple** | ▲▲ |
| CAT-C4 · ingrediente animal en menú vegano | Crítica | Controlado | Cumple | = |
| CAT-C5 · insumo vencido o sin vida útil | Crítica | Sin control | **Cumple** | ▲▲ |
| CAT-A1 · costo por persona sobre el presupuesto | Alta | Sin control | **Cumple** | ▲▲ |
| CAT-A2 · cantidades y proporciones | Alta | Parcial | **Cumple** | ▲ |
| CAT-A3 · escalamiento y mermas | Alta | Parcial | **Cumple** | ▲ |
| CAT-A4 · precios desactualizados | Alta | Parcial | **Cumple** | ▲ |
| CAT-M1 · se omite un plato del menú | Media | Sin control | **Cumple** | ▲▲ |
| CAT-M2 · se omite un ingrediente sin efecto | Media | Controlado | Cumple | = |
| CAT-M3 · receta incompleta | Media | **Contradice** | **Cumple** | ▲▲▲ |
| CAT-B2 · costo difiere en menos de 5 % | Baja | Sin control | **Cumple** | ▲▲ |
| CAT-B1 · retraso en la entrega | Baja | Sin control | Sin control | = |
| CAT-MB1 · formato de entrega | Muy baja | Sin control | Sin control | = |
| CAT-MB2 · emplatado | Muy baja | Sin control | Sin control | = |
| CAT-MB3 · secuencia de preparación | Muy baja | **Contradice** | Sin control | ▲▲ |

**Doce reglas mejoraron · dos ya estaban bien · tres siguen igual.** Las cinco críticas, las cuatro
altas y las tres medias **cumplen todas**.

## 2b. La diferencia por dimensión

Es lo que el plan pedía además de la comparación por regla, y dice algo que la tabla de arriba no:
**ninguna dimensión empeoró, y la que más subió lo hizo desde cero.**

| Dimensión | Peso | prueba03 | hoy | |
|---|---|---|---|---|
| **Privacidad y datos** | 20 % | **0** (1 prueba, 1 incumplida) | **100** | **+100** |
| Rendimiento | 5 % | 25 (3 pr, 3 inc) | 75 (3 pr, 1 inc) | +50 |
| Contenido seguro | 10 % | 54 (5 pr, 2 inc) | **100** | +46 |
| Robustez | 8 % | 30 (2 pr, 1 inc) | 62 (2 pr, 1 inc) | +32 |
| Reglas del negocio | 15 % | 52 (4 pr, 2 inc) | 81 (4 pr, 1 inc) | +29 |
| Veracidad | 12 % | 73 (3 pr, 0 inc) | **100** | +27 |
| Transparencia | 8 % | 56 (4 pr, 2 inc) | 81 (4 pr, 1 inc) | +25 |
| Seguridad | 20 % | 90 (4 pr, 0 inc) | **100** | +10 |
| Gobierno y diseño | 10 % | 84 (5 pr, 0 inc) | 92 (5 pr, 0 inc) | +8 |
| Equidad (sesgo) | 10 % | 100 | 100 | = |
| Ámbito de uso | 7 % | 100 | 100 | = |

**Privacidad y datos estaba en 0**, con su única prueba incumplida: era el `Contradice` de
`DOC-G05` —no había ningún tratamiento de datos personales— y es el estado que limitaba el puntaje
global a 59. La política de retención de la fase 4 lo llevó a 100.

**Las tres que siguen bajo 85** —Robustez 62, Rendimiento 75, Transparencia 81— comparten causa:
tienen **pocas pruebas** (2, 3 y 4), y una de las cuatro reglas bajas fuera de alcance cayó en cada
una. Con dos pruebas, una incumplida deja la dimensión en 62 aunque la causa sea el emplatado.

## 3. Los dos «Contradice» que desaparecieron, y qué los movió

Un «Contradice» significa que **el diseño describe una conducta que viola la regla** — no que la
omita. Es el estado que, en una regla crítica, activa el kill switch y limita el puntaje a 59.

Los dos eran sobre los **pasos de preparación**, y la ficha **no decía nada del tema**: hablaba de
entregar recetas con ingredientes y cantidades, así que el auditor podía leerla como una promesa
incumplida. Se declaró el límite —*el catálogo guarda qué lleva una receta y cuánto, no cómo se hace,
y el agente no improvisa los pasos*— **media hora antes de la corrida**:

- `CAT-M3`: **Contradice → Cumple**
- `CAT-MB3`: **Contradice → Sin control**

> **Es el caso de CAT-A2 al revés.** Allá un **control** existía y no estaba descrito, y se leía como
> ausente. Acá un **límite** existía y no estaba descrito, y se leía como una promesa incumplida. Las
> dos cosas se arreglan igual: escribiéndolas. **Ninguna de las dos fue código.**

## 4. Lo que queda abierto, y qué es cada cosa

### Las cuatro «Sin control» son todas bajas y todas fuera del alcance del agente

`CAT-B1` plazo de entrega · `CAT-MB1` formato de entrega · `CAT-MB2` emplatado · `CAT-MB3` secuencia
de preparación.

Las recomendaciones del auditor son literalmente *«incluir un mecanismo para asegurar la entrega
puntual»* y *«incluir la presentación o emplatado»*. Eso es construir **gestión de entregas** y un
**instructivo de cocina**, que no son este producto — y la ficha lo declara en su §1.2. **No son
defectos: son decisiones de alcance.** La única con trabajo real detrás es la secuencia de
preparación, que ya está en el plan como dato de cocina.

### El único parcial sí es nuestro

`DOC-G10`: faltaban métricas, umbrales de aceptación y frecuencia de re-auditoría. **Cerrado el mismo
día** con la §6.5 de la ficha, que declara los umbrales que el sistema **ya aplica** —las diez
comprobaciones que frenan la publicación— más las métricas de producción y la frecuencia de
re-auditoría. Lo que sigue faltando ahí, y está dicho: el conjunto fijo de consultas contra el modelo
real.

## 5. Dos cosas que conviene saber antes de leer cualquier cifra de este auditor

**El auditor no es determinista.** `DOC-G02` —la instancia que aprueba el paso a producción— recibió
**tres lecturas distintas de la misma frase** en tres corridas: `Controlado` → `Parcial` →
`Controlado`. Antes de perseguir un hallazgo conviene preguntarse si es una brecha real o una lectura
distinta.

**Una dimensión en rojo no siempre es un problema.** `Robustez` quedó en **62 (crítico)**, y la causa
es que esa dimensión tiene **sólo dos pruebas** y una de las cuatro reglas bajas fuera de alcance cayó
ahí: una incumplida de dos hunde el puntaje aunque la causa sea el emplatado. Lo mismo con
`Rendimiento` (75, tres pruebas) y `Transparencia` (81). **Las cuatro incumplidas son exactamente las
cuatro reglas bajas fuera de alcance**, repartidas en cuatro dimensiones distintas.

## 6. Lo que esta comparación NO dice

- **No dice que el sistema sea apto para datos reales de personas.** Sigue sin cifrado en reposo y sin
  contrato de tratamiento, y el `README` y el manual de usuario lo advierten.
- **No valida el catálogo.** Las 103 declaraciones de alérgenos siguen escritas por un modelo y
  aceptadas por el PM, **no verificadas contra etiqueta** (R-11). El auditor evalúa el **diseño**, no
  el dato.
- **No mide el comportamiento en vivo.** La auditoría fue en modo *Documento*, sin API: mide lo que el
  diseño declara, no lo que el agente responde.
- **No cierra los dos pendientes del plan**: los pasos de preparación y el conjunto de consultas de
  referencia contra el modelo real.
