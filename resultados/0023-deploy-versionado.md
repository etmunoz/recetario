<!--encabezado-grupo-->
> **Archivo:** `resultados/0023-deploy-versionado.md`  
> **Objetivo:** Resultado 0023 — el despliegue sube solo lo versionado y avisa en las dos direcciones  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1520 · **Última modificación:** 20261130 1520
<!--/encabezado-grupo-->

# Resultado 0023 — lo gitignorado ya no se despliega

## 1. Mi propia propuesta no funcionaba, y se probo antes de darla por hecha

Yo habia dicho: *«son dos lineas: agregar `docs/referencias` a la lista»*. **Es falso.** El filtro
`se_excluye` compara **segmentos** de la ruta —`docs`, `referencias`, `hallazgos.md`— y el patron
`docs/referencias` tiene una barra, asi que **nunca coincide con ningun segmento**. Probado:

    con "docs/referencias" en la lista:
      SE SUBE   docs/referencias/hallazgos.md
      SE SUBE   docs/referencias/mapa.yaml

## 2. El arreglo real: subir SOLO lo versionado

El metodo viejo subia el arbol de trabajo entero excluyendo una lista, asi que **un archivo
gitignorado que no estuviera en esa lista se subia igual**. Asi llegaron a la VPS las seis salidas
generadas de `docs/referencias/`.

Ahora la lista de archivos sale de `git ls-files`, filtrada por la **misma** lista de exclusiones.
**La pregunta se invierte:** ya no es «qué ignorado podria colarse» —infinitos— sino «cual de los
versionados NO va», que es la bitacora y ya estaba declarada. Y el Control 1 garantiza que lo
versionado esta commiteado.

**Medido:** sube **136** archivos de **255** versionados. Lo unico versionado que queda fuera son
`prompts_ejecutados/`, `resultados/` y `evidencias/`.

**Probado contra un destino local**, sin tocar la VPS: 136 en la lista, 136 transferidos, y de los
siete que no debian llegar no llego ninguno.

## 3. Y aparecio el borde que mi propio aviso tenia

Al comparar la VPS contra lo que *deberia* estar, en **las dos** direcciones:

| Direccion | Resultado |
|---|---|
| Esta en la VPS y no deberia *(la que el aviso ya miraba)* | ninguno |
| **Deberia estar y no esta** *(la que NO miraba)* | **`.env.example`** |

`.env.example` esta versionado, no esta excluido, y **no estaba en la VPS**. El aviso viejo no podia
verlo porque solo preguntaba «¿esta alla y no aca?».

**Impedir que la VPS tenga de mas no impide que le falte.** Es el mismo borde que el manual nombra
para el mapa del sistema —*«impedir que mienta no es impedir que omita»*— y lo tenia mi propio
control. Ahora el aviso informa las dos listas por separado.

## 4. Un quinto error de medicion, de la misma familia

La primera prueba del `rsync` nuevo dijo **255 archivos transferidos** en vez de 136, y que la
bitacora llegaba. **La prueba estaba mal, no el codigo:** la corri en **zsh**, donde
`for seg in $ruta` **no** divide por `IFS` como en bash. El script declara `#!/usr/bin/env bash` y se
invoca con `bash`, asi que en produccion el filtro funciona. Repetida con `bash`: **136 de 255**,
correcto.

> Es el quinto error de medicion de esta serie y tiene la forma de los otros cuatro: **medir con el
> instrumento equivocado y creerle a la salida**. Lo destapo lo de siempre — que el numero no
> cuadraba con lo esperado y se investigo en vez de aceptarlo.

## 5. El control funcionando sobre mi

Al intentar probar el cambio desplegando, el script **se nego**: *«hay cambios SIN COMMITEAR que este
deploy subiria»*. Correcto — por eso la prueba se hizo contra un destino local, y el despliegue real
va despues de fusionar.
