> **Archivo:** `resultados/0049-revision-pr37.md`
> **Objetivo:** Qué encontró la revisión del PR #37 y qué se corrigió antes de fusionar
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1710 · **Última modificación:** 20261201 1710

# 0049 · Resultado · Revisión del PR #37

## La respuesta: sí, pero no como estaba

Encontré un defecto en mi propio PR y una cosa que creí defecto y no lo era. Las dos salieron de
probar el camino que el PR **no** había probado.

## Lo que el PR no probaba

Verifiqué el renderizado de la pantalla (104 campos de cada uno) y `guardar_ingrediente` llamada
directo. **No el POST del formulario** — que es exactamente por donde entró el defecto del
`_rellenar_parametros`, que reventaba sólo en producción porque la suite nunca ejercía ese camino.

Lo que cambia en ese camino: el handler pasa **texto del formulario**, y un `<input>` en blanco manda
`""`, nunca `None`. Toda la lógica de «None significa no lo toques» estaba escrita contra `None`.

## El defecto, que era mío

Con los cinco campos nuevos, un valor ilegible **se descartaba en silencio** y
`guardar_ingrediente` devolvía `ok: True`. El formulario respondía **«guardado»** y la corrección no
había entrado.

El caso que lo muestra entero: `conservacion="camara de frio"`, `vida_util_dias="90"`,
`carbohidratos_g="no se"` → guardaba los dos primeros, tiraba el tercero, decía que todo bien.

`merma_pct` ya avisaba desde CAT-A3. No había ningún motivo para que estos cinco se comportaran
distinto, y la pantalla donde esto pasa es precisamente **la que existe para corregir los valores que
cargó el agente**: un error invisible ahí deja a alguien creyendo que corrigió un dato.

**El arreglo:** los cinco se validan **antes del INSERT**, y un valor ilegible devuelve
`{ok: False, error}` nombrando el campo y el valor que llegó, sin escribir nada a medias. `""` sigue
significando «no lo toques». La fecha de revisión del precio entra **sólo** como `AAAA-MM-DD`, porque
es la columna que CAT-A4 cuenta en días.

## Lo que creí defecto y no lo era

Primero concluí que una fecha de precio ilegible se trataba como vigente —que es la falla más grave
posible en este proyecto, lo desconocido cayendo al lado permisivo— y **estaba equivocado**.

La causa de mi error: medí con **Pastel de choclo**, que no lleva papa, que era el ingrediente al que
le había ensuciado la fecha. Vi «todos los precios vigentes» y lo leí como el síntoma.

Con una receta que sí lleva papa —hay 18—, `evaluar_vigencia_de_precios` hace lo correcto: la fecha
ilegible cae en `sin_fecha` y el veredicto es **`no_se`**, *«la valorización es una estimación, no un
precio vigente»*. La defensa en profundidad queda en las dos capas: la validación impide que el dato
entre, y la regla lo degrada igual si entrara por otra vía.

**Es la tercera vez en este trabajo que afirmo sobre una medición mal armada.** Las tres veces el
error fue el mismo: dar por buena la muestra sin comprobar que contenía lo que iba a medir.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **310 pasan, 10 se saltan** |
| Las 7 pruebas nuevas miden algo | revertir `bd_recetas.py` y correrlas | **las 7 fallan** antes del cambio |
| Los 7 casos del formulario | blanco · válido · fecha mal escrita · fecha inexistente · otro formato · número que no es número · mezcla | evidencia `el_camino_del_formulario.txt` |
| Nada se escribe a medias | un campo bueno y uno malo en el mismo guardado | los dos quedan como estaban |
| La fecha ilegible no pasa por vigente | ensuciar la columna por SQL y evaluar una receta con papa | `no_se`, no `cumple` |

Evidencias en `evidencias/0049-revision-pr37/`.

## Lo que esta ronda NO hizo

- **No probó el POST por HTTP**, con cookie y CSRF: probó la función que el handler llama, con lo que
  el handler le pasa. Queda en el roadmap una prueba que ejerza el servidor del administrador de punta
  a punta — es el hueco que dejó pasar el defecto del `_rellenar_parametros`.
- **No revisó los otros formularios** del administrador (recetas, cantidades, usuarios) con el mismo
  criterio. No encontré motivo para sospechar de ellos, y no los medí: son dos afirmaciones distintas.
