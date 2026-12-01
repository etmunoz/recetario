> **Archivo:** `prompts_ejecutados/0052-verificador-solo-lectura.md`
> **Objetivo:** Que la herramienta de diagnóstico no modifique lo que viene a medir
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1900 · **Última modificación:** 20261201 1900

# 0052 · El verificador no puede cambiar lo que mide

## De dónde sale

Del propio ciclo de cierre. Antes de que el PM corriera con `sudo` el verificador contra producción,
revisé qué hacía de verdad, y encontré que **llamaba a `asegurar_bd()`** — que hace `ALTER TABLE` y
los `UPDATE` del poblado de columnas.

El archivo se describía en su propio encabezado como *«sin escribir una sola fila»*. **Las dos cosas
no podían ser verdad a la vez**, y la que estaba escrita era la falsa.

## Por qué no se podía dejar pasar

El comando que estaba a punto de correrse era `sudo … ver_estado_catalogo.py` contra el PostgreSQL de
producción compartido. Una herramienta de diagnóstico que escribe convierte la verificación en una
intervención: después de correrla, el estado que informa es el que ella misma creó.
