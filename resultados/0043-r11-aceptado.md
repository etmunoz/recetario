> **Archivo:** `resultados/0043-r11-aceptado.md`
> **Objetivo:** Resultado — R-11 pasa a aceptado, con su alcance y su residual escritos
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1049 · **Última modificación:** 20261201 1049

# 0043 · R-11 aceptado

## La decisión

> **«apruebo el r-11 con los 103»** — Ezequiel Muñoz (PM), 2026-12-01

R-11 pasa de **Abiertos** a **Aceptados**. Era el único riesgo del registro cuyo daño es **físico y
no informático**.

## Qué se acepta exactamente

Un riesgo aceptado se acepta **con alcance**, no en general. Lo que el PM aceptó es esto y sólo esto:

> **Que ninguna persona revisó las 103 declaraciones de alérgenos una por una con la etiqueta a la
> vista, y que el sistema se usa igual.**

Las escribió el agente desde la composición de cada alimento y las revisó un segundo modelo — que
encontró **dos contradicciones reales**, así que la revisión sirvió. Pero **dos modelos pueden
compartir el mismo error**, y una segunda opinión no es la ficha de un proveedor.

## Qué NO se acepta, porque sigue vivo

Aceptar un riesgo **no lo vuelve falso**. Por eso R-11 sigue en el registro, con nombre y fecha, en
vez de desaparecer:

- El sistema **no afirma** lo que no sabe: un ingrediente sin dato vuelve toda su receta «no
  confirmable». Eso no cambia con la aceptación.
- Los **39 productos elaborados** siguen pidiendo la ficha del proveedor en cada respuesta.
- **La aceptación es del catálogo de hoy.** Un ingrediente nuevo cargado desde el administrador
  arranca en `sin_dato` y **no queda cubierto**: quien lo cree marca la casilla, y marcarla es
  afirmar un hecho sobre un alimento.
- **Esto no es apto para un cliente real sin revisión profesional.** Es el equivalente alimentario
  de R-13, que ya dice que el sistema no se usa con datos reales de personas. Conviene leerlos juntos.

## Lo que se actualizó, y lo que NO

**Los documentos vivos**, que son los que mienten si no se tocan:

| Documento | Decía | Dice |
|---|---|---|
| `manual_riesgos.md` | R-11 en Abiertos | en **Aceptados**, con quién y cuándo |
| `analisis.md` | «R-11 sigue abierto» | aceptado, con su alcance |
| `manual_administrador.md` | «el motivo de que R-11 siga abierto» | el PM aceptó ese riesgo |
| `manual_seguridad.md` | C2/C3/C5 los tres en ❌ | E1/E3/E4 cerrados, R-11 aceptado |
| `constitucion.md` | «las 88 declaraciones» | 103, y la aceptación |

**`docs/adopcion_ingenieria.md` NO se tocó, y es deliberado.** Está congelado desde el cierre del
paso 9. Su línea sobre los riesgos vive en la tabla *«Dónde vive cada pendiente desde hoy»* y es un
**puntero, no un inventario**: afirma que los riesgos abiertos viven en el registro de riesgos, y eso
sigue siendo cierto. La cifra describe el 2026-11-30, que es la fecha escrita en el encabezado.

> **Lo edité y lo reverti.** Corregir el «8» a «5» habría roto la propiedad que lo hace útil —ser el
> registro fiel de un momento— y habría obligado a editarlo cada vez que un riesgo cambie de estado.
> Es exactamente lo que el paso 9 prohíbe: *el registro de adopción no se edita más*.

## Verificación

| Cifra | Comando |
|---|---|
| **5 abiertos + 10 mitigados + 3 aceptados = 18**, contado contra las secciones reales | `evidencias/0043-r11-aceptado/recuento.txt` |
| Ningún documento vivo dice ya que R-11 está abierto | `grep -rn "R-11" --include="*.md"` |
| 242 pruebas en verde, 10 saltadas | `.venv/bin/python -m pytest -q` |

## Lo que queda abierto en el registro

**R-02, R-03, R-04, R-06, R-07.** Ninguno con daño físico. El más sustantivo sigue siendo **R-03**:
el gateway confía en la cabecera `X-Usuario` sin validarla, y espera una aceptación con nombre del PM
o una mitigación.
