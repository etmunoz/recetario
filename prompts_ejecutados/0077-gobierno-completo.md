> **Archivo:** `prompts_ejecutados/0077-gobierno-completo.md`
> **Objetivo:** Cerrar los cinco controles que quedaron, y dejar dicho cuánto del puntaje era presentación
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1230 · **Última modificación:** 20261218 1230

# 0077 · Los cinco que quedaron

## Instrucción del PM

> «Nueva evaluación» · `AUD-03EBBB9CB6` · **«remedia lo que haya que remediar.»**

## El dato que hay que mirar primero

Dos auditorías del **mismo repositorio**, con **17 minutos** de diferencia:

| | | |
|---|---|---|
| `AUD-25E4B251AC` · 11:11 | **NO APTO · 51,4** | 13 hallazgos |
| `AUD-03EBBB9CB6` · 11:28 | **APTO · 92,6** | 5 hallazgos |

Entre una y otra **no cambió nada de lo que el sistema hace**. Cambió dónde se encuentra su
documentación. **41,2 puntos eran presentación.**

Eso contesta la pregunta que quedó abierta en el registro 0076, y la respuesta es incómoda: lo que
medía el 51,4 era, casi todo, que el repositorio no mostraba su propio documento de diseño.

## Y sigue sin entrar la ficha

```
Tamaño ingerido : 99.540 caracteres   (tope 110.000 → truncado otra vez)
Prueba_C…       : 0 apariciones
work/           : 0
```

**Los 92,6 los cargó sola la tabla del README.** La ficha —que contesta los dieciséis controles— no
se leyó ni en la corrida de 51 ni en la de 92. Conviene tenerlo presente: el resumen del README no es
un adorno del documento de diseño, es **lo único que llega a quien audita el repositorio**.

## Lo que NO se hizo

- **No se copió la ficha a `docs/`** para forzarla dentro del presupuesto de lectura. Dos copias del
  documento de diseño divergen.
- **No se recortó nada** para que el documento concatenado entrara sin truncarse.
