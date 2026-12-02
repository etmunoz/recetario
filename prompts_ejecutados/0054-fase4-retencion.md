> **Archivo:** `prompts_ejecutados/0054-fase4-retencion.md`
> **Objetivo:** Fase 4 · DOC-G05 — política de retención, purga automática y borrado a pedido
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1320 · **Última modificación:** 20261202 1320

# 0054 · Fase 4 · DOC-G05, el último ticket alto

## Instrucción del PM

> «vamos por la fase 4»

Y en la misma sesión, las dos decisiones que atravesaban todos los documentos de la fase y que no me
correspondía tomar:

| Decisión | Lo que el PM eligió |
|---|---|
| El **plazo** que queda escrito en la política | **90 días** las conversaciones; 180 los logs técnicos, 365 la traza de auditoría |
| Quién ejecuta el **borrado a pedido** | **Sólo el administrador**, que ya tiene rol, CSRF y bitácora |

## Por qué se preguntó antes de escribir

El plazo **es** la política: queda en el código, en el manual, en el README y en el registro de
riesgos. Escribir todo con un número propio y cambiarlo después no es editar una constante, es
reescribir cinco documentos. Y el número no se podía derivar de nada: es criterio del PM, igual que
las decisiones D1 a D5.
