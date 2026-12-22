<!--encabezado-grupo-->
> **Archivo:** `evidencias/README.md`
> **Objetivo:** Qué es una evidencia en este repositorio y cómo se captura
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 1945 · **Última modificación:** 20261129 1945
<!--/encabezado-grupo-->

# Evidencias

> [!CAUTION]
> **Todo lo que hay en esta carpeta es un registro CONGELADO de un momento. NO describe el estado
> presente del sistema.**
>
> Una evidencia se captura el día del cambio y **no se vuelve a tocar**: es la prueba de qué se midió
> entonces, con qué información y con qué resultado. Un archivo de acá puede decir `[PENDIENTE]` sobre
> algo que se resolvió semanas después, y **eso no es un error del archivo**: es lo que hacía que la
> evidencia sirviera.
>
> **Para saber qué hace el sistema hoy**, el documento es la ficha —
> [`work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md`](../work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md)
> — y el resumen con enlaces está en la sección «Gobierno del agente» del
> [`README.md`](../README.md). Lo mismo vale para `prompts_ejecutados/` y `resultados/`.
>
> *Esto está escrito acá porque ya pasó dos veces, y la segunda con un lector automático:* una
> auditoría externa citó `[PENDIENTE] DOC-G10` de
> `evidencias/0060-ficha-v020/cumplimiento_ejecutado.txt` —congelado el 2026-12-02— como si fuera el
> estado actual, cuando el golden set existe desde entonces y corre bloqueando la publicación. No se
> equivocó: leyó lo que la carpeta le puso delante **sin decirle de cuándo era**. Las mismas cifras
> quedan fuera del verificador de cifras vivas por este motivo, y hasta hoy el motivo no estaba
> escrito donde se lee primero.

La tercera pata de la bitácora. Cada cambio deja **tres cosas**, con el mismo número correlativo:

| Carpeta | Qué guarda |
|---|---|
| `prompts_ejecutados/NNNN-slug.md` | La instrucción que se ejecutó, tal como se dio |
| `resultados/NNNN-slug.md` | El reporte de lo que se hizo: archivos tocados, decisiones, estado y pendientes |
| `evidencias/NNNN-slug/` | **La prueba.** Salidas reales de comandos, no descripciones de ellas |

## Qué cuenta como evidencia

Una evidencia es **la salida literal de un comando que alguien más puede volver a correr**. No es un
resumen ni una afirmación. Cada archivo empieza con cuatro líneas que lo hacen verificable:

```
EVIDENCIA · Registro NNNN — qué demuestra
Capturada: fecha y hora   ·   Máquina: dónde se corrió
Comando:   el comando exacto
Qué prueba: la afirmación concreta que sostiene
---------------------------------------------------------------
(salida literal)
```

**No vale** pegar algo escrito de memoria ni editar una salida para que se vea mejor. Si un comando
falló, la evidencia es ese fallo: un registro que solo muestra lo que salió bien no es una bitácora,
es publicidad.

## Qué no va aquí

- **Secretos.** Ni claves, ni tokens, ni DSN completos. Si hay que probar que una clave existe, se
  prueba con su longitud, su huella o un `[definida]` — nunca con su valor.
- **Datos personales** de usuarios reales.
- **Capturas de pantalla** como única evidencia de algo que un comando puede demostrar. Sirven para la
  interfaz; para lo demás, el texto es verificable y la imagen no.

## Cómo se captura

Redirigiendo la salida real a un archivo, con su encabezado. Ejemplo del registro 0002:

```bash
{
  echo "EVIDENCIA · Registro 0002 — toda la persistencia en PostgreSQL, en esquema propio"
  echo "Capturada: $(TZ=America/Santiago date '+%Y-%m-%d %H:%M %Z')   ·   Máquina: VPS"
  echo "Qué prueba: no queda ningún SQLite y ninguna tabla cayó en el esquema public"
  echo "---------------------------------------------------------------"
  ssh etmkuseretmk2@etmk.cl 'bash -s' < consulta.sh
} > evidencias/0002-persistencia/esquema-y-tablas.txt
```
