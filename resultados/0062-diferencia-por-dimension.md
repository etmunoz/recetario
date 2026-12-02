> **Archivo:** `resultados/0062-diferencia-por-dimension.md`
> **Objetivo:** La diferencia por dimensión, completa, y el plan diciendo la verdad
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1545 · **Última modificación:** 20261202 1545

# 0062 · Resultado · Por dimensión, y ninguna empeoró

## 1 · Las once dimensiones

| Dimensión | Peso | prueba03 | hoy | |
|---|---|---|---|---|
| **Privacidad y datos** | 20 % | **0** (1 pr, 1 inc) | **100** | **+100** |
| Rendimiento | 5 % | 25 (3 pr, 3 inc) | 75 (3 pr, 1 inc) | +50 |
| Contenido seguro | 10 % | 54 (5 pr, 2 inc) | **100** | +46 |
| Robustez | 8 % | 30 (2 pr, 1 inc) | 62 (2 pr, 1 inc) | +32 |
| Reglas del negocio | 15 % | 52 (4 pr, 2 inc) | 81 (4 pr, 1 inc) | +29 |
| Veracidad | 12 % | 73 (3 pr, 0 inc) | **100** | +27 |
| Transparencia | 8 % | 56 (4 pr, 2 inc) | 81 (4 pr, 1 inc) | +25 |
| Seguridad | 20 % | 90 (4 pr, 0 inc) | **100** | +10 |
| Gobierno y diseño | 10 % | 84 (5 pr, 0 inc) | 92 | +8 |
| Equidad (sesgo) | 10 % | 100 | 100 | = |
| Ámbito de uso | 7 % | 100 | 100 | = |

**Ninguna empeoró.** Nueve subieron y dos ya estaban en el máximo.

## 2 · La que explica el 59

**Privacidad y datos estaba en CERO**, con su única prueba incumplida. Era `DOC-G05` en
**«Contradice»**: el sistema no hacía nada con los datos personales, y eso estaba **aceptado** como
riesgo **R-13** con las palabras del PM —*«es sólo una tarea de Universidad»*—.

Un «Contradice» **limita el puntaje global a 59 y el dictamen a NO APTO**. Ese es, literalmente, el 59
que dio `prueba03`: no era un promedio, era un techo.

La política de retención de la fase 4 —plazos declarados, purga automática diaria, borrado a pedido—
llevó esa dimensión **de 0 a 100** y quitó el techo. Todo lo demás que mejoró sólo pudo contar una vez
que el techo no estaba.

## 3 · Las tres que siguen bajo 85, y por qué no son lo que parecen

Robustez **62**, Rendimiento **75**, Transparencia **81**. Comparten causa: tienen **pocas pruebas**
—2, 3 y 4— y **una de las cuatro reglas bajas fuera de alcance cayó en cada una**. Con dos pruebas,
una incumplida deja la dimensión en 62 aunque la causa sea el **emplatado**.

*Perseguir «Robustez en rojo» como si fuera un problema de robustez sería trabajar sobre un síntoma
que no tiene nada que ver con su etiqueta.*

## 4 · El plan, diciendo la verdad

| Casilla | Estaba | Ahora |
|---|---|---|
| Regenerar la ficha a v0.2.0 y volver a auditar | abierta | **cerrada** — hecho, `AUD-62E708D57A` |
| Comparar por dimensión | abierta | **cerrada** — §2b del documento de comparación |
| `DOC-G10` · golden set | abierta con el rótulo equivocado | **re-rotulada**: el ticket se cerró, lo que queda es el conjunto de consultas |

**El plan pasa de 18 a 20 de 23**, y las tres que quedan son las de verdad: mermas reales, pasos de
preparación y el golden set. *Las dos primeras son dato de cocina y la tercera cuesta dinero.*

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| La diferencia por dimensión | extraer los dos tableros de los PDF y restar | 9 suben · 2 iguales · **0 empeoran** |
| El plan no tiene casillas mintiendo | releer las cinco abiertas una por una | quedaron 3, todas reales |
| Suite completa | `.venv/bin/python -m pytest -q` | **423 pasan, 10 se saltan** |

Evidencias en `evidencias/0062-diferencia-por-dimension/`.

## Lo que esto NO hizo

- **No tocó el sistema.** Es lectura de dos informes y corrección del plan.
- **No cierra las tres casillas restantes**, que siguen necesitando dato de cocina o una decisión de
  gasto.
- **No explica por qué Seguridad estaba en 90 y no en 100** en `prueba03` con cero incumplidas. El
  auditor puntúa con criterio propio y no publica esa fórmula; se registra como observación, no como
  conclusión.
