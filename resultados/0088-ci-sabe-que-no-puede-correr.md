> **Archivo:** `resultados/0088-ci-sabe-que-no-puede-correr.md`
> **Objetivo:** Qué quedó protegido en el servidor y por qué el CI ya no está en rojo permanente
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261221 1100 · **Última modificación:** 20261221 1100

# 0088 · Resultado — una puerta en el servidor, y un CI que dice la verdad

## 1 · `main` protegida, y probado saltándosela

| Qué | Estado |
|---|---|
| Pull request obligatorio | sí |
| Rama al día antes de fusionar | sí |
| **Alcanza a administradores** | **sí** |
| Force-push · borrado de la rama | bloqueados |
| Conversaciones resueltas antes de fusionar | sí |
| Aprobaciones exigidas | **0** — ver abajo |

**No se leyó de una pantalla de configuración: se probó.** Se hizo un commit en `main` saltando el
hook local con la variable que el propio hook declara (`RECETARIO_PERMITIR_MAIN=1`), que es
exactamente el escenario del clon sin hooks, y el servidor lo rechazó:

```
remote: error: GH006: Protected branch update failed for refs/heads/main.
remote: - Changes must be made through a pull request.
 ! [remote rejected] main -> main (protected branch hook declined)
```

El commit de prueba se deshizo; `main` quedó donde estaba.

### Por qué cero aprobaciones, que es una decisión y no una omisión

Las tres propiedades del prompt son incompatibles de a tres. Se conservaron las dos que **no
dependen de que nadie esté disponible** —nada entra sin PR, nada se fusiona desactualizado— antes
que una tercera que traba el trabajo. La aprobación del PM sigue existiendo: es la del chat, y
ninguna fusión ocurre sin ella. Lo que cambió es que ahora **no hay otra puerta**, ni siquiera para
la cuenta del PM.

Si en algún momento se quiere el candado del lado del servidor, la única forma es **Fabio como
revisor obligatorio** (tiene permiso de escritura). Es una línea de configuración; desde ahí ninguna
fusión avanza sin él.

## 2 · El CI dejó de estar en rojo permanente

De siete comprobaciones, **una** fallaba: `cifras de la documentacion` salía con 2 («NO SÉ») porque
su verificador vive en el manual central, que es un repositorio **privado** y **no autocontenido**
—importa `comun/` de su propio árbol, y por eso el manual prohíbe copiarlo suelto—.

**La corrección no fue tolerar la ignorancia.** El CI tiene razón en tratar «NO SÉ» como fallo: *el
punto de ese trabajo es tener certeza, no un verde sobre algo que no se midió*. Lo que faltaba era
distinguir dos cosas que se veían iguales:

> **«No miré»** engaña. **«No puedo correr acá, y está declarado por qué»** informa.

Tres piezas:

1. **Si existe el secreto `TOKEN_MANUAL_CENTRAL`** —un PAT de alcance fino con `contents: read` sobre
   `etmunoz/ingenieria`—, el manual se clona y la comprobación **corre de verdad**. El token viaja en
   una cabecera, no en la URL: así no queda en el `.git/config` del clon ni en una línea de comando.
2. **Si no existe**, la comprobación se **omite imprimiendo su motivo**, y el resumen separa las tres
   cosas: cuántas pasaron, cuántas se omitieron con motivo, cuántas fallaron. Más un `::warning::`
   con el paso exacto para cerrarlo.
3. **La lista de omitibles es una excepción del proyecto, con motivo obligatorio**, y se comprueba
   contra `.githooks/comprobaciones`: nombrar ahí una comprobación que ya no existe **hace fallar el
   trabajo**. Una lista mantenida a mano al lado de lo que enumera se desincroniza en silencio.

No se tocó el formato `<etiqueta>|<comando>`: el `pre-push` viene del manual central, sólo entiende
el prefijo `!`, y no se corrige desde acá.

### Probado, no supuesto

| Caso | Resultado |
|---|---|
| `CENTRAL=no` (el CI de hoy) | 9 pasan · 1 omitida con motivo · 0 fallan · **salida 0** |
| `CENTRAL=si` (con el manual) | la comprobación **corre**: 13 cifras, 13 verificadas |
| La lista nombra una etiqueta inexistente | `::error::` y **salida 1** |

## Lo que NO cierra, y queda escrito

Mientras no exista el secreto, **un clon sin hooks podría publicar una cifra falsa**. El
`post-commit` la frena —y es bloqueante— pero sólo para quien instaló los hooks. Está escrito en la
cabecera del workflow, no en el aire.

Y por eso este chequeo **todavía no se agregó a los checks obligatorios** de la rama: exigir un
check que se omite sería exigir nada. Se agrega cuando el secreto exista.
