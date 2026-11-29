<!--encabezado-grupo-->
> **Archivo:** `respuestas/0002-persistencia-postgresql.md`
> **Objetivo:** Registro 0002 — reporte: persistencia única en PostgreSQL, esquema propio y migración de datos
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 1550 · **Última modificación:** 20261129 1550
<!--/encabezado-grupo-->

# Registro 0002 · Toda la persistencia en PostgreSQL (esquema propio)

Prompt: [`prompts_ejecutados/0002-persistencia-postgresql.md`](../prompts_ejecutados/0002-persistencia-postgresql.md).
Decisión formal: [`docs/decisiones/ADR-0002`](../docs/decisiones/ADR-0002-persistencia-unica-postgresql.md).

## 1. Qué se migró

| Almacén | Antes | Ahora |
|---|---|---|
| Memoria conversacional | PostgreSQL (ya migrado) | PostgreSQL · `src/memoria/bd.py` |
| Almacén de config | `config.sqlite` | PostgreSQL · tabla `config` |
| Estado de la clave Gemini | `config.sqlite` | PostgreSQL · tabla `estado` |
| Usuarios del login | `usuarios.sqlite` | PostgreSQL · tabla `usuarios` |
| Catálogo de recetas | `data/recetas_cl.sqlite` (versionado) | PostgreSQL · `recetas`/`ingredientes`/`receta_items` |
| Checkpointer del coordinador | PostgreSQL (`public`) | PostgreSQL **en el esquema propio** |

**No queda ningún archivo `.sqlite`.** `sqlite3` sobrevive solo como motor en RAM del fallback volátil.

## 2. Archivos tocados

**Nuevos:** `src/memoria/almacen.py` (motor común PG + fallback), `tools/migrar_sqlite_a_postgres.py`,
`tests/conftest.py`, `tests/test_persistencia_postgres.py`, `docs/decisiones/ADR-0002-…md`.

**Reescritos:** `src/config/ajustes.py`, `src/config/estado.py`, `src/config/usuarios.py`,
`src/agente_cocinachilena/bd_recetas.py`, `tools/reset_evaluador.py` (apuntaba a un SQLite que ya no
existía). **Ajustados:** `src/memoria/bd.py` (−100 líneas: su maquinaria pasó al motor común),
`src/coordinador/graph.py` (checkpointer dentro del esquema), `.env.example`, `.gitignore`,
`deploy/recetario.env.example`, `deploy/README-RECETARIO.md`, `README.md`, `AGENTS.md`, `LEAME.txt`,
`ARQUITECTURA.txt`, `PLAN.md`, `docs/ARQUITECTURA.md`, `docs/MEJORAS_FUTURAS.md`, `docs/APRENDIZAJES.md`.

## 3. Aislamiento (la instancia del VPS está en producción)

Dos capas: **rol/base dedicados `recetario`** + **esquema propio** (`PG_SCHEMA`, def. `recetario`),
creado solo y fijado por conexión con `SET search_path`. El pool del checkpointer recibe
`options=-c search_path=<esquema>`. **Nunca** se escribe en `public`.

Verificado contra el PostgreSQL del Mac: con `PG_SCHEMA=recetario_prueba` las tablas se crearon en
`recetario_prueba.*` y `public` quedó intacto.

## 4. Migración de la data histórica

`tools/migrar_sqlite_a_postgres.py` **traslada filas** (no re-siembra), preservando salt y hash.
Dry-run por defecto, exige `--aplicar`, se niega sin `PG_DSN` alcanzable, imprime base y esquema de
destino, idempotente. La memoria conversacional es **opt-in** (`--memoria`): suele ser historial de otro
producto. Probado de punta a punta: 2 usuarios + 1 config + catálogo (20/37/106) migrados, y después
**la clave personal de cada usuario seguía sirviendo** (`verificar()` → True), con rol y `debe_cambiar`
intactos.

Data disponible para migrar en la VPS (`~/tarea_2_curso_2/`): `usuarios.sqlite` **6 usuarios**,
`config.sqlite` (config 1 + estado 1), `data/recetas_cl.sqlite` (20/37/106), y
`logs/memoria.sqlite` (conversaciones 586, accesos 373, eventos 37, despachos 10, destinatarios 3,
perfiles 1) si se decide llevarla.

## 5. Política del login ante una caída de PostgreSQL

Única excepción al fallback genérico (un store vacío haría que `seed()` repoblara a todos con la
`CLAVE_INICIAL`). Comportamiento verificado:

| | Sin `PG_DSN` | Con `PG_DSN` y Postgres caído |
|---|---|---|
| Login | store volátil completo | valida contra **caché de solo lectura** |
| Cambiar/resetear/crear clave | sí | **rechazado** |
| `seed()` con `CLAVE_INICIAL` | sí | **rechazado** (la inicial no revive) |

## 6. Verificación

```bash
.venv/bin/python -m pytest -q          # 148 passed, 10 skipped  (143 antes + 5 nuevos)
.venv/bin/python -m compileall -q src tests tools   # OK
```

- La suite es **hermética por construcción**: `tests/conftest.py` vacía `PG_DSN` para todos los tests.
- Comprobado que tras el arnés la base de pruebas no recibe escrituras (mismas 14 tablas que antes).

## 7. Incidente (y por qué existe el arnés)

Antes de crear `tests/conftest.py`, una corrida de la suite con el `.env` local —cuyo `PG_DSN` apuntaba
a la base **`t2c2`** del Mac, heredado de tarea_2— **escribió 4 tablas en el `public` de esa base**:
`config` (0 filas), `recetas` (20), `ingredientes` (37), `receta_items` (106). Base de pruebas, sin
pérdida de datos: las tablas de tarea_2 (`checkpoint_*`, `conversaciones`, `accesos`, `despachos`,
`destinatarios`, `perfiles`) no se tocaron. **Quedan pendientes de borrar** (requiere el OK del usuario):

```sql
DROP TABLE public.recetas, public.ingredientes, public.receta_items, public.config;
```

De ahí salieron dos defensas: el **esquema propio** y el **arnés hermético**. Ambas lecciones están en
`docs/APRENDIZAJES.md` §2b.

## 8. Hallazgo: `tools/aplicar_encabezados.py` daña archivos

El tool **no es idempotente** como afirma `CONVENCIONES.md` §1: reemplaza el `Objetivo:` escrito a mano
por la primera línea del docstring (o por un genérico `"<archivo> del proyecto."`), **borra** las líneas
`Proyecto:`/`Origen:` y trunca textos a media frase. Tocó 97 archivos; se revirtieron 58 que solo
cambiaban por la fecha y se restauraron a mano los `Objetivo:` dañados. **No volver a correrlo sin
arreglarlo** (anotado en `docs/MEJORAS_FUTURAS.md`).

## 9. Despliegue a la VPS — HECHO el 2026-11-29

Antes de desplegar se verificó de quién eran las 4 tablas contaminadas (el usuario advirtió que otras
apps manejan recetas). **`trabajofinalcurso2` usa los mismos nombres de tabla y la misma base `t2c2` en
su `.env` local**, así que se comprobó con tres huellas estructurales: `receta_items` **sin clave
primaria** (la DDL de tfc2 define `PRIMARY KEY (receta, ingrediente)`), columnas de recetario
(`porciones_base`/`precio_clp`, no `cocina`/`alergenos`/`kcal`) y **cero rastro de tfc2** en esa base
(sin `usuarios`, `estado` ni su tabla `_ping`). Eran mías. Se respaldaron con `pg_dump` a
`~/respaldos/respaldo_4_tablas_t2c2_20261129-1628.sql` y se borraron; `t2c2.public` quedó con sus 10
tablas originales.

| Paso | Resultado |
|---|---|
| rsync del código | 104 archivos, sin `.env`, SQLite ni bitácora |
| `uv sync` en la VPS | 31 s · Python 3.13.18 · psycopg 3.3.9 · checkpoint-postgres 3.2.1 + checkpoint 4.3.1 |
| Suite en la VPS | 144 passed, 14 skipped |
| `/etc/recetario.env` | generado **desde `/etc/t2c2.env`**; `API_KEY` y clave de Postgres nuevas (44/32 chars, generadas en el server) |
| Rol/base `recetario` | creados por el usuario con la clave ya presente en el env (por stdin, sin exponerla) |
| Migración | 6 usuarios + config + estado + catálogo 20/37/106 |
| 5 servicios systemd | `active`; puertos 2026/8810/8811/8812 escuchando |
| Gateway | `/salud` ok · `/agentes` 401 sin clave, 200 con clave (2 agentes) |
| Consulta real | ruteó a cocinachilena y costeó el pastel de choclo con datos de PostgreSQL |
| Sitios | `recetario.etmk.cl` 302 → `/login` 200 · `monitorrecetario.etmk.cl` 401 (Basic) · HSTS + X-Frame-Options + nosniff |
| **Aislamiento** | **15 tablas, todas en el esquema `recetario`; `public` con 0** — incluidas las `checkpoint_*` de PostgresSaver |

## 10. Pendiente

1. **Buzón `recetario@etmk.cl`**: lo crea el usuario en ISPConfig. Hoy despacha como
   `tarea2curso2@etmk.cl` (provisorio, heredado del env de tarea_2).
2. **Historial conversacional de tarea_2** (586 conversaciones, 373 accesos, 37 eventos, 10 despachos,
   3 destinatarios): NO migrado, a la espera de decisión. Se trae con `--memoria`.
3. **RAM**: 797 MB disponibles con los 4 stacks arriba. Si aprieta, detener `clamd` (≈1 GB).
4. Usuario **`profesor`** heredado de tarea_2: se dejó; se borra desde `/usuarios` del monitor.
5. `recetario.config` heredó un **`REDIS_URL`** de tarea_2: inocuo hoy (ningún agente usa RAG), útil
   cuando se active el RAG del backlog.
6. `src/canales/web.py` no implementa `do_HEAD`: una petición HEAD responde **501** (los GET están bien).
   Afecta solo a monitores externos que sondeen con HEAD.
7. Arreglar `tools/aplicar_encabezados.py` (ver §8).
8. Backlog de `docs/MEJORAS_FUTURAS.md`: rebrand del `administrador` y del prompt de `cocinachilena`
   (todavía deriva a agentes podados), RAG sobre documentos, nuevos agentes.
9. Portar el aislamiento por esquema a **`trabajofinalcurso2`**: su `.env` local apunta a la base `t2c2`
   y usa los mismos nombres de tabla que tarea_2, sin `search_path` propio.
