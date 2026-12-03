# --8<-- encabezado-grupo
# Archivo: tests/test_pool_de_conexiones.py
# Objetivo: Que las conexiones a PostgreSQL se reusen, y que una base caída se note rápido.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261203 1100
# Última modificación: 20261203 1100
# --8<-- fin-encabezado-grupo

"""Pruebas del pool de conexiones (`src/memoria/almacen.py`).

**Por qué existe el pool, medido el 2026-12-03.** Cada `conn()` abría una conexión TCP nueva a
PostgreSQL, se autenticaba y la cerraba. El listado de recetas del administrador hace `clasificar` y
`costear_receta` por receta —dos conexiones cada una—, así que dibujar una pantalla costaba **307
ciclos de conectar-autenticar-cerrar**. La consulta era lo barato; lo caro era el saludo.

**Y por qué el cortocircuito.** Al poner el pool, las pruebas que simulan PostgreSQL caído pasaron de
segundos a **110**: cada intento esperaba el timeout completo y ninguno recordaba que el anterior ya
había fallado. En producción eso es peor que lento — con la base caída, cada petición colgaría el
timeout entero **antes** de caer al fallback, y el sistema se volvería inusable justo cuando el
fallback existe para que no lo sea.

Lo que NO se puede probar acá: el beneficio real, que sólo se ve contra un PostgreSQL de verdad. La
suite es hermética por construcción. Lo que se prueba es la **lógica** del pool y del cortocircuito;
el número se midió en el servidor y está en la bitácora.
"""
from __future__ import annotations

import time

import pytest

from src.memoria import almacen


@pytest.fixture(autouse=True)
def _limpio():
    """Cada prueba parte sin pools ni memoria de fallos: son estado global del proceso."""
    almacen._POOLS.clear()
    almacen._FALLO_HASTA.clear()
    yield
    almacen._POOLS.clear()
    almacen._FALLO_HASTA.clear()


def test_un_pool_por_DSN_y_se_reusa(monkeypatch):
    """Lo que el pool compra: la segunda llamada no vuelve a abrir nada."""
    creados = []

    class PoolFalso:
        def __init__(self, dsn, **kw):
            creados.append(dsn)

        def open(self, **kw):
            pass

    monkeypatch.setitem(almacen._POOLS, "x", PoolFalso("x"))
    assert almacen._pool("x") is almacen._POOLS["x"]
    assert almacen._pool("x") is almacen._POOLS["x"]
    assert creados == ["x"], "se creó más de un pool para el mismo DSN"


def test_un_DSN_CAIDO_no_se_reintenta_en_cada_peticion():
    """EL DEFECTO QUE ESTO CIERRA. Sin memoria del fallo, cada petición paga el timeout entero.
    Con ella, **la primera paga y las siguientes caen directo al fallback**.

    > **La primera versión de esta prueba no probaba nada.** Parcheaba una función inventada
    > (`_construir_pool`) que `_pool` nunca llama, así que el contador se quedaba en cero y la
    > aserción pasaba sola. *Un control que no puede fallar no es un control* — y es el mismo
    > defecto que esta sesión ya encontró dos veces. Ahora se mide el efecto observable: la marca
    > queda puesta, y los intentos siguientes son **inmediatos** y traen el error del corte."""
    dsn = "postgres://nadie@127.0.0.1:1/no-existe"

    with pytest.raises(Exception):  # noqa: B017, PT011 - el primero intenta de verdad
        almacen._pool(dsn)
    assert dsn in almacen._FALLO_HASTA, "el fallo no quedó anotado: cada petición reintentaría"

    t0 = time.monotonic()
    for _ in range(20):
        with pytest.raises(Exception) as e:  # noqa: PT011
            almacen._pool(dsn)
        assert "no se reintenta" in str(e.value), "volvió a intentar conectar en vez de cortocircuitar"
    assert time.monotonic() - t0 < 0.5, "veinte intentos cortocircuitados deberían ser instantáneos"


def test_la_marca_del_fallo_CADUCA(monkeypatch):
    """Corto a propósito: si la base vuelve, el sistema se tiene que dar cuenta solo. Una marca que
    no caduca convierte una caída de un minuto en un fallback permanente hasta el próximo reinicio."""
    dsn = "postgres://nadie@127.0.0.1:1/x"
    almacen._FALLO_HASTA[dsn] = time.monotonic() - 1  # ya venció
    # Al estar vencida, se vuelve a intentar: el error que llega es el de conexión, no el del corte.
    with pytest.raises(Exception) as e:  # noqa: PT011
        almacen._pool(dsn)
    assert "no se reintenta" not in str(e.value), "la marca vencida seguía cortocircuitando"


def test_la_espera_es_corta_porque_una_base_caida_tiene_que_notarse():
    """Subir este número hace que una caída tarde más en verse, y el fallback existe para lo
    contrario. Era el `connect_timeout=5` de antes y se conserva en ese orden."""
    assert almacen.ESPERA_APERTURA_S <= 10, "una base caída tardaría demasiado en notarse"
    assert almacen.ESPERA_TRAS_FALLO_S <= 60, "una caída breve dejaría el fallback puesto de más"


def test_el_pool_es_CHICO_porque_la_instancia_es_compartida():
    """La instancia de PostgreSQL del VPS la comparten otros proyectos. Cuatro servicios con un pool
    generoso se convierten en un consumo que nadie pidió."""
    assert almacen.POOL_MAX_DEF <= 8, "un pool grande por proceso, en una instancia compartida"


def test_sin_DSN_no_se_toca_el_pool_y_se_usa_el_InMem():
    """La suite es hermética: `conftest.py` vacía `PG_DSN`. Si el pool se tocara sin DSN, las
    pruebas estarían hablando con una base."""
    alm = almacen.Almacen("prueba_pool", lambda idcol: [
        "CREATE TABLE IF NOT EXISTS prueba_pool (clave TEXT PRIMARY KEY)"])
    with alm.conn() as db:
        assert db.backend == "mem"
        assert not db.durable
    assert almacen._POOLS == {}, "se creó un pool sin DSN"


def test_los_pools_se_CIERRAN_al_terminar_el_proceso():
    """DEFECTO ENCONTRADO EN EL SERVIDOR, no en la suite — y vale la pena entender por qué.

    Al terminar un proceso que había usado el pool, `psycopg_pool` avisaba «couldn't stop thread
    'recetario-worker-0' within 5.0 seconds»: son sus hilos, que nadie detenía. En una herramienta
    son segundos de más al salir; en un servicio, un `systemctl restart` que se queda esperando.

    **La suite no podía verlo.** `conftest.py` vacía `PG_DSN` para que ninguna prueba toque un
    PostgreSQL real, así que acá nunca se crea un pool. *La hermeticidad que protege la base de
    producción es la misma que esconde este defecto* — un intercambio que vale la pena, siempre que
    se sepa que existe. Por eso se prueba con un pool fingido."""
    cerrados = []

    class PoolFalso:
        def close(self):
            cerrados.append(True)

    almacen._POOLS["uno"] = PoolFalso()
    almacen._POOLS["dos"] = PoolFalso()
    assert almacen.cerrar_pools() == 2
    assert len(cerrados) == 2, "no se cerraron todos los pools"
    assert almacen._POOLS == {}, "el registro quedó con pools ya cerrados"


def test_el_cierre_queda_registrado_para_correr_SOLO():
    """Nadie se acuerda de llamar a `cerrar_pools()` antes de salir, así que tiene que correr solo.

    Se comprueba sobre el **código fuente** y no inspeccionando `atexit`, que no tiene API pública
    para listar sus callbacks. La primera versión de esta prueba fingía inspeccionarlo con un helper
    que terminaba devolviendo siempre lo que hacía pasar la aserción: *un control que no puede
    fallar no es un control*, y es la cuarta vez en dos días que escribo uno así."""
    import pathlib as _p  # noqa: PLC0415

    fuente = (_p.Path(almacen.__file__)).read_text(encoding="utf-8")
    # Una LÍNEA que registre, no la subcadena: comentarla deja el texto intacto y el registro
    # muerto. La primera versión buscaba la subcadena y sobrevivía a comentar la línea — lo encontró
    # la mutación, no la lectura.
    registra = [l for l in fuente.splitlines()
                if l.strip().startswith("atexit.register(cerrar_pools)")]
    assert registra, (
        "el cierre de los pools ya no se registra en atexit (o la línea quedó comentada): "
        "los hilos del pool quedarían vivos al salir, y un restart se colgaría esperándolos")


def test_cerrar_dos_veces_no_revienta():
    """`atexit` puede correr después de un cierre manual. Un cierre que falla al repetirse convierte
    una limpieza en un error al apagar."""
    assert almacen.cerrar_pools() == 0
    assert almacen.cerrar_pools() == 0
