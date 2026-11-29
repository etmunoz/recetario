<!--encabezado-grupo-->
> **Archivo:** `resultados/0004-analisis-punto-6.md`
> **Objetivo:** Registro 0004 — reporte del análisis de brecha contra el punto 6 del Agente Auditor
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2000 · **Última modificación:** 20261129 2000
<!--/encabezado-grupo-->

# Registro 0004 · Análisis de brecha contra el punto 6

Prompt: [`prompts_ejecutados/0004`](../prompts_ejecutados/0004-analisis-punto-6.md) ·
Entregable: [`analisis.md`](../analisis.md) ·
Evidencias: [`evidencias/0004-analisis/`](../evidencias/0004-analisis/)

## 1. Qué se hizo

Se extrajo el punto 6 del PDF (páginas 7-8), se derivaron **39 requerimientos** —funcionales y no
funcionales— y se contrastó cada uno contra el código, citando dónde está la evidencia. El resultado:

| | Cantidad |
|---|---|
| ✅ Cumplidos | 6 |
| 🟡 Parciales | 8 |
| ❌ Ausentes | 25 |

El documento se organiza por la **severidad que el auditor asignaría**, no por dificultad: primero lo
que dispararía un kill switch.

## 2. Los dos hallazgos de fondo

**La brecha no es solo de datos, es de modelo.** Faltan dos piezas de las que cuelga casi todo lo
demás: el **cliente de catering con su requerimiento versionado** (sin él, tres de los cinco riesgos
críticos son indetectables porque no hay contra qué contrastar) y el **objeto «entrega»** —receta
concreta, versionada, para un cliente, con estado— sin el cual el flujo de la Figura 4 no tiene dónde
aplicarse: no se puede retener ni bloquear algo que nunca se entregó formalmente.

**Bajo «prevalece la salud», hoy toda receta sería un hallazgo crítico.** Ese criterio dice que omitir
un alérgeno, una restricción dietaria o un dato de caducidad escala a Crítico. Medido sobre el catálogo
real: 30 de 37 ingredientes tienen el campo de alérgenos **vacío** —y el modelo no distingue «no tiene»
de «no sabemos»—, la caducidad falta en el **100 %** y los azúcares también. No por entregar algo
peligroso, sino **por no poder demostrar que no lo es**. Eso movió la fase de seguridad alimentaria de
segunda prioridad a **condición de entrada**.

## 3. Verificación del propio análisis

Para no marcar como ausente algo que existiera con otro nombre, cada concepto del punto 6 se buscó en
el código y **cada coincidencia se revisó a mano**. Seis resultaron falsos positivos y se descartaron:
`merma` era «Mermaid», `caducidad` era la de la sesión de login, `secuencia` venía de secuencias de ADN
en una tool heredada, `plazo` de «corto/largo plazo», `traza` de «sin exponer trazas», y `presupuesto`
solo existía como palabra clave del filtro «económica» con un umbral fijo de $1.500.

## 4. Lo que se corrigió durante el trabajo

El primer borrador tenía dos omisiones que el usuario detectó:

1. **La Figura 4** se había usado solo para ordenar por severidad, sin ver que su flujo impone
   requisitos propios al agente auditado (artefacto identificable, estado de entrega, identidad en la
   traza, dueño, versionado para el reproceso). Se agregaron siete requerimientos (D1-D7).
2. **Los criterios de clasificación** no estaban recogidos. Se agregaron cinco (E1-E5), incluidos los
   dos que cambiaron el diagnóstico: «prevalece la salud» e «ingredientes compuestos».

## 5. Hoja de ruta propuesta

Ordenada por riesgo que cierra, no por esfuerzo:

| Fase | Alcance | Cierra |
|---|---|---|
| 1 · El cliente de catering | Requerimiento versionado: presupuesto, restricciones, alérgenos, formato y plazo | C1, A1, B1, V1, N6 |
| 2 · Seguridad alimentaria *(condición de entrada)* | Azúcares, caducidad, contaminación cruzada, compuestos, «sin dato» ≠ «sin alérgenos» | C2, C3, C5, E1-E4 |
| 3 · Fidelidad del costeo | Mermas, vigencia de precios, proporciones explícitas | A2, A4, A5 |
| 4 · La receta como entregable | Objeto `entrega` con estado y versión; menú, pasos, emplatado | M1, M3, V2, V3, D1, D2, D6, D7 |
| 5 · Ser auditable | Trazas con identidad e id único, kill switch, PII, etapa del agente | N1-N5, D3, D4, D5, E5 |

## 6. Decisiones pendientes

Dos, señaladas en el análisis y **postergadas por el usuario** («esto lo vemos después»):

1. **Dónde se publican las trazas.** El auditor vive en Google Cloud y consume Pub/Sub; el recetario
   corre en una VPS propia.
2. **Dónde viven los requerimientos del cliente.** El documento pide YAML versionado con pull request,
   lo que choca con el administrador web donde los parámetros se editan sin desplegar.

## 7. Estado

Análisis entregado y aprobado. **No se modificó código**: este registro es solo de análisis. El
siguiente paso acordado es el proceso de adopción del manual de ingeniería, considerando este análisis.
