> **Archivo:** `prompts_ejecutados/0095-el-flujo-en-un-diagrama.md`
> **Objetivo:** La instrucción del PM: agregar el diagrama del flujo a la §3 de la ficha
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1900 · **Última modificación:** 20261222 1900

# 0095 · El flujo, en un diagrama

## La instrucción, textual

> «agrega el diagrama del flujo a la §3»

Sale de la propuesta que la revisión documental (bitácora 0094) dejó anotada **como propuesta y no
como hallazgo**: la §3.2 describía el flujo en una tabla de dieciocho filas y un diagrama ahorraba
tres párrafos.

## Lo que había que decidir primero

**El formato.** La ficha se entrega como **PDF** y `tools/exportar_pdf.py` **no renderiza Mermaid**:
un bloque así habría salido como código crudo, que es peor que no tener diagrama. La ficha ya usa
arte ASCII con caracteres de caja para su diagrama de arquitectura, así que el del flujo sigue ese
formato. Se verificó exportando el PDF.

## Lo que apareció al dibujarlo

Dibujar obliga a ordenar, y ordenar destapó tres inconsistencias que la tabla escondía. Están en el
resultado.
