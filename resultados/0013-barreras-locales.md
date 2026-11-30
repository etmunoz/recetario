<!--encabezado-grupo-->
> **Archivo:** `resultados/0013-barreras-locales.md`  
> **Objetivo:** Resultado 0013 — barreras locales a main e instalador de hooks por clon  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2300 · **Última modificación:** 20261129 2300
<!--/encabezado-grupo-->

# Resultado 0013 — las barreras que si se pueden tener

## 1. El PM tenia razon, y esta medido

No se supuso: se consulto la API de GitHub (solo lectura).

| Mecanismo | Respuesta |
|---|---|
| `branches/main/protection` | **403** — *«Upgrade to GitHub Pro or make this repository public to enable this feature»* |
| `rulesets` | **403** — el mismo mensaje |

La repo es **privada** y de usuario; la cuenta no es Pro. Las dos vias al control de servidor estan
cerradas. **Decision: no se paga** y **no se hace publica la repo** —es una tarea de universidad, y
publicarla es una puerta de un solo sentido—. En su lugar se refuerzan las barreras locales, y se
escribe lo que eso NO cubre.

## 2. Lo que cambio al agregar colaboradores

Antes de este registro, el unico con push era `etmunoz`, asi que un control que viviera en un solo
clon alcanzaba casi. El PM va a agregar a Gustavo y Fabio, y eso **invierte la prioridad**: el
problema mas grave dejo de ser `main` y paso a ser el **clon**.

**`core.hooksPath` vive en `.git/config`, que no se versiona.** Un clon recien hecho de esta repo no
tiene **ningun** hook: ni el revisor que impide que un secreto entre al historial, ni la suite antes
del push, ni el control de rama protegida. Y **nada lo avisa**. Git no ejecuta nada al clonar, por
diseno: si lo hiciera, clonar una repo ajena seria ejecutar su codigo.

## 3. Lo que se hizo

| Cambio | Que cubre |
|---|---|
| `.githooks/pre-push-proyecto` | frena el **push** a `main`/`master` — el paso que de verdad publica |
| `tools/instalar_hooks.sh` | deja los hooks y la config del manual activos en un clon, en un comando |
| Control 0 del deploy | **se niega a desplegar** si `core.hooksPath` no es `.githooks` |
| `!hooks de proyecto` | ahora cubre los **dos** hooks propios, no solo el `pre-commit` |
| README · seccion «Si acabas de clonar» | lo primero que ve quien clona |
| `AGENTS.md` · sexta regla dura | el instalador entra en las reglas que si se rompen duelen |

**Por que el `pre-push` ademas del `pre-commit`:** el `pre-commit` frena commitear en `main`, pero
solo donde el archivo existe en el arbol de trabajo. Un `checkout` de un commit anterior a su
incorporacion no esta protegido, y ahi si se puede commitear en `main`. El `pre-push` cubre la salida.

**Por que el Control 0 en el deploy:** no hay forma de automatizar la instalacion de hooks, pero si
de que la falta no pase inadvertida. El despliegue es la unica puerta que se usa siempre y que puede
notarlo.

## 4. Verificacion

**`pre-push-proyecto`, alimentado como lo hace git** (`<ref local> <sha> <ref remoto> <sha>` por stdin):

| Caso | Esperado | Resultado |
|---|---|---|
| push a `refs/heads/main` | frena | **1** |
| push a una rama de trabajo | pasa | **0** |
| `RECETARIO_PERMITIR_MAIN=1` | pasa y avisa | **0** |
| varias refs, una es `main` | frena | **1** |
| stdin vacio (nada que empujar) | pasa | **0** |

**Y la prueba que de verdad cuenta: push real contra un remoto de prueba.** El intento de probarlo
en la repo real no midio nada —git dijo *«Everything up-to-date»* y nunca llamo al hook, porque no
habia nada que empujar—. Con un remoto propio y afirmando **que ramas existen en el remoto**:

| Caso | Esperado en el remoto | Resultado |
|---|---|---|
| `git push origin main` | vacio (frenado) | **vacio** |
| `git push -u origin mia` | `mia` | **`mia`** |
| `RECETARIO_PERMITIR_MAIN=1 git push origin main` | `main mia` | **`main mia`** |

**Control 0 del deploy:** con `core.hooksPath` sin definir, **frena** y nombra el comando que lo
arregla. **Instalador:** corrido sobre este clon, idempotente, dejo la config igual a como estaba y
comprobo los cinco hooks.

Suite: **151 pasan, 10 saltadas**.

## 5. Un defecto propio, encontrado antes de que hiciera dano

La primera version del instalador escribia `ingenieria.rutas-prohibidas = "credenciales/, .env"` —un
valor que **yo supuse**—, cuando el proyecto habia declarado `credenciales, logs, data`. Corrido en
un clon nuevo habria dejado `logs/` y `data/` sin proteger, y en este clon habria sobrescrito en
silencio la declaracion real. Se detecto porque se consulto el valor existente **antes** de correr el
script. Ahora el valor real esta en el script con su motivo, y el script es la fuente de ese valor
para un clon nuevo.

## 6. Lo que queda sin cubrir, dicho explicito

- **Las dos barreras son locales.** Protegen el clon donde los hooks estan instalados. Un
  colaborador que no corra el instalador puede commitear y empujar a `main`, y lo unico que lo
  frenaria es el despliegue.
- **`--no-verify` las apaga** —junto con el revisor de secretos—. La regla §8 lo prohibe; no hay
  control tecnico que lo impida del lado del cliente.
- **El control que cerraria las dos cosas cuesta:** GitHub Pro, o hacer la repo publica. El PM
  decidio no pagar ni publicarla.

## 7. La decision del PM sobre los colaboradores

Puestas las dos opciones —`Write`, que permite empujar a `main` directo y deja todo en manos del hook
local, o `Triage`, que no permite empujar y obliga a *fork* + PR— **el PM eligio `Triage`**.

Es el **unico control de servidor gratis** que queda en una repo privada sin Pro, y el unico que no
depende de que cada clon haya corrido `tools/instalar_hooks.sh`. El costo es friccion: cada uno
necesita su *fork*, y los PR son *cross-fork*. Queda como regla en §8.1.

### La decision NO se pudo ejecutar, y el motivo importa

El PM envio las invitaciones a `hbkfabio` y `guswolf-007`. Salieron con **`write`**, no `triage`. Al
intentar corregirlas, la API respondio:

> **422 Validation Failed** — *«You can only give write access to user-owned repositories»*

**El rol `Triage` no existe en un repositorio de usuario.** Los roles intermedios —`triage`,
`maintain`— son solo de repositorios de **organizacion**. En una repo personal un colaborador tiene
`write` o no esta. Las dos invitaciones quedaron pendientes con `write`.

Asi que no hay ningun control de servidor disponible en la configuracion actual, y las opciones
tienen todas un costo:

| Opcion | Que da | Que cuesta |
|---|---|---|
| **Transferir la repo a una organizacion** (gratis) | `Triage` pasa a existir: no pueden empujar nada, trabajan por *fork* + PR | crear la org y mover la repo; la *branch protection* seguiria necesitando plan Team |
| **GitHub Pro** | *branch protection* sobre `main` en esta misma repo, conservando `write` | ~US$4/mes |
| **Dejar `write`** | nada del lado del servidor | `main` depende de que cada clon haya corrido `tools/instalar_hooks.sh` |

### La decision, cerrada

**El PM eligio dejar `write`** y hacer el los push a `main` segun lo acordado con Gustavo y Fabio. No
se paga Pro ni se transfiere la repo: mover la repo cambiaria su URL y los profesores pueden tener ya
el enlace, lo que en una entrega de universidad pesa mas que la barrera.

**Lo que eso significa, dicho sin adornos:** la proteccion de `main` pasa a ser un **acuerdo entre
personas**. Los tres pueden empujar; nada del lado del servidor lo impide. El unico control que
queda es local, y **solo existe en los clones donde se corrio `tools/instalar_hooks.sh`**.

Por eso el instalador quedo como **sexta regla dura** de `AGENTS.md` y no como una recomendacion: en
esta configuracion es la unica cosa que impide que un secreto entre al historial. Un acuerdo no
escanea claves.
