<!--encabezado-grupo-->
> **Archivo:** `docs/revisiones/auditoria_codigo_20261130_0030.md`  
> **Objetivo:** Auditoría de código — paso 7 de la adopción del manual de ingeniería  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261130 0030 · **Última modificación:** 20261130 0030
<!--/encabezado-grupo-->

# Auditoría de código — 2026-11-30 00:30

> **Esto es un reporte, no una limpieza.** No se borró ni se editó nada de código al auditar.
> Borrar «código muerto» que en realidad se usa de forma dinámica es la forma más común en que
> una limpieza rompe producción — y este reporte tiene **dos casos donde eso habría pasado**.
> Cada arreglo es un plan aparte, con sus pruebas.

## Qué se midió, y con qué

| Herramienta | Resultado |
|---|---|
| `referencias_cruzadas.py` | 884 objetos · 5211 aristas · **24 declarados** + **10 hallazgos nuevos** |
| `mapa_aplicacion.py` | 9 endpoints · 6 capacidades · *no cita nada inexistente* **y** *declara todas las superficies reales* |
| `auditoria_manuales.py` | dentro de la línea base (paso 6) |

**Se probó sin configuración primero**, como la plantilla exige: 884 objetos sobre 78 archivos `.py`
y 54 `.md` es plausible para el tamaño del repositorio. *Cero hallazgos sobre nada no es cero*, y
declarar carpetas a medias habría dejado de mirar parte del código.

---

## Severidad 1 · Lo que se rompe si alguien lo «limpia»

**No son hallazgos: son los falsos positivos peligrosos**, declarados en
`referencias_cruzadas.toml` con su motivo. Van primero porque el riesgo de esta auditoría no es
que falte un hallazgo: es que alguien actúe sobre uno de estos.

| Objeto | La herramienta dice | La verdad | Qué pasa si se borra |
|---|---|---|---|
| `src/agente_cocinachilena/graph.py` · `src/agente_administrador/graph.py` | huérfano: *nada lo importa* | se registran **por cadena** en `langgraph.json`: `"./src/agente_cocinachilena/graph.py:graph"` | **el sistema entero deja de funcionar** |
| 14 × `Handler.do_GET` / `do_POST` / `log_message` | función muerta | subclases de `BaseHTTPRequestHandler`, las llama `ThreadingHTTPServer` por nombre | **los tres sitios dejan de responder** |
| 2 × `redirect_request` | función muerta | subclases de `HTTPRedirectHandler` pasadas a `build_opener()` | las pruebas de voz y de QA siguen redirecciones que no deben seguir |

**Confianza: alta.** Verificado leyendo `langgraph.json` y los `import` de cada módulo, no por
inferencia.

---

## Severidad 2 · Lógica de sesión duplicada (el hallazgo que más importa)

### F1 · `web.py` no usa `sesion.py`, y reimplementa su mecánica completa

`src/canales/sesion.py` existe **para ser la mecánica compartida de sesión** de los tres canales.
Medido:

| Canal | Usa las constantes de `sesion.py` | Importa `sesion` |
|---|---|---|
| `monitor.py` | 3 veces | sí |
| `admin.py` | 4 veces | sí |
| **`web.py`** | **0** | **no** |

`web.py` —el sitio con más usuarios— tiene **su propio** `MAX_FALLOS = 6`, `VENTANA_FALLOS = 300`,
`SESION_TTL = 8 * 3600`, su propio almacén de sesiones y su propio manejo de cookie.

**Los tres valores coinciden hoy**, así que **nada está roto**. El problema es lo que pasa mañana:
cambiar la política anti-fuerza-bruta en `sesion.py` **no afecta al chat**, y no hay nada que lo
avise. Es lógica de seguridad en dos lugares con un solo dueño declarado.

**Confianza: alta** (verificado por conteo de usos e imports, y comparando los tres valores).
**Severidad: alta** por ser seguridad, aunque hoy no haya divergencia.

### F2 · `COOKIE_CHAT` está muerta *por consecuencia* de F1

`sesion.py:33` declara `COOKIE_CHAT = "recsid"` y nadie la usa: `web.py` escribe `"recsid"` como
literal en 6 lugares. Cambiar la constante hoy **no cambia nada**.

**No se arregla por separado:** se resuelve al resolver F1. Arreglarla sola —hacer que `web.py`
importe solo la constante— dejaría el 90 % de la duplicación en pie y daría la sensación de estar
hecho.

---

## Severidad 3 · Código muerto real

| # | Objeto | Qué es | Confianza |
|---|---|---|---|
| **F3** | `bd_recetas.py::_resolver` | **Superado por `_buscar_receta`** en la migración a PostgreSQL. `_resolver` opera sobre el diccionario `RECETAS` en memoria; la ruta viva consulta la tabla con `LIKE`. 0 referencias | **alta** |
| **F4** | `coordinador/auth.py::modo_demo` | Dead, **y falla hacia el lado permisivo**: devuelve `True` —*sin exigencia de token*— cuando no hay `A2A_TOKENS_VALIDOS` configurado. Hoy no tiene efecto porque nadie la llama | **alta** |
| **F5** | `memoria/bd.py::guardar_nombre` | Función pública del almacén que nada llama | **alta** |
| **F6** | `integraciones/ejemplo_mcp_langgraph.py` + su `consultar_meteosource` | **Vestigio del proyecto de origen**: `meteosource` era del agente de meteorología, uno de los 7 podados al derivar el Recetario. La desvinculación no lo alcanzó | **alta** |

> **F4 merece una línea aparte y es tarea del paso 8.** Una función muerta que, si alguien la
> cablea sin leerla, **desactiva la exigencia de token por omisión**, no es sólo código muerto: es
> un *fail-open* esperando. Que hoy nadie la llame es la única razón de que no importe.

> **F6 es la tercera vez que aparece un resto de los proyectos de origen** después de que la
> desvinculación se declaró completa (las otras dos: `tools/monitor_puente.py` y
> `tests/test_tarea2.py`, ambos encontrados en la VPS por el aviso de huérfanos del paso 6). El
> patrón no es descuido puntual: **la desvinculación se verificó buscando lo que se sabía que
> existía**, no barriendo el árbol.

---

## Severidad 4 · Módulos huérfanos: decisión, no defecto

«Sin uso» **no** es «muerto»: estos pueden ser puntos de entrada manuales legítimos.

| Módulo | Qué es | Mención viva |
|---|---|---|
| `tools/coordinador_web.py` | visor web del coordinador | solo bitácora congelada |
| `tools/evidencia_robustez.py` | genera evidencias de robustez | solo bitácora congelada |
| `tools/monitor_web.py` | visor web del monitor | solo bitácora congelada |
| `tools/prueba_voz_correo.py` | prueba de voz y correo | solo el plan de origen (congelado) |

**Ninguno tiene documentación viva** que diga cómo ni para qué correrlo. **Confianza: media** — hay
que preguntarle al PM si los usa.

### Y el límite que resultó ser un hallazgo: **este reporte borró 5 de sus propios hallazgos**

Al volver a correr la herramienta **después** de escribir este documento, los **7 hallazgos de tipo
`huerfano` desaparecieron** — los 2 declarados y los 5 reales. Medido:

| Momento | `huerfano` reportados | Declaraciones vigentes |
|---|---|---|
| antes de escribir este reporte | **7** | 24 |
| después de escribirlo | **0** | 22 *(las 2 de `graph.py` quedaron sin hallazgo)* |

**La causa, verificada:** la única mención nueva de esos módulos es **este archivo**. Una mención en
un documento cuenta como referencia para el chequeo de huérfanos, así que **nombrar un módulo en un
reporte lo saca de la lista de huérfanos.**

Eso contesta lo que esta auditoría había dejado como *«no sé»*: los cuatro scripts que el paso 2
anotó —`exportar_pdf.py`, `probar_gemini.py`, `qa_entrega.py`, `txt_a_png.py`— **nunca** aparecieron
como huérfanos porque `docs/adopcion_ingenieria.md` los nombra desde el paso 0. No era el
`if __name__ == "__main__"`: era la documentación.

**Las tres consecuencias prácticas:**

1. **El chequeo de huérfanos deja de servir para un módulo en cuanto algo lo documenta.** No es un
   defecto de la herramienta —un módulo citado en la documentación *está* referenciado, en algún
   sentido— pero sí un borde que hay que conocer antes de leer el número.
2. **La cifra de huérfanos hay que tomarla de una corrida hecha ANTES de documentar.** Las 7 de este
   reporte son esa corrida; las 0 de ahora no significan que el problema se resolvió.
3. **Las 2 declaraciones de `graph.py` quedaron sin hallazgo** y la herramienta pide borrarlas. Se
   borraron, **pero su motivo se conservó como comentario en `referencias_cruzadas.toml`**: si alguien
   deja de mencionar esos archivos en la documentación, el hallazgo vuelve **sin declarar**, y es el
   más peligroso de todo este reporte. El comentario está para que quien lo vea reaparecer lo
   reconozca en el acto.

---

## Severidad 5 · Documentación que cita código muerto

### F7 · `analisis.md` requisito E4 cita `_resolver()`

> «`_resolver()` hace coincidencia por subcadena sobre el nombre de la receta, no sobre marcas ni
> sinónimos de ingredientes»

**El veredicto ❌ sigue siendo correcto**: `_buscar_receta` hace exactamente eso
(`WHERE nombre LIKE %nombre%`). Lo que está viejo es **la función que cita**, que ya no corre.

**Severidad: baja** —la conclusión no cambia— pero es una cita que apunta a código muerto en el
documento que el PM usa para decidir el alcance. **Confianza: alta.**

---

## Resumen por confianza y severidad

| Severidad | Hallazgos | Confianza alta | Confianza media |
|---|---|---|---|
| 1 · rompe si se toca mal | 0 *(24 falsos positivos declarados)* | — | — |
| 2 · duplicación sensible | 2 (F1, F2) | 2 | 0 |
| 3 · código muerto real | 4 (F3–F6) | 4 | 0 |
| 4 · huérfanos a decidir | 4 | 0 | 4 |
| 5 · documentación | 1 (F7) | 1 | 0 |
| **Total** | **11** | **7** | **4** |

*Son 11 y la herramienta reportó 10: F7 no lo encontró ninguna herramienta, salió de leer por qué
`_resolver` estaba muerto.*

---

## Lo que NO se hizo, a propósito

- **Ninguna limpieza.** Auditar no es reparar.
- **La comprobación de referencias cruzadas sigue APAGADA** en `.githooks/comprobaciones`. Está
  calibrada, pero con 10 hallazgos nuevos la herramienta sale con 1 y **frenaría cada push** por
  algo que nadie decidió. Un hook que frena siempre es un hook que se saltea. Se enciende cuando
  estos hallazgos estén resueltos o declarados.
- **Las 6 salidas generadas** (`docs/referencias/hallazgos.md` y compañía) se agregaron al
  `.gitignore`: son derivados regenerables. `docs/referencias/mapa.yaml` **sí** se versiona, porque
  se escribe a mano.

## Qué atacar primero — propuesta al PM

1. **F1** (sesión duplicada). Es seguridad, y es el único que puede morder sin avisar. Arreglarlo
   cierra F2 de paso.
2. **F6** y **F4** juntos: los dos son restos, y F4 falla hacia el lado permisivo.
3. **F7**: una línea en `analisis.md`.
4. **F3, F5** y los cuatro huérfanos: barato, pero necesita que el PM confirme que no los usa.
