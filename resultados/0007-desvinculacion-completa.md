<!--encabezado-grupo-->
> **Archivo:** `resultados/0007-desvinculacion-completa.md`
> **Objetivo:** Registro 0007 — reporte: cierre de los vínculos con tarea_1_curso_2 y tarea_2_curso_2
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2230 · **Última modificación:** 20261129 2230
<!--/encabezado-grupo-->

# Registro 0007 · Desvinculación completa de los proyectos de origen

Prompt: [`prompts_ejecutados/0007`](../prompts_ejecutados/0007-desvinculacion-completa.md) ·
Evidencia: [`evidencias/0007-desvinculacion/`](../evidencias/0007-desvinculacion/)

## 1. Qué había quedado mal, y por qué

El registro 0003 cerró la independencia **de infraestructura**: base y esquema propios, ACL cerrada,
puertos, servicios, `EnvironmentFile`, buzón, cookie y cabecera `Server`. Todo eso está verificado.

Lo que **no** se hizo fue extender ese criterio a los **metadatos y al código**. Peor: el defecto de
`pyproject.toml` se había reportado en la primera revisión del proyecto y se volvió a mencionar como
hallazgo varias veces sin cerrarse nunca. Reportar no es cerrar.

## 2. Los nueve vínculos reales, cerrados

| # | Dónde | Qué decía | Ahora |
|---|---|---|---|
| 1 | `pyproject.toml` | `name = "tarea-1-curso-2"` | `recetario` |
| 2 | `pyproject.toml` | descripción de un «agente de viajes» | la del Recetario |
| 3 | `pyproject.toml` | `requires-python = ">=3.11"` | `>=3.13`, que es la real |
| 4 | `uv.lock` | arrastraba el nombre viejo | regenerado |
| 5 | `src/agente_administrador/prompts.py` | **el agente se presentaba como «tarea2curso2» ante el usuario** | Agente Administrador del Recetario |
| 6 | `src/fichas.py` | la *agent card* publicada decía «se llama tarea2curso2» | ídem |
| 7 | `tools/monitor_puente.py` | apuntaba por defecto al home de **otro usuario** del servidor (`web1/etmkuseragente/tarea_1_curso_2/logs/`) | sin valores por defecto: el modo remoto no arranca sin configuración explícita |
| 8 | `tools/empaquetar_entrega.py` | empaquetaba con el nombre `tarea_1_curso_2` | `recetario` |
| 9 | `src/coordinador/a2a.py` | citaba `src/consumidor/a2a_cliente.py`, que no existe acá | referencia corregida |

Más: `tests/test_tarea2.py` → `tests/test_base.py` (con `git mv`, preservando historia).

**Los dos de fondo** son el 5 y el 6 —un usuario preguntaba «¿quién eres?» y el sistema respondía con
el nombre de otro proyecto— y el 7, que es el único que tocaba de verdad a otro proyecto: una ruta por
defecto al home de otra cuenta del servidor.

## 3. Dos afirmaciones que habían quedado falsas

El barrido las encontró, y son el defecto de «documentación que miente»:

- `deploy/CHECKLIST-ACTIVACION.md` seguía diciendo que el correo despachaba como
  `tarea2curso2@etmk.cl`. Es falso desde que se creó el buzón propio (registro 0003).
- `docs/MEJORAS_FUTURAS.md` §4 seguía listando como pendiente el rebrand del administrador, que
  acababa de hacerse. Ahora figura como hecho, junto con el prompt de `cocinachilena`.

## 4. Lo que queda mencionando el origen, y por qué es legítimo

`README.md`, `AGENTS.md`, `LEAME.txt`, `docs/ARQUITECTURA.md`, `CONVENCIONES.md`, los ADR y la bitácora
citan `tarea_2_curso_2` como **origen** del proyecto: es historia declarada, no dependencia. Los
archivos de `deploy/` dicen «aislado de `t2c2-*`», que es precisamente la afirmación de independencia.
Y `tools/migrar_sqlite_a_postgres.py` nombra la ruta de origen porque **es su insumo**.

Borrar esas menciones no haría al proyecto más independiente: lo haría menos honesto sobre de dónde
viene.

## 5. Verificación

- Barrido `git grep` sobre todo el árbol: **sin coincidencias funcionales** en código, herramientas,
  despliegue ni manifiestos.
- Identidad del agente comprobada **en ejecución**, no leyendo el archivo: el prompt y la *agent card*
  nombran al Recetario.
- Suite: **151 pasan, 10 se saltan.**

## 6. Lo que queda pendiente de decidir

`tools/monitor_puente.py` es un backoffice del «puente A2A» de tarea_1, que el Recetario **no tiene**.
Se le quitó el vínculo, pero la herramienta entera sobra. No se borró porque la regla es que «sin uso»
no es «muerto» y la baja la decide el PM: queda anotada con los otros cinco scripts sin consumidor para
el paso 7 de la adopción.
