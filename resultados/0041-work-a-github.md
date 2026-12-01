<!--encabezado-grupo-->
> **Archivo:** `resultados/0041-work-a-github.md`  
> **Objetivo:** Resultado — work/ versionada en GitHub y excluida del despliegue a la VPS  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261130 2310 · **Última modificación:** 20261130 2310
<!--/encabezado-grupo-->

# 0041 · Resultado

## Qué se hizo

| Archivo | Cambio |
|---|---|
| `.gitignore` | Deja de ignorar `work/`. El comentario explica la decisión y dónde quedó la barrera |
| `deploy/deploy_local_a_vps.sh` | `"work"` entra a `EXCLUIR`, con su motivo |
| `tests/test_despliegue_excluye_work.py` | Dos pruebas que **ejecutan** el filtro recortado del propio script, y una que exige que todo PDF o PPTX versionado sea binario |
| `.gitattributes` | PDF, PPTX, DOCX, XLSX, PNG y JPG declarados **binarios** |
| `work/` | 23 archivos del taller más un `README.md` que los indexa |

## Por qué la barrera tenía que moverse

El despliegue sube **solo lo versionado** (`git ls-files`) menos `EXCLUIR`. Mientras `work/` estaba
ignorada, no viajaba porque no estaba versionada. Al versionarla, esa barrera desaparece sola, y la
única que queda es `EXCLUIR`. Sin agregarla, el próximo despliegue habría subido los PDF del taller a
la VPS.

El filtro compara **segmentos** de la ruta (`se_excluye`), así que `"work"` sin barra excluye toda la
carpeta. Ya pasó una vez que un patrón con barra (`docs/referencias`) parecía excluir y no excluía
nada; por eso la prueba ejecuta el filtro en vez de buscar la palabra.

## Revisión antes de subir

`work/` estaba ignorada justamente porque «lo que entre puede traer datos de terceros». Antes de
versionarla se leyó lo que no había generado esta sesión: el informe de la prueba 03 y la
presentación al directorio. Traen la PII enmascarada por el propio auditor y solo datos de prueba
(RUT 12.345.678-5 en las fichas y pautas, que es el dato de prueba del template). El material del
taller (template y caso Los Alerces) es de UAI × Xerax: la repo es privada.

**Sin encabezado de grupo en los documentos de `work/`, a propósito**: son entregables que se suben
tal cual al auditor, y el encabezado quedaría dentro del documento evaluado. El `README.md` de la
carpeta sí lo lleva.

## Lo que apareció al commitear: git tomaba tres PDF por texto

El `pre-commit` frenó el commit: «estos archivos no están en UTF-8» — los tres informes del
auditor. **No era un falso positivo del hook.** `git check-attr` decía `text: auto` y `git diff
--numstat` les contaba líneas: con `* text=auto`, git **adivina** si un archivo es texto, y esos PDF
no tienen bytes nulos. En un checkout de Windows git les habría convertido los finales de línea y
los habría dejado **corruptos**.

El arreglo no es saltar el hook: es declararlos binarios en `.gitattributes`. Después, los 14
binarios de `work/` quedan como binarios y son **idénticos byte a byte** a los del computador del PM.

## Verificación

| Qué | Cifra | Comando |
|---|---|---|
| Archivos versionados en `work/` | **24** | `git ls-files work \| wc -l` |
| De esos, los que subiría el despliegue | **0** | `grep -o 'subida *: [0-9]*' evidencias/0041-work-a-github/lista_de_subida.txt \| grep -o '[0-9]*$'` |
| Binarios de `work/` que git ya NO trata como texto | **14** | `grep -c ': text: unset$' evidencias/0041-work-a-github/binarios.txt` |
| Binarios de `work/` idénticos byte a byte al original | **14** | `grep -c '^idéntico' evidencias/0041-work-a-github/binarios.txt` |
| Pruebas nuevas que fallan sin la exclusión | **2** | `grep -c '^FAILED' evidencias/0041-work-a-github/regresion_sin_exclusion.txt` |

Suite completa: ver `evidencias/0041-work-a-github/suite.txt`.

## También

- `README.md`: 23 archivos de prueba. Decía 20, y ya eran 22 en `main` antes de este cambio (los PR 26 a 29 agregaron dos); el verificador de cifras lo encontró al commitear.

## Pendiente

- **Nada de esto toca la VPS.** Si `work/` ya estuviera en el servidor por algún motivo, el aviso
  de archivos huérfanos del despliegue lo diría; hoy nunca se subió, porque estaba ignorada.
