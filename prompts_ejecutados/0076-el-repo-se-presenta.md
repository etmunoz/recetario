> **Archivo:** `prompts_ejecutados/0076-el-repo-se-presenta.md`
> **Objetivo:** Que el repositorio, leído de corrido, cuente lo que el sistema hace y no lo que le faltaba
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1200 · **Última modificación:** 20261218 1200

# 0076 · El repositorio se presenta mal

## Instrucción del PM

> «lo que arroja el auditor desde el .git, más antecedentes para que mejores al agente recetario»
> · «dale, hazlo y después corremos el auditor de nuevo»

## Qué pasó

El repositorio se abrió al público para que el auditor lo leyera. Resultado: **NO APTO · 51,4**, con
**trece hallazgos, todos de diseño y todos `DOC-G*`** — justo los controles de gobierno donde la
ficha saca 16 de 16.

Eso no cuadraba, así que se fue al informe a ver **qué leyó**:

```
Documento revisado : github_etmunoz_recetario.md
Tamaño ingerido    : 99.402 caracteres   (tope 110.000 → truncado)
```

Y contando sobre el propio informe: **`Prueba_C…` → 0 apariciones. `ficha` → 0. `work/` → 0.**

**La ficha nunca entró.** Vive en `work/`, con nombre de entrega de curso, y —comprobado antes de
tocar nada— **ni el `README.md` ni `AGENTS.md` la nombraban**.

Peor: los pasajes que el auditor cita como evidencia salen de `analisis.md` y de
`docs/revisiones/`, que son **nuestros propios análisis de brecha**. Leyó la lista de lo que faltaba
y la tomó por el estado actual.

## La conclusión, sin adornos

**El auditor no se equivocó.** Leyó lo que el repositorio le puso delante. El repositorio entierra
el documento que responde y destaca los que enumeran huecos.

## Lo que NO se hizo

- **No se copió la ficha a `docs/`.** Dos copias del documento de diseño divergen, y este proyecto
  ya pagó eso varias veces.
- **No se reescribió `analisis.md`.** Su valor es registrar contra qué se midió la brecha; lo que le
  faltaba era decir **de cuándo es**.
- **No se tocó nada para subir el puntaje.** Lo que se arregló es que el repositorio sea legible por
  alguien que llega sin contexto — persona o máquina.
