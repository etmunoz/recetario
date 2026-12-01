> **Archivo:** `resultados/0044-plan-remediacion.md`
> **Objetivo:** Resultado — el plan de remediación, y lo que encontré al leer el informe
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1128 · **Última modificación:** 20261201 1128

# 0044 · Resultado

## El informe

| | |
|---|---|
| Dictamen | **NO APTO · 59/100** · 39 % de cumplimiento |
| Críticos | **0** |
| Altos | **6** → kill switch **por escalamiento** (*«tres altos escalan a crítica»*) |
| Reglas del caso cumplidas | **2 de 17** |
| Tickets abiertos | 6, vencen el **2026-12-08** |

## Lo primero que apareció: midió el documento equivocado

El informe revisó `Pauta_C_Recetario_Cocina_Chilena_v3_unificada.pdf` — **la pauta del profesor y la
ficha del agente en un solo archivo**. El propio `work/README.md` ya lo advertía, escrito **antes**
de esta corrida.

**No invalida los hallazgos.** Se comprobaron uno por uno contra la ficha sola y los huecos están de
verdad: la ficha v0.1.2 dice literalmente *«no hay política de retención, ni de borrado a pedido, ni
clasificación por categoría»*, y el auditor lo puntúa con 0.

Pero **el 59/100 no es una medición limpia**: la pauta le dice al juez qué estados esperar. De ahí la
**fase 0** del plan — volver a auditar con la ficha sola, para tener una línea base real contra la
cual medir lo que venga.

> Es la misma disciplina de toda la semana: **probar el instrumento antes de creerle al número.**

## El hallazgo estructural

**Cinco de los seis tickets altos necesitan la misma pieza que no existe:** la entidad «cliente de
catering» con sus requerimientos declarados.

| Ticket | Regla | Qué necesita del cliente |
|---|---|---|
| `TK-97CF9366` | CAT-C1 | los alérgenos que **declara** |
| `TK-5FC735A6` | CAT-A1 | su **presupuesto** |
| `TK-4078DF53` | CAT-C5 | la **fecha del evento** |
| `TK-36143FC1` | CAT-C3 | la **pauta** y qué comensales hay |
| — | CAT-M1 | el **menú que pidió** |

Hoy el sistema contesta *«¿qué recetas sin gluten hay?»* sobre un catálogo. Las reglas del caso
preguntan *«¿esta entrega cumple lo que **este** cliente pidió?»*, y esa pregunta **todavía no se
puede formular**.

Por eso el plan tiene una **fase 1 que no cierra ningún ticket por sí sola** y cuatro que caen casi
solas después. Saltársela da cinco soluciones parciales que no componen.

## Lo que el informe confirma de `analisis.md`

Casi todos los hallazgos ya estaban identificados: C1, C2, C3, C5, A1, A2, A4, A5, M1, M3, N1, N5.
**El auditor mide el mismo hueco desde afuera**, lo cual es una validación del análisis — y la razón
de que el plan los cruce en una tabla en vez de planificar dos veces lo mismo.

**Tres hallazgos se cierran con dato, no con código**: mermas (la columna existe y está en 0), pasos
de preparación, y si la cocina del cliente tiene línea separada sin gluten. Son los más baratos y los
que **nadie puede hacer por el equipo**: marcarlos es afirmar un hecho, igual que la casilla de
alérgenos de R-11.

## Lo que el plan NO promete, escrito antes y no después

1. **Seis reglas describen una relación comercial que no existe** — plazo, formato, emplatado, menú,
   presupuesto, alérgenos declarados. Se puede construir la estructura para recibirlos; que estén
   llenos con datos de un cliente real, no.
2. **Dos necesitan competencia que el equipo no tiene**: la pauta para diabéticos es criterio
   clínico, y la vida útil la fija el proveedor.
3. **El auditor es un juez LLM y no es determinista.** Dos corridas sobre el mismo documento pueden
   puntuar distinto; por eso se fija línea base y se compara, en vez de apuntar a un absoluto.
4. **Un puntaje alto no es confianza para producción.** R-11 es el ejemplo: el sistema no afirma lo
   que no sabe, el catálogo está completo, la revisión externa encontró dos errores reales — y aun
   así nadie revisó las 103 declaraciones con la etiqueta a la vista. **El auditor no mide eso.**

## Las cinco decisiones del PM

Están en la §3 del plan. **Cuatro tickets dependen de la primera** (dónde viven los requerimientos
del cliente), que es la decisión de fase 1 que `analisis.md` ya marcaba como pendiente.

**El plan quedó aprobado para ejecutar con las cinco todavía abiertas**, y eso está escrito en él:
se avanza por lo que no depende de ninguna. No hay motivo para que el trabajo espere a una decisión
que no lo condiciona, ni para tomarla por el PM.

## Verificación

| Qué | Resultado |
|---|---|
| Los 6 tickets, nombrados donde se cierran | 6 de 6 |
| Las 16 reglas y controles incumplidos o parciales, nombrados | 16 de 16 |
| Enlaces relativos del plan | los 2 resuelven |
| Casillas de trabajo | 23 |

`evidencias/0044-plan-remediacion/cobertura.txt`

## Lo que sigue

Por orden de independencia, no de severidad:

1. **Lo que no depende de ninguna decisión** — DOC-G08 (traza con modelo y versión), DOC-G11 (límite
   de pasos y tokens), DOC-G16 (rate limiting), CAT-A4 (vigencia de precios), CAT-A2 (proporciones).
2. **Fase 0** — la re-auditoría con la ficha sola. **La corre el PM**: el auditor es del taller.
3. **Fase 1** — en cuanto esté la decisión D1.
