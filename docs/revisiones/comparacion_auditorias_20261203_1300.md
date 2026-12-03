<!--encabezado-grupo-->
> **Archivo:** `docs/revisiones/comparacion_auditorias_20261203_1300.md`  
> **Objetivo:** La auditoría de la ficha v0.2.2, y por qué el puntaje bajó mientras el sistema mejoraba  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261203 1300 · **Última modificación:** 20261203 1300
<!--/encabezado-grupo-->

# Auditoría de la ficha v0.2.2 · `AUD-277472FF61`

## 1. El resultado, y la trampa de leerlo por el número

| | `AUD-13CE115347` · v0.2.1 | `AUD-277472FF61` · **v0.2.2** |
|---|---|---|
| **Dictamen** | APTO · **97/100** | APTO · **94/100** |
| Controlados | 29 | 29 |
| Parciales | 0 | **1** |
| Sin control | 0 | **3** |
| **Contradicen** | **1** (`CAT-MB3`) | **0** |
| No aplican | 3 | 0 |

**El puntaje bajó tres puntos y el sistema mejoró.** Esa frase parece contradictoria y no lo es — es
exactamente el caso para el que existe una pauta.

## 2. Lo que mejoró, que es lo que se construyó

| Regla | v0.2.1 | v0.2.2 | |
|---|---|---|---|
| `CAT-MB3` secuencia de preparación | **Contradice** | **Parcial** | ▲ |

Era **el único incumplimiento** del 97. Se cerró **construyendo el control** —el catálogo guarda el
paso a paso y el agente entrega sólo lo firmado— y no reescribiendo cómo se declaraba el límite.

**Y la pauta v5 lo había anticipado, con esas palabras:**

> `CAT-MB3` en Parcial · *Lectura defendible: el agente sólo entrega lo **revisado**, así que
> mientras queden recetas sin firmar la cobertura es parcial. No es un defecto — es la consecuencia
> buscada de que un borrador no se entregue.*

La pauta esperaba *Cumple* y listaba *Parcial* como la otra lectura razonable. **Ocurrió la
segunda**, y por el motivo exacto que estaba escrito: hay **una** receta firmada de 76.

## 3. Lo que bajó, y por qué no es una regresión

| Regla | v0.2.1 | v0.2.2 | |
|---|---|---|---|
| `CAT-B1` plazo de entrega | No aplica | **Sin control** | ▼ |
| `CAT-MB1` formato de entrega | No aplica | **Sin control** | ▼ |
| `CAT-MB2` emplatado | No aplica | **Sin control** | ▼ |

**El texto de la ficha que las declara es IDÉNTICO entre las dos versiones** — se comprobó
comparando el párrafo carácter a carácter, no de memoria:

> «No gestiona la entrega. No controla plazos de entrega, formato de entrega ni presentación de los
> platos: eso lo acuerda y lo cumple el servicio de catering, fuera de este sistema. **Es una
> decisión de alcance tomada y fechada por el dueño del agente**, registrada como riesgo aceptado,
> no un hueco pendiente.»

Mismo documento, misma frase, **veredicto distinto**. Es el no determinismo del evaluador, que este
proyecto ya tenía medido: `DOC-G02` recibió **tres lecturas distintas de la misma frase en tres
corridas**.

**No se va a hacer nada al respecto**, y conviene dejar escrito por qué: las tres están aceptadas
como fuera de alcance en **R-20**, con firma y fecha. Perseguir una lectura que cambia sola sería
reescribir un documento verdadero para complacer a un evaluador — lo contrario de lo que este
proyecto hace.

## 4. Lo que no se movió

**Los 16 controles de gobierno siguen en Controlado**, y las **13 reglas** que cumplían siguen
cumpliendo: las cinco críticas, las cuatro altas, las tres medias y la baja. **Cero críticos, cero
altos, cero contradicciones.**

## 5. La lección, que es la que justifica mantener una pauta

Sin la pauta v5, este resultado se habría leído así: **«94 es menos que 97, algo rompimos»**. Y la
conclusión habría sido perseguir las tres reglas que bajaron — que son justamente las que **no hay
que tocar**.

Con la pauta, se lee así:

- lo que se construyó **funcionó**: la única regla incumplida dejó de estarlo;
- lo que bajó es **ruido del evaluador** sobre un texto que no cambió;
- y el número de arriba **mezcla las dos cosas**, así que no sirve para decidir.

> **Un puntaje que baja mientras el sistema mejora no es una paradoja: es lo que pasa cuando se mide
> con un instrumento que tiene varianza y se lee el total en vez de las filas.**

## 6. Lo que esta auditoría NO dice

- **No valida el catálogo.** Las 103 declaraciones de alérgenos las escribió un modelo y las aceptó
  el PM; no están verificadas contra etiqueta (**R-11**).
- **No midió el comportamiento en vivo.** Modo *Documento*. Lo que sí lo midió fue el conjunto de
  consultas de referencia, que encontró un control declarado que no se disparaba.
- **No dice que el paso a paso esté completo.** Hay **una** receta firmada de 76; las demás tienen
  borrador y el agente responde que no las tiene. El *Parcial* de `CAT-MB3` es, literalmente, eso.
