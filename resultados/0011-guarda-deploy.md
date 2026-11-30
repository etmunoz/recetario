<!--encabezado-grupo-->
> **Archivo:** `resultados/0011-guarda-deploy.md`  
> **Objetivo:** Resultado 0011 — guarda en el script de despliegue y flujo de trabajo de 10 pasos  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261129 2140 · **Última modificación:** 20261129 2140
<!--/encabezado-grupo-->

# Resultado 0011 — la guarda del despliegue

## La causa, que no fue solo un descuido

El descuido fue encadenar `commit; push; deploy` con `;` en vez de `&&`: el `pre-commit` freno el
commit por un secreto aparente, la cadena siguio igual, y la VPS recibio el arbol de trabajo sin
commitear mientras `git log -1` seguia mostrando el commit anterior. Y se reporto el despliegue como
exitoso sin comprobar que el commit existiera.

Pero al buscar como evitarlo aparecio algo peor: **`AGENTS.md` regla 8 ordenaba el flujo al reves** —
*«editar → desplegar → reiniciar → commit/push»*. El error estaba escrito como practica del proyecto.
Mientras esa linea existiera, cualquiera que siguiera la documentacion iba a desplegar antes de
commitear, y con razon.

## Lo que se hizo

| # | Cambio | Donde |
|---|---|---|
| 1 | El script **se niega** si hay cambios sin commitear entre los archivos que subiria | `deploy/deploy_local_a_vps.sh` |
| 2 | El script **se niega** si el commit no esta en `origin/<rama>` | idem |
| 3 | **Una sola** lista de exclusiones, usada por el `rsync` *y* por el control de limpieza | idem |
| 4 | Escape deliberado `--permitir-sucio`: hay que escribirlo y avisa que sube sin commitear | idem |
| 5 | Sello `recetario/.desplegado` en la VPS con commit, fecha y rama | idem |
| 6 | Flujo corregido y completo, 10 pasos | `AGENTS.md` regla 8 |
| 7 | Regla §8.1 con la tabla de los 10 pasos y la trampa que lo origino | `docs/reglas/reglas_desarrollo.md` |

**Por que el control va en el script y no en una regla sola:** una regla la tiene que recordar quien
despliega; el script no se olvida. La regla queda igual, escrita, para que el control no se borre el
dia que alguien simplifique el script sin saber por que estaba.

## El flujo, como lo fijo el PM

> **editar → probar → reparar → documentar → commit → push → PR → desplegar → reiniciar → verificar**

Dos pasos se agregaron a la lista del PM, con su motivo:

- **PR**, entre `push` y `desplegar` — es la regla §8 del propio proyecto: nada entra a `main` sin PR.
- **verificar**, al final — porque el error no fue solo desplegar sucio, fue **reportar exito sin
  comprobar**. El despliegue no termina cuando el `rsync` dice OK, sino cuando el servicio responde.

## Verificacion

| Que se comprobo | Resultado |
|---|---|
| El script frena un arbol sucio | si, y sale con codigo **1** |
| El filtro de exclusiones (extraido del script real, no copiado) | **10/10** casos correctos |
| Un archivo sucio en `resultados/` **no** frena (no se sube) | correcto |
| Suite completa | **151 pasan, 10 saltadas** |
| El commit ocurrio de verdad | `git log -1` comprobado, `f237c60 -> ea36461` |

## Lo que este registro deja abierto

- **La regla del PR se cumplio a medias.** El commit se hizo primero en `main`, contra la §8 que
  dice que no se commitea directo a `main`. Se corrigio antes de publicar —el trabajo se movio a la
  rama `estructura-paso4-y-guarda-deploy` y `main` volvio a `f237c60`— pero el error se cometio.
  Nada tecnico lo impide todavia: hoy la regla depende de que el agente se acuerde, que es
  exactamente lo que este registro dice que no alcanza. **Candidato a la misma clase de arreglo que
  el despliegue:** un `pre-commit` que frene un commit directo a `main`.
