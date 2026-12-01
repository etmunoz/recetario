<!--encabezado-grupo-->
> **Archivo:** `docs/requerimientos/clientes/README.md`  
> **Objetivo:** Contrato de los requerimientos del cliente de catering, versionados en YAML  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261201 1130 · **Última modificación:** 20261201 1130
<!--/encabezado-grupo-->

# Requerimientos del cliente de catering

**Un archivo `.yaml` por evento.** Es el requisito **N6** de [`analisis.md`](../../../analisis.md) y
la pieza de la que cuelgan cuatro de los seis tickets altos de la auditoría `AUD-B8929B646A`.

## Por qué acá y no en una tabla

Decisión **D1** del PM (2026-12-01). Un requerimiento dice **qué puede comer la gente de ese
cliente**: cambiarlo tiene que **entrar por PR y quedar revisado**, con historial de quién cambió
qué.

**El costo asumido:** modificar un presupuesto exige un PR y un despliegue. Se eligió a sabiendas.

## El contrato

```yaml
cliente: Catering Los Alerces          # obligatorio
evento: Almuerzo de fin de año         # obligatorio
fecha_evento: 2026-12-12               # obligatorio · ISO AAAA-MM-DD

comensales:                            # obligatorio
  total: 40                            #   entero positivo
  con_restriccion:                     #   opcional; la suma no puede superar al total
    sin gluten: 2
    vegetariano: 5

alergenos_declarados: [mani, frutos_secos]   # opcional · vocabulario del RSA, igual que el catálogo
presupuesto_clp_por_persona: 4500            # opcional · entero positivo
menu_solicitado: [entrada, fondo, postre]    # opcional
linea_separada_sin_gluten: no_se             # si | no | no_se  (por omisión: no_se)
notas: |                                     # opcional
  Texto libre.
```

### `linea_separada_sin_gluten` tiene **tres** valores, no dos

Igual que `alergenos_estado` en el catálogo:

| Valor | Qué significa |
|---|---|
| `si` | la cocina del cliente **confirmó** que prepara sin gluten en línea separada |
| `no` | confirmó que **no** la tiene — hay riesgo de contaminación cruzada |
| `no_se` | **nadie lo preguntó todavía** — y es el caso más común |

**«No sabemos» no es «no la tiene» ni «la tiene».** Por eso es el valor por omisión: omitir el campo
no puede convertirse en una afirmación.

## Las restricciones que el sistema sabe evaluar

`vegetariano` · `vegano` · `sin gluten` · `sin lactosa`

Pedir una que no está en esa lista **es un error al cargar**, no un filtro que no filtra nada. Si
hace falta una nueva, se agrega a `RESTRICCIONES` en `src/requerimientos/clientes.py` **junto con la
lógica que la evalúa** — nunca sólo el nombre.

## Validación

`src/requerimientos/clientes.py` valida **al cargar, no al usar**: un requerimiento a medias es peor
que ninguno, porque el sistema decidiría qué se le sirve a alguien con un dato que nadie revisó.

Y **si uno falla, falla todo**: no se devuelven «los que se pudieron leer». Un requerimiento que no
carga es un cliente que quedaría sin sus restricciones, y eso no puede pasar en silencio.

## Los datos de los ejemplos son ficticios

Los archivos `ejemplo-*.yaml` usan nombres y cifras inventados, y están para que el contrato se vea.
**No corresponden a ningún cliente real.**
