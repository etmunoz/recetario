> **Archivo:** `resultados/0074-suite-hermetica-sin-clave.md`
> **Objetivo:** Resultado de hacer la suite independiente de la clave del modelo
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 0240 · **Última modificación:** 20261218 0240

# 0074 · La suite, hermética respecto del modelo · resultado

## El arreglo

En `tests/conftest.py`, **a nivel de módulo**, una clave de juguete para `GOOGLE_API_KEY` y
`GEMINI_API_KEY`.

Tres decisiones dentro de eso, y ninguna es obvia:

**Va a nivel de módulo, no en un fixture.** Un `import` en la cabecera de un archivo de pruebas
ocurre al **recolectar**, antes de que corra cualquier fixture. Hoy los imports del archivo que
fallaba son perezosos y un fixture habría bastado; mañana alguien escribe uno arriba y el arreglo
deja de servir sin que nada avise.

**Se pisa el valor en vez de rellenarlo sólo si falta.** Es lo que hace que la suite corra
**idéntica** con `.env` y sin él — que era justamente el defecto— y, de paso, **ninguna prueba puede
hacer una llamada real y cobrada** aunque alguien la escriba por error. El conjunto de consultas de
referencia, que sí gasta, vive fuera de la suite a propósito.

**Es el mismo criterio que `PG_DSN`,** que el `conftest` vacía desde el 2026-11-29 porque una corrida
con un `.env` heredado escribió cuatro tablas en la base de otro proyecto. La hermeticidad del
almacenamiento ya estaba resuelta así; faltaba la del modelo.

## La medición, en los dos sentidos

| Corrida | Antes | Después |
|---|---|---|
| Como CI (`GOOGLE_API_KEY=` vacía) | **4 failed**, 36 passed *(en el archivo afectado)* | **556 passed**, 10 skipped |
| Como en local (con el `.env` real) | 555 passed | **556 passed**, 10 skipped |

Reproducirlo en local tuvo su truco: con la variable **ausente** la suite pasa igual, porque
`dotenv` la rellena desde el `.env`. Hay que presentarla **vacía** —presente y sin valor— para que
`dotenv` no la pise. Es el mismo matiz que ya costó tiempo con el cargador de `.env` en el registro
0066.

## La prueba, verificada por mutación

`test_la_suite_corre_con_una_clave_de_juguete_y_no_con_la_real` fija **las dos mitades**: que haya
clave —para que el import no reviente— y que **no sea la de verdad** —para que ninguna prueba pueda
gastar—. Quitar la línea del `conftest` la hace fallar.

## Lo que queda abierto

| Qué | Por qué no se hizo |
|---|---|
| `cifras de la documentación` sigue en `NO SÉ` en CI | el verificador vive en `etmunoz/ingenieria`, **privado**: hace falta un token, y eso es decisión del PM sobre un secreto y sobre una dependencia entre repositorios |

Mientras esa comprobación siga saliendo `2`, **CI va a seguir en rojo** aunque todo lo demás esté
bien — y eso reproduce exactamente la condición que dejó pasar cuatro fusiones sin mirar.
