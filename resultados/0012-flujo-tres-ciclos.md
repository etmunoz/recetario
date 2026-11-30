<!--encabezado-grupo-->
> **Archivo:** `resultados/0012-flujo-tres-ciclos.md`  
> **Objetivo:** Resultado 0012 — flujo en tres ciclos y pre-commit de rama protegida  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2215 · **Última modificación:** 20261129 2215
<!--/encabezado-grupo-->

# Resultado 0012 — el flujo en tres ciclos y el `pre-commit` de rama protegida

## 1. Lo que el PM corrigio del flujo, y la correccion que hubo que hacerle

El flujo que yo habia escrito en el registro 0011 documentaba **solo la cola**
(`commit → push → desplegar → reiniciar → verificar`). El PM le agrego la cabeza —`editar, probar,
reparar, documentar`— y despues algo que la primera version no tenia: que **revisar produce
trabajo**, con su propio `analizar → implementar → probar → reparar → documentar`.

**Hubo que corregir una sola cosa de la propuesta: el PR no puede ir antes del commit.** Un PR es una
comparacion entre ramas, asi que git necesita el commit hecho y empujado antes de que exista algo que
revisar. El PM lo confirmo: «el commit de la rama de trabajo es antes del pr». Y al ordenarlo aparecio
un paso que ninguna de las dos listas nombraba: **fusionar**.

Queda en tres ciclos (reglas §8.1, `AGENTS.md` regla 8):

| Ciclo | Pasos |
|---|---|
| **1 · preparar** | editar → probar → reparar → documentar → **commit** (rama) → push |
| **2 · revisar** *(se repite por ronda)* | abrir PR → analizar → implementar → probar → reparar → documentar → commit → push |
| **3 · cerrar** | fusionar → desplegar → reiniciar → **verificar** |

**El `documentar` del ciclo 2 es bitacora completa**, con numero correlativo propio: las
observaciones del PM en la revision **son prompts**. Este registro es el primer caso.

## 2. El `pre-commit` que frena `main`

El registro 0011 dejo abierto que la regla §8 —todo entra por PR— no tenia ningun control tecnico, y
que yo mismo la habia roto commiteando el paso 4 directo a `main`. El PM aprobo el arreglo.

**Donde vive y por que ahi:**

- La logica esta en **`.githooks/pre-commit-proyecto`**, archivo del proyecto.
- `.githooks/pre-commit` solo lo **invoca**, en siete lineas al principio. Ese archivo viene del
  manual **central** y una actualizacion lo sobrescribe: si la logica estuviera adentro, se perderia.
- Y para que la perdida no sea silenciosa, `.githooks/comprobaciones` gana **`!hook de proyecto`**,
  que falla si el `pre-commit` dejo de invocarlo. Es la misma leccion del 0011: un control que
  depende de que alguien se acuerde no es un control.

**Comportamiento:** frena en `main` y `master`; no opina con `HEAD` suelto (rebase, bisect); el mensaje
dice como mover el trabajo (`git switch -c`) y aclara que lo del indice no se pierde. Excepcion
deliberada: `RECETARIO_PERMITIR_MAIN=1`, que hay que escribir y avisa en pantalla.

## 3. Verificacion

El hook se probo **intentando commitear**, no leyendolo, en un repositorio de prueba aparte:

| Caso | Esperado | Resultado |
|---|---|---|
| `git commit` en `main` | frena, `main` sigue en 1 commit | **frenado**, 1 commit |
| `RECETARIO_PERMITIR_MAIN=1 git commit` en `main` | entra y avisa | **entro**, 2 commits |
| `git commit` en rama de trabajo | entra sin ruido | **entro**, 3 commits |

Suite: **151 pasan, 10 saltadas**.

## 4. El limite del control, encontrado al probarlo en el repo real

Al intentar el commit prohibido **en el repo real** el hook **no freno**, y el commit entro en `main`
local. No es un defecto del hook: `core.hooksPath` apunta a `.githooks/` **del arbol de trabajo**, y
el `main` de hoy todavia no tiene ni la llamada ni `pre-commit-proyecto` —viven en esta rama—. El
commit de prueba se quito (`git branch -f main f237c60`); nunca llego a `origin`.

Lo que hay que saber de esto:

- **El control empieza a proteger `main` cuando el PR se fusiona**, no antes. Es inherente a un hook
  versionado: hasta que el archivo esta en el arbol de esa rama, no corre.
- **Y sigue sin proteger un `checkout` de un commit anterior a la fusion.** Un hook en el repositorio
  protege donde existe; no es un control de servidor. El control de verdad para `main` seria una
  *branch protection rule* en GitHub, que no depende del clon de nadie. Queda anotado como
  pendiente.
- **Por eso la prueba en repositorio aparte no sobraba**: midio la logica del hook de forma aislada,
  que es lo que se queria verificar. Las dos pruebas dicen cosas distintas y las dos hacian falta.

## 5. Lo que costo, y vale anotarlo

**Tres de los cuatro intentos de prueba midieron mal y uno dijo «ok» igual.** Primero porque `main`
no existia como referencia (sin commit inicial), despues porque el repo de prueba quedo en otra rama
entre corridas, y despues porque faltaba `ingenieria.python` y el revisor de secretos frenaba todo
por un motivo ajeno al hook. En dos de esos casos la salida decia «ok» porque el `grep` no encontraba
el mensaje de error y el `&&` daba verde sobre nada.

**De ahi sale la practica que se incorpora:** una prueba de hook **afirma el estado antes y despues**
—rama y numero de commits—, no busca una cadena en la salida. Un `grep` que no encuentra nada es
indistinguible de un exito. Es la misma forma de defecto que `chequeos_sin_mirar` encontro en la
comprobacion `compila`: verde sobre el vacio.
