<!--encabezado-grupo-->
> **Archivo:** `respuestas/0001-scaffold-recetario.md`
> **Objetivo:** Registro 0001 — reporte completo del scaffold del Recetario (todo lo realizado).
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
<!--/encabezado-grupo-->

# Registro 0001 · Reporte de bitácora — Scaffold del Recetario

**Fecha:** 2026-11-27 · **Origen:** derivado de `tarea_2_curso_2`. · **Repo:** `github.com/etmunoz/recetario` (privada).

Este reporte documenta **todo** lo realizado para construir el scaffold del "Recetario para Servicios
de Catering" a partir de `tarea_2_curso_2`, siguiendo [`PLAN.md`](../PLAN.md) §5 (Fases 1–6). Estado
final: **scaffold estabilizado, suite verde (143 passed, 10 skipped, 0 fallos)**, listo para el deploy
aislado y para continuar en una nueva sesión.

---

## 0. Resumen en una línea

Se copió la arquitectura completa de tarea_2, se **podaron 7 de los 9 agentes** (quedan `cocinachilena`
+ `administrador`), se **extrajo el RAG** a infraestructura reusable, se **migró la memoria de SQLite a
PostgreSQL** (durable) con **fallback InMem** (tolerancia total), se **rebrandeó** la UI/gateway/monitor,
y se prepararon los **servicios systemd `recetario-*`** y la publicación aislada (`recetario.etmk.cl` +
`monitorrecetario.etmk.cl`). Todo sin tocar el proyecto `t2c2-*` de la VPS.

---

## 1. Fase 1 — Copia de la arquitectura (base)

- `rsync` del árbol de `tarea_2_curso_2` a `proyectos/recetario`, **excluyendo** `.git`, `.venv`, `logs`,
  `__pycache__`, `*.sqlite`, la bitácora de tarea_2, evidencias, `CREDENCIALES.txt`, `langgraph.local.json`.
- El **catálogo de recetas** `data/recetas_cl.sqlite` se copió aparte (es **dato del producto**, va
  versionado; `.gitignore` lo exceptúa de la regla `data/*.sqlite`).
- Se preservaron los documentos ya creados del proyecto (`PLAN.md`, `docs/APRENDIZAJES.md`, `README.md`,
  `.gitignore`).

## 2. Fase 2 — Poda de los 7 agentes

**Eliminados** (directorios, datos y tests propios):
- `src/agente_bioinformatica`, `src/agente_machinelearning`, `src/agente_meteo_mcp`,
  `src/agente_meteorologia`, `src/agente_mlbioinformatica`, `src/agente_reiki`, `src/agente_viajes`.
- `data/reiki/` (documentos del RAG de Reiki). `data/modelos_ds.sqlite` no estaba (excluido por rsync).
- Tests borrados: `test_a2a_viajes`, `test_agente_bioinformatica`, `test_agente_machinelearning`,
  `test_agente_mlbioinformatica`, `test_agente_reiki`, `test_agente_viajes`, `test_bd_modelos`,
  `test_meteo_mcp`, `test_rag_reiki`, `test_swarm`.

**Quedan 2 agentes:** `src/agente_cocinachilena` (funcional) y `src/agente_administrador` (recepción).

**Referencias limpiadas en archivos conservados:**
- `src/coordinador/catalogo.py` — default `A2A_GRAFOS_LOCALES` → `agente_administrador,agente_cocinachilena`.
- `src/coordinador/graph.py` — ejemplos del bloque demo `__main__` a consultas de recetas/recepción.
- `src/coordinador/prompts.py` — ejemplos del system prompt del supervisor a dominio recetario (se
  mantuvo intacta la lógica de ruteo multiagente, pensada para crecer).
- `src/agente_administrador/prompts.py` y `herramientas.py` — ejemplos a `agente_cocinachilena`.
- `src/fichas.py` — `FICHAS` reducido a las 2 agent cards.
- `langgraph.json` — de 9 grafos a **2** (`agente_cocinachilena`, `agente_administrador`).

## 3. Fase 3 — RAG extraído a infraestructura reusable

- Nuevo paquete **`src/rag/`** (`rag.py` + `__init__.py`) generalizado desde `agente_reiki/rag.py`,
  **desacoplado** del agente: índice configurable (`REDIS_INDEX`, def. `recetario_rag`), carpeta de
  documentos `data/rag` (`RAG_DOCS`), backends **local** (InMemoryVectorStore, persiste a `logs/rag.json`)
  o **redis** (RediSearch). API pública intacta: `cargar()`, `buscar()`, `disponible()`.
- `tools/cargar_rag_reiki.py` → reescrito como **`tools/cargar_rag.py`** usando `src.rag`.
- **Capacidad conservada para después:** hoy **ningún agente** consulta el RAG; queda la infraestructura
  lista para un futuro agente de recetas sobre documentos (backlog `PLAN.md` §8).

## 4. Fase 4 — Configuración del coordinador y entorno

- **`.env.example`** (local) reescrito: `A2A_BASE=http://127.0.0.1:2024`,
  `A2A_GRAFOS_LOCALES=agente_administrador,agente_cocinachilena`, puertos **8810/8811/8812**, SMTP/MAIL a
  `recetario@etmk.cl`, `PG_DSN` comentado (local usa InMem), y **RAG/MCP comentados** (futuro).
- Checkpointer del coordinador (`src/coordinador/graph.py`): ya venía con **`PostgresSaver` primario
  (con `PG_DSN`, pool `timeout=5`) + `InMemorySaver` fallback** — se mantuvo (es justo lo pedido).
- Los 2 grafos de `langgraph.json` compilan con `create_agent` **sin checkpointer** (patrón obligatorio:
  un checkpointer propio tumba a `langgraph-api`).

## 5. Fase 4b — Memoria migrada a PostgreSQL + fallback InMem (tolerancia total)

Reescrito **`src/memoria/bd.py`** de `sqlite3` a **`psycopg`** conservando **todas** las funciones
públicas (`guardar_mensaje`, `ultimo_agente`, `guardar_perfil`, `obtener_perfil`, `guardar_nombre`,
`obtener_nombre`, `historial`, `historial_reciente`, `registrar_destinatario`, `baja_destinatario`,
`listar_destinatarios`, `es_destinatario_permitido`, `correo_de_usuario`, `registrar_despacho`,
`despachos`, `registrar_acceso`, `accesos`, `resumen_accesos`, `registrar_evento`, `eventos`) + una nueva
`estado()` (backend activo/durable, para el monitor/diagnóstico).

Diseño de tolerancia total:
- **Primario PostgreSQL** (durable): una conexión por operación vía `PG_DSN`; `CREATE TABLE IF NOT EXISTS`
  idempotente; `RETURNING id`.
- **Fallback InMem** (volátil): si la **conexión a Postgres falla** (o no hay `PG_DSN`), degrada a un
  **SQLite `:memory:`** singleton del proceso y sigue operando (sin persistir hasta que Postgres vuelva).
- Capa `_Db` unifica ambos: SQL con placeholders `%s` (se traducen a `?` en InMem), acceso a filas por
  nombre (`fila["col"]`) y `ON CONFLICT`/`excluded` (compatibles con Postgres y SQLite ≥3.24).

**Fuera de alcance (se quedan en SQLite, por decisión del `PLAN.md` §3.5):** catálogo de recetas
`data/recetas_cl.sqlite` (producto), `config.sqlite` (ajustes) y `usuarios.sqlite` (login). Moverlos es
backlog.

Tests de memoria adaptados (`test_tarea2.py`, `test_agente_administrador.py`): se fuerza el **fallback
InMem** con `PG_DSN=""` + `importlib.reload(bd)` (hermético, sin Postgres; store vacío por test).
`test_tarea2.py` se reescribió a la realidad del recetario (2 fichas, `listar_agentes` = 1, correo con
agente `cocinachilena`, nuevos tests `estado()`/perfil); `test_correo` se hizo hermético limpiando SMTP.
`test_resiliencia_a2a.py` reetiquetado a `agente_cocinachilena` (que sí tiene réplica local).

## 6. Fase 5 — Rebranding de UI y documentación

**Código (UI/servicios):**
- `src/canales/web.py` — títulos, cabeceras, textos de bienvenida/onboarding, mapa de íconos (2 agentes),
  hint del correo (`recetario@etmk.cl`), defaults de puerto (`WEB_PORT=8811`, `API_BASE=:8810`), login.
- `src/canales/monitor.py` — títulos y avisos (reiniciar `recetario-langgraph`/`recetario-api`),
  default `MONITOR_PORT=8812`.
- `src/api/app.py` — título del gateway FastAPI.
- `src/canales/correo.py` — `MAIL_FROM` por defecto `recetario@etmk.cl`.
- El texto de auto-presentación del `administrador` (dice «tarea2curso2») se **dejó tal cual** (rebrand en
  backlog, `PLAN.md` §8 / `docs/MEJORAS_FUTURAS.md`).

**Documentación** (reescrita/actualizada con la realidad del recetario y línea de origen):
- `README.md` (reescrito), `ARQUITECTURA.txt` (diagrama ASCII a 2 agentes + nota de memoria),
  `LEAME.txt`, `AGENTS.md`, `CONVENCIONES.md`, `docs/ARQUITECTURA.md`, `docs/MEJORAS_FUTURAS.md`,
  `docs/decisiones/ADR-0001-memoria-corto-plazo.md`.

## 7. Fase 6 — Despliegue aislado (artefactos)

- **5 units systemd** nuevos `deploy/systemd/recetario-{langgraph,api,web,monitor,fichas}.service`
  (puertos **2026/8810/8811/8812**, `EnvironmentFile=/etc/recetario.env`, `WorkingDirectory=.../recetario`).
  Se borraron los `t2c2-*.service`.
- **`deploy/recetario.env.example`** (plantilla de `/etc/recetario.env`): `PG_DSN` **activa** (rol/base
  `recetario`), `A2A_BASE=:2026`, puertos nuevos, SMTP/MAIL `recetario@etmk.cl`, y **RAG/MCP comentados**.
- `deploy/deploy_local_a_vps.sh` — destino remoto `recetario/` y reinicio de servicios `recetario-*`.
- `deploy/README-T2.md` → **`deploy/README-RECETARIO.md`** (guía de deploy reescrita: rol/base Postgres,
  publicación de los 2 sitios con proxy + SSL + Force-HTTPS + HSTS).
- `deploy/CHECKLIST-ACTIVACION.md` y `deploy/set_redis_url.sh` actualizados.

## 8. Dependencias

- `pyproject.toml` / `requirements.txt`: **+** `psycopg[binary]>=3.2`, `psycopg-pool>=3.2`,
  `langgraph-checkpoint-postgres>=3.2,<4`; **–** `langgraph-swarm` (el swarm/viajes se podó).
  Combo instalado verificado: **checkpoint-postgres 3.2.1 + checkpoint 4.3.1** (compatible).
- `uv sync` + `uv lock` OK. Se eliminó `main.py` (era CLI exclusiva del agente `meteo_mcp`).

## 9. Verificación

```bash
uv sync
.venv/bin/python -m pytest tests/ -q      # 143 passed, 10 skipped, 0 fallos
python3 -m compileall -q src tests tools  # OK
```

- Suite verde. Los 10 *skipped* requieren `GOOGLE_API_KEY`/red (se saltan sin clave).
- Nota: correr la suite con un `.env` local que tenga `PG_DSN` hacia un Postgres inalcanzable puede dejar
  *warnings* de "pool thread" al cerrar (artefacto del pool del checkpointer; benigno; en CI sin `.env`
  no ocurre).
- Grep final: **no** quedan `t2c2-*`, puertos `2025/8796/8797/8798`, ni referencias a agentes podados en
  el código funcional. Las menciones a `tarea_2_curso_2` / 7 agentes aparecen solo en contexto histórico
  de **origen/poda**.

## 10. Pendiente / backlog (para la nueva sesión)

Ver `PLAN.md` §8 y `docs/MEJORAS_FUTURAS.md`. Lo principal:
1. **Deploy real** en la VPS: `bash deploy/deploy_local_a_vps.sh`; crear rol/base `recetario` en el
   PostgreSQL compartido y rotar la clave; escribir `/etc/recetario.env`; instalar/activar los 5 units
   `recetario-*`; publicar `recetario.etmk.cl` + `monitorrecetario.etmk.cl` en ISPConfig (lo hace el
   usuario con guía puntual).
2. **Rebrand** de `agente_cocinachilena → agente_recetario` y del texto del `administrador`.
3. **RAG de recetarios** sobre documentos (ya está la infra en `src/rag/`): sumar un agente que lo use.
4. Incorporar servicios con **Redis/MCP** (librerías y adaptador ya presentes).
5. Tools de la entrega de tarea_2 que quedaron como estaban (no los usa el recetario): `coordinador_web.py`,
   `evidencia_robustez.py`, `empaquetar_entrega.py`, `monitor_puente.py`/`monitor_web.py` (default de
   título) — repasar o retirar si no aplican.

## 11. Archivos clave (mapa rápido)

| Área | Ruta |
|---|---|
| Agente funcional | `src/agente_cocinachilena/` + `data/recetas_cl.sqlite` |
| Recepción | `src/agente_administrador/` |
| Coordinador/supervisor | `src/coordinador/` (checkpointer Postgres+InMem en `graph.py`) |
| Gateway | `src/api/app.py` (:8810) |
| Web + voz | `src/canales/web.py` (:8811) |
| Monitor | `src/canales/monitor.py` (:8812) |
| Correo | `src/canales/correo.py` |
| Memoria (Postgres+InMem) | `src/memoria/bd.py` |
| RAG (infra futura) | `src/rag/` |
| Fichas | `src/fichas.py` (2) · `langgraph.json` (2) |
| Deploy | `deploy/systemd/recetario-*.service` · `deploy/recetario.env.example` · `deploy/README-RECETARIO.md` |
| Plan y aprendizajes | `PLAN.md` · `docs/APRENDIZAJES.md` |
