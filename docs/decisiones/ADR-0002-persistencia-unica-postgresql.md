<!--encabezado-grupo-->
> **Archivo:** `docs/decisiones/ADR-0002-persistencia-unica-postgresql.md`  
> **Objetivo:** ADR-0002 · Toda la persistencia en PostgreSQL (esquema propio) con fallback volátil  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261129 1550 · **Última modificación:** 20261129 1609
<!--/encabezado-grupo-->

# ADR-0002 · Toda la persistencia en PostgreSQL (esquema propio) con fallback volátil

**Estado:** aceptada · **Fecha:** 2026-11-29 · Sucede a [`ADR-0001`](ADR-0001-memoria-corto-plazo.md),
que cubría solo el checkpointer del coordinador.

## Contexto

`plan_scaffold_20261127_1135.md` §3.5 llevó a PostgreSQL el checkpointer y el store de memoria conversacional, pero dejó
**fuera de v1** tres almacenes en SQLite: `config.sqlite` (almacén de config **y** estado de la clave
Gemini), `usuarios.sqlite` (login) y `data/recetas_cl.sqlite` (catálogo de recetas, versionado en git).

Quedarse ahí tenía costos reales: tres archivos que hay que respaldar aparte, un catálogo binario
versionado en git que ensucia los diffs, y —sobre todo— el **login en un archivo local**, el dato más
sensible del sistema, fuera de la base que sí se respalda.

Además, dos hechos del entorno obligan a ser cuidadosos:

1. El PostgreSQL del VPS es una instancia **compartida y en producción**: la usan `portalweb`, `t2c2` y
   `tfc2`, todas con sus tablas en `public`.
2. Durante esta misma migración, una corrida de tests con un `.env` de desarrollo apuntando a un
   `PG_DSN` alcanzable **escribió cuatro tablas en el `public` de otra base**. El accidente fue inocuo
   (una base de pruebas), pero demostró que "rol y base dedicados" no alcanzan como aislamiento.

## Decisión

1. **Toda la persistencia vive en PostgreSQL.** Cinco almacenes: memoria conversacional, config, estado
   de la clave Gemini, usuarios del login y catálogo de recetas. Más el checkpointer del coordinador.
   **No queda ningún archivo `.sqlite`.** `sqlite3` sobrevive únicamente como motor **en RAM** del
   fallback (`:memory:`), que no persiste nada.
2. **Un motor común:** `src/memoria/almacen.py`. Cada módulo declara su DDL y obtiene un `Almacen` con
   PostgreSQL primario y fallback volátil. El SQL se escribe con placeholders `%s` y se traduce a `?`
   para el fallback, así cada almacén tiene una sola implementación.
3. **Aislamiento en dos capas:** rol/base dedicados `recetario` **y** un **esquema propio**
   (`PG_SCHEMA`, def. `recetario`), creado solo y fijado por conexión con `SET search_path`. Nunca se
   escribe en `public` — tampoco el checkpointer, cuyo pool recibe `options=-c search_path=<esquema>`.
4. **La data histórica se traslada, no se re-siembra:** `tools/migrar_sqlite_a_postgres.py` lee los
   `.sqlite` existentes y copia sus filas, **preservando salt y hash** de cada clave. Hace *dry-run* por
   defecto, exige `--aplicar`, se niega a correr sin `PG_DSN` alcanzable y es idempotente.
5. **El login es la única excepción al fallback.** Ver abajo.
6. **La suite es hermética por construcción:** `tests/conftest.py` vacía `PG_DSN` para todos los tests.

## El login: por qué no usa el fallback normal

Los demás almacenes degradan a un store volátil **vacío** y siguen operando. Con credenciales eso sería
un downgrade de seguridad: un store vacío haría que `seed()` repoblara a todos con la `CLAVE_INICIAL`,
o sea que **una caída de Postgres reinstauraría la clave inicial del grupo**.

Se distinguen dos situaciones:

| Situación | Comportamiento |
|---|---|
| **Sin `PG_DSN`** (desarrollo local, tests) | El store volátil es el almacén legítimo: lectura y escritura completas. |
| **Con `PG_DSN` pero Postgres caído** | Valida contra una **caché de solo lectura** (salt+hash, poblada desde Postgres en cada lectura durable y precalentada al arrancar). **Rechaza** altas, cambios y resets de clave. |

Así, durante una caída: quien ya se autenticó sigue entrando, nadie pierde un cambio de clave a medias y
la `CLAVE_INICIAL` no revive. Verificado en `tests/test_persistencia_postgres.py`.

## Consecuencias

**A favor**

- Un solo lugar que respaldar; el dato más sensible (claves) queda en la base respaldada.
- Sin binarios en git: el catálogo se siembra desde los diccionarios de `bd_recetas.py`, que son la
  fuente de verdad, o se migra desde el SQLite heredado.
- El aislamiento por esquema hace **imposible** repetir el accidente: un `PG_DSN` mal apuntado, en el
  peor caso, crea un esquema `recetario` en la base equivocada, sin tocar las tablas de nadie.
- Tolerancia total real: ninguna caída de Postgres deja el sistema sin servicio.

**En contra / a vigilar**

- El catálogo pasó de un archivo local a consultas a la base: `recetas_por_restriccion` cuesta ~20
  costeos, cada uno con sus consultas. En `localhost` es despreciable; si llegara a notarse, cachear.
- Con `PG_DSN` configurado pero Postgres caído, **nadie que no esté en la caché puede entrar**. Es
  deliberado: la alternativa era degradar las credenciales.
- Un `PG_SCHEMA` distinto por error deja los datos "invisibles" (están, en otro esquema). El monitor
  muestra el esquema activo en el estado de cada almacén.

## Alternativas descartadas

- **Dejar config/usuarios/catálogo en SQLite** (el plan original): tres respaldos, claves fuera de la
  base, catálogo binario en git.
- **Rol/base dedicados sin esquema propio:** no previene el accidente que ya ocurrió.
- **Fallback volátil completo para el login:** reinstaura la `CLAVE_INICIAL` en cada caída.
- **Fail-closed puro para el login** (sin caché): una caída de Postgres dejaría el sitio inservible.
- **Reemplazar `sqlite3 :memory:` por estructuras en Python** para el fallback: habría que reimplementar
  JOINs, `LIKE` y `ORDER BY` sin ganar durabilidad. Si se quiere borrar la dependencia por completo,
  queda como trabajo futuro.
