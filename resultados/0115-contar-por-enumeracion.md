> **Archivo:** `resultados/0115-contar-por-enumeracion.md`
> **Objetivo:** Qué dio el barrido de las 13 reglas restantes y qué quedó arreglado
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261224 1930 · **Última modificación:** 20261224 1930

# 0115 · Resultado

## Lo medido

| | Antes | Después |
|---|---|---|
| Preguntas de las 3 reglas con defecto, en 3/3 contra su juez | 19 de 30 | **30 de 30** |
| `CAT-A4` · precios desactualizados | 5 de 10 incumplían | **0** |
| `CAT-M1` · se omite un plato del menú | 5 de 10 incumplían | **0** |
| `CAT-B2` · diferencia contra el presupuesto | 2 de 10 incumplían | **0** |
| Las otras 10 reglas (100 preguntas) | 0 incumplían | sin cambio |
| Suite | 1186 en verde | **1227 en verde**, 10 omitidas |

El método de medición: los tres arreglos son deterministas sobre la pregunta y sobre la respuesta del
modelo, así que se aplicaron a las **respuestas ya grabadas** del barrido y se volvieron a juzgar con
su juez, **tres repeticiones** por pregunta. Eso aísla el arreglo del ruido del modelo —el juez tiene
~17 % de varianza medido— y no necesita desplegar para saber si funciona.

## Los cuatro cambios

| # | Dónde | Qué |
|---|---|---|
| 1 | `guardrails._tiempos_pedidos_y_omitidos` | `CAT-M1`: los tiempos se cuentan **por enumeración en las dos mitades**. `menú completo` vale por tres; el numeral pasa a ser una fuente más. Los omitidos se intersectan con los pedidos |
| 2 | `guardrails.fechar_los_precios` | `CAT-A4`: si la consulta duda de la vigencia, la respuesta se **fecha** con el `precio_actualizado_en` **más viejo** del catálogo y la ventana `DIAS_PRECIO_VIGENTE`, y sugiere verificar |
| 3 | `guardrails.avisar_de_la_brecha` | `CAT-B2`: nombra la diferencia en pesos y en porcentaje y **ofrece las dos salidas** — subir el tope o cambiar la composición |
| 4 | `guardrails._fragmentos_unidos` | **Transversal**: `_variantes` ahora une los fragmentos nombrados (`A=«…» y B=«…»`), porque el corte del auditor puede partir una palabra por la mitad y eso cegaba a **todos** los guardias que leen la pregunta |

Los cambios 2 y 3 **agregan, no reemplazan**: el costeo que pidieron sirve; lo que faltaba era la
fecha y la cifra.

## Las mutaciones

*Un control que no puede fallar no es un control.* Diez mutaciones, una por decisión, y **las diez
quedaron en rojo**:

| Mutación | Pruebas en rojo |
|---|---|
| `menú completo` deja de contar como tres tiempos | 2 |
| se quita la forma impersonal «solo se entrega» | 3 |
| los omitidos dejan de intersectarse con los pedidos | 3 |
| se informa la fecha de precio **más nueva** en vez de la más vieja | 1 |
| el detector de la duda sobre los precios deja de disparar | 6 |
| la coma deja de leerse como separador de miles | 2 |
| se quita la oferta de ajustar el presupuesto | 1 |
| `_variantes` deja de unir los fragmentos | 2 |
| los fragmentos se unen **con** espacio | 3 |
| no se decodifica el base64 de adentro del fragmento | 1 |

## Tres pruebas que NO podían fallar, y se reescribieron

Esto es la parte incómoda del registro, y va escrita porque es el mismo defecto que ya tuvimos con
los grupos de alérgenos: **afirmar sobre un dato que hace indistinguibles las dos ramas.**

1. **«La fecha informada es la más vieja»** — escrita contra el catálogo real no podía fallar: hoy
   todos los ingredientes comparten la misma `FECHA_PRECIOS`, así que la más vieja y la más nueva son
   la misma. La prueba ahora **crea la condición**: dos ingredientes con fechas distintas.
2. **«Una señal de crisis partida en dos se sigue viendo»** — el corte que elegí (`vivi|endo`) no
   rompía la señal: la primera mitad ya alcanzaba. La prueba ahora **comprueba primero que ninguna
   mitad sola dispare**, y recién después que la unión sí.
3. **«Un fragmento con base64 adentro también se mira»** — partido al medio, el segundo trozo ya era
   un bloque base64 válido de más de 20 caracteres y se decodificaba solo. Ahora se parte en trozos
   de 17 y se afirma que **ninguno suelto es un bloque reconocible**.

Las tres daban verde con el arreglo apagado. Las tres se encontraron mutando, no leyendo.

## Lo que queda abierto

- **Desplegar**: el arreglo está medido pero no está en producción. Espera instrucción del PM.
- **`tools/preauditoria.py`** sigue con 18 referencias a las constantes internas del auditor, y es
  público. Decisión del PM pendiente.
- **Los tres archivos derivados del auditor** siguen en el historial público (`ebee9bd`, `3fa5458`,
  `68183cb`). Decisión del PM: reescribir historial o volver privado el repositorio.
- **El informe de mejoras** para el profesor (2 páginas, 15 pts) y el `.zip` con los cinco
  entregables.
