> **Archivo:** `resultados/0061-fase0-cerrada.md`
> **Objetivo:** DOC-G10 cerrado y la fase 0 registrada, con la comparación regla por regla
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1515 · **Última modificación:** 20261202 1515

# 0061 · Resultado · La fase 0, cerrada

## 1 · La medición que el plan pedía desde el principio

El plan abría con: *«Sin esto, cualquier mejora que midamos después es contra un número
contaminado»*. Hoy dejó de serlo.

| | `prueba03` · AUD-B8929B646A | `AUD-62E708D57A` |
|---|---|---|
| Documento | la **pauta** (trae las respuestas adentro) | la **ficha** v0.2.0 |
| Dictamen | **NO APTO · 59/100** | **APTO · 92/100** |
| Controlados · Parciales · Sin control | 13 · 9 · 8 | **28 · 1 · 4** |
| **Contradicen** | **3** | **0** |
| Kill switch | **activado** | no activado |

**Doce reglas mejoraron, cinco siguen igual.** Las cinco críticas, las cuatro altas y las tres medias
**cumplen todas**. El detalle regla por regla está en
[`docs/revisiones/comparacion_auditorias_20261202_1500.md`](../docs/revisiones/comparacion_auditorias_20261202_1500.md).

### Lo que movió los dos «Contradice», y no fue código

`CAT-M3` pasó de **Contradice a Cumple** y `CAT-MB3` de **Contradice a Sin control**. Los dos eran
sobre los pasos de preparación, y lo único que cambió fue **declarar el límite en la ficha, media hora
antes de la corrida**: *el catálogo guarda qué lleva una receta y cuánto, no cómo se hace, y el agente
no improvisa los pasos*.

> **Es el caso de CAT-A2 al revés, y juntos son la lección del día.** Un **control** que existe y no
> está descrito se lee como **ausente**. Un **límite** que existe y no está descrito se lee como una
> **promesa incumplida**. Las dos cosas se arreglan escribiéndolas, y ninguna de las dos fue código.

## 2 · DOC-G10, cerrado

Era el único parcial del informe y el único que nos correspondía: faltaban **métricas, umbrales de
aceptación y frecuencia de re-auditoría**.

La nueva **§6.5** de la ficha los declara, y la decisión de diseño es que **no son metas
aspiracionales: son los umbrales que el sistema ya aplica**, y diez comprobaciones automáticas los
hacen cumplir frenando la publicación de código.

| | Qué se declara |
|---|---|
| **Antes de publicar** | Suite 100 % en verde · cero secretos (también dentro de PDF) · cero cifras de la documentación discrepantes de su comando · inventario de herramientas coincidente en las dos direcciones · recuento de riesgos coincidente · bitácora de tres patas completa. **Cada una bloqueante** |
| **En producción** | Latencia (3,2 s en marcha, 6,9 s tras un reinicio; atención sobre 10 s) · consultas con error · consultas frenadas por límite · decisiones **sin dato** contadas aparte · estado de la clave del modelo |
| **Re-auditoría** | Ante cambio de prompt, herramientas, modelo o tratamiento de datos · al cerrar cada fase del plan · piso de una vez por período académico. **Umbral: cero críticas y cero altas** |
| **Lo que falta** | El conjunto fijo de consultas contra el modelo real, **con su costo dicho**: son llamadas que se pagan y no son deterministas, así que verifican el **hecho** y no el texto |

*Al escribirla afirmé «diez comprobaciones» con una tabla de seis filas. Lo corregí antes de
exportar: una cifra que no calza con lo que enumera es exactamente el defecto que este proyecto
persigue, y lo acababa de cometer en el documento que lo declara.*

## 3 · La trazabilidad de los informes, que estaba rota

**Las dos auditorías de hoy se llaman igual** —`Informe_Auditoria_g1_prueba04`— porque el nombre del
agente en la plataforma no cambió entre corridas; el `(1)` es el sufijo del navegador. Son auditorías
**distintas**: una con caso GENERAL y otra con CASO-07.

El `work/README.md` ahora las distingue por su **ID de auditoría** y su **caso**, con la advertencia
de por qué se llaman igual. Y deja escrito el mecanismo que descubrimos: **el caso lo elige un
selector de la plataforma, no el documento**; las corridas 01 a 03 obtuvieron CASO-07 porque el
archivo subido **era la pauta**, que lo declara adentro. Esa fue la contaminación.

## 4 · Dos advertencias que quedaron escritas, y valen para la próxima

- **El auditor no es determinista.** `DOC-G02` recibió **tres lecturas distintas de la misma frase**
  en tres corridas: `Controlado` → `Parcial` → `Controlado`. Antes de perseguir un hallazgo hay que
  preguntarse si es una brecha o una lectura.
- **Una dimensión en rojo no siempre es un problema.** `Robustez` quedó en **62 (crítico)** porque
  tiene **sólo dos pruebas** y una de las cuatro reglas bajas fuera de alcance cayó ahí. Las cuatro
  incumplidas son exactamente esas cuatro reglas, repartidas en cuatro dimensiones.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **423 pasan, 10 se saltan** |
| La comparación regla por regla | extraer los dos PDF y contrastar estado por estado | **12 mejoraron · 5 igual** |
| La ficha sigue sin IDs de reglas | contarlos tras agregar la §6.5 | **0** |
| Sin afirmaciones absolutas | buscar «garantiza», «es seguro», «sin riesgo» | **ninguna** |
| Las cifras de la ficha | el verificador, que la incluye | 13 de 13 coinciden |
| «Diez comprobaciones» es cierto | contarlas en `.githooks/comprobaciones` | 10 |
| El PDF regenerado | extraer su texto | la §6.5 está |

Evidencias en `evidencias/0061-fase0-cerrada/`, con una copia del informe nombrada por su ID de
auditoría.

## Lo que esto NO hizo

- **No decidió el alcance de las cuatro reglas bajas** (plazo de entrega, formato, emplatado y
  secuencia de preparación). Es la decisión 2 que el PM dejó pendiente: o se aceptan como límite con
  nombre y fecha en el registro de riesgos, o se construyen — y construirlas es otro producto.
- **No construyó el conjunto de consultas contra el modelo real.** Sigue declarado con su costo.
- **No cambió nada del sistema.** Todo lo de este registro es documentación: la §6.5 describe
  umbrales que ya se aplicaban y que nadie había escrito.
- **No valida el catálogo.** Las 103 declaraciones de alérgenos siguen aceptadas y no verificadas
  contra etiqueta (R-11). El auditor evalúa el diseño, no el dato.
