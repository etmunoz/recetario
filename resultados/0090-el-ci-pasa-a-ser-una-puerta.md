> **Archivo:** `resultados/0090-el-ci-pasa-a-ser-una-puerta.md`
> **Objetivo:** Qué quedó exigido en main, y cómo se comprobó que de verdad frena
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 0100 · **Última modificación:** 20261222 0100

# 0090 · Resultado — se cierra un hueco abierto desde el 30 de noviembre

## Lo que quedó exigido en `main`

| Qué | Estado |
|---|---|
| Pull request obligatorio | sí |
| Rama al día antes de fusionar | sí |
| **Checks obligatorios** | **`comprobaciones` · `instalador-en-windows`** |
| **Alcanza a administradores** | **sí** |
| Force-push · borrado de la rama | bloqueados |
| Conversaciones resueltas | sí |
| Aprobaciones exigidas | 0 — ver bitácora 0088 para el motivo |

## Cómo se comprobó, que es lo único que vale

No se leyó de una pantalla de configuración. Se abrió un **PR deliberadamente en rojo** —con una
prueba que falla a propósito— y se intentó fusionarlo de las dos formas:

```
$ gh pr merge 104 --merge
X Pull request etmunoz/recetario#104 is not mergeable: the base branch policy prohibits the merge.

$ gh pr merge 104 --merge --admin
GraphQL: Required status check "comprobaciones" is failing. (mergePullRequest)
```

**Ni con `--admin`.** Esa segunda línea es la que importa: `gh` ofrece esa bandera como la vía del
administrador, y si hubiera funcionado la puerta sería decorativa para la cuenta del PM — que es
exactamente lo que se quería evitar. `main` quedó intacta y el PR se cerró.

Es el mismo criterio con el que se probó la protección de rama en la bitácora anterior: se intentó
un push directo saltando el hook local, y el servidor lo rechazó con `GH006`.

## La cabecera del workflow, corregida

Decía *«LO QUE NO CIERRA MIENTRAS NO EXISTA EL SECRETO»*. El secreto existe desde el 2026-12-22, así
que esa frase pasó a ser falsa en el momento en que el PM lo creó. Ahora dice lo que es cierto: que
las diez corren y que el trabajo es una puerta.

**Y declara el comportamiento futuro, que es la parte que se olvida:** si el token caduca —son de
alcance fino y vencen— la comprobación vuelve a **omitirse con su motivo** y el trabajo sigue en
**verde** sobre las otras nueve. Es deliberado: un PAT vencido no es una regresión del código, y
trancar cada fusión por eso convertiría la renovación de una credencial en una emergencia. Lo que se
pierde queda dicho en el log con un `::warning::` y el paso para renovarlo.

## La cadena que esto cierra

| Fecha | Qué faltaba |
|---|---|
| 2026-11-30 | El workflow escribe su propio hueco: se ve en rojo y se fusiona igual |
| 2026-12-21 | Se contrata Pro · `main` protegida y **probada** con un push directo rechazado (`GH006`) |
| 2026-12-21 | El CI deja de estar en rojo permanente: «no puedo correr acá» ≠ «no miré» (bitácora 0088) |
| 2026-12-22 | Se crea `TOKEN_MANUAL_CENTRAL`: las diez corren de verdad |
| **2026-12-22** | **Los dos trabajos pasan a ser checks obligatorios. Un PR en rojo no entra, ni con `--admin`.** |

## Lo que sigue abierto, y es de otro

Gustavo (`guswolf-007`) tiene la invitación **renovada y sin expirar**, pero todavía no la aceptó:
sigue sin ser colaborador. Al aceptar y clonar, en Windows: `uv sync` primero y después
`tools\instalar_hooks.ps1` — está en el README.
