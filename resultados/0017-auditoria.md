<!--encabezado-grupo-->
> **Archivo:** `resultados/0017-auditoria.md`  
> **Objetivo:** Resultado 0017 — auditoria de codigo: 11 hallazgos, 7 de confianza alta, cero limpieza  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 0035 · **Última modificación:** 20261130 0035
<!--/encabezado-grupo-->

# Resultado 0017 — la auditoria del paso 7

**El reporte completo** esta en
[`docs/revisiones/auditoria_codigo_20261130_0030.md`](../docs/revisiones/auditoria_codigo_20261130_0030.md).
Aca va lo que hay que saber sin leerlo entero.

## 1. No se limpio nada, y es la regla del paso

Auditar no es reparar: produce un reporte, no un commit de limpieza. Y en esta auditoria **eso no es
una formalidad**: hay dos hallazgos donde actuar habria roto produccion.

## 2. Los dos falsos positivos peligrosos

| Objeto | La herramienta dice | La verdad | Si se borra |
|---|---|---|---|
| los dos `graph.py` | huerfano, nada lo importa | `langgraph.json` los carga **por cadena** | **el sistema entero deja de funcionar** |
| 14 × `do_GET`/`do_POST`/`log_message` | funcion muerta | los llama `ThreadingHTTPServer` por nombre | **los tres sitios dejan de responder** |

Los dos estan **declarados** en `referencias_cruzadas.toml` con su motivo, para que la proxima
corrida no los vuelva a proponer. **El riesgo de esta auditoria no era que faltara un hallazgo: era
que alguien actuara sobre uno de estos.**

## 3. La calibracion, hecha como la plantilla exige

**Primero sin configuracion**, porque lo que se declara mal deja de mirarse y sale verde: 884
objetos y 5211 aristas sobre 78 archivos `.py` y 54 `.md` — plausible. *Cero hallazgos sobre nada no
es cero.* La autodeteccion acierta, asi que **no se declaro `[scan]`**.

Despues, los **24 falsos positivos uno por uno con su motivo**: 14 handlers del framework, 2
`redirect_request` de urllib, los 2 grafos de `langgraph.json` y 6 enlaces de documentos congelados
(la bitacora del curso y un plan cerrado: apuntaban bien cuando se escribieron, y un documento
congelado se mueve, no se corrige).

Quedan **10 hallazgos nuevos**, y la lista es legible.

## 4. El hallazgo que mas importa: F1

`src/canales/sesion.py` existe **para ser la mecanica compartida de sesion**. Medido:

| Canal | Usa sus constantes | Importa `sesion` |
|---|---|---|
| `monitor.py` | 3 veces | si |
| `admin.py` | 4 veces | si |
| **`web.py`** | **0** | **no** |

`web.py` —el sitio con mas usuarios— tiene su propio `MAX_FALLOS`, `VENTANA_FALLOS`, `SESION_TTL`,
almacen de sesiones y manejo de cookie. **Los tres valores coinciden hoy, asi que nada esta roto.**
El problema es manana: cambiar la politica anti-fuerza-bruta en `sesion.py` **no afectaria al chat**,
y nada lo avisaria. Es logica de seguridad en dos lugares con un solo dueño declarado.

## 5. F4 y F6, que merecen una linea aparte

**F4 · `modo_demo` falla hacia el lado permisivo.** Esta muerta, pero devuelve `True` —*sin exigencia
de token*— cuando no hay `A2A_TOKENS_VALIDOS` configurado. Que nadie la llame es la unica razon de
que hoy no importe. Si alguien la cablea sin leerla, desactiva la exigencia de token por omision.
**Tarea del paso 8.**

**F6 es la TERCERA aparicion de un resto de los proyectos de origen** despues de declarar la
desvinculacion completa: `ejemplo_mcp_langgraph.py` con su `consultar_meteosource`, de cuando existia
el agente de meteorologia (uno de los 7 podados). Las otras dos fueron `tools/monitor_puente.py` y
`tests/test_tarea2.py`, las dos encontradas **en la VPS** por el aviso del paso 6.

**El patron no es descuido puntual:** la desvinculacion se verifico **buscando lo que ya se sabia que
existia**, no barriendo el arbol. Tres hallazgos despues, eso queda dicho.

## 6. El mapa, verificado en las dos direcciones

`docs/referencias/mapa.yaml` declara **6 capacidades** sobre los **9 endpoints** del gateway.
`mapa_aplicacion.py` responde las dos cosas que hacen falta:

- *«El mapa no cita nada inexistente»* — lo declarado existe.
- *«El mapa declara todas las superficies reales»* — lo que existe esta declarado.

Cubrir una sola direccion se ve identico a cubrir las dos, y por eso importa que lo diga.

Tres superficies van como **`sin_medir` con su motivo**, que no es lo mismo que vacio: pantallas, BFF
y CLI **existen**, y esta herramienta no las puede leer porque el proyecto no usa rutas por archivos
—los tres sitios renderizan HTML en Python sobre `http.server`—. Declararlas vacias habria afirmado
que no hay.

> Se corrio con `PG_DSN=""`: la herramienta **importa** los modulos, y el mapa lee rutas, no datos.
> Sin eso el import habria podido crear tablas. El `.env` local apunta a `localhost`, no a la VPS
> —se verifico antes— pero la precaucion no costaba nada.

## 7. El limite resulto ser un hallazgo: el reporte borro 5 de sus propios hallazgos

Al correr la herramienta **despues** de escribir el reporte, los **7 hallazgos `huerfano`
desaparecieron**: 7 -> 0, y 24 declaraciones -> 22.

**Causa verificada:** la unica mencion nueva de esos modulos es el propio reporte. **Una mencion en
un documento cuenta como referencia**, asi que nombrar un modulo en un reporte lo saca de la lista.

Eso contesta el *«no se»* que habia quedado: los cuatro scripts del paso 2 nunca salieron como
huerfanos porque `docs/adopcion_ingenieria.md` los nombra desde el paso 0. **No era el `__main__`:
era la documentacion.** La hipotesis que probe y refute era la equivocada, y la correcta aparecio
sola al volver a medir despues de escribir.

**Consecuencias:**

1. El chequeo de huerfanos **deja de servir para un modulo en cuanto algo lo documenta**.
2. La cifra hay que tomarla de una corrida hecha **antes** de documentar. Los 7 del reporte son esa
   corrida; los 0 de ahora **no** significan que se resolvio.
3. Las 2 declaraciones de `graph.py` quedaron sin hallazgo y se borraron, **pero su motivo quedo como
   comentario en `referencias_cruzadas.toml`**: si alguien deja de mencionarlos en la documentacion,
   el hallazgo vuelve **sin declarar**, y es el mas peligroso del reporte.

## 8. La comprobacion del hook sigue APAGADA, y el motivo cambio

Estaba comentada esperando la calibracion. Ya esta calibrada — **y sigue apagada por otra razon**:
con 10 hallazgos nuevos la herramienta sale con **1**, asi que frenaria **cada push** por algo que
nadie decidio todavia. Un hook que frena siempre es un hook que se saltea.

El comentario en `.githooks/comprobaciones` ahora dice **ese** motivo, no el viejo, y nombra el
reporte donde estan los 10. Se enciende cuando esten resueltos o declarados.

## 9. Recuento

| Severidad | Hallazgos | Alta | Media |
|---|---|---|---|
| 1 · rompe si se toca mal | 0 *(24 falsos positivos declarados)* | — | — |
| 2 · duplicacion sensible | 2 (F1, F2) | 2 | 0 |
| 3 · codigo muerto real | 4 (F3–F6) | 4 | 0 |
| 4 · huerfanos a decidir | 4 | 0 | 4 |
| 5 · documentacion | 1 (F7) | 1 | 0 |
| **Total** | **11** | **7** | **4** |

Son 11 y la herramienta reporto 10: **F7 no lo encontro ninguna herramienta** —`analisis.md` cita
`_resolver()`, que ya no corre— salio de leer *por que* `_resolver` estaba muerta. El veredicto ❌ de
ese requisito sigue siendo correcto; lo que esta viejo es la cita.

## 10. Lo que queda abierto, para que el PM decida

1. **F1** (sesion duplicada) primero: es seguridad y es el unico que puede morder sin avisar.
   Arreglarlo cierra F2.
2. **F6 y F4** juntos: los dos son restos, y F4 falla hacia el lado permisivo.
3. **F7**: una linea en `analisis.md`.
4. **F3, F5 y los cuatro huerfanos**: barato, pero necesita que el PM confirme que no los usa.
