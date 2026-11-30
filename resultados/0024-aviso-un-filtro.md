<!--encabezado-grupo-->
> **Archivo:** `resultados/0024-aviso-un-filtro.md`  
> **Objetivo:** Resultado 0024 — el filtro del lado de la VPS se genera desde EXCLUIR  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1600 · **Última modificación:** 20261130 1600
<!--/encabezado-grupo-->

# Resultado 0024 — dos listas, dentro del control contra dos listas

## 1. Que paso

El despliegue del PR #12 funciono —136 archivos, solo lo versionado— y su aviso nuevo dijo:

    AVISO · estos archivos del repo NO llegaron a la VPS:
      .env.example

**Y si habia llegado:** `ls -l` en la VPS lo muestra, subido por ese mismo despliegue a las 12:23.

## 2. La causa, y es la mas ironica posible

Los dos lados de la comparacion usaban **filtros distintos**:

| Lado | Filtro |
|---|---|
| La VPS | `find ... -not -name '.env*'` — **glob**, excluye `.env.example` |
| El repo | `se_excluye`, con `EXCLUIR` que declara `.env` y `.env.local` **exactos** |

Asi que el archivo estaba en la lista de «deberia estar» y no en la de «esta alla», y el aviso
concluyo que faltaba.

**Dos listas que divergen, DENTRO del control construido para detectar divergencias.** Es la tercera
vez que este patron muerde en este proyecto:

1. El `rsync` excluia `respuestas` —nombre viejo— y no `credenciales/`.
2. CI podria haber reescrito la lista de comprobaciones en vez de leer la del hook.
3. Esta.

## 3. El arreglo: una sola fuente, otra vez

El filtro del lado de la VPS **se genera desde `EXCLUIR`** en un bucle, replicando la semantica de
`se_excluye`: un patron coincide si lo hace **cualquier segmento** de la ruta, sea el nombre del
archivo (`-name`) o una carpeta intermedia (`-path`). Ya no hay ningun patron escrito a mano del lado
de la VPS: **0**.

**Verificado contra la VPS real**, extrayendo el bloque del script de verdad —no una copia—:

    en la VPS: 136  ·  deberian estar: 136
    --- estan alla y no deberian ---   (ninguno)
    --- deberian estar y no estan ---  (ninguno)

## 4. Un sexto error de medicion, y el mismo remedio

El primer intento de probar esto fallo con `EXCLUIR[@]: unbound variable`: habia anidado
`source <(...)` dentro de un `bash -c` con comillas sobre comillas, y el array no se cargo. **La
prueba estaba mal, no el codigo.** Se repitio escribiendo el script de prueba **en un archivo**, que
es el instrumento adecuado, y extrayendo el bloque del script real en vez de retipearlo.
