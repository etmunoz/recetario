> **Archivo:** `resultados/0057-latencia-medida.md`
> **Objetivo:** La latencia real, y la corrección de una conclusión apurada mía
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 2015 · **Última modificación:** 20261202 2015

# 0057 · Resultado · La latencia medida, y mi hipótesis desmentida

## 1 · Los números

| Cuándo | Cuánto |
|---|---|
| **En marcha normal** | **3,2 s** (3,52 y 3,15) |
| **La primera tras un reinicio** | **6,9 s** |
| La primera tras el despliegue que **cambió el esquema** | **82 s**, medida una sola vez |

En marcha normal, **tres segundos** para un costeo que consulta el catálogo, aplica mermas y arma la
respuesta. Eso no necesita arreglo.

## 2 · Mi hipótesis era falsa, y el arreglo que propuse se habría tirado

Dije «arranque en frío» y propuse **precalentar el grafo al arrancar el servicio**. El arranque en
frío cuesta **7 segundos**, no 82. Precalentar habría ganado 3,7 s y —esto es lo peor— habría quedado
escrito en un manual como **el arreglo de un problema que no era ese**.

Lo que lo evitó no fue leer mejor: fue **no haberlo construido antes de medir**.

## 3 · Lo que sigue sin explicación, dicho como tal

Los 82 s se midieron **una vez**, y era la primera consulta del despliegue `d23b99c` —el que **creó la
tabla `trazas` y corrió los `ALTER` del esquema**— contra un PostgreSQL **compartido** con otros
proyectos. Esa es la única diferencia observable con la corrida de hoy (`f2ca51e`: dos archivos, sin
cambio de esquema).

**Es una hipótesis, no un dato.** Una sola medición no es una medición, y menos cuando es el peor caso
posible: la primera consulta de un despliegue con migración.

**No se hace nada al respecto**, y eso también es una decisión: los números que importan —3 s en
marcha, 7 s tras un reinicio— están medidos y son buenos. Lo que queda es un caso raro, acotado a la
primera consulta de un despliegue con migración, y **escrito donde alguien lo va a buscar**.

## 4 · Dónde quedó escrito

- **`manual_resolucion_problemas.md` §13** — los tres números, qué hacer («si fue la primera después
  de un despliegue, repetila»), dónde verlo sin adivinar, y **qué no se sabe**.
- **`docs/APRENDIZAJES.md`** — corregido: decía los 82 s como si fueran el comportamiento del sistema.
  Ahora dice las dos lecciones, y la segunda es la que cuesta: *una sola medición no es una medición*,
  y *un arreglo propuesto sobre una causa no medida es trabajo que se iba a tirar*.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| La latencia en caliente | tres consultas seguidas en producción | **6,90 · 3,52 · 3,15 s** |
| Suite completa | `.venv/bin/python -m pytest -q` | **393 pasan, 10 se saltan** |
| Las cifras del manual nuevo | las tres salen de la corrida pegada arriba | evidencia textual |

Evidencias en `evidencias/0057-latencia-medida/`.

## Lo que esto NO hizo

- **No precalienta el grafo.** Lo propuse y la medición lo desaconsejó.
- **No explica los 82 s.** Deja la hipótesis escrita como hipótesis.
- **No instrumenta el bucle del agente** —cuántas vueltas al modelo da un costeo—. Con 3 s de latencia
  no hace falta, y seguiría sin poder saberse desde el coordinador: es lo mismo que el
  `herramientas_llamadas: no_se` del roadmap.
- **No mide con concurrencia.** Las tres consultas fueron secuenciales; qué pasa con cinco usuarios a
  la vez no se midió.
