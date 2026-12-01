> **Archivo:** `resultados/0051-estado-verificable.md`
> **Objetivo:** Los dos motivos del silencio en el journal, y el verificador que ya no depende de él
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1830 · **Última modificación:** 20261201 1830

# 0051 · Resultado · El estado se le pregunta a los datos

## Los dos motivos del silencio, los dos míos

**1 · El servicio equivocado.** Indiqué `journalctl -u recetario-api`. El gateway **no toca el
catálogo**: el único `asegurar_bd()` fuera del módulo está en `src/canales/admin.py:731`, en el
arranque del **administrador**. La línea, si salió, salió ahí.

**2 · El `stdout` sin flush.** **Ninguna de las seis unidades declaraba `PYTHONUNBUFFERED`.** Cuando
el journal recoge la salida, Python la trata como un canal de bloque y la deja en un buffer de varios
KB: una línea de diagnóstico de un proceso que queda vivo sirviendo peticiones **puede no aparecer
nunca**. Sin fallar, sin aviso.

Así que el silencio era compatible con tres cosas distintas —la columna ya tenía dato, el poblado no
corrió, o el mensaje está en un buffer— y **no permitía distinguirlas**. Eso es una verificación que
no verifica.

## Lo que se arregló

**`PYTHONUNBUFFERED=1` en las seis unidades**, puesto recorriendo `deploy/systemd/recetario-*.service`
y no escribiendo una lista a mano, con el motivo en el propio archivo. *Requiere copiar los units a
`/etc` y `daemon-reload`: es un paso con sudo del PM.*

**`tools/ver_estado_catalogo.py`** — de sólo lectura. Cuenta, por cada columna opcional, cuántas filas
tienen valor propio y cuántas siguen en el valor por defecto, y puede volcar la fila completa de un
ingrediente. Es la verificación que no depende de ningún mensaje: **le pregunta a los datos**.

Y lo más importante de su diseño: **con el backend volátil sale con 2 (NO SÉ)** y lo dice en la
primera línea —*«Esto NO es producción»*—, en vez de informar alegremente sobre un catálogo en RAM.
Es el mismo criterio que salvó la corrida en seco de `actualizar_catalogo.py` esta mañana.

No imprime ningún secreto: ni el DSN, ni usuarios, ni claves. Sólo cuenta filas y muestra dato de
negocio.

## La lección, que es la de siempre con otra cara

Ya está anotada en `docs/APRENDIZAJES.md` como *derivar en vez de preguntar*. Acá la forma fue
**verificar un efecto por su rastro en un log en vez de por su resultado en los datos**. El rastro es
una consecuencia del efecto, no el efecto — y tiene sus propios modos de falla, que son justamente
los dos de arriba.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **320 pasan, 10 se saltan** |
| El verificador dice NO SÉ sin Postgres | correrlo sin `PG_DSN` | sale **2**, y lo dice en la 1ª línea |
| Informa bien con datos | correrlo sobre el catálogo sembrado | 103 ingredientes · 76 recetas, 13 columnas |
| Las 6 unidades tienen el flush | `grep -c PYTHONUNBUFFERED=1 deploy/systemd/*.service` | 1 en cada una de las 6 |
| Quién llama a `asegurar_bd` | `grep -rn asegurar_bd src/` | sólo `admin.py:731` fuera del módulo |

Evidencias en `evidencias/0051-estado-verificable/`.

## Lo que esto NO hizo

- **No verificó producción todavía.** Eso es el paso siguiente, y ahora sí se puede: desplegar,
  reiniciar, y correr el verificador **con el entorno del servicio cargado**.
- **No puso el verificador en el `pre-push`.** Necesita el `PG_DSN` de producción; en local saldría
  siempre NO SÉ, y una comprobación que siempre dice NO SÉ enseña a ignorar las que sí miran.
- **No tocó el `print` del arranque.** Con el flush arreglado sirve, y es útil tenerlo; lo que ya no
  hace es ser la única forma de saber.
