<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0002-persistencia-postgresql.md`
> **Objetivo:** Registro 0002 — instrucciones ejecutadas: toda la persistencia a PostgreSQL con esquema propio
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 1550 · **Última modificación:** 20261129 1550
<!--/encabezado-grupo-->

# Registro 0002 · Prompts ejecutados

Sesión del 2026-11-29. Las instrucciones llegaron de forma incremental, mientras se preparaba el
despliegue; cada una amplió o acotó la anterior.

1. «revisa este proyecto, la repo asociada y el clon. Y me das un estatus de tu entendimiento.»
2. «partamos con el deploy, dame las instrucciones para hacerlo.»
3. «tienes que cambiar sqlite por posgresql completamente.»
4. «en recetario.env lo copias de t2cs.env»
5. «rev¡sa que cree los recetario.etmk.cl y monitorrecetario.etmk.cl.»
6. «tienes que usar esa data de sqlite para llevar a posgresql»
7. «en el Mac de prueba, pero en la VPS hay posgresql que essta en producción así que tienes ue crear
   un esquema propio y tener mucho cuidado.»

Decisión consultada en el camino: qué debe pasar con el **login** si PostgreSQL se cae. Respuesta del
usuario: «usas a posgresql y fallback con inmemory» → se implementó como **caché de solo lectura**
poblada desde PostgreSQL (no re-siembra la `CLAVE_INICIAL`). Ver `docs/decisiones/ADR-0002`.

Salida completa en [`respuestas/0002-persistencia-postgresql.md`](../respuestas/0002-persistencia-postgresql.md).
