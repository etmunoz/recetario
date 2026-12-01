> **Archivo:** `prompts_ejecutados/0042-secretos-en-documentos.md`
> **Objetivo:** Instrucción recibida — asegurar que no entren secretos a `work/`, que ahora se versiona
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1039 · **Última modificación:** 20261201 1039

# 0042 · Secretos dentro de los documentos

## Instrucción del PM

> «necesito que work/ quede en la repo en GitHub, puesto que lo utilizaré para pasar cosas de un
> equipo a otro a través de GitHub, lo que hay que asegurarse es de que no vayan usuarios, claves,
> api keys ni ningún secreto. Vale?»

## Las dos mitades del encargo

1. **Auditar lo que ya está** versionado en `work/`.
2. **Dejar un control** para lo que entre después — porque `work/` es, por diseño, la carpeta por
   donde entra material de afuera.

## Lo que apareció al verificar el control existente

El hook de secretos trabaja **línea a línea sobre texto**. Se probó intentando commitear el mismo
señuelo dos veces: en un `.md` frena el commit, en un `.pdf` **pasa**.
