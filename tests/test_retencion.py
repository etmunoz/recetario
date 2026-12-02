# --8<-- encabezado-grupo
# Archivo: tests/test_retencion.py
# Objetivo: Pruebas de la política de retención (DOC-G05, decisión D4): plazos, purga y borrado a pedido.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1020
# Última modificación: 20261202 1020
# --8<-- fin-encabezado-grupo

"""Pruebas de `src/memoria/retencion.py`.

Sin API key, sin red y sin PostgreSQL (el `conftest` deja todo en el fallback volátil).
"""
from __future__ import annotations

import datetime
import pathlib

import pytest

from src.memoria import bd, retencion

HOY = datetime.date(2026, 12, 2)


def _conn_de(tabla: str):
    """La conexión del almacén DUEÑO de esa tabla.

    Las ayudantes de esta prueba usaban la conexión del almacén de la memoria para todo. Funcionaba
    mientras todos los plazos vivían ahí; con `trazas` en su propio almacén, el mismo código decía
    «no such table». El dueño se deriva igual que en la política, no con un mapa escrito acá."""
    import importlib  # noqa: PLC0415

    ruta = retencion.todas_las_tablas().get(tabla, "src.memoria.bd")
    return importlib.import_module(ruta)._conn()


def _tablas_con_plazo() -> list[str]:
    """Sólo las tablas que la política purga por antigüedad, más las de estado que las pruebas
    comparan. Lo que no entra en ninguno de los dos no es asunto de estas pruebas."""
    return sorted(set(retencion.PLAZOS) | set(retencion.SIN_PLAZO))


def _vaciar():
    for tabla in _tablas_con_plazo():
        with _conn_de(tabla) as db:
            db.execute(f"DELETE FROM {tabla}")


def _contar() -> dict[str, int]:
    conteo = {}
    for tabla in _tablas_con_plazo():
        with _conn_de(tabla) as db:
            conteo[tabla] = db.execute(f"SELECT COUNT(*) AS n FROM {tabla}").fetchone()["n"]
    return conteo


@pytest.fixture
def sembrado():
    """Dos personas, filas viejas y nuevas en cada tabla con plazo, y estado actual en las otras."""
    _vaciar()
    viejo, nuevo = "2025-01-01", "2026-12-01"   # el viejo pasa CUALQUIERA de los plazos
    with bd._conn() as db:
        for sesion, ts in (("ana:s1", viejo), ("ana:s2", nuevo), ("beto:s1", viejo), ("beto:s2", nuevo)):
            db.execute("INSERT INTO conversaciones (sesion, rol, contenido, ts) VALUES (%s,%s,%s,%s)",
                       (sesion, "user", "hola", ts))
        for usuario, ts in (("ana", viejo), ("ana", nuevo), ("beto", nuevo)):
            db.execute("INSERT INTO eventos (usuario, evento, ts) VALUES (%s,%s,%s)", (usuario, "login", ts))
        for ts in (viejo, nuevo):
            db.execute("INSERT INTO accesos (ruta, metodo, status, con_api_key, ts) "
                       "VALUES (%s,%s,%s,%s,%s)", ("/preguntar", "POST", 200, 1, ts))
            db.execute("INSERT INTO despachos (destinatario, asunto, estado, ts) VALUES (%s,%s,%s,%s)",
                       ("a@b.cl", "hola", "ok", ts))
        db.execute("INSERT INTO perfiles (usuario, nombre, ts) VALUES (%s,%s,%s)", ("ana", "Ana", viejo))
        db.execute("INSERT INTO destinatarios (correo, nombre, alta_ts) VALUES (%s,%s,%s)",
                   ("a@b.cl", "ana", viejo))
    # La traza vive en OTRO almacén: se siembra con su conexión, o la prueba de la purga no la mide.
    with _conn_de("trazas") as db:
        for ts in (viejo, nuevo):
            db.execute("INSERT INTO trazas (ts, hilo, usuario, modelo, version, resultado) "
                       "VALUES (%s,%s,%s,%s,%s,%s)", (ts, "ana:s1", "ana", "m", "v", "ok"))
    return _contar()


# ── la política está completa y declarada ───────────────────────────────────────────────────────

def test_toda_tabla_de_la_memoria_tiene_un_plazo_decidido():
    """Es la prueba que falla cuando alguien agrega una tabla y no decide qué hacer con sus datos.
    La lista de tablas se **deriva del DDL**: con una lista escrita al lado, una tabla nueva quedaría
    fuera de la política en silencio, que es exactamente cómo se pierde una política."""
    sin_decidir = retencion.tablas_sin_decidir()
    assert sin_decidir == [], (
        f"estas tablas no están ni en PLAZOS ni en SIN_PLAZO: {sin_decidir}. "
        "Decidilo en src/memoria/retencion.py, con su motivo.")


def test_ninguna_tabla_esta_en_los_dos_diccionarios():
    """Estar en los dos sería una política ambigua, y la ambigüedad la resolvería el orden del código."""
    assert set(retencion.PLAZOS) & set(retencion.SIN_PLAZO) == set()


def test_los_plazos_son_dias_positivos_y_la_columna_de_fecha_existe():
    for tabla, (dias, col, que) in retencion.PLAZOS.items():
        assert isinstance(dias, int) and dias > 0, f"{tabla}: plazo {dias}"
        assert que.strip(), f"{tabla}: sin descripción de qué guarda"
        with _conn_de(tabla) as db:
            db.execute(f"SELECT {col} FROM {tabla} LIMIT 1")   # revienta si la columna no existe


def test_la_traza_de_auditoria_se_guarda_mas_que_las_conversaciones():
    """No es una preferencia estética: `eventos` es lo que permite responder «¿quién hizo esto?», y
    las conversaciones son lo que puede llevar un dato personal. Invertir los plazos sería guardar
    más tiempo lo sensible y menos tiempo lo que da cuentas."""
    assert retencion.PLAZOS["eventos"][0] > retencion.PLAZOS["conversaciones"][0]


# ── la purga ────────────────────────────────────────────────────────────────────────────────────

def test_en_seco_no_borra_nada(sembrado):
    """Una herramienta que borra datos por omisión no se puede usar para mirar."""
    res = retencion.purgar(desde=HOY)
    assert res["aplicado"] is False
    assert res["total"] > 0, "la prueba no mide nada si no había nada vencido"
    assert _contar() == sembrado


def test_la_purga_borra_lo_vencido_y_deja_lo_reciente(sembrado):
    """Lo esperado **se deriva de la base**, contando lo que no pasó el corte, en vez de escribir el
    número a mano: un número a mano hay que corregirlo cada vez que el fixture cambia, y corregirlo
    es la ocasión de escribir el número equivocado."""
    previo = retencion.purgar(desde=HOY)
    esperado = {t: sembrado[t] - d["filas"] for t, d in previo["por_tabla"].items()}
    assert any(v > 0 for v in esperado.values()), "la prueba no mide nada si no sobrevive nada"
    assert previo["total"] > 0, "la prueba no mide nada si no había nada vencido"

    retencion.purgar(desde=HOY, aplicar=True)

    quedan = _contar()
    for tabla, cuantas in esperado.items():
        assert quedan[tabla] == cuantas, f"{tabla}: quedaron {quedan[tabla]}, se esperaban {cuantas}"


def test_la_purga_no_toca_NINGUNA_tabla_de_estado():
    """La propiedad es estructural y vale para las once, no sólo para las que una prueba alcance a
    sembrar: **la purga sólo recorre `PLAZOS`**. Formularla sobre los datos obligaba a sembrar una
    fila en cada tabla de estado —once esquemas distintos— y la prueba se volvía sobre el fixture en
    vez de sobre la política."""
    recorridas = set(retencion.purgar(desde=HOY)["por_tabla"])
    assert recorridas == set(retencion.PLAZOS)
    assert recorridas & set(retencion.SIN_PLAZO) == set()


@pytest.mark.parametrize("tabla", ["perfiles", "destinatarios"])
def test_y_con_datos_a_la_vista_tampoco(sembrado, tabla):
    """Las dos que el fixture siembra, medidas sobre la base: `perfiles` y `destinatarios` no son
    histórico —el nombre con que alguien quiere que se le hable, la allowlist del correo—. Purgarlos
    por antigüedad le quitaría a alguien su configuración por no haber entrado en tres meses, y
    dejaría de despachar sin que nadie lo pidiera."""
    assert sembrado[tabla] > 0, "la prueba no mide nada"
    retencion.purgar(desde=HOY, aplicar=True)
    assert _contar()[tabla] == sembrado[tabla]


def test_toda_tabla_de_estado_dice_POR_QUE_no_tiene_plazo():
    """Un `SIN_PLAZO` sin motivo es indistinguible de un olvido, y es la mitad de la política: la
    decisión de NO purgar algo tiene que poder auditarse igual que la de purgarlo."""
    for tabla, motivo in retencion.SIN_PLAZO.items():
        assert len(motivo.strip()) > 30, f"{tabla}: el motivo es demasiado corto para ser uno"


def test_el_conteo_en_seco_es_exactamente_lo_que_despues_se_borra(sembrado):
    """Si difirieran, el número que se le muestra a quien confirma el borrado sería otro que el
    borrado real — y es el número sobre el que decide."""
    previsto = retencion.purgar(desde=HOY)
    antes = sum(_contar().values())
    aplicado = retencion.purgar(desde=HOY, aplicar=True)
    assert previsto["total"] == aplicado["total"] == antes - sum(_contar().values())


def test_purgar_dos_veces_no_borra_mas(sembrado):
    primera = retencion.purgar(desde=HOY, aplicar=True)["total"]
    segunda = retencion.purgar(desde=HOY, aplicar=True)["total"]
    assert primera > 0 and segunda == 0


# ── el borrado a pedido ─────────────────────────────────────────────────────────────────────────

def test_el_borrado_a_pedido_se_lleva_todo_lo_de_la_persona(sembrado):
    res = retencion.borrar_datos_de_usuario("ana", aplicar=True)
    assert res["ok"] and res["total"] == 5   # 2 conversaciones + 2 eventos + 1 perfil
    assert retencion.datos_de_usuario("ana")["total"] == 0


def test_el_borrado_de_una_persona_no_toca_a_otra(sembrado):
    antes_beto = retencion.datos_de_usuario("beto")["total"]
    retencion.borrar_datos_de_usuario("ana", aplicar=True)
    assert retencion.datos_de_usuario("beto")["total"] == antes_beto


def test_el_borrado_a_pedido_no_toca_la_allowlist_del_correo(sembrado):
    """La allowlist no es un dato de la persona que se borra: es a quién puede escribirle el sistema."""
    retencion.borrar_datos_de_usuario("ana", aplicar=True)
    assert _contar()["destinatarios"] == sembrado["destinatarios"]


def test_un_usuario_parecido_no_se_borra_por_accidente(sembrado):
    """Los hilos son `usuario:sesion`, así que el prefijo se corta en el `:`. Sin eso, borrar «ana»
    se llevaría también a «anamaria»."""
    with bd._conn() as db:
        db.execute("INSERT INTO conversaciones (sesion, rol, contenido, ts) VALUES (%s,%s,%s,%s)",
                   ("anamaria:s1", "user", "hola", "2026-12-01"))
    retencion.borrar_datos_de_usuario("ana", aplicar=True)
    assert retencion.datos_de_usuario("anamaria")["total"] == 1


def test_el_borrado_en_seco_no_borra(sembrado):
    res = retencion.borrar_datos_de_usuario("ana")
    assert res["aplicado"] is False and res["total"] == 5
    assert retencion.datos_de_usuario("ana")["total"] == 5


def test_sin_usuario_no_borra_y_lo_dice(sembrado):
    for vacio in ("", "   ", None):
        res = retencion.borrar_datos_de_usuario(vacio, aplicar=True)
        assert res["ok"] is False and "usuario" in res["error"].lower()
    assert sum(_contar().values()) == sum(sembrado.values())


def test_alguien_dado_de_baja_sigue_siendo_alcanzable(sembrado):
    """El hueco que esto cubre: quien fue dado de baja deja de estar en `usuarios.listar()` pero sus
    datos siguen. Si la lista saliera del padrón de cuentas, **la persona más probable que pida el
    borrado sería justo la que no se puede alcanzar**."""
    from src.config import usuarios  # noqa: PLC0415

    # Un nombre propio de esta prueba: con «ana» la prueba pasaba sola y fallaba en la suite completa,
    # porque otra prueba deja creada una cuenta con ese nombre. Una prueba que depende del orden no
    # mide lo que dice medir.
    nadie = "persona-dada-de-baja"
    with bd._conn() as db:
        db.execute("INSERT INTO conversaciones (sesion, rol, contenido, ts) VALUES (%s,%s,%s,%s)",
                   (f"{nadie}:s1", "user", "hola", "2026-12-01"))
    con_cuenta = {u["usuario"] for u in usuarios.listar()}
    assert nadie not in con_cuenta, "la prueba no mide nada si esa persona tiene cuenta"
    assert nadie in retencion.personas_con_datos()
    assert retencion.datos_de_usuario(nadie)["total"] == 1


# ── la pantalla del administrador ───────────────────────────────────────────────────────────────

def test_mirar_la_pantalla_de_datos_no_borra_nada(sembrado):
    """Una pantalla que purga al abrirla convierte un diagnóstico en una intervención. Ya pasó con
    `ver_estado_catalogo.py`, que llamaba a `asegurar_bd()`."""
    from src.canales.admin import _datos  # noqa: PLC0415

    _datos("admin", "csrf")
    assert _contar() == sembrado


def test_la_pantalla_deriva_los_plazos_de_la_politica(sembrado):
    """Si los repitiera, la pantalla podría afirmar un plazo que el sistema no aplica."""
    from src.canales.admin import _datos  # noqa: PLC0415

    html = _datos("admin", "csrf").decode("utf-8")
    for tabla, (dias, _col, _que) in retencion.PLAZOS.items():
        assert tabla in html and f"{dias} días" in html, f"falta {tabla} ({dias} días)"
    for tabla in retencion.SIN_PLAZO:
        assert tabla in html, f"falta {tabla}"
    assert "exempleado" not in html


# ── la purga automática: que exista y que el despliegue no la reinicie ──────────────────────────

_SYSTEMD = pathlib.Path(__file__).resolve().parent.parent / "deploy" / "systemd"


def test_la_purga_tiene_timer_porque_automatica_no_significa_a_mano():
    """D4 pide purga **automática**. Si dependiera de que alguien corra la herramienta, no sería una
    política: sería una intención."""
    timer = _SYSTEMD / "recetario-purga.timer"
    assert timer.exists(), "falta el timer: la purga no sería automática"
    texto = timer.read_text(encoding="utf-8")
    assert "OnCalendar=" in texto
    assert "Persistent=true" in texto, ("sin Persistent, una purga que cae con el servidor apagado "
                                        "se saltea el día")
    assert "Unit=recetario-purga.service" in texto


@pytest.mark.parametrize("unidad", sorted(p.name for p in _SYSTEMD.glob("recetario-*.service")))
def test_una_unidad_sin_WantedBy_la_dispara_un_timer(unidad):
    """El despliegue lista para reiniciar las unidades que declaran `WantedBy=`. Una unidad sin
    `WantedBy=` que **no** tenga timer no la arrancaría nadie; y si apareciera en el comando de
    reinicio, un `systemctl restart recetario-purga` **ejecutaría la purga** — y ese comando está
    pensado para copiarse y pegarse."""
    texto = (_SYSTEMD / unidad).read_text(encoding="utf-8")
    if "\nWantedBy=" in texto:
        return
    timers = [p for p in _SYSTEMD.glob("recetario-*.timer")
              if f"Unit={unidad}" in p.read_text(encoding="utf-8")]
    assert timers, f"{unidad} no declara WantedBy= y ningún timer la dispara: no la arrancaría nadie"


def test_el_despliegue_no_ofrece_reiniciar_la_purga():
    """Se comprueba contra el script, no contra una lista: lo que importa es que el comando que el
    PM copia no incluya una unidad que al 'reiniciarse' borra datos."""
    script = (_SYSTEMD.parent / "deploy_local_a_vps.sh").read_text(encoding="utf-8")
    assert "grep -l '^WantedBy='" in script, ("el script volvió a derivar la lista por nombre: "
                                              "incluiría recetario-purga")


# ── el permiso de la sección: el agujero que apareció al agregarla ──────────────────────────────

def test_toda_ruta_de_una_seccion_admin_exige_admin():
    """El defecto que esto fija: el permiso del POST se gobernaba con una **lista de prefijos escrita
    a mano** —`/usuarios/`, `/pausas/`, `/config`— al lado de la tupla de páginas admin del GET. Al
    agregar `/datos` quedó fuera de esa lista: un usuario logueado **sin rol admin** podía borrar los
    datos de otra persona armando el POST a mano. Ocultar la pestaña nunca fue el control.

    Ahora los dos gates derivan de `SOLO_ADMIN`, y esta prueba recorre esa tupla: una sección nueva
    queda cubierta por existir, no por acordarse de agregarla en tres lugares."""
    from src.canales import admin  # noqa: PLC0415

    for base in admin.SOLO_ADMIN:
        assert admin.exige_admin(base), base
        for accion in ("/borrar", "/purgar", "/crear", "/rol", "/pausar", "/cualquier-cosa"):
            assert admin.exige_admin(base + accion), base + accion


def test_lo_que_no_es_seccion_admin_no_queda_bloqueado_de_mas():
    """El riesgo simétrico, que se ve igual que estar bien configurado: bloquear de más dejaría al
    rol sin admin sin poder editar el catálogo, que es justo lo que sí puede hacer."""
    from src.canales import admin  # noqa: PLC0415

    for ruta in ("/", "/ingredientes", "/ingredientes/guardar", "/recetas", "/recetas/borrar",
                 "/receta", "/login", "/salir"):
        assert not admin.exige_admin(ruta), ruta
    # Y un prefijo que sólo se parece no cuenta como la sección.
    assert not admin.exige_admin("/datossecreto")


def test_los_dos_gates_del_servidor_usan_la_misma_funcion():
    """Si uno de los dos volviera a traer su propia lista, los permisos divergirían otra vez — y la
    divergencia no falla: deja una ruta abierta."""
    fuente = (pathlib.Path(__file__).resolve().parent.parent / "src" / "canales" / "admin.py"
              ).read_text(encoding="utf-8")
    assert fuente.count("if ruta in SOLO_ADMIN:") == 1, "el GET dejó de derivar de SOLO_ADMIN"
    assert fuente.count("if exige_admin(ruta) and not ses.get(\"admin\", False):") == 1, \
        "el POST dejó de derivar de SOLO_ADMIN"
    # Lo que no puede volver es el GATE con su propia lista. Un `startswith` suelto es despacho
    # —elegir qué acción ejecutar— y eso es legítimo: lo que importa es que el permiso no se decida
    # con una lista paralela.
    assert 'ruta.startswith("/pausas/")' not in fuente, "volvió la lista de prefijos del gate a mano"


@pytest.mark.parametrize("ruta", ["/datos", "/datos/purgar", "/datos/borrar"])
def test_por_HTTP_un_usuario_sin_rol_admin_recibe_403(sembrado, ruta):
    """La prueba que de verdad ejerce el gate: un servidor real, una cookie de sesión **sin** rol
    admin, y el pedido armado a mano — que es exactamente cómo se explotaría.

    Es también el primer test que toca el administrador por HTTP; hasta ahora la suite probaba la
    función que el handler llama, y los dos defectos de esta semana vivieron **entre** el handler y la
    función."""
    import threading  # noqa: PLC0415
    import urllib.error  # noqa: PLC0415
    import urllib.request  # noqa: PLC0415
    from http.server import ThreadingHTTPServer  # noqa: PLC0415

    from src.canales import sesion  # noqa: PLC0415
    from src.canales.admin import Handler  # noqa: PLC0415

    antes = _contar()
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    try:
        tok = sesion.abrir("sin-rol", admin=False)
        # Con un CSRF inventado el pedido lo frena el control de CSRF —que corre primero— y nunca
        # llega al gate de permiso: la prueba daba 200 y no medía lo que dice medir. Se usa el CSRF
        # REAL de la sesión, que es además el escenario realista: quien tiene sesión tiene su token.
        csrf = sesion.de_cookie(f"{sesion.COOKIE_ADMIN}={tok}", sesion.COOKIE_ADMIN)["csrf"]
        url = f"http://127.0.0.1:{servidor.server_address[1]}{ruta}"
        datos = (f"csrf={csrf}&objetivo=ana".encode() if ruta != "/datos" else None)
        pedido = urllib.request.Request(url, data=datos, method="POST" if datos else "GET")
        pedido.add_header("Cookie", f"{sesion.COOKIE_ADMIN}={tok}")
        try:
            with urllib.request.urlopen(pedido, timeout=10) as r:
                código = r.status
        except urllib.error.HTTPError as e:
            código = e.code
        assert código == 403, f"{ruta} devolvió {código} a un usuario sin rol admin"
    finally:
        servidor.shutdown()
        servidor.server_close()

    despues = _contar()
    # `eventos` SUBE, y eso es correcto: el rechazo queda registrado. Lo que no puede pasar es que
    # algo se haya BORRADO. Comparar la foto completa habría dado un falso rojo por el propio
    # registro del intento — el control funcionando.
    for tabla in ("conversaciones", "perfiles", "destinatarios", "accesos", "despachos"):
        assert despues[tabla] == antes[tabla], f"{ruta} borró de {tabla} sin rol admin"
    assert despues["eventos"] > antes["eventos"], "el intento sin permiso tiene que quedar registrado"


# ── el ALCANCE de la política, que es donde estuvo el punto ciego ───────────────────────────────

_SRC = pathlib.Path(__file__).resolve().parent.parent / "src"


def test_todo_almacen_del_proyecto_esta_declarado_en_la_politica():
    """El punto ciego del 2026-12-02: la política derivaba sus tablas de **un** almacén de siete, y la
    prueba de «toda tabla tiene plazo» estaba en verde — para las seis tablas que miraba. `trazas`,
    `usuarios`, `pausas`, `config`, `estado` y el catálogo quedaban fuera del alcance del control.

    **Un control derivado puede estar correctamente derivado de la fuente equivocada**, y eso se ve
    igual que estar bien. Esta prueba controla el alcance: escanea `src/` buscando quién crea un
    `Almacen` y falla si no está en `ALMACENES`."""
    import re  # noqa: PLC0415

    # Se busca la CONSTRUCCIÓN (`= Almacen(`), no la mención. Buscando sólo «Almacen(» el escaneo se
    # encontraba a sí mismo: `retencion.py` nombra la cadena en el comentario que explica este
    # control. Un detector que se dispara con su propia documentación es ruido.
    construye = re.compile(r"=\s*Almacen\s*\(")
    encontrados = set()
    for archivo in _SRC.rglob("*.py"):
        if archivo.name == "almacen.py":
            continue   # el módulo que DEFINE Almacen, no un almacén
        if construye.search(archivo.read_text(encoding="utf-8")):
            rel = archivo.relative_to(_SRC.parent).with_suffix("")
            encontrados.add(".".join(rel.parts))
    faltan = sorted(encontrados - set(retencion.ALMACENES))
    assert faltan == [], (
        f"estos módulos crean un Almacen y la política no los mira: {faltan}. "
        "Agregalos a retencion.ALMACENES y decidí el plazo de sus tablas.")


def test_la_politica_no_declara_almacenes_que_no_existen():
    """La dirección contraria: un `ALMACENES` con una ruta muerta daría una falsa sensación de
    cobertura, y `todas_las_tablas()` la omitiría en silencio."""
    assert retencion.almacenes_ilegibles() == []


def test_la_politica_cubre_todas_las_tablas_de_todos_los_almacenes():
    """La prueba de arriba cubre el alcance; ésta, el contenido. Las dos hacen falta: con una sola,
    un almacén declarado pero con una tabla nueva volvería a pasar inadvertido."""
    sin_decidir = retencion.tablas_sin_decidir()
    assert sin_decidir == [], (
        f"estas tablas no están ni en PLAZOS ni en SIN_PLAZO: {sin_decidir}")
    assert len(retencion.todas_las_tablas()) >= 16, "¿se perdió un almacén del escaneo?"
