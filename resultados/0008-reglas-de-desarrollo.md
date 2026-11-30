<!--encabezado-grupo-->
> **Archivo:** `resultados/0008-reglas-de-desarrollo.md`
> **Objetivo:** Registro 0008 — reporte del paso 3: reglas de desarrollo, especificación y constitución
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2340 · **Última modificación:** 20261129 2340
<!--/encabezado-grupo-->

# Registro 0008 · Las reglas de desarrollo del proyecto

Prompt: [`prompts_ejecutados/0008`](../prompts_ejecutados/0008-reglas-de-desarrollo.md) ·
Evidencia: [`evidencias/0008-reglas/`](../evidencias/0008-reglas/)

## 1. Qué se produjo

| Documento | Estado |
|---|---|
| [`docs/reglas/reglas_desarrollo.md`](../docs/reglas/reglas_desarrollo.md) | **488 líneas, sin huecos.** El documento normativo del repositorio |
| [`docs/requerimientos/especificacion.md`](../docs/requerimientos/especificacion.md) | **Borrador.** 14 requisitos, 7 reglas de negocio y 5 criterios, **todos marcados «observado, sin revisar»** |
| [`docs/requerimientos/constitucion.md`](../docs/requerimientos/constitucion.md) | **7 preguntas al PM. Ningún principio escrito por el agente** |

## 2. La regla nueva del PM: todo por PR

Queda en §8 como regla dura, con su consecuencia escrita y no escondida: **hoy no hay CI**, así que el
pull request es una puerta de **revisión humana**, no automática. Lo único que verifica antes de
publicar son los hooks locales, que corren en la máquina de quien empuja. Montar CI sobre el PR es lo
que cierra esa brecha, y está declarado en la adopción.

## 3. Tres divergencias respecto de la plantilla, resueltas a favor del proyecto

La regla del paso es clara: donde el proyecto contradiga a la plantilla, **gana el proyecto y se
escribe el motivo**. Una convención distinta con motivo no es una brecha.

1. **Encabezado de archivos** — cinco campos del curso, visibles al renderizar, en vez de los siete del
   manual.
2. **Planes y walkthroughs** — la bitácora de tres patas en vez de `docs/planes/` y `docs/revisiones/`.
   Cumple lo mismo y agrega la **prueba**, que el manual no exige: es más estricta.
3. **Flujo** — pull request, por decisión del PM, en vez de *trunk-based*.

## 4. Cuatro brechas marcadas 🚧 en vez de afirmarse

Un documento de reglas que describe una arquitectura inexistente es el defecto que este paso existe
para evitar. Por eso:

- **No existe módulo de configuración central**: medido, **59 lecturas de `os.environ` en 18 módulos**.
- **No hay linter, verificador de tipos ni análisis de seguridad.**
- **`tools/aplicar_encabezados.py` daña archivos**, así que la convención de encabezados no tiene
  mecanismo que la verifique, y está **prohibido correrla**.
- **Los precios del catálogo no llevan fecha de actualización**, que el punto 6 exige.

## 5. Un bloque condicional que decidí NO incluir

La plantilla trae «**portado con original de referencia**», y el diagnóstico había listado ese rasgo
porque el proyecto deriva de `tarea_2_curso_2`. **No lo incluí**: ese bloque impone que el original sea
un diseño cerrado y que la traducción sea regenerable desde él. Acá no es así —se podó y se
evolucionó—, y aplicarlo habría metido reglas falsas en el documento. Una regla que no aplica enseña a
saltear las que sí.

Conservados: **A** (web), **B** (base relacional), **D** (máquina compartida), **E** (LLM), **F**
(fuentes externas). Borrados: contenedores, escritorio y librería/CLI.

## 6. §11.1 — ocho trampas que ya costaron tiempo

La sección que más se consulta. Se sembró con lo que esta sesión vivió, no con generalidades: escribir
en la base de otro proyecto, la suite no hermética, la plantilla de entorno que habría dejado el sitio
sin usuarios, el despliegue que iba a subir credenciales, las referencias colgantes tras podar agentes,
**«reportar no es cerrar»**, la herramienta del proyecto que daña archivos, y el `python3` del PATH que
no es el del proyecto.

## 7. Verificación

- **0 huecos `<ASÍ>`** en las reglas.
- **Cada módulo de la tabla §3 comprobado contra el disco**, uno por uno; `docs/planes/`, declarada
  como «no se construye», efectivamente no existe.
- **§4.4 se corrigió con la evidencia en la mano**: decía dos archivos sobre las 500 líneas y son
  **tres** — `web.py` (528) faltaba.
- **Enlaces**: AGENTS.md 27 relativos / 0 rotos y **0 marcas 🚧 pendientes** (se quitaron al existir el
  archivo); reglas 16 / 0; especificación 4 / 0.
- **Suite**: 151 pasan, 10 se saltan.

## 8. Lo que el PM tiene que decidir

1. **Las 7 preguntas de la constitución.** Hasta que las conteste, la especificación **no se da por
   aprobada**: así lo dice el molde.
2. **El «fuera de alcance» de la especificación está vacío a propósito.** Es lo que evita que alguien
   complete en seis meses algo que se descartó. Los candidatos están en `MEJORAS_FUTURAS.md` y en el §9
   de `analisis.md`, pero ninguno es decisión mientras el PM no lo diga.
3. **Si los 39 requerimientos del punto 6 entran como requisitos decididos**, y en qué orden.
