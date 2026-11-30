<!--encabezado-grupo-->
> **Archivo:** `resultados/0015-readme.md`  
> **Objetivo:** Resultado 0015 — README al estandar: indice, estado verificable y una sola arquitectura  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2320 · **Última modificación:** 20261129 2320
<!--/encabezado-grupo-->

# Resultado 0015 — el README del proyecto

## 1. El defecto que el paso nombra como el mas humillante, y estaba

El README mandaba correr:

    uv run --with pytest pytest tests/test_tarea2.py -q

**`tests/test_tarea2.py` no existe.** Es un resto de `tarea_2_curso_2`: al derivar el Recetario las
pruebas se reorganizaron en 16 archivos y el comando quedo apuntando al viejo. Cualquiera que siguiera
el README obtenia un error. Ademas corria **un** archivo, no la suite.

Reemplazado por `uv run pytest -q`, **corrido de verdad**: 151 pasan, 10 se saltan.

Se verificaron tambien, uno por uno: `uv sync` (hay `uv.lock`), las 4 rutas de servicios —compilan—,
`langgraph.json`, los 3 enlaces de la seccion y las 11 variables que el README promete en
`.env.example`.

> **Un error propio, en el camino:** reporte al PM que faltaban `PG_DSN` y `PG_SCHEMA` en
> `.env.example`. **Era falso.** Estan, comentadas y con buena explicacion (lineas 25 y 28); mi patron
> `^#\?VAR` no contemplaba el espacio despues del `#`. Se corrigio en el momento. La leccion no es
> «revisar mejor»: es que un patron que no encuentra algo **no prueba que no este**, igual que un
> `grep` vacio no prueba un exito (ver 0012 §5).

## 2. La duplicacion: la arquitectura se contaba en CUATRO lugares

Medido por afirmaciones repetidas (`solo 127.0.0.1`, `PostgresSaver`, `allowlist`,
`anti-fuerza-bruta`, `guardia_entrada`): README (85 de 189 lineas), `docs/ARQUITECTURA.md` (167),
`AGENTS.md` y `ARQUITECTURA.txt` (93).

**La copia del README era la que iba a quedar vieja**, porque la regla 9 de `AGENTS.md` solo obliga a
actualizar `docs/ARQUITECTURA.md`.

**Decision del PM:** el README conserva el **diagrama ASCII** y la orientacion —la constitucion §2
pide que la ruta sea visible para los profesores, y quien llega tiene que ver la forma del sistema sin
abrir otro archivo—, y el detalle (agentes, flujo nodo por nodo, fuentes de datos, seguridad,
despliegue) pasa a ser **un enlace** al documento vivo.

### `ARQUITECTURA.txt` eliminado, despues de comprobar que no se perdia nada

Segunda decision del PM: *«hay que dejar uno»*. Se elimino `ARQUITECTURA.txt` y quedo
`docs/ARQUITECTURA.md`.

**Antes de borrar se verifico el contenido**, porque borrar sin mirar es como se pierde informacion:
se extrajeron las **26 piezas** que el `.txt` nombraba y se comprobo que **todas** estan en
`docs/ARQUITECTURA.md`. Seis parecian faltar —`Configuracion`, `Coordinacion`, `FRONTEND WEB`,
`Monitorizacion`, `Registro de eventos`, `Trazabilidad`— y era un artefacto de la busqueda: el `.txt`
escribe sin acentos y el `.md` con. Comprobadas una por una.

Y su proposito —ver el sistema **sin renderizador**— lo cubre el diagrama ASCII que el README
conserva.

**Esto revierte una decision declarada**, asi que se actualizo donde estaba escrita:
`docs/adopcion_ingenieria.md` la tenia en «Lo que NO se va a tocar» como *«son para entrega del
curso»*. Ahi ahora dice que `LEAME.txt` se conserva y `ARQUITECTURA.txt` se elimino, con el motivo.
**Una decision revertida en silencio deja el documento mintiendo.**

Referencias corregidas en los documentos **vivos**: `AGENTS.md:73` y `LEAME.txt:107`. Las de
`resultados/0001`, `resultados/0002` y `evidencias/0005` **no se tocaron**: son historia congelada.

## 3. Lo que el README no tenia y ahora si

| Seccion | Por que importa |
|---|---|
| **Estado**, con tabla *Cifra \| Comando* | Hasta hoy el `post-commit` decia en **cada commit**: *«NO SE: no se encontro ninguna tabla Cifra \| Comando»*. Ahora el verificador corre y compara |
| **Donde esta cada cosa** | El indice, ruteado por *usar* / *modificar* / *operar* / *registro*. Es la que el manual dice que mas falta: sin ella, saber que existe obliga a recorrer `docs/` entero |
| **Que vas a ver** | Convierte «se instalo» en «entendi que hace» |
| **Estructura del repositorio** | Mapa de orientacion, no un listado del arbol |
| **Alcance y limites** | Lo que el sistema **no** hace a proposito. Sin esto, quien lee asume que lo no mencionado funciona |
| **Licencia y uso** | No existia. La ausencia de licencia **no** significa libre: significa que nadie puede usarlo legalmente. Queda «uso academico interno», explicito |

La seccion **Pruebas** ahora dice **que NO cubre la suite** (no hay CI; Gemini simulado; PostgreSQL
real solo donde esta declarado; nada de navegador, voz, correo real, proxy ni systemd; el despliegue
se verifico a mano).

## 4. La tabla de cifras: 5 de 5 verificadas

| Que | Cifra |
|---|---|
| Agentes locales | 2 |
| Archivos de prueba | 16 |
| Servicios systemd | 6 |
| ADR | 2 |
| Requerimientos del analisis | 39 |

    5 cifras en 1 documentos: 5 verificadas, 0 discrepan, 0 mal formadas, 0 no verificables.
    Todas las cifras declaradas coinciden con su comando.

**Y una fila se quito despues de probarla.** El primer intento declaraba «Registros de bitacora:
14», y el `post-commit` del propio commit la marco como discrepante: habia pasado a 15, porque ese
commit agregaba este registro. Subirla a 15 era el arreglo facil y el equivocado — **esa cifra va a
discrepar en cada commit que agregue un registro**, y un control que se pone rojo por algo rutinario
es el que se aprende a ignorar (manual, cap. 18 §2). Se quito la fila y **la omision quedo declarada
en el README**, con el motivo.

**Dos cosas mas que costo acertar:**

1. **La cifra de la suite NO va en la tabla, a proposito.** El verificador solo admite ocho programas
   que no ejecutan ni escriben (`git ls-files`, `grep`, `wc`, `cut`, `cat`, `head`, `echo`,
   `printf`): **no corre `pytest`**. Ponerla ahi habria dejado un comando que nadie verifica, y *una
   cifra con un comando al lado que no se corre parece verificacion y es lo contrario*. Va en prosa,
   con su comando y su fecha, y el README dice por que.
2. **El primer intento de la fila 39 fallo** y el verificador lo dijo: el `\|` que una tabla de
   Markdown exige se desescapa a `|`, que en una expresion regular es alternancia y rompe el patron
   (`grep` salio con 2). Se reescribio sin barras: `grep -cE '^. [A-Z]+[0-9]+ ' analisis.md`.
   **La herramienta encontro el error que yo no habria visto leyendo.**

## 5. Verificacion

| Que se comprobo | Resultado |
|---|---|
| Los 22 enlaces relativos del README | **22/22 resuelven** |
| Las 4 anclas internas, contra los titulos reales | **4/4** |
| Tabla de cifras | **5/5 verificadas**, 0 discrepan |
| Comando de pruebas del README, corrido | **151 pasan, 10 saltadas** |
| Las 4 rutas de servicios compilan | **ok** |
| Enlaces vivos al archivo eliminado | **0** (solo quedan en historia congelada) |
| Suite completa tras los cambios | **151 pasan, 10 saltadas** |

## 6. Lo que queda anotado para los pasos siguientes

- **La seccion «Seguridad» salio del README** y hoy apunta a las reglas. Cuando el **paso 8** escriba
  `manual_riesgos.md` y el modelo de amenaza, ese enlace debe repuntar ahi.
- **`AGENTS.md` sigue contando la arquitectura** en su seccion «Piezas». Es la tercera copia. No se
  toco en este paso —no es su alcance y el PM pidio cuidado con romper cosas—, pero queda anotado:
  deberia quedar como enlace a `docs/ARQUITECTURA.md`.
- **`LEAME.txt` se deriva del README a mano.** No hay nada que lo mantenga sincronizado; el README lo
  declara para que nadie lo edite creyendo que es la fuente. Candidato a generarse, o a eliminarse si
  la entrega del curso no lo exige.
