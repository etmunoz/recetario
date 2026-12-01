> **Archivo:** `resultados/0053-despliegue-verificado.md`
> **Objetivo:** El resultado de la verificación contra producción y la comparación hecha mecanismo
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1950 · **Última modificación:** 20261201 1950

# 0053 · Resultado · Verificado contra producción

## 1 · El dato

El verificador corrió contra el PostgreSQL de producción (`Catálogo en «pg»`) y devolvió **103
ingredientes · 76 recetas**, con `vida_util_dias`, `conservacion` y `precio_actualizado_en` en
**103 / 0 · completa**.

**Eso es la prueba de que `_completar_columna_recien_creada()` corrió contra la base real**, no sólo
en la simulación local. Sin ese arreglo esa línea habría dicho `0 / 103 · ← ENTERA en su valor por
defecto`, y CAT-C5 habría retenido todas las recetas.

Las **20 afirmaciones** de la salida —2 conteos, 13 columnas y 5 valores de la papa— se compararon
contra el catálogo del código: **todas coinciden**. La papa en producción trae `vida_util_dias 60`,
`conservacion 'seco'`, `merma 0.2`, `carbohidratos_g 0.18`, `azucares_g 0.01`.

## 2 · Lo que estaba mal en cómo lo verifiqué

La comparación la hice **copiando los veinte números de la salida a un archivo y contrastándolos con
un script de una sola vez**. Funcionó, y no sirve: *una comparación que depende de que alguien
transcriba bien no es una verificación, es una lectura*. Hoy ya me equivoqué tres veces leyendo a ojo
—la receta que no llevaba papa, la clave `veredictos` que supuse, la ventana de 30 minutos— así que
dejar el cierre apoyado en una transcripción mía era apoyarlo en lo que ya falló.

**Ahora lo hace la herramienta:** `ver_estado_catalogo.py --comparar` contrasta cada cifra de la base
contra lo que la semilla del código dice que debería ser, en la misma corrida, y sale con 1 si alguna
difiere. Nadie transcribe nada.

### Lo que compara, y por qué así

Compara **conteos por columna**, no fila por fila. Es deliberado: quien administra va a corregir
mermas y vidas útiles con los valores reales de esta cocina —es justo el trabajo que el PM dejó para
después— y eso **no puede salir como hallazgo**. Lo que sí tiene que salir es una columna entera
desviada, que es el síntoma de un poblado que no ocurrió.

| Escenario | Qué reporta |
|---|---|
| la base es la semilla | ✓ coinciden |
| corrigieron la merma de la papa y la vida útil del tomate | ✓ coinciden (es el trabajo esperado) |
| una columna entera sin poblar | ✗ una línea, nombrando la columna |
| falta un ingrediente | ✗ **una** línea |
| un alta del administrador | ✗ una línea, dicho como alta |

**La primera versión reportaba ocho diferencias por un solo ingrediente faltante**, porque calculaba
lo esperado sobre todo el `CATALOGO` y la cuenta de cada columna se desviaba. Nueve líneas para un
único hecho es exactamente la forma de ruido que enseña a ignorar un reporte. Ahora lo esperado se
calcula **sobre los ingredientes que están en los dos lados**.

## 3 · Lo que quedó vivo y verificado en producción

| Qué | Estado |
|---|---|
| CAT-C3 · gramos de carbohidratos y azúcares, informando sin juzgar | vivo |
| Los 5 campos nuevos editables en el administrador | vivo |
| El arreglo de `bloqueante` en `evaluar_entrega` | vivo |
| El poblado de columnas recién creadas | **vivo y verificado contra la base real** |
| `PYTHONUNBUFFERED=1` en los 6 servicios | vivo (leído de `/proc/<pid>/environ`) |
| El verificador de sólo lectura | desplegado; no necesita reinicio |

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **326 pasan, 10 se saltan** |
| El catálogo de producción | el verificador con el env del servicio | «pg» · 103 · 76 · las 3 columnas completas |
| Las 20 cifras | comparadas contra el código | **todas coinciden** |
| `--comparar` distingue los 5 escenarios | ejecutarlos uno por uno | la tabla de arriba |
| Un faltante da **una** línea | borrar un ingrediente y comparar | 1, no 8 |

Evidencias en `evidencias/0053-despliegue-verificado/`, con la salida de producción completa.

## Lo que esto NO hizo

- **No corrió `--comparar` contra producción**: se agrega en este cambio, así que todavía no está
  desplegado. La verificación de hoy se hizo con la comparación manual, que dio 20 de 20. La próxima
  no necesita transcripción.
- **No verificó el comportamiento del agente en producción** —preguntarle por una receta y ver que
  informa los gramos sin juzgar—. Lo verificado es el **dato**; el comportamiento sobre ese dato está
  cubierto por las 326 pruebas, no por una corrida en vivo.
- **No cierra `CAT-A3`.** Las 50 mermas de producción son las del oficio, no mediciones de esta
  cocina. La casilla sigue abierta a propósito.
