> **Archivo:** `resultados/0095-el-flujo-en-un-diagrama.md`
> **Objetivo:** El diagrama del flujo, y las tres inconsistencias que dibujarlo destapó
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1900 · **Última modificación:** 20261222 1900

# 0095 · Resultado — dibujar obliga a ordenar

## El diagrama

Arte ASCII, 88 caracteres de ancho, en la §3.2. **No Mermaid**: el exportador de PDF no lo renderiza
y habría salido como código crudo. La ficha ya usaba este formato para su diagrama de arquitectura.

Muestra los nueve pasos, los catorce controles que cuelgan de dos de ellos, y **lo que la tabla no
dejaba ver**: que los caminos que no llegan al agente —una crisis, una consulta fuera de ámbito, un
agente pausado— **no se saltan el guardia de salida**. Pasan por él igual, y por eso una respuesta
frenada también queda redactada y con su traza.

## Las tres inconsistencias que aparecieron al dibujar

Ninguna estaba en el informe de la revisión anterior: **salieron de tener que poner los pasos en
orden**, que es lo que un diagrama obliga a hacer y una tabla permite evitar.

| | Qué estaba mal | Por qué importaba |
|---|---|---|
| **1** | Las filas `2d` (aritmética) y `2e` (consulta normativa) estaban numeradas en el **paso 2**, el límite de ritmo. En el código corren **dentro del guardia de entrada**, que es el paso 4 | Las escribí yo así en las bitácoras 0086 y 0091. El documento ubicaba dos controles en un componente que no los ejecuta |
| **2** | La tabla estaba **desordenada**: `2c` antes de `2b`, `8c`/`8d` antes de `8b`, y los sub-controles del paso 4 antes de los pasos 2 y 3 | Es una tabla que se lee en secuencia. El orden **es parte de lo que afirma** |
| **3** | Las letras de la tabla no eran las del dibujo: `8c` para las restricciones donde el diagrama dice `8f` | Dos fuentes para un dato terminan diciendo dos cosas. Era una contradicción **dentro del mismo documento** |

Las filas quedaron renumeradas (`4a` crisis, `4b` urgencia, `4d` norma, `4e` aritmética, `8e`
declaración de IA, `8f` restricciones, `8h` caducidad) y ordenadas, y el encabezado pasó de
«Los nueve pasos de una consulta» a nombrar también **los catorce controles** — porque la tabla ya
tenía dieciocho filas y el nueve describía sólo la columna vertebral.

## Que no vuelvan a divergir

Dos pruebas nuevas, porque **el diagrama y la tabla son dos fuentes para un dato**:

- `test_el_diagrama_del_flujo_y_la_tabla_dicen_lo_mismo` — cada paso que la tabla numera tiene que
  existir en el dibujo, **y la tabla tiene que estar en orden**. No compara el texto: el dibujo dice
  más que la tabla y **debe poder decir más**. Compara las etiquetas, que son el contrato.
- `test_el_recuento_de_controles_del_encabezado_es_el_del_diagrama` — la cifra del encabezado contra
  los controles dibujados. Es una cifra en prosa, de las que el verificador no mira.

**Probadas por mutación:** cambiando `8f` por `8z` en la tabla, la primera falla.

### Una prueba que empezó sobre-especificada, y lo dijo ella misma

El primer patrón exigía que cada letra estuviera **al inicio de línea**. Falló en `8f` — y tenía
razón en fallar: el cuadro del guardia de salida lista sus nueve controles **en dos columnas**, así
que `f · ` no empieza ninguna línea. Anclarlo al inicio habría **prohibido un diagrama de dos
columnas**, que es justo lo que lo hace legible. El patrón se desancló y el motivo quedó escrito al
lado, porque la próxima persona va a querer anclarlo de nuevo.

## Verificación

- **755 pruebas en verde** (antes 753).
- PDF exportado sin glifos faltantes: el exportador se niega si no puede dibujar alguno.
- Ancho del diagrama: 88 caracteres, dentro de lo que entra en el PDF.
