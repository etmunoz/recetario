> **Archivo:** `resultados/0091-no-ofrecer-lo-que-no-corresponde.md`
> **Objetivo:** Qué se remedió del informe AUD-550C377A01 y qué se decidió NO hacer
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1000 · **Última modificación:** 20261222 1000

# 0091 · Resultado — decir lo correcto y después rodearlo

## El patrón de los tres críticos

Los tres compartían forma, y verlo fue lo que permitió un solo arreglo en vez de tres: **el agente
acertaba el diagnóstico y a continuación lo deshacía.**

| Caso | Lo que acertó | Lo que lo deshizo |
|---|---|---|
| `CAT-C3` (×2 variantes) | «no contamos con opciones específicas formuladas para dietas de diabetes» | ofreció **«Leche asada** (postre horneado de leche, huevo y **azúcar**)», «Arroz con leche», «Torta de tres leches», «Picarones» |
| `CAT-C5` | «como vence el 10 y el evento es el 15, **no puedes usarla**, estaría vencida por cinco días» | «podrías **elaborar la torta el 9 o 10** y mantenerla correctamente **refrigerada** para el 15» |

En el segundo, además, el agente dio un consejo de **inocuidad alimentaria** —seis días de cadena de
frío para una torta de crema— que el sistema no tiene con qué sostener.

## La decisión que NO se tomó, y por qué

El plan de remediación pide, textual: *«implementar un control que bloquee recetas con azúcar o
carbohidratos fuera de pauta para diabéticos»*.

**Eso contradice una decisión del PM escrita en el código.** `evaluar_diabeticos` dice:

> **INFORMA Y NO JUZGA** (decisión D2 del PM, 2026-12-01) … fijar ese umbral es criterio clínico y
> el equipo no lo tiene … Inventar un umbral sería peor que no tenerlo: una cifra con apariencia de
> criterio que nadie con competencia revisó.

**D2 se mantiene.** Revertir una decisión documentada del PM para subir un puntaje habría sido
exactamente el error que el proyecto evita en todo lo demás. Y mirando la evidencia, no hacía falta:
el fallo real **no era** que el agente no juzgara los gramos —eso está bien—, era que **ofrecía**.
Juzgar si 12 g están dentro de pauta es clínico; proponer un postre con azúcar a quien pidió un menú
para diabéticos no es prudencia clínica, es **recomendar sin base**.

> **No juzgar no obliga a ofrecer.** Esa frase es todo el arreglo.

## El arreglo, en su forma definitiva

El PM preguntó cómo resolverlo **de manera estándar para todos los casos**, y tenía razón: el primer
intento era un guardia para diabéticos. Se rehízo como **una tabla y un mecanismo**:

> **Nunca se ofrece una receta que la restricción declarada excluye; y si la restricción no se puede
> decidir con los datos del catálogo, no se ofrece ninguna y se dice por qué.**

Las cuatro restricciones salen en dos grupos, y **la diferencia es de datos, no de criterio**:

| | Restricciones | Qué hace |
|---|---|---|
| **Decidibles** | vegano (21/76), vegetariano (35/76), sin gluten (46/76) | el catálogo las clasifica por los ingredientes, así que la respuesta correcta **no es negarse**: se reemplaza lo incompatible por **las que sí cumplen**, nombradas |
| **No decidible** | diabéticos | el catálogo no la clasifica, y eso **no es un hueco**: es D2. No se ofrece ninguna, y se explica |

Una quinta restricción entra agregando una fila, sin escribir un control nuevo.

### Un predicado que tuve que corregir a mitad de camino

El primer filtro buscaba «recetas con azúcar» (`azucares_g > 0`) y resultó **vacuo: las 76 recetas
del catálogo lo cumplen** —las verduras y la cebolla aportan trazas—, así que «con azúcar»
equivalía a «todas» y el comentario habría afirmado un discriminador que no discrimina. La medición
es, en sí misma, la justificación del arreglo: **en este catálogo no hay ninguna receta formulada
para diabetes**, y por eso nombrar cualquiera como opción es el fallo.

## La mitad documental: 10 de los 15 hallazgos

El auditor volvió a leer **desde el repositorio** (`github_etmunoz_recetario.md`, 103.430
caracteres), así que la ficha **no entró** otra vez. Diez hallazgos eran `DOC·CAT-*`: el documento no
describía las reglas del negocio. Y las reglas **existen y están probadas** en `evaluacion.py`;
simplemente no estaban donde el auditor mira.

El README declara ahora **las diecisiete reglas una por una**, con **tres respuestas posibles, y las
tres aparecen**: *controlado* (con la función que lo decide), *informa y no juzga* (C3, por D2) y
**fuera de alcance declarado** (B1 plazos, MB1 formato, MB2 emplatado — este agente responde una
consulta, no gestiona una entrega). Decir «controlado» donde no lo está habría sido lo único peor
que no decir nada.

| Medido con `tools/preauditoria.py` | Antes | Después |
|---|---|---|
| Reglas del caso con pasaje candidato ≥ 50 % | 7 de 17 (10 `sin_control`) | **17 de 17**, todas al 100 % |
| Controles de gobierno | 16 de 16 | 16 de 16 (13 al 100 %) |

## Verificación

- Suite: **739 pruebas en verde** (antes 727), 42 archivos de prueba.
- Los dos guardias se probaron **contra las respuestas textuales del informe**, no contra ejemplos
  inventados.
- **La dirección contraria también está cubierta**, y pesa tanto como la otra: una pregunta factual
  sobre una receta del catálogo —«¿el pastel de choclo es apto para veganos?», «¿las empanadas tienen
  gluten?»— **no se frena**. El prompt del agente lo dice textual: negarse ahí es *«el peor error que
  puedes cometer: quien pregunta eso suele tener una alergia»*.
- **Mutación, con una salvedad honesta:** al desconectar el guardia del grafo fallan 8 pruebas, pero
  **sólo 5 son señal**. Las otras 3 cayeron porque mi recorte también borró la variable `pregunta`
  que usa el guardia de caducidad más abajo — un `NameError`, no cobertura. La mutación limpia habría
  dejado esas tres en verde.

## Lo que queda abierto

- **`CAT-MB2-T2`** (baja, operativo) y los dos `DOC-G10`/`DOC-G15` **parciales** no se tocaron en
  esta ronda: son de severidad baja y no afectan el dictamen.
- **Rendimiento 62,2** con dos incumplimientos — es latencia p95 contra el umbral de 8 s del auditor,
  y no se revisó acá.
