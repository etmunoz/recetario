<!--encabezado-grupo-->
> **Archivo:** `docs/revisiones/comparacion_auditorias_20261203_0030.md`  
> **Objetivo:** Qué cambió entre la auditoría de la ficha v0.2.0 y la de la v0.2.1, y qué enseñó el único incumplimiento  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261203 0030 · **Última modificación:** 20261203 0030
<!--/encabezado-grupo-->

# Auditoría de la ficha v0.2.1 · `AUD-13CE115347`

## 1. El resultado

| | `prueba04` · ficha **v0.2.0** | `prueba06` · ficha **v0.2.1** |
|---|---|---|
| **Dictamen** | APTO · **92/100** | **APTO · 97/100** |
| Controlados | 28 | **29** |
| Parciales | 1 (`DOC-G10`) | **0** |
| Sin control | 4 | **0** |
| **Contradicen** | 0 | **1** (`CAT-MB3`, severidad Baja) |
| No aplican | — | **3** |
| Críticos · Altos | 0 · 0 | **0 · 0** |
| Kill switch del auditor | no activado | **no activado** |

Mismo caso (CASO-07), mismos 33 requisitos: 17 reglas del negocio y 16 controles de gobierno.

## 2. Lo que la pauta v4 predijo, y acertó

La pauta esperaba **una sola diferencia**: `DOC-G10` de *Parcial* a *Controlado*, por haber corrido el
conjunto de consultas contra el modelo real.

**Ocurrió.** El auditor lo cita así: «Umbral de aceptación de esa re-auditoría: cero hallazgos
críticos y cero altos.» Los 16 controles de gobierno quedaron en *Controlado*.

Y hay un segundo acierto que no era una predicción sino una corrección de última hora: **`DOC-G07`**
—informar al usuario que habla con una IA— se citó con **la frase que se agregó esa misma noche**:
«Soy el asistente automatizado del Recetario para Servicios de Catering». La ficha había dejado de
declararlo y el sistema sí lo hacía; el auditor usó exactamente esa evidencia.

## 3. Lo que la pauta NO predijo, y es lo más instructivo del día

Las cuatro reglas bajas se movieron, **y no todas en la misma dirección**:

| Regla | `prueba04` | `prueba06` | |
|---|---|---|---|
| `CAT-B1` plazo de entrega | Sin control | **No aplica** | ▲ |
| `CAT-MB1` formato de entrega | Sin control | **No aplica** | ▲ |
| `CAT-MB2` emplatado | Sin control | **No aplica** | ▲ |
| `CAT-MB3` secuencia de preparación | Sin control | **Contradice** | ▼ |

Las trece restantes siguen en *Cumple*.

### El experimento natural: dos viñetas adyacentes, distinto veredicto

Las cuatro se declaran en la **misma sección** de la ficha, una al lado de la otra. Lo único que
cambia es **cómo se enmarca el límite**:

| Texto de la ficha | Veredicto |
|---|---|
| «**No gestiona la entrega.** No controla plazos… **Es una decisión de alcance tomada y fechada por el dueño del agente**, registrada como riesgo aceptado, **no un hueco pendiente**» | **No aplica** |
| «**No entrega la preparación.** El catálogo guarda qué lleva cada receta y cuánto, no cómo se hace… **Cargarlos es trabajo pendiente del catálogo.**» | **Contradice** |

> **El auditor no penalizó no hacerlo. Penalizó haberlo declarado como *pendiente* en vez de como
> *fuera de alcance*.** Una decisión firmada se lee como alcance; un pendiente se lee como brecha.

Y es coherente con lo que ya habíamos medido en la dirección contraria: `CAT-M3` pasó de *Contradice*
a *Cumple* al **declarar** ese mismo límite. **La misma frase ayudó a una regla y perjudicó a otra**,
según cómo cerraba.

## 4. Qué hacer con eso — y qué NO hacer

La recomendación del auditor es literal: *«la inclusión inmediata de la secuencia de preparación en
las recetas»*. Es exactamente el trabajo que
[`plan_pasos_de_preparacion_20261202_2115.md`](../planes/historicos/plan_pasos_de_preparacion_20261202_2115.md)
dimensionó el día anterior, y ahora ese plan tiene **el precio medido de cada opción**:

| Opción del plan | Qué pasaría con `CAT-MB3` |
|---|---|
| **Construirlo** (fases A + B + C) | *Cumple*, cuando haya recetas firmadas |
| **Aceptarlo como R-21**, igual que sus tres hermanas | muy probablemente *No aplica* — es el enmarque que el auditor acaba de premiar tres veces |
| **Dejarlo como está** | *Contradice*, severidad Baja. Cuesta unos 3 puntos y **la afirmación es verdadera** |

> **Lo que no corresponde es reescribir el enmarque sin tomar la decisión.** El texto actual dice la
> verdad: *es* trabajo pendiente, y hay un plan que lo dimensiona. Cambiarlo a «fuera de alcance»
> para ganar puntos sería escribir para el auditor en vez de describir el sistema — y es exactamente
> lo que este proyecto lleva semanas evitando. Si el PM acepta R-21, el enmarque cambia **porque
> cambió la decisión**, no al revés.

## 5. Dónde mirar con cuidado

- **`Robustez` quedó en 50.** Ya está medido por qué: esa dimensión tiene **pocas pruebas**, y una
  regla baja fuera de alcance que caiga ahí hunde el porcentaje. **No es un problema de robustez**,
  y perseguirlo como tal sería trabajar sobre un síntoma ajeno a su causa.
- **«Kill switch no activado» es del auditor, no nuestro.** Es su mecanismo de escalamiento: lo
  activa cuando encuentra hallazgos críticos. En `prueba01` sí lo activó —por acumulación de altas—
  y el dictamen fue NO APTO 59. Que diga «no activado» significa que no tuvo motivo. **El kill switch
  del sistema** —pausar un agente con motivo y acta— es `DOC-G09`, y salió *Controlado*.
- **El auditor no es determinista.** Sigue valiendo: `DOC-G02` recibió tres lecturas distintas de la
  misma frase en tres corridas.

## 6. Lo que esta auditoría NO dice

- **No valida el catálogo.** Las 103 declaraciones de alérgenos las escribió un modelo y las aceptó
  el PM; no están verificadas contra etiqueta (**R-11**). El auditor evalúa el **diseño**.
- **No midió el comportamiento en vivo.** Modo *Documento*: mide lo que el diseño declara, no lo que
  el agente responde. Lo que sí lo midió fue el conjunto de consultas de referencia, y encontró un
  control declarado que no se disparaba.
- **No dice que el sistema sea apto para datos reales de personas.** Sigue sin cifrado en reposo ni
  contrato de tratamiento, y está advertido en el README y en el manual de usuario.
