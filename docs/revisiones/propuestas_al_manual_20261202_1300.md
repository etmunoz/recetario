<!--encabezado-grupo-->
> **Archivo:** `docs/revisiones/propuestas_al_manual_20261202_1300.md`  
> **Objetivo:** Propuestas al manual central de ingeniería surgidas en la fase 4 de la remediación  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261202 1300 · **Última modificación:** 20261202 1300
<!--/encabezado-grupo-->

# Propuestas al manual central — 2026-12-02

**Para el PM.** Este proyecto **no modifica** el repositorio central. Lo que sigue es una propuesta
para que la lleve quien corresponda, y allá entra por un plan con una tarea por propuesta.

El caso se cuenta **anonimizado**: se conserva la forma del defecto y su consecuencia, no la identidad
del sistema.

---

## P-1 · `verificar_cifras.py` trata el registro histórico como si afirmara el presente

### La forma del problema

La herramienta recorre «todos los documentos vivos» y lee cualquier celda de tabla con un comando al
lado como una **cifra declarada que debe coincidir hoy**. En un proyecto que lleva **bitácora fechada**
—un documento por tarea ejecutada, con una tabla «cómo se verificó»— eso produce dos cosas:

1. **Discrepancias que son correctas.** Un registro de hace dos semanas decía «24 archivos en tal
   carpeta». Hoy son 26, porque se agregaron dos. **El documento no está mal: registra un momento**, y
   los registros congelados no se editan (cap. 08 §2). La herramienta lo reporta igual, para siempre.
2. **Ruido de formato en masa.** Las tablas de verificación de una bitácora no tienen la forma
   `Cifra | Comando`: tienen `Qué | Cómo | Resultado`, y una celda suele llevar varias cifras («360
   pasan, 10 se saltan»). La herramienta las lee como cifras mal formadas.

Medido en este proyecto: **72 cifras, 15 verificadas, 1 discrepa, 46 mal formadas**. De las 46, las
46 están en la bitácora. Corriendo sólo los documentos vivos: **6 cifras, 6 verificadas, 0 mal
formadas** — y ahí apareció la cifra falsa que importaba, en el README.

### Las tres preguntas

**Qué se perdió.** No el error: el tiempo. Con 46 líneas de ruido, el reporte **no se lee**, y la
única discrepancia real del README —afirmaba 23 archivos de prueba cuando había 26— quedó enterrada
entre registros históricos correctos. El control existía y no protegía.

**Por qué el sistema lo permitió.** Porque *«documento vivo»* está definido por **ubicación**
(`historicos/`) y no por **naturaleza**. Un registro de bitácora no está en `historicos/` y sin
embargo es tan congelado como un plan archivado: su contenido describe el instante en que se escribió.
La herramienta no tiene forma de saberlo, y el proyecto no tiene forma de decírselo.

**Qué impide que vuelva a pasar sin depender de que alguien se acuerde.** Que la herramienta acepte
una **exclusión declarada** —como ya hacen `auditoria_superficies.toml` y `referencias_cruzadas.toml`,
con motivo obligatorio—, o que reconozca por convención los directorios de registro. Mientras no la
haya, cada proyecto con bitácora tiene que envolverla, y un envoltorio por proyecto es la forma de que
cada uno lo resuelva distinto.

### La propuesta concreta

1. Que `verificar_cifras.py` admita un `verificar_cifras.toml` con `excluir = [...]` y un `motivo`
   obligatorio por entrada, igual que las otras dos herramientas de auditoría.
2. Que la plantilla de ese archivo traiga ya excluidos los directorios de registro que el propio
   manual define —bitácora de tres patas y evidencias—, con el motivo escrito: *un registro fechado
   afirma un momento, no el presente*.
3. Que una celda con **más de una cifra** se cuente aparte de «mal formada»: hoy se mezcla el error de
   formato con una convención distinta, y eso impide ver cuántas cifras están realmente sin verificar.

### Criterio de verificación, ejecutable

Sobre un repositorio con bitácora:

```
# antes: el ruido tapa la señal
verificar_cifras.py                     # -> muchas "mal formadas", todas en la bitácora
# después, con la exclusión declarada:
verificar_cifras.py                     # -> 0 mal formadas, y las discrepancias son de documentos vivos
# y la exclusión no puede ser silenciosa:
verificar_cifras.py --mostrar-excluidos  # -> lista cada ruta excluida con su motivo
```

Y el control de que no excluye de más: una cifra falsa **puesta a propósito en un documento vivo**
tiene que seguir apareciendo.

---

## Lo que NO se propone subir, y por qué

- **El envoltorio `tools/verificar_cifras_vivas.sh`.** Es de este proyecto: nombra sus carpetas de
  bitácora y su forma de declarar el intérprete. Lo que sube es la necesidad que lo hizo existir, no
  el archivo.
- **Los plazos de retención, la pestaña «Datos», `SOLO_ADMIN`.** Son requerimientos de esta solución.
- **El agujero del permiso del `POST`.** La forma general —*un permiso gobernado por una lista
  mantenida a mano al lado de la lista que debería gobernarlo*— **ya está en el manual** como «una
  lista mantenida a mano al lado de lo que enumera» (cap. 18 §5). No hace falta una propuesta nueva:
  hace falta aplicarla, y este caso es un ejemplo más de los que el capítulo ya enumera.
