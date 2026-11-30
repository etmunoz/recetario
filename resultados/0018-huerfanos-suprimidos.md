<!--encabezado-grupo-->
> **Archivo:** `resultados/0018-huerfanos-suprimidos.md`  
> **Objetivo:** Resultado 0018 — una mencion en un documento cuenta como referencia: el reporte suprimio 5 de sus hallazgos  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 0050 · **Última modificación:** 20261130 0050
<!--/encabezado-grupo-->

# Resultado 0018 — el reporte que borro sus propios hallazgos

## 1. Que se midio

| Momento | `huerfano` reportados | Declaraciones vigentes | Hallazgos nuevos |
|---|---|---|---|
| Antes de escribir el reporte del paso 7 | **7** | 24 | 10 |
| Despues de escribirlo y fusionarlo | **0** | 22 | 5 |

## 2. La causa, verificada

La **unica** mencion nueva de esos modulos es
`docs/revisiones/auditoria_codigo_20261130_0030.md` — el reporte de la auditoria. Comprobado archivo
por archivo:

    coordinador_web.py      -> resultados/0001 + el reporte
    evidencia_robustez.py   -> resultados/0001 + el reporte
    monitor_web.py          -> resultados/0001 + el reporte
    prueba_voz_correo.py    -> el plan de origen + el reporte
    ejemplo_mcp_langgraph.py-> resultados/0017 + adopcion + el reporte

**Una mencion en un documento cuenta como referencia** para el chequeo `huerfano`. Asi que
**nombrar un modulo en un reporte lo saca de la lista de huerfanos.**

No es un defecto de la herramienta: un modulo citado en la documentacion *esta* referenciado, en
algun sentido. Pero es un borde que hay que conocer **antes** de leer el numero.

## 3. Y contesta el «no se» que el paso 7 habia dejado escrito

El reporte del paso 7 decia: *«los cuatro scripts del paso 2 no aparecen como huerfanos y tienen 0
importaciones reales; probe la hipotesis del `if __name__ == "__main__"` y se refuta; **no se** cual
es el criterio»*.

**El criterio es este.** `docs/adopcion_ingenieria.md` los nombra desde el **paso 0**, asi que nunca
pudieron salir como huerfanos. La hipotesis que probe era la equivocada, y la correcta aparecio sola
al **volver a medir despues de un cambio**.

> **La leccion de metodo:** dejar escrito «no se» en vez de inventar un motivo fue lo que permitio
> que la respuesta encajara despues. Si hubiera escrito una explicacion plausible, el hallazgo de hoy
> habria entrado en conflicto con una afirmacion ya publicada en vez de completarla.

## 4. Las tres consecuencias

1. **El chequeo de huerfanos deja de servir para un modulo en cuanto algo lo documenta.**
2. **La cifra se toma de una corrida hecha ANTES de documentar.** Los 7 del reporte son esa corrida;
   los 0 de ahora **no** significan que el problema se resolvio. Los cinco modulos siguen sin
   importarse y sin documentacion viva de como correrlos.
3. **Las 2 declaraciones de `graph.py` quedaron sin hallazgo** y la herramienta pedia borrarlas —una
   declaracion sin hallazgo hace salir la corrida con 1—. Se borraron, **y su motivo quedo como un
   aviso destacado en `referencias_cruzadas.toml`**:

   > *«LEER ESTO SI VUELVE A APARECER `huerfano` SOBRE UN graph.py»* — con la explicacion completa y
   > la instruccion de **volver a declararlo**, no de borrar nada.

   Es el falso positivo mas peligroso de toda la auditoria —borrar un `graph.py` rompe el sistema
   entero— y la proteccion mecanica se perdio al perderse la declaracion. El aviso escrito es lo que
   queda, puesto donde el proximo lector de ese archivo lo va a ver.

## 5. Que NO se hizo

No se toco codigo. Esto sigue siendo el paso 7, y auditar no es reparar. Lo unico que cambio son
tres documentos —el reporte, el resultado 0017 y el registro de adopcion— para que digan lo que
ahora **esta medido** en vez de lo que estaba como «no se», y el `.toml`, que la herramienta pedia
corregir.
