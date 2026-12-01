> **Archivo:** `resultados/0052-verificador-solo-lectura.md`
> **Objetivo:** El verificador pasa a ser de sólo lectura de verdad, y las erratas de los comandos a producción
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1905 · **Última modificación:** 20261201 1905

# 0052 · Resultado · El verificador no cambia lo que mide

## 1 · El defecto de la herramienta, encontrado antes de usarla

`tools/ver_estado_catalogo.py` llamaba a `bd.asegurar_bd()` para conocer el backend. Eso corre
`_actualizar_esquema()` —`ALTER TABLE`— y `_completar_columna_recien_creada()` —los `UPDATE` del
poblado. Y el encabezado del archivo decía *«sin escribir una sola fila»*.

El comando que estaba a punto de ejecutarse era `sudo … ver_estado_catalogo.py` contra el PostgreSQL
de producción. **Una herramienta de diagnóstico que escribe convierte la verificación en una
intervención**: después de correrla, el estado que informa es el que ella misma creó, y ya no se puede
saber cuál era.

**El arreglo:** lee con `bd._conn()` y hace sus propios `SELECT`. Lo único que corre al conectar es el
`CREATE TABLE IF NOT EXISTS` del almacén, que es idempotente y no toca filas. Consecuencias que valen:

- **Ya no siembra**, así que en local con InMem informa `0 ingredientes` — que es la verdad de ese
  proceso. Antes mostraba 103 porque los había creado ella.
- **Si una columna no existe, lo dice** (`← LA COLUMNA NO EXISTE en la tabla`) y devuelve 1, en vez de
  crearla. Crearla es trabajo del arranque del servicio.

La prueba que lo fija deja una columna entera en su valor por defecto y comprueba que el verificador
**la reporta y no la puebla**.

## 2 · Dos erratas en los comandos a producción, de la misma forma

| Lo que mandé | Por qué falló |
|---|---|
| `sudo cp ~web6/recetario/…` | `~web6` es el **raíz web** de ISPConfig (`/var/www/clients/client1/web6`), no el home del usuario de shell |
| `sudo cp /var/…/recetario/deploy/systemd/recetario-*.service …` | el **glob lo expande el shell del usuario**, y `administrator` no puede atravesar `…/home/etmkuseretmk2` (`drwxr-x--- web6:client1`); `cp` recibió el asterisco literal |
| `sudo -u web6 … . /etc/recetario.env` | `web6` **no puede leer** ese archivo: lo lee systemd como root y lo inyecta al servicio |

Las tres son la misma: **escribí el comando desde lo que yo veía en mi sesión —que entra como
`etmkuseretmk2`— en vez de desde lo que puede ver y hacer quien lo ejecuta.** Es una variante de lo
que ya anoté hoy: verifiqué contra mi propio contexto, no contra el de producción.

El arreglo del segundo caso es dejar que **root expanda el glob**, metiendo todo dentro de
`sudo bash -c '…'`. El del tercero, correr el verificador como root con `PYTHONDONTWRITEBYTECODE=1`
—ahora que es de sólo lectura, es seguro—, porque el `PG_DSN` sólo lo puede leer root.

## 3 · Lo que sí quedó verificado del despliegue

| Qué | Cómo | Resultado |
|---|---|---|
| El código desplegado es el de `main` | sello `.desplegado` en la VPS | `1f43327` |
| El reinicio fue **después** del despliegue | `mtime` del archivo vs `ActiveEnterTimestamp` | 17:34:47 → 17:36:24 UTC |
| Las 6 unidades en `/etc` tienen el flush | `grep -c PYTHONUNBUFFERED=1 /etc/systemd/system/recetario-*.service` | 6 × `:1` |
| Los **procesos vivos** lo tienen | `/proc/<pid>/environ` de `admin` y `fichas` | los dos |
| Los 5 puertos responden | `curl` a 2026/8810/8811/8812/8813 | 200 · 404 · 302 · 200 · 200 |

El 404 de `:8810` es correcto —el gateway no publica raíz— y el 302 de `:8811` es el redirect al login.

## Cómo se verificó esta tanda

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **321 pasan, 10 se saltan** |
| El verificador no escribe | dejar una columna en su valor por defecto y correrlo | la reporta, no la puebla |
| Detecta una columna ausente | `DROP COLUMN azucares_g` y correrlo | `← LA COLUMNA NO EXISTE` |
| Dice NO SÉ sin Postgres | correrlo sin `PG_DSN` | sale 2, y **lo escribe**, no sólo en el código |
| La forma del comando corre en la VPS | ejecutarlo allá como `etmkuseretmk2` | corre; sale 2 por falta de `PG_DSN` |

Evidencias en `evidencias/0052-verificador-solo-lectura/`.

## Lo que esto NO hizo

- **Sigue sin verificar producción.** Es lo único que falta, y ya no hay nada que lo bloquee.
- **No probé el comando con `sudo`**, porque no tengo ese acceso. Lo que sí probé es todo lo demás de
  su forma, corriéndolo en la VPS como el usuario del despliegue.
