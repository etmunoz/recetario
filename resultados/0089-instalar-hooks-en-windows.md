> **Archivo:** `resultados/0089-instalar-hooks-en-windows.md`
> **Objetivo:** Por qué el instalador de Windows es un lanzador y no una segunda implementación
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261221 1800 · **Última modificación:** 20261221 1800

# 0089 · Resultado — un instalador, dos puertas

## La decisión, que es lo único interesante acá

`tools/instalar_hooks.ps1` **no instala nada**. Encuentra el `bash.exe` que trae Git para Windows y
corre `tools/instalar_hooks.sh`. Toda la lógica —qué claves de git se declaran, con qué valores y por
qué— vive en el `.sh` y **no se repite**.

El motivo no es elegancia: **dos instaladores que hacen lo mismo divergen.** Se corrige uno, el otro
sigue declarando lo anterior, y nadie se entera hasta que un clon queda a medias. Este proyecto ya
pagó por esa forma —dos listas de exclusiones del despliegue— y por eso el CI hoy **lee**
`.githooks/comprobaciones` en vez de copiarlo.

Y la decisión está **sostenida por una prueba, no por una convención**:
`test_el_lanzador_de_windows_no_duplica_la_logica` falla si el `.ps1` declara una clave de git por
su cuenta. Portar lógica al `.ps1` parece inofensivo y es como empieza.

## El bug de plataforma que esto cierra

El instalador buscaba sólo `.venv/bin/python`. Ahora busca las dos disposiciones y, si no encuentra
ninguna, lo dice nombrando ambas rutas. Lo que estaba en juego no era un aviso feo: sin
`ingenieria.python` declarado, en Windows los hooks encuentran los alias de la Microsoft Store
—que fallan al ejecutarse— y **las comprobaciones dejan de proteger en silencio**.

## Lo que no se podía verificar acá, y dónde se verifica

**No hay PowerShell en la máquina de desarrollo, así que la sintaxis del `.ps1` no se pudo
comprobar localmente.** Entregar PowerShell sin ejecutar habría sido exactamente el defecto que el
manual llama *lo documentado como seguro se ejecuta igual*.

Se agregó el trabajo de CI **`instalador-en-windows`** (`windows-latest`), que:

1. crea el entorno con `uv sync`,
2. corre `tools/instalar_hooks.ps1` **desde PowerShell, como lo correría una persona**,
3. comprueba que `core.hooksPath`, `ingenieria.rutas-prohibidas` e `ingenieria.python` quedaron
   declaradas, que la del intérprete apunta a `Scripts` y —lo que de verdad importa— **que ese
   intérprete se puede ejecutar**. Un valor que no corre deja las comprobaciones en NO SÉ, que es el
   modo de falla silencioso que este trabajo existe para impedir.

**Ese trabajo habría cazado el bug que lo motiva.** Por eso hay además una prueba que falla si el
trabajo desaparece: un instalador de PowerShell que nadie ejecutó no es un instalador.

## Probado, no supuesto

| Mutación | Resultado |
|---|---|
| Se cambia `.venv/Scripts/python.exe` por otra ruta en el `.sh` | falla `test_el_instalador_busca_las_dos_disposiciones_de_venv` |
| Se agrega un `git config ingenieria.python` al `.ps1` | falla `test_el_lanzador_de_windows_no_duplica_la_logica` |

Suite: **706 pruebas en verde** (antes 699). El instalador sigue funcionando en macOS —se corrió—, y
en Windows lo ejecuta el CI.

## Lo que queda para Gustavo

Al aceptar la invitación y clonar, en Windows: `uv sync` **primero**, después
`powershell -ExecutionPolicy Bypass -File tools\instalar_hooks.ps1`. Está en el README, en la
sección «Si acabas de clonar».
