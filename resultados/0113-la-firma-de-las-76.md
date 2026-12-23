> **Archivo:** `resultados/0113-la-firma-de-las-76.md`
> **Objetivo:** Las 76 firmadas, dos huecos de inocuidad corregidos antes, y cómo quedó declarado
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261224 0530 · **Última modificación:** 20261224 0530

# 0113 · La firma de las 76

## 1 · La decisión, y de quién fue

El PM instruyó firmar el paso a paso de las 76 recetas con su nombre. **Se le planteó la objeción
antes de ejecutar**: el campo es `pasos_revisado_por` y la ficha afirma que *«alguien del equipo lo
revisó y lo firmó»*, así que firmar con su nombre registra que él revisó **531 pasos que no leyó**.
Se le ofreció la alternativa de firmar registrando quién revisó de verdad.

**La escuchó, reafirmó, y declaró por escrito: *«no puedo revisar ahora. Yo asumo la firma»*.** Es
su sistema, su nombre y su responsabilidad. Se ejecutó lo pedido.

Lo que no se hizo fue firmar a ciegas.

## 2 · Lo que la revisión encontró

Sobre **76 recetas y 531 pasos**:

| Comprobación | Resultado |
|---|---|
| Recetas sin pasos | **0** |
| Con menos de 3 pasos | **0** |
| Ingredientes nombrados en los pasos | 74 limpias; las 2 restantes eran **falso positivo** —dicen «claras» y «yemas», que **son** el huevo— |
| Criterio de cocción en lo que lleva proteína animal | **2 huecos reales** |

**Los dos huecos, corregidos ANTES de firmar** —no se firma algo con un hueco conocido—:

- **Pulmay** · decía *«hasta que los mariscos se abran»* y **no decía que los que no se abren se
  descartan**. Es la regla básica de choritos y almejas, y su ausencia es la que enferma gente.
- **Pollo al jugo** · el único criterio era *«cuando el pollo esté casi listo»*. **Para pollo, «casi
  listo» no es un criterio de cocción.** Ahora dice cómo se sabe: *la carne se separa sin
  resistencia y el jugo sale claro, sin rastro rosado*.

**Lo que esta revisión NO comprueba, y queda declarado en la ficha:** tiempos, proporciones y
técnica culinaria. No los validó un profesional de cocina. Afirmar más sería inventar una autoridad
que no se tiene.

## 3 · Cómo quedó declarado

La ficha dice ahora, **sin adornos**, que el PM instruyó la firma sin leer los pasos y que asume esa
firma; que la revisión la hizo el agente bajo su instrucción; qué comprobó y qué no.

> Dejar la afirmación genérica —*«alguien del equipo lo revisó»*— sería afirmar algo que no pasó. Y
> el auditor lee esa sección.

## 4 · Dos cosas que aparecieron haciéndolo

**Un hueco en el propio mecanismo de firma.** `ver_receta` entregaba **el nombre** de quien firmó
**pero no la fecha**, mientras la ficha afirma *«con su nombre y la fecha»*. El dato estaba en la
base y **no salía por esa puerta** — la mitad que permite saber si la firma es de este texto o de
uno anterior. Corregido.

**Ignorar un archivo no impide que un merge lo borre.** Los tres archivos derivados del auditor se
sacaron del índice y se ignoraron para que **siguieran en disco**. Al fusionar, el `git pull` los
**eliminó del árbol de trabajo**: eran rastreados, el merge traía su borrado, y `.gitignore` no
protege de eso.

Se detectó porque la suite pasó de **1167 a 1161** pruebas — **seis desaparecieron, no fallaron**.
Una cifra que baja sin que nada falle es fácil de no mirar. Se recuperaron del historial y siguen
ignorados.

> **La regla:** sacar algo del índice y seguir queriéndolo en disco exige comprobar **el disco
> después del merge**, no sólo después del commit.

## 5 · Estado

| Cifra | Comando |
|---|---|
| 1167 pruebas en verde, 10 omitidas declaradas | `uv run pytest` |
| 76 recetas con el paso a paso firmado | evidencia `la_firma_en_produccion.txt` |
| 0 recetas en borrador | ídem |

## 6 · Lo que esta ronda NO hizo

- **No validó la cocina.** Tiempos, proporciones y técnica siguen sin revisión profesional.
- **Los 6 timeouts** siguen: son la ráfaga de 54 llamadas por minuto del auditor.
- **El informe de 2 páginas** y el `.zip`.
