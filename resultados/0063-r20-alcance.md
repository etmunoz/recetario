> **Archivo:** `resultados/0063-r20-alcance.md`
> **Objetivo:** R-20 aceptado, y por qué la cuarta regla queda fuera de esa aceptación
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1605 · **Última modificación:** 20261202 1605

# 0063 · Resultado · R-20, y la que no se acepta

## 1 · Las cuatro no son iguales

Al escribir la decisión apareció que **tres son alcance y una es trabajo pendiente**:

| Regla | Qué pide | Decisión |
|---|---|---|
| `CAT-B1` | Que la receta no se entregue con retraso | **Aceptada** — el agente no entrega nada: responde una consulta |
| `CAT-MB1` | Que el formato de entrega sea el acordado | **Aceptada** — el entregable al cliente final es del catering |
| `CAT-MB2` | Que se entregue el emplatado | **Aceptada** — el emplatado es trabajo de cocina |
| `CAT-MB3` | Que se informe la secuencia de preparación | **NO aceptada** — tiene trabajo planificado |

**`CAT-MB3` queda fuera de la aceptación**, y está escrito tanto en el riesgo como en la casilla del
plan. Hay trabajo comprometido para ella —los pasos de preparación en el catálogo, junto con
`CAT-M3`— y es **dato de cocina pendiente, no un límite permanente**.

> *Aceptarla habría cancelado en silencio algo que el plan promete.* Un riesgo aceptado cierra una
> discusión; meter ahí adentro trabajo vivo lo borra sin que nadie lo decida.

## 2 · R-20, con su consecuencia escrita

**Aceptado por Ezequiel Muñoz (PM), 2026-12-02.** Impacto bajo.

Y lleva escrita la consecuencia, para que nadie la persiga después: **las tres reglas aceptadas
arrastran tres dimensiones del tablero** porque tienen pocas pruebas.

| Dimensión | Pruebas | Incumplidas | Puntaje |
|---|---|---|---|
| Robustez | 2 | 1 | **62 (rojo)** |
| Rendimiento | 3 | 1 | 75 |
| Transparencia | 4 | 1 | 81 |

**«Robustez en rojo» no es un problema de robustez: la causa es el emplatado.** Dejarlo escrito es
la mitad del valor de aceptar un riesgo — la otra mitad es que alguien, dentro de seis meses, no
gaste una semana persiguiendo una etiqueta.

**La alternativa, y por qué no se toma:** las recomendaciones del auditor son *«incluir un mecanismo
para asegurar la entrega puntual»* y *«incluir la presentación o emplatado en las recetas»*. Eso es
construir gestión de entregas y un instructivo de cocina — **otro producto**.

## 3 · Dónde quedó

- **`manual_riesgos.md` · R-20**, con quién aceptó y cuándo. Recuento verificado: **20 riesgos — 5
  abiertos, 12 mitigados, 3 aceptados**.
- **El plan**, en la casilla de los pasos de preparación, dice que `CAT-MB3` quedó **explícitamente
  fuera** de R-20 y por qué.
- **La ficha §1.2**, que ya decía que el sistema no gestiona la entrega, ahora aclara que es **una
  decisión de alcance tomada y fechada por el dueño del agente, registrada como riesgo aceptado**, no
  un hueco pendiente. *Que un documento diga «no hace X» es distinto de que diga «decidimos no hacer
  X, y acá está quién lo decidió».*

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **423 pasan, 10 se saltan** |
| El recuento de riesgos | su verificador | **20**, coincide con los bloques |
| Las cifras de la ficha | el verificador de cifras, que la incluye | **detectó** que decía 19 riesgos con 20; corregido |
| La ficha sigue sin IDs de reglas | contarlos | **0** |
| Las cuatro reglas y su estado real | extraídas del informe `AUD-62E708D57A` | las cuatro en «sin control», todas bajas |

Evidencias en `evidencias/0063-r20-alcance/`.

## Lo que esto NO hizo

- **No cierra `CAT-MB3`**, a propósito: sigue abierta en el plan como dato de cocina.
- **No cambia el sistema.** Es una decisión registrada y tres documentos que la reflejan.
- **No vuelve a auditar.** Las tres reglas aceptadas van a seguir marcándose «sin control» en cada
  corrida; eso es el costo asumido, no un defecto por corregir.
