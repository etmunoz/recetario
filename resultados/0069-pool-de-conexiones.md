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
