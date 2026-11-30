> **Archivo:** `resultados/0026-manual-tecnico-catalogo.md`
> **Objetivo:** Resultado — esquema del catálogo documentado y tres referencias falsas del manual corregidas
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1357 · **Última modificación:** 20261130 1357

# 0026 · Resultado

## Qué se hizo

**1. El esquema del catálogo, completo.** El diagrama decía «tablas recetas/ingredientes/items» y son
**cinco**. Se corrigió el nodo y se agregó una sección con la tabla de las cinco y, sobre todo, **el
motivo de las tres columnas de seguridad alimentaria** de `ingredientes`, que contestan tres preguntas
distintas y se confunden con facilidad:

| Columna | La pregunta |
|---|---|
| `alergenos` | *qué* alérgenos tiene (vocabulario del RSA, DS 977 art. 107) |
| `alergenos_estado` | **¿tenemos el dato?** `declarado` / `sin_dato` |
| `ficha_proveedor` | **¿quién es la autoridad sobre el resto?** (en un elaborado, la marca) |

Con el precedente escrito: hasta el 2026-11-30 la segunda columna no existía, la lista vacía
significaba a la vez «no tiene» y «no sabemos», y **30 de 37 ingredientes se presentaban como seguros
sin que nadie lo hubiera verificado**. Y el puntero a R-11 para quien toque ese esquema.

**2. La línea «Última revisión», que el manual se exigía a sí mismo y no tenía.** El prompt de
mantención del propio documento manda actualizar «el diagrama, la tabla de componentes, la lista de
fuentes externas y la línea *Última revisión*». Esa línea **no existía**: el documento pedía mantener
al día algo que no estaba. Ahora existe, con fecha.

**3. Una referencia a una carpeta que no existe.** El prompt mandaba dejar traza en
`prompts_ejecutados/` + **`respuestas/`**, y la bitácora de este proyecto es
`prompts_ejecutados/` + `resultados/` + `evidencias/` — las tres, con el mismo correlativo
(`convenciones.md` §2). Un documento que ordena escribir en una carpeta inexistente no se cumple: se
ignora.

## El error propio, y vale registrarlo

Al revisar las rutas que el manual nombra **quité también la referencia a `src/fichas.py`**, dando por
supuesto que no existía. **Sí existe** — es la Agent Card de los agentes locales. La restauré en el
mismo cambio.

Es la misma familia de siempre: **afirmar una ausencia sin enumerar un conjunto cerrado**. Lo que la
atrapó fue comprobar las rutas una por una con `test -e` *después* de editar, en vez de confiar en la
lectura. El control correcto es el que corrí al final, y debió ir antes:

```bash
for r in src deploy/systemd langgraph.json src/fichas.py prompts_ejecutados resultados evidencias; do
  [ -e "$r" ] && echo "  existe   $r" || echo "  NO existe $r"
done
```

## Por qué esto no venía en el PR 14

La **regla 9 de `AGENTS.md`** pide actualizar el manual técnico *en el mismo cambio*, y el PR 14 no lo
hizo. **No hay comprobación automática que lo detecte**: la regla sólo está escrita, y una regla que
depende de que alguien se acuerde se incumple. Queda como propuesta al manual central —un control que
falle el push si cambia un DDL sin tocar el manual técnico— anotado en `docs/roadmap.md`.

## Verificación

| Cifra | Comando |
|---|---|
| 8 `subgraph` y 8 `end`: Mermaid balanceado | `evidencias/0026-manual-tecnico-catalogo/comprobaciones.txt` |
| Las 7 rutas que el manual nombra existen | ídem |
| 174 pruebas en verde, 10 saltadas | `.venv/bin/python -m pytest -q` |
