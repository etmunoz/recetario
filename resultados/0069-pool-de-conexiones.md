> **Archivo:** `resultados/0069-pool-de-conexiones.md`
> **Objetivo:** Resultado del diagnóstico y el arreglo de la lentitud del administrador
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261203 1115 · **Última modificación:** 20261203 1115

# 0069 · El pool de conexiones · resultado

## El diagnóstico, medido

| Pantalla | Conexiones a la base |
|---|---|
| Abrir **una** receta | 16 |
| Dibujar el listado | **307** |
| Volver al listado | **307** otra vez |

De dónde salen: por **cada** receta, `clasificar()` abre 2 conexiones y `costear_receta()` abre 2 —
4 × 76 = **304**, más 3 del marco.

**La causa**, en `src/memoria/almacen.py`:

```python
c = psycopg.connect(dsn, connect_timeout=5)
```

Cada `conn()` abría una conexión TCP **nueva**, se autenticaba y la cerraba. **No había pool.** Así
que no eran 307 consultas lentas: eran **307 ciclos de conectar-autenticar-cerrar**. *La consulta
era lo barato; lo caro era el saludo.*

> **Que abrir una receta fuera rápido y el listado lento es lo que confirma el diagnóstico**, y es
> la parte que distingue medir de suponer: descarta que la base esté lenta, que la red lo esté o que
> los datos sean muchos. Lo que escala con la lentitud es el **número de recetas**, no su tamaño.

## No lo causó la columna nueva, y se comprobó

El PM lo dijo —«es de antes»— y aun así se verificó contra el historial: `git show` del commit
anterior muestra que `clasificar()` y `costear_receta()` por receta ya estaban. La columna de pasos
pide los 76 estados en **una** consulta; fue la única parte que ya estaba bien hecha.

## El arreglo, y por qué ése

Un **pool** en el motor común. Se eligió sobre la alternativa obvia —quitar el N+1 del listado—
porque arregla **la causa y no el síntoma**: sirve a todo el proyecto, chat y monitor incluidos, no
sólo a la pantalla que lo hizo evidente. Quitar el N+1 habría dejado el saludo caro en todas las
demás rutas.

Y se hizo **una cosa a la vez**: si se tocaran las dos, una mejora no diría cuál la produjo.

## Lo que el pool rompió, y hubo que arreglar también

**Al ponerlo, la suite pasó de 20 a 160 segundos.** Las dos pruebas lentas eran las que simulan
**PostgreSQL caído**: cada intento esperaba el timeout completo del pool, y ninguno recordaba que el
anterior ya había fallado.

En producción eso es **peor que lento**: con la base caída, *cada* petición colgaría el timeout
entero antes de caer al fallback — y el sistema se volvería inusable **justo cuando el fallback
existe para que no lo sea**.

Con el cortocircuito —no reintentar un DSN que falló hace menos de 20 s— esa prueba bajó de **110 s
a 5,8 s**: la primera paga y las siguientes caen directo al InMem. Y la marca **caduca**, porque una
que no caducara convertiría una caída de un minuto en un fallback puesto hasta el próximo reinicio.

> El pool no era sólo «ir más rápido»: cambiaba el comportamiento ante una caída, que es donde este
> sistema tiene su promesa más delicada. **Una mejora de rendimiento que empeora el modo degradado
> no es una mejora.**

## Tres decisiones que quedan escritas

- **La distinción que no se puede perder:** si falla **obtener** una conexión → fallback InMem, como
  siempre. Si falla una consulta **ya abierta** → se propaga. Confundirlas convertiría un error de
  SQL en un cambio silencioso de backend, y el sistema «funcionaría» escribiendo en un almacén que
  se pierde al reiniciar.
- **El pool es chico** (4 por proceso, `PG_POOL_MAX`): la instancia de PostgreSQL del VPS es
  **compartida con otros proyectos**, y cuatro servicios con un pool generoso son un consumo que
  nadie pidió.
- **Las conexiones se revisan antes de entregarse** (`check_connection`): una conexión muerta —tras
  reiniciar Postgres— se ve igual que una sana hasta que una consulta falla.

## Un test mío que no probaba nada

La primera versión de `test_un_DSN_CAIDO_no_se_reintenta_en_cada_peticion` parcheaba una función
**inventada** (`_construir_pool`) que `_pool` nunca llama. El contador se quedaba en cero y la
aserción pasaba sola.

*Un control que no puede fallar no es un control* — y es la **tercera vez en dos días** que escribo
uno así. Ahora mide el efecto observable: la marca queda puesta y veinte intentos posteriores son
instantáneos. Comprobado por mutación: quitando el cortocircuito, la prueba cae.

## Verificación

- **513 pruebas en verde** (eran 507), 6 nuevas.
- La suite volvió a 25-34 s. Los segundos de más son el test de «Postgres caído» pagando su timeout
  **una** vez, que es exactamente lo que el cortocircuito deja pasar.

## Lo que NO se pudo medir acá

**El beneficio real.** La suite es hermética y no habla con PostgreSQL, así que «cuánto tarda ahora
el listado» sólo se puede tomar **en el servidor**, después de desplegar. Hasta entonces, lo que se
puede afirmar es que la causa está corregida — no cuánto mejoró.

## Medido en producción: 10,34 s → 0,75 s

| | Antes | Después |
|---|---|---|
| El trabajo del listado (76 recetas) | **10,34 s** | **0,75 s** |
| Por receta | 136 ms | 10 ms |
| **Conexiones físicas** | **304** | **1** |

**Casi 14 veces más rápido**, y el contador de conexiones físicas es lo que importa más que el
reloj: confirma que mejoró **por donde se dijo que mejoraría**. Un cronómetro que baja sin explicar
por qué deja abierta la posibilidad de que la causa fuera otra.

De paso quedó medido lo que mi estimación erraba: supuse 8 ms por conexión y eran **34**. La
estimación servía para ordenar el problema, no para dimensionarlo — y por eso se midió en el
servidor en vez de reportar el cálculo.

## Un defecto que sólo apareció al desplegar

La salida del servidor terminaba así:

```
couldn't stop thread 'recetario-worker-0' within 5.0 seconds
hint: you can try to call 'close()' explicitly
```

Son los hilos del pool, que **nadie detenía**: nunca se llamaba a `close()`. En una herramienta son
segundos de más al salir; **en un servicio, un `systemctl restart` que se queda esperando a que el
proceso muera**. Corregido con `cerrar_pools()` registrado en `atexit`.

> **La suite no podía encontrarlo, y conviene saber por qué.** `conftest.py` vacía `PG_DSN` para que
> ninguna prueba toque un PostgreSQL real, así que ahí **nunca se crea un pool**. *La hermeticidad
> que protege la base de producción es la misma que esconde esta clase de defecto.* Es un
> intercambio que vale la pena —y que hay que tener presente—: lo que sólo existe con la base real,
> se encuentra con la base real.

## Y una prueba mía que sobrevivió a su propia mutación

La primera versión de `test_el_cierre_queda_registrado_para_correr_SOLO` buscaba la **subcadena**
`atexit.register(cerrar_pools)` en el código. Al mutar —comentando esa línea— **la prueba siguió
pasando**: el texto seguía ahí, dentro del comentario.

Ahora busca una **línea** que registre, no un texto que aparezca. *Lo encontró la mutación, no la
lectura* — que es exactamente para lo que se mutan las pruebas.

## Cerrado

Desplegado el commit del cierre de pools y reiniciados los cinco servicios a las **11:31 UTC** del
2026-12-03. Las marcas de tiempo del `systemctl` —11:31:22 → 11:31:34 → 11:31:40— coinciden con los
`sleep` del comando: **ningún servicio tardó de más en parar**, que es precisamente lo que el cierre
de pools evita.

Agent cards repuestas tras el reinicio y los tres sitios respondiendo.

**El PM confirmó el resultado en la pantalla:** *«quedó rápido, ahora anda muy bien»*.

> El registro queda cerrado con las dos puntas que empezó: un reporte subjetivo —«es muy lento»— se
> convirtió en una medición, la medición en una causa, la causa en un arreglo, y el arreglo volvió a
> medirse antes de darlo por bueno. **La confirmación subjetiva del final no reemplaza a la
> medición: la acompaña.** Si sólo tuviéramos la sensación, no sabríamos que mejoró de 304
> conexiones a 1 — ni podríamos reconocer el mismo defecto la próxima vez que aparezca en otra
> pantalla.
