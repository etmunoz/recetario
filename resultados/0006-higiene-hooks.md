<!--encabezado-grupo-->
> **Archivo:** `resultados/0006-higiene-hooks.md`
> **Objetivo:** Registro 0006 — reporte del paso 2: higiene del repositorio y hooks instalados
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2130 · **Última modificación:** 20261129 2130
<!--/encabezado-grupo-->

# Registro 0006 · Higiene del repositorio y hooks

Prompt: [`prompts_ejecutados/0006`](../prompts_ejecutados/0006-higiene-hooks.md) ·
Evidencias: [`evidencias/0006-higiene/`](../evidencias/0006-higiene/) ·
Registro de adopción: [`docs/adopcion_ingenieria.md`](../docs/adopcion_ingenieria.md)

## 1. Revisión de lo versionado — limpio

Se buscó en el árbol trackeado **y en los 25 commits del historial**. **No hay ningún secreto real.**
Todo lo que coincide con los patrones es: plantillas (`cambia-esta-clave`, `la-clave-rotada`),
documentación enmascarada con `***`, y la clave falsa `AIzaSy…rstuv` con la que los tests verifican que
el guardrail de salida **redacta** claves. El único archivo de entorno que estuvo versionado alguna vez
es `.env.example`. Cero artefactos generados versionados.

Cinco scripts sin consumidor quedaron **anotados, no borrados** — se deciden en el paso 7: «sin uso» no
es «muerto».

## 2. `.gitignore` saneado — cada patrón declara en qué dirección puede fallar

Reescrito en tres grupos, con el motivo escrito en el propio archivo:

| Grupo | Criterio |
|---|---|
| **Sin anclar a propósito** (`.env`, `*.sqlite`, `logs/`, `credenciales/`, …) | Protegen secretos o datos: si fallan, que fallen **excluyendo de más** |
| **Anclados a la raíz** (`/.venv/`, `/dist/`, …) | Excluir de más podría **ocultar un módulo real** con el mismo nombre |
| **Ruido de herramientas** (`__pycache__/`, `.pytest_cache/`, …) | Sin anclar: no hay módulo que pueda llamarse así |

Se agregaron `.pytest_cache/`, `.ruff_cache/` y `.mypy_cache/`, que no estaban.

**Verificado con un clon limpio**, no leyendo: 133 archivos, todo lo esencial presente, sin `.env` ni
`credenciales/`, y la suite corre ahí con **código de salida 0** (147 pasan, 14 se saltan — los cuatro
skips extra son los tests que dependen de un `.env`, que el clon correctamente no trae).

## 3. Hooks instalados

`core.hooksPath` apunta a `.githooks/`, versionada: los hooks se revisan como código y no hay que
re-copiarlos tras cada clon. Los tres —`pre-commit`, `pre-push`, `post-commit`— quedaron en **`100755`
en el índice**, que es lo que importa: en Linux y macOS git omite un hook sin bit de ejecución **sin
avisar**. Se agregó `.gitattributes` para fijar los finales de línea en el repositorio.

`.githooks/comprobaciones` declara **solo lo que el proyecto tiene de verdad**: compila, pruebas, modos
de los hooks y bitácora completa. No se declararon comprobaciones de linter ni de tipos porque el
proyecto no los tiene: devolverían «no sé», y eso no protege, solo parece.

**`compila` daba verde en un repositorio vacío** y se corrigió. `compileall` sobre carpetas
inexistentes tiene éxito, así que la comprobación afirmaba algo sobre la nada. Ahora se niega con «no
sé». Lo detectó `ingenieria chequeos_sin_mirar`, no la lectura del archivo.

## 4. El hook de secretos — probado intentando commitear

No se dio por bueno leyéndolo. Cuatro señuelos, con una clave **inventada** (las de ejemplo de los
proveedores están en las listas de excepción de los escáneres: medirían el señuelo, no el hook):

| Señuelo | Qué camino mide | Resultado |
|---|---|---|
| `GOOGLE_API_KEY = "AIza…"` | La regla del **nombre sensible** | **Frenado** |
| `valor = "AIza…"` | La regla **por forma**: el nombre no ayuda | **Frenado** |
| La clave suelta en un `.md` | Que la regla por forma valga **fuera del código** | **Frenado** |
| Archivo en Latin-1 | El control de **codificación** UTF-8 | **Frenado**, nombrando el archivo |

Si frenara el primero y pasara otro, el hook frenaría *un caso*, no los secretos.

## 5. Lo que quedó pendiente de decidir

1. **gitleaks no está instalado.** Intenta correr por Docker, que no está levantado, y el hook lo
   **avisa** en amarillo. Hoy protege un solo motor —el revisor del manual, que frenó los cuatro
   señuelos—, así que la cobertura es real, pero es uno y no dos. Decisión del PM: `brew install
   gitleaks`, o aceptar un motor con el motivo escrito.
2. **El borde declarado del revisor:** una clave sin prefijo publicado y con nombre neutro pasa. La
   `API_KEY` de este proyecto tiene exactamente esa forma (44 caracteres aleatorios, sin prefijo).
3. Los cinco scripts sin consumidor, para el paso 7.
4. Sin linter ni verificador de tipos: cuando se agreguen, entran a `comprobaciones`.

## 6. Estado

Paso 2 cerrado. **Esto desactiva los dos hallazgos que el diagnóstico marcó como bloqueantes**: ya hay
hooks, y `rutas-prohibidas` quedó declarada (`credenciales, logs, data`). Sigue pendiente el tercero,
que no es de este paso: **no hay CI**, así que los hooks protegen en la máquina de quien commitea y
nada verifica del lado del servidor. El siguiente paso de la secuencia es el 3 (`reglas`).
