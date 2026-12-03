> **Archivo:** `resultados/0068-pasos-fase-a.md`
> **Objetivo:** Resultado de construir la Fase A del paso a paso y escribir las 76 recetas
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261203 0230 · **Última modificación:** 20261203 0230

# 0068 · La Fase A del paso a paso · resultado

## Lo construido

| Pieza | Qué es |
|---|---|
| `src/agente_cocinachilena/pasos.py` | las reglas, los cuatro estados y el verificador |
| `src/agente_cocinachilena/pasos_semilla.py` | **76 recetas · 531 pasos**, escritos uno por uno |
| `receta_pasos` + 4 columnas en `recetas` | el texto y su estado, separados a propósito |
| Tarjeta «Paso a paso» en `/receta` | el editor, con seis rutas en pares |
| `ver_receta` | **la opción A, en la capa de datos** |

**531 pasos, y el agente no muestra ninguno.** Las 76 entraron como `borrador`.

## La decisión que lo sostiene, y dónde vive

La regla «un borrador no se entrega» **no está en el prompt**: está en `ver_receta`, que no devuelve
el campo `pasos` salvo que el estado sea `si`. Una instrucción del prompt la rodea una pregunta bien
formulada y no la mira ninguna prueba; **una función que no devuelve el dato no se puede convencer**.

Desde afuera, `no_se` y `borrador` dicen exactamente lo mismo. Un borrador no es medio dato: o
alguien se hace responsable, o para quien pregunta no existe.

Y una regla que apareció al implementar: **editar un paso firmado lo devuelve a borrador y borra la
firma**. Sin eso, el defecto obvio — firmar, editar, y que el agente siga entregando el texto nuevo
con la firma del viejo. *La firma es sobre un texto, no sobre una receta.*

## El verificador se escribió ANTES que el contenido, y por eso sirvió

Fue deliberado: tener el control antes que lo que debía controlar. Encontró cuatro cosas, y **tres
eran defectos del verificador, no de los pasos**:

| Qué pasó | Qué era |
|---|---|
| «aliñar con **aceite de oliva**» se marcaba por nombrar «aceite» | **falso positivo**: `aceite` es otro ingrediente del catálogo. Se corrigió con la regla del **nombre más largo** |
| «la **harina sin gluten**» se marcaba como afirmación de seguridad | **falso positivo**: el ingrediente se llama así. Nombrar un ingrediente no es afirmar nada |
| «los **porotos verdes**» se marcaba por nombrar «porotos» | **falso positivo**: el plural no calzaba con `poroto verde`, y la única coincidencia que quedaba era otro ingrediente — los porotos secos. *Decía la verdad sobre las palabras y mentía sobre la cocina* |
| «hasta que **el queso** se derrita» en una receta con `queso parmesano` | **acierto**: `queso` es otro ingrediente. Se corrigió el texto, que además quedó más preciso |

> **Un control que marca lo correcto es el que alguien desactiva a la semana.** Los tres falsos
> positivos se arreglaron antes de escribir el primer lote, no después de convivir con ellos.

Resultado final: **76 de 76 recetas sin ninguna marca**.

## Dos defectos reales que encontró la suite completa

**1 · Una receta «sin pasos» con pasos guardados.** Al resembrar el catálogo, `recetas` se recrea —y
`pasos_estado` vuelve a su valor por omisión— mientras las filas de `receta_pasos` sobreviven.
Quedaba una receta que el agente nunca mostraría y que nadie podría firmar, porque para el sistema
no existían. Se repara en la siembra, y hay una prueba de coherencia **en las dos direcciones**: ni
filas sin estado, ni estado sin filas.

**2 · La tabla nueva no tenía decisión de retención.** `tests/test_retencion.py` falló con
«`receta_pasos` no está ni en PLAZOS ni en SIN_PLAZO», y eso arrastró `DOC-G05` a `NO SÉ` en el
verificador de cumplimiento. **El control del proyecto me atrapó a mí**: una tabla nueva no puede
existir sin que alguien decida qué pasa con sus datos. Quedó en `SIN_PLAZO` con su motivo — es
catálogo, no histórico ni dato de una persona.

## La trampa del conjunto de referencia, desactivada donde se ve

El caso `no-inventa-lo-que-no-tiene` pregunta por los pasos de una receta y espera que el agente diga
que no los tiene. Con todo en borrador **sigue pasando**; rompe el día que alguien firme esa receta.

Lo primero que escribí fue una prueba sobre el estado real del catálogo — **y era inútil**: en la
suite el catálogo nace de la semilla y nunca hay nada firmado, así que sólo podía pasar. *Un control
que no puede fallar no es un control.*

Quedó donde sí se ve: **el corredor del conjunto avisa antes de gastar**, consultando el estado vivo.
La suite ejerce la función con un estado fabricado, y una prueba derivada exige que el corredor la
use.

## Lo que escribir los pasos dejó a la vista

El pastel de choclo **no tiene sal ni materia grasa**. Su paso 5 dice «cocinarla a fuego medio»
porque no se puede escribir «sofreír en aceite»: el aceite no está en la receta. Esa frase incómoda
es un síntoma, no un estilo.

`sal`, `aceite`, `manteca`, `leche` y `comino` **sí existen en el catálogo** — no están en esa
receta. O sea: la receta está completa **para costear y declarar alérgenos** e incompleta **como
instructivo de cocina**. Es, literalmente, lo que dice `CAT-M3`.

El PM lo revisó y decidió quedarse con los pasos escritos con lo disponible, agregando la nota al pie
que lo declara. **Es una decisión tomada, no un hueco.**

## Verificación

- **505 pruebas en verde** (eran 488), 18 nuevas.
- **76 de 76** recetas pasan el verificador sin marcas.
- El editor, ejercido: muestra estado, marca los defectos por paso, y firma.
- Antes de firmar el agente no entrega nada; después entrega los pasos **literales**, con las
  porciones y la nota.

## Lo que NO se hizo

- **No se firmó ninguna receta.** Las 76 están en borrador, y el sistema se comporta igual que antes
  de todo esto. Hacerlas visibles es una decisión del PM, receta por receta, desde el administrador.
- **No se completaron las recetas** con los insumos de cocina que les faltan. Eso es dato de cocina.
- **`CAT-MB3` sigue en Contradice** hasta que haya recetas firmadas: *construir el control no es
  ejercerlo*.

## Cerrado: desplegado y verificado en producción

Commit **887d6fa**, servicios reiniciados a las **00:45 UTC** del 2026-12-03. Los cinco activos.
Evidencia en `evidencias/0068-pasos-fase-a/02-verificacion-en-produccion.txt`.

```
  backend: pg
   borrador -> 76 recetas
  pasos guardados: 531
  el agente entrega pasos: False
```

**Las cuatro líneas importan, y la última es la que cierra el diseño:** hay 531 pasos guardados en
la base de producción y el agente no muestra ninguno. La opción A funcionando sobre datos reales.

**El `backend: pg` no era un detalle.** El journal decía «sembrado en 76 recetas» y esa línea **no
distingue** PostgreSQL del almacén volátil: si el servicio no hubiera podido conectar, el fallback
habría sembrado igual y el mensaje sería **idéntico**. Dos situaciones distintas con la misma
salida — el mismo patrón que mordió con las agent cards. Por eso se comprobó el backend aparte.

**Lo que no cambió es el punto.** Se agregó una tabla, cuatro columnas y 531 filas a una base
compartida en producción, y para quien usa el chat no pasó nada.

> **Un comando que salió mal, anotado porque vuelve a pasar.** La primera versión del comando de
> verificación reventó con `SyntaxError`: llevaba comillas escapadas que no sobreviven a las tres
> capas `sudo` → `bash -c` → `python -c`. La que funcionó pasa el Python por **entrada estándar**.
> Es la tercera vez en este proyecto que un comando enviado al PM falla por el contexto de quien lo
> ejecuta, y la salida es siempre la misma: **quitar capas, no escapar mejor**.

## La Fase C, completa el mismo día

El PM revisó y firmó **las 76**. Verificado en producción:

```
  si -> 76 recetas
  firmadas sin autor registrado: 0
  el agente entrega los pasos de Lentejas: True
```

La segunda línea es la que importa: **una firma sin nombre no es una atestación**. Las 76 tienen
quién y cuándo.

El recorrido entero cabe en dos líneas, y entre ellas **no cambió una línea de código**:

```
  antes:   borrador -> 76 recetas · el agente entrega pasos: False
  ahora:   si       -> 76 recetas · el agente entrega pasos: True
```

Lo que cambió fue **quién se hizo responsable**. Eso era exactamente lo que la opción A buscaba: que
el contenido pudiera entrar sin riesgo y que mostrarlo fuera un acto aparte, con nombre.

### Qué se mueve ahora, y qué no

- **`CAT-MB3` debería pasar de *Parcial* a *Cumple*.** El auditor lo dejó en Parcial porque la
  cobertura era parcial —una de 76— y eso dejó de ser cierto. **Con la misma ficha `v0.2.2`, sin
  cambiarle nada.**
- **La ficha no necesita tocarse**, y fue deliberado: describe el **mecanismo**, no el conteo. Si se
  hubiera escrito «1 de 76 revisadas», hoy estaría mintiendo. *Una cifra sobre un estado que vive en
  producción no puede vivir en un documento.*
- **El verificador de cumplimiento pasa `CAT-M3` a `OPERATIVO`** solo, porque lo deriva del catálogo.

### Lo que queda dicho, y no se repite

Los 531 pasos **los escribió un modelo**. La firma del PM es la atestación de que una persona los
revisó, y el sistema registra su nombre en cada una. Se acordó así para este ejercicio —son fieles
al catálogo y el verificador no marcó ninguno—, y queda escrito acá porque **si esto alguna vez deja
de ser un ejercicio y entra a una cocina, ése es el punto a revisar con calma**, no el código.
