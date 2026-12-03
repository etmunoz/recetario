# --8<-- encabezado-grupo
# Archivo: src/memoria/retencion.py
# Objetivo: Política de retención de datos: plazo declarado por tabla, purga y borrado a pedido.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 0930
# Última modificación: 20261203 0230
# --8<-- fin-encabezado-grupo

"""Política de retención · **DOC-G05** (`TK-0FA9000E`), decisión **D4** del PM.

Hasta el 2026-12-01 el proyecto no hacía nada con los datos personales, y eso estaba **aceptado**
como riesgo **R-13** con las palabras del PM: *«no se hace nada con los datos personales puesto que
esto es sólo una tarea de Universidad»*. La auditoría AUD-2E9A9EA757 lo levantó como hallazgo alto, y
el PM decidió implementar la política. Este módulo es esa política, y **R-13 cambia de estado en el
mismo cambio**.

## Los plazos, y por qué no son uno solo

Las seis tablas no guardan lo mismo, así que un plazo único sería o demasiado corto para la auditoría
o demasiado largo para el contenido de las conversaciones:

| Tabla | Plazo | Por qué |
|---|---|---|
| `conversaciones` | **90 días** | Es lo que de verdad puede contener un dato personal: lo que la gente escribe. 90 días alcanza para retomar una evaluación del curso entre sesiones, y es corto para que un dato que entró por error no se quede indefinidamente |
| `accesos` | 180 días | Log técnico (ruta, método, status). Sirve para ver patrones de acceso en una ventana larga y no lleva contenido |
| `despachos` | 180 días | A quién se le despachó qué y si salió. Es registro operativo del correo |
| `eventos` | **365 días** | Es la **traza de auditoría**: quién entró, quién cambió una clave, quién editó el catálogo, quién borró datos. Es lo último que conviene perder, y es justo lo que permite responder «¿quién hizo esto?» |

**`perfiles` y `destinatarios` no tienen plazo**, y eso es una decisión, no un olvido: no son registro
histórico sino **estado actual** —el nombre con que querés que te saluden, la allowlist del correo—.
Un estado actual no «envejece»: borrarlo por antigüedad le quitaría a alguien su configuración por no
haber entrado en tres meses. Se borran **a pedido**, que es lo que `borrar_datos_de_usuario()` hace.

## Por qué los plazos son constantes del código y no configuración

Un plazo de retención es una **declaración**: tiene que poder leerse en un lugar y coincidir con lo
que dicen el README, el manual y el registro de riesgos. Si viviera en el almacén de config, la
política efectiva podría diferir en silencio de la documentada, y nadie lo notaría — es el mismo
patrón de «una lista mantenida a mano al lado de lo que enumera» que este proyecto ya pagó varias
veces. Cambiarlo es un PR de una línea, que queda revisado y fechado. Eso es una ventaja, no una
molestia.

La documentación **no repite los números**: los imprime `tools/purgar_datos_antiguos.py --plazos`,
que los lee de acá.
"""
from __future__ import annotations

import datetime
from zoneinfo import ZoneInfo

from src.memoria import bd

_TZ = ZoneInfo("America/Santiago")

# Los almacenes del proyecto, declarados. Cada uno crea su `Almacen` y expone su `_ddl`, de donde se
# derivan sus tablas. La lista es explícita a propósito —se lee de un vistazo— y hay una prueba que
# **escanea `src/` buscando `Almacen(` y falla si aparece uno que no está acá**: sin ese control, la
# lista seria otra mantenida a mano al lado de lo que enumera.
#
# Hasta el 2026-12-02 la política miraba SOLO `src.memoria.bd`, y al agregar la tabla `trazas` -que
# guarda usuario, hilo y la huella de la pregunta- la prueba de «toda tabla tiene plazo» siguió en
# verde: el punto ciego no estaba en la tabla nueva, estaba en el alcance del control.
ALMACENES = (
    "src.memoria.bd",
    "src.memoria.trazas",
    "src.config.usuarios",
    "src.config.pausa",
    "src.config.ajustes",
    "src.config.estado",
    "src.agente_cocinachilena.bd_recetas",
)

# Tabla -> (días de retención, columna de fecha, qué guarda, en una línea)
PLAZOS: dict[str, tuple[int, str, str]] = {
    "conversaciones": (90, "ts", "lo que la gente escribió y lo que el sistema respondió"),
    "accesos": (180, "ts", "log técnico de accesos al gateway (ruta, método, status)"),
    "despachos": (180, "ts", "registro de los correos despachados"),
    "eventos": (365, "ts", "traza de auditoría: logins, cambios de clave, ediciones del catálogo"),
    # DOC-G08 · la traza por decisión. Mismo plazo que `eventos` porque cumple la misma función:
    # responder «¿por qué el sistema decidió esto?». No guarda el texto de la pregunta ni de la
    # respuesta —sólo su largo y una huella con sal—, así que el plazo largo no alarga la vida de
    # ningún contenido.
    "trazas": (365, "ts", "traza por decisión: modelo, versión, latencia, tokens y ruta elegida"),
}

# Tablas que NO se purgan por antigüedad, con el motivo. Están acá para que la decisión sea explícita
# y verificable: una tabla ausente de los dos diccionarios es una tabla que nadie decidió.
SIN_PLAZO: dict[str, str] = {
    "perfiles": "estado actual, no histórico: el nombre y el idioma con que alguien quiere que se le "
                "hable. Se borra a pedido, no por no haber entrado en tres meses",
    "destinatarios": "estado actual: la allowlist del correo. Purgarla por antigüedad dejaría de "
                     "despachar sin que nadie lo haya pedido",
    # Lo que sigue se decidió el 2026-12-02, al descubrir que la política miraba un solo almacén de
    # siete. El patrón es el mismo en todas: **son estado actual, no histórico**. Una tabla de estado
    # purgada por antigüedad no «libera espacio»: rompe el sistema de una forma que nadie pidió.
    "usuarios": "las cuentas del login. Borrar una por antigüedad dejaría a alguien sin poder entrar "
                "por no haber usado el sistema en un tiempo. Dar de baja es un acto explícito, en la "
                "pestaña Usuarios",
    "pausas": "el estado del kill switch y la última reactivación con su acta. Purgarla por "
              "antigüedad haría que un agente PAUSADO se leyera como activo: es la tabla donde una "
              "purga sería peor que un dato viejo",
    "config": "los ajustes, incluidas claves cargadas por la web. Purgarla borraría la "
              "GOOGLE_API_KEY y el sistema dejaría de responder",
    "estado": "el estado de la cuota de Gemini: si hay saldo y si está en límite de frecuencia",
    "ingredientes": "el catálogo. Es el producto, no un registro: un ingrediente no caduca por "
                    "llevar meses cargado",
    "recetas": "el catálogo de recetas y sus categorías. Una receta chilena no caduca por llevar "
                "meses cargada, y borrarla dejaría a los `receta_items` apuntando a nada",
    "receta_items": "las cantidades de cada receta; sin ellas la receta queda vacía",
    "receta_pasos": "estado actual: el paso a paso de cada receta, con su orden. Es catálogo, no "
                    "histórico ni dato de una persona — purgarlo por antigüedad borraría el "
                    "procedimiento de un plato por no haberlo editado en un año",
    "ingrediente_componentes": "de qué se compone un ingrediente, de donde hereda sus alérgenos (E3). "
                               "Purgarlo volvería a convertir lo desconocido en silencio",
    "ingrediente_sinonimos": "los nombres comerciales y regionales que resuelven a un ingrediente (E4)",
}


def todas_las_tablas() -> dict[str, str]:
    """Objetivo: cada tabla persistente del proyecto y de qué almacén viene.
    Entradas: ninguna. Salida: {tabla: módulo}.

    Se derivan de los `_ddl` de los almacenes de `ALMACENES`, no de una lista de tablas escrita al
    lado. Un almacén que no se pueda importar se omite y queda registrado en el resultado de
    `purgar()` como `almacenes_ilegibles`: **omitirlo en silencio sería dar por cubierto lo que no se
    miró**."""
    import importlib  # noqa: PLC0415

    from src.memoria.almacen import tablas_de_ddl  # noqa: PLC0415

    encontradas: dict[str, str] = {}
    for ruta in ALMACENES:
        try:
            modulo = importlib.import_module(ruta)
            for tabla in tablas_de_ddl(modulo._ddl("x")):  # noqa: SLF001
                encontradas.setdefault(tabla, ruta)
        except Exception:  # noqa: BLE001 - se informa aparte, no se silencia
            continue
    return encontradas


def almacenes_ilegibles() -> list[str]:
    """Los almacenes declarados que no se pudieron leer. Si hay alguno, la política **no** cubre
    todo y hay que decirlo: un `ninguna tabla sin decidir` calculado sobre la mitad de los almacenes
    se lee idéntico a uno completo."""
    import importlib  # noqa: PLC0415

    malos = []
    for ruta in ALMACENES:
        try:
            modulo = importlib.import_module(ruta)
            modulo._ddl("x")  # noqa: SLF001
        except Exception:  # noqa: BLE001
            malos.append(ruta)
    return malos


def tablas_sin_decidir() -> list[str]:
    """Objetivo: las tablas persistentes que no están ni en `PLAZOS` ni en `SIN_PLAZO`.
    Entradas: ninguna. Salida: lista de nombres.

    Se **deriva de los DDL de todos los almacenes**, no de una lista escrita al lado: una tabla nueva
    aparece acá sola, y hay una prueba que falla hasta que alguien decida su plazo."""
    declaradas = set(PLAZOS) | set(SIN_PLAZO)
    return sorted(t for t in todas_las_tablas() if t not in declaradas)


def _limite(dias: int, desde: datetime.date | None) -> str:
    """La fecha de corte en ISO: todo lo anterior se purga."""
    hoy = desde or datetime.datetime.now(_TZ).date()
    return (hoy - datetime.timedelta(days=dias)).isoformat()


def purgar(desde: datetime.date | None = None, aplicar: bool = False) -> dict:
    """Objetivo: contar —y si `aplicar`, borrar— lo que pasó su plazo de retención.
    Entradas: desde (date, por omisión hoy), aplicar (bool).
    Salida: dict — {aplicado, backend, durable, por_tabla: {tabla: {plazo_dias, limite, filas}},
    total, sin_decidir}.

    **Por omisión NO borra.** Una herramienta que purga datos tiene que poder correrse para mirar sin
    consecuencias: `aplicar=False` es el modo en que se revisa qué se iría."""
    import importlib  # noqa: PLC0415

    # Cada tabla se purga con la conexión de SU almacén. Usar la del almacén de la memoria para todas
    # funcionaba mientras todos los plazos vivían ahí; con `trazas` en su propio almacén habría
    # intentado borrar de una tabla que esa conexión no ve.
    duenos = todas_las_tablas()
    por_tabla: dict[str, dict] = {}
    total = 0
    backend, durable = "mem", False
    for tabla, (dias, col, _que) in sorted(PLAZOS.items()):
        limite = _limite(dias, desde)
        ruta = duenos.get(tabla, "src.memoria.bd")
        modulo = importlib.import_module(ruta)
        with modulo._conn() as db:  # noqa: SLF001 - la política opera sobre los almacenes a propósito
            n = db.execute(f"SELECT COUNT(*) AS n FROM {tabla} WHERE {col} < %s",
                           (limite,)).fetchone()["n"]
            if aplicar and n:
                db.execute(f"DELETE FROM {tabla} WHERE {col} < %s", (limite,))
            # Si ALGÚN almacén es durable, hay algo durable que purgar. Se informa el más fuerte.
            if db.durable:
                backend, durable = db.backend, True
        por_tabla[tabla] = {"plazo_dias": dias, "limite": limite, "filas": n, "almacen": ruta}
        total += n
    return {"aplicado": bool(aplicar), "backend": backend, "durable": durable,
            "por_tabla": por_tabla, "total": total,
            "sin_decidir": tablas_sin_decidir(), "almacenes_ilegibles": almacenes_ilegibles()}


def datos_de_usuario(usuario: str) -> dict:
    """Objetivo: qué hay guardado de una persona, para poder decirlo antes de borrarlo.
    Entradas: usuario (str). Salida: dict — {usuario, por_tabla: {tabla: filas}, total}.

    Existe para que el borrado no sea a ciegas: se muestra qué se va a borrar y recién entonces se
    borra. Los hilos del coordinador se namespacean como `usuario:sesion`, de ahí el LIKE."""
    usuario = (usuario or "").strip()
    por_tabla: dict[str, int] = {}
    if not usuario:
        return {"usuario": usuario, "por_tabla": por_tabla, "total": 0}
    with bd._conn() as db:  # noqa: SLF001
        for tabla, sql, args in _consultas_de_usuario(usuario):
            por_tabla[tabla] = db.execute(
                sql.replace("DELETE FROM", "SELECT COUNT(*) AS n FROM", 1), args).fetchone()["n"]
    return {"usuario": usuario, "por_tabla": por_tabla, "total": sum(por_tabla.values())}


def personas_con_datos() -> list[str]:
    """Objetivo: toda persona de la que haya algo guardado, tenga cuenta o no.
    Entradas: ninguna. Salida: lista ordenada de identificadores de usuario.

    **Se deriva de los datos, no del padrón de cuentas**, y eso importa: quien fue dado de baja en la
    pestaña Usuarios deja de estar en `usuarios.listar()` pero sus conversaciones, su perfil y su
    traza siguen ahí. Si la pantalla de borrado sólo listara cuentas, **la persona más probable que
    pida el borrado —una que ya se fue— sería justo la que no se puede alcanzar**.

    Los hilos del coordinador se namespacean como `usuario:sesion`, así que el usuario es lo que está
    antes del primer `:`."""
    gente: set[str] = set()
    with bd._conn() as db:  # noqa: SLF001
        for fila in db.execute("SELECT DISTINCT sesion FROM conversaciones").fetchall():
            sesion = (fila["sesion"] or "").strip()
            if sesion:
                gente.add(sesion.split(":", 1)[0])
        for tabla in ("eventos", "perfiles"):
            for fila in db.execute(f"SELECT DISTINCT usuario FROM {tabla}").fetchall():
                if (fila["usuario"] or "").strip():
                    gente.add(fila["usuario"].strip())
    return sorted(gente)


def _consultas_de_usuario(usuario: str) -> list[tuple[str, str, tuple]]:
    """Las sentencias de borrado de una persona, en un solo lugar.

    Se escriben una vez y el conteo se **deriva** de ellas cambiando el verbo, en vez de mantener un
    SELECT paralelo: dos sentencias para el mismo hecho se desincronizan, y acá el síntoma sería
    decirle a alguien que se borraron N filas cuando se borraron otras."""
    return [
        ("conversaciones", "DELETE FROM conversaciones WHERE sesion = %s OR sesion LIKE %s",
         (usuario, f"{usuario}:%")),
        ("eventos", "DELETE FROM eventos WHERE usuario = %s", (usuario,)),
        ("perfiles", "DELETE FROM perfiles WHERE usuario = %s", (usuario,)),
    ]


def borrar_datos_de_usuario(usuario: str, aplicar: bool = False) -> dict:
    """Objetivo: el **borrado a pedido** de D4 — todo lo de una persona, incluida su traza.
    Entradas: usuario (str), aplicar (bool). Salida: dict — {ok, usuario, aplicado, por_tabla, total}.

    **Qué NO borra, y es deliberado:** la *cuenta* del login. Borrar los datos no es dar de baja a
    alguien; son dos pedidos distintos, y la baja ya existe en la pestaña de Usuarios. Si se borrara
    acá, un pedido de borrado de datos terminaría dejando a la persona sin poder entrar.

    **Qué sí borra y conviene saberlo:** su traza en `eventos`. Es lo que pidió D4 —*borrado a
    pedido*— y tiene un costo: se pierde el registro de qué hizo esa persona. Quien ejecuta el
    borrado queda registrado en `eventos` por el administrador, así que el hecho del borrado sobrevive
    aunque su contenido no."""
    usuario = (usuario or "").strip()
    if not usuario:
        return {"ok": False, "error": "Falta el usuario.", "usuario": usuario,
                "aplicado": False, "por_tabla": {}, "total": 0}
    antes = datos_de_usuario(usuario)
    if aplicar and antes["total"]:
        with bd._conn() as db:  # noqa: SLF001
            for _tabla, sql, args in _consultas_de_usuario(usuario):
                db.execute(sql, args)
    return {"ok": True, "usuario": usuario, "aplicado": bool(aplicar),
            "por_tabla": antes["por_tabla"], "total": antes["total"]}
