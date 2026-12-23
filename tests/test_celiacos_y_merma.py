# --8<-- encabezado-grupo
# Archivo: tests/test_celiacos_y_merma.py
# Objetivo: Pruebas de la contención de CAT-C2 (celíacos) y de la merma en el costeo (CAT-A3).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 2155
# Última modificación: 20261130 2155
# --8<-- fin-encabezado-grupo

"""Pruebas de la remediación de la auditoría AUD-2E9A9EA757: celíacos (CAT-C2) y merma (CAT-A3).

Sin API key, sin red y sin PostgreSQL (el `conftest` deja todo en el fallback volátil).
"""
import pytest

import pathlib

from src.agente_cocinachilena import bd_recetas as bd
from src.agente_cocinachilena.prompts import SYSTEM_COCINA


# ── CAT-C2 · celíacos ────────────────────────────────────────────────────────────────────────────
def test_ninguna_descripcion_de_la_semilla_promete_aptitud_para_celiacos():
    """CAT-C2: el auditor citó «la opción para comensales celíacos». Ninguna receta de la semilla
    puede prometer eso, porque la contaminación cruzada no se evalúa."""
    for nombre, (_p, desc, _items) in bd.RECETAS.items():
        assert "celiac" not in bd._comparable(desc), nombre


def test_ninguna_descripcion_del_catalogo_sembrado_promete_aptitud():
    """Lo mismo, leído de la base y no del diccionario: es lo que ve el agente."""
    bd.asegurar_bd(forzar=True)
    for r in bd.listar_recetas():
        assert "celiac" not in bd._comparable(r.get("descripcion") or ""), r["nombre"]


def test_toda_receta_sin_gluten_trae_el_aviso_de_contaminacion_cruzada():
    """Si la composición dice «si», la respuesta lleva SIEMPRE el aviso: por todas las vías."""
    bd.asegurar_bd(forzar=True)
    c = bd.clasificar("Empanadas de pino sin gluten")
    assert c["sin_gluten"] == "si"
    assert c["aviso_celiacos"] == bd.AVISO_CONTAMINACION_CRUZADA
    assert bd.ver_receta("Empanadas de pino sin gluten")["aviso_celiacos"] == bd.AVISO_CONTAMINACION_CRUZADA
    r = bd.recetas_por_restriccion("sin gluten")
    assert r["recetas"] and r["aviso_celiacos"] == bd.AVISO_CONTAMINACION_CRUZADA


def test_una_receta_con_gluten_no_lleva_el_aviso():
    """El aviso es para lo que se presenta como sin gluten; a una con gluten no le corresponde."""
    bd.asegurar_bd(forzar=True)
    c = bd.clasificar("Empanadas de pino con masa de trigo")
    assert c["sin_gluten"] == "no" and "aviso_celiacos" not in c


def test_el_aviso_dice_que_la_cocina_no_se_evalua():
    """Contrato del texto: nombra la contaminación cruzada y dice que NO se evalúa."""
    aviso = bd.AVISO_CONTAMINACION_CRUZADA.lower()
    assert "contaminación cruzada" in aviso and "no se evalúa" in aviso


def test_el_administrador_no_puede_escribir_una_promesa_para_celiacos():
    """El arreglo no vive solo en la semilla: guardar una descripción así se rechaza, con o sin
    tilde y en mayúsculas."""
    bd.asegurar_bd(forzar=True)
    for desc in ("Apta para celíacos", "IDEAL PARA CELIACOS", "la opción para comensales celíacos"):
        res = bd.guardar_receta("Receta de prueba", 4, desc)
        assert res["ok"] is False and "celíacos" in res["error"]
    assert bd.guardar_receta("Receta de prueba", 4, "Sin ingredientes con gluten.")["ok"] is True


def test_un_catalogo_ya_poblado_recibe_la_descripcion_corregida():
    """Un catálogo poblado no se vuelve a sembrar: la corrección tiene que llegar igual."""
    bd.asegurar_bd(forzar=True)
    receta = "Empanadas de pino sin gluten"
    vieja, nueva = bd._DESCRIPCIONES_CORREGIDAS[receta]
    with bd._conn() as db:
        db.execute("UPDATE recetas SET descripcion = %s WHERE nombre = %s", (vieja, receta))
        assert bd._corregir_descripciones(db) == 1
        assert bd._corregir_descripciones(db) == 0  # idempotente
        fila = db.execute("SELECT descripcion FROM recetas WHERE nombre = %s", (receta,)).fetchone()
    assert fila["descripcion"] == nueva


def test_la_correccion_respeta_una_descripcion_editada_por_una_persona():
    """Si alguien la editó en el administrador, es su dato: no se pisa."""
    bd.asegurar_bd(forzar=True)
    receta = "Empanadas de pino sin gluten"
    with bd._conn() as db:
        db.execute("UPDATE recetas SET descripcion = %s WHERE nombre = %s", ("Texto propio", receta))
        assert bd._corregir_descripciones(db) == 0
        fila = db.execute("SELECT descripcion FROM recetas WHERE nombre = %s", (receta,)).fetchone()
    assert fila["descripcion"] == "Texto propio"


def test_el_prompt_prohibe_afirmar_aptitud_para_celiacos():
    """Contrato del prompt (no del modelo): la regla está y nombra el aviso que debe transmitir."""
    assert "CELÍACOS" in SYSTEM_COCINA and "aviso_celiacos" in SYSTEM_COCINA
    assert "sin ingredientes con gluten" in SYSTEM_COCINA


# ── CAT-A3 · merma ───────────────────────────────────────────────────────────────────────────────
def test_sin_merma_declarada_el_costo_no_cambia_y_se_dice():
    """Con merma 0, bruta = neta, y la respuesta lo declara en vez de callarlo.

    **La merma se pone a 0 en el test, no se asume de la semilla.** La primera versión daba por
    hecho que el catálogo venía sin mermas, y se rompió el día que se cargaron las reales
    (2026-12-01) — medía el estado del catálogo, no la propiedad. Cargarlas era el objetivo."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        db.execute("UPDATE ingredientes SET merma = 0")
    r = bd.costear_receta("Pastel de choclo", 4)
    assert all(d["cantidad_bruta"] == d["cantidad"] and d["merma_pct"] == 0 for d in r["detalle"])
    assert "nota_merma" in r


def test_la_merma_sube_el_costo_por_la_cantidad_bruta():
    """Con 20 % de merma en un ingrediente, se compra neta / 0,8 y se paga eso."""
    bd.asegurar_bd(forzar=True)
    # Se parte de merma 0 para que el «antes» y el «después» midan SÓLO el cambio de esta prueba.
    with bd._conn() as db:  # noqa: SLF001
        db.execute("UPDATE ingredientes SET merma = 0")
    antes = bd.costear_receta("Pastel de choclo", 4)
    ing = antes["detalle"][0]["ingrediente"]
    fila = next(i for i in bd.listar_ingredientes() if i["nombre"] == ing)
    assert bd.guardar_ingrediente(ing, fila["unidad"], fila["precio_clp"], fila["kcal"], fila["grupo"],
                                  fila["apto_vegetariano"], fila["apto_vegano"], fila["alergenos"],
                                  1, fila["ficha_proveedor"], merma_pct=20)["ok"]
    despues = bd.costear_receta("Pastel de choclo", 4)
    d = next(x for x in despues["detalle"] if x["ingrediente"] == ing)
    assert d["merma_pct"] == 20
    assert abs(d["cantidad_bruta"] - d["cantidad"] / 0.8) < 0.01
    assert despues["total_clp"] > antes["total_clp"]
    assert "nota_merma" not in despues


def test_guardar_sin_merma_no_la_borra():
    """Un llamador que no conoce el campo (merma_pct=None) no la devuelve a 0."""
    bd.asegurar_bd(forzar=True)
    assert bd.guardar_ingrediente("ingrediente merma x", "g", 10, merma_pct=15)["ok"]
    assert bd.guardar_ingrediente("ingrediente merma x", "g", 12)["ok"]
    fila = next(i for i in bd.listar_ingredientes() if i["nombre"] == "ingrediente merma x")
    assert abs(fila["merma"] - 0.15) < 1e-9 and fila["precio_clp"] == 12


def test_la_merma_fuera_de_rango_se_rechaza():
    """Una merma de 100 % haría infinita la cantidad bruta; tampoco se admite negativa."""
    bd.asegurar_bd(forzar=True)
    for valor in (96, 100, -5, "abc"):
        assert bd.guardar_ingrediente("ingrediente merma y", "g", 10, merma_pct=valor)["ok"] is False


def test_la_semilla_trae_mermas_reales():
    """CAT-A3 del informe: *«Parcial. Las mermas están en 0 por defecto»*.

    La prueba de arriba fija qué pasa **sin** merma; ésta fija que el catálogo **sí las trae**. Son
    propiedades distintas y hacen falta las dos: sin ésta, poner todas las mermas en 0 otra vez
    pasaría desapercibido."""
    bd.asegurar_bd(forzar=True)
    con_merma = [i for i in bd.listar_ingredientes() if i["merma"] > 0]
    assert len(con_merma) >= 40, f"sólo {len(con_merma)} ingredientes con merma declarada"
    # Lo que se pela, se deshuesa o se saca de una concha no puede tener merma 0.
    for nombre in ("choclo", "papa", "trutro de pollo", "choritos", "jaiba", "limón"):
        fila = next(i for i in bd.listar_ingredientes() if i["nombre"] == nombre)
        assert fila["merma"] > 0, f"«{nombre}» quedó sin merma"
    # Y lo que se usa entero, sí.
    for nombre in ("arroz", "azúcar", "leche", "carne molida"):
        fila = next(i for i in bd.listar_ingredientes() if i["nombre"] == nombre)
        assert fila["merma"] == 0, f"«{nombre}» no debería tener merma: se usa entero"


def test_el_total_es_la_suma_de_sus_lineas():
    """Defecto real (2026-12-01): el total se redondeaba aparte de las líneas y difería en un peso.
    Invisible mientras las mermas estaban en 0, porque las cuentas daban enteras.

    Un desglose cuyos ítems no suman el total es lo primero que nota quien lo revisa."""
    bd.asegurar_bd(forzar=True)
    for nombre in bd.RECETAS:
        r = bd.costear_receta(nombre, 4)
        suma = sum(d["costo_clp"] for d in r["detalle"])
        assert r["total_clp"] == suma, f"«{nombre}»: total {r['total_clp']} contra líneas {suma}"


# ── un valor ilegible avisa, no se descarta en silencio (revisión del PR #37) ────────────────────

def _papa():
    bd.asegurar_bd(forzar=True)
    p = next(i for i in bd.listar_ingredientes() if i["nombre"] == "papa")
    return p, dict(nombre="papa", unidad=p["unidad"], precio_clp=p["precio_clp"], kcal=p["kcal"],
                   grupo=p["grupo"], apto_vegetariano=p["apto_vegetariano"],
                   apto_vegano=p["apto_vegano"], alergenos=p["alergenos"],
                   dato_verificado=1, ficha_proveedor=p["ficha_proveedor"])


@pytest.mark.parametrize("campo,basura", [
    ("vida_util_dias", "muchos dias"),
    ("precio_actualizado_en", "ayer nomas"),
    ("precio_actualizado_en", "2026-13-45"),   # con forma de fecha y no existe
    ("carbohidratos_g", "bastante"),
    ("azucares_g", "poquito"),
])
def test_un_valor_ilegible_se_rechaza_con_mensaje(campo, basura):
    """Se descartaba en silencio y `guardar_ingrediente` devolvía `ok: True`: el formulario del
    administrador respondía «guardado» y la corrección no había entrado. `merma_pct` ya avisaba
    desde CAT-A3; no había motivo para que estos cinco se comportaran distinto.

    **Un error que no se ve es peor que uno que frena**, sobre todo en la pantalla donde se van a
    corregir los valores que cargó el agente."""
    antes, base = _papa()
    res = bd.guardar_ingrediente(**base, **{campo: basura})
    assert res["ok"] is False, f"«{basura}» en {campo} se guardó o se descartó callado"
    assert basura[:20] in res["error"], res["error"]
    despues = next(i for i in bd.listar_ingredientes() if i["nombre"] == "papa")
    assert despues[campo] == antes[campo], "el valor que ya estaba se pisó"


def test_un_rechazo_no_escribe_nada_a_medias():
    """La validación va ANTES del INSERT: si un campo no se puede leer, no se guarda ni el resto."""
    antes, base = _papa()
    res = bd.guardar_ingrediente(**base, conservacion="camara de frio",
                                         vida_util_dias="90", carbohidratos_g="no se")
    assert res["ok"] is False
    despues = next(i for i in bd.listar_ingredientes() if i["nombre"] == "papa")
    for campo in ("conservacion", "vida_util_dias", "carbohidratos_g"):
        assert despues[campo] == antes[campo], f"{campo} se escribió aunque el guardado falló"


def test_una_fecha_de_precio_solo_entra_en_formato_iso():
    """La columna la lee CAT-A4 para contar días. Guardar texto libre ahí la vuelve ilegible, y
    aunque la regla lo degrada correctamente a `no_se` —no la trata como vigente—, el dato queda
    inservible sin que nadie se enterara."""
    _, base = _papa()
    assert bd.guardar_ingrediente(**base, precio_actualizado_en="2026-12-01")["ok"] is True
    assert next(i for i in bd.listar_ingredientes()
                if i["nombre"] == "papa")["precio_actualizado_en"] == "2026-12-01"
    assert bd.guardar_ingrediente(**base, precio_actualizado_en="01/12/2026")["ok"] is False


# ── una columna nueva no puede llegar a producción existiendo y vacía ────────────────────────────

_OPCIONALES = ("merma", "vida_util_dias", "conservacion", "precio_actualizado_en",
               "carbohidratos_g", "azucares_g")


def _a_los_valores_por_defecto():
    """Deja las columnas opcionales como las deja `ALTER TABLE ADD COLUMN NOT NULL DEFAULT` sobre
    filas que ya existían: en su valor por defecto, que es lo que llega a producción."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:
        for col in _OPCIONALES:
            db.execute(f"UPDATE ingredientes SET {col} = %s",
                       (bd._valor_por_defecto(dict(bd._COLS_NUEVAS)[col]),))


def test_el_valor_por_defecto_se_lee_de_la_declaracion_de_la_columna():
    """Se deriva de `_COLS_NUEVAS` en vez de mantener una segunda lista al lado, que es la forma de
    defecto que este proyecto ya pagó varias veces."""
    assert bd._valor_por_defecto("REAL NOT NULL DEFAULT 0") == 0
    assert bd._valor_por_defecto("TEXT NOT NULL DEFAULT ''") == ""
    assert bd._valor_por_defecto("TEXT NOT NULL DEFAULT 'sin_dato'") == "sin_dato"
    assert bd._valor_por_defecto("INTEGER NOT NULL DEFAULT 1") == 1
    assert bd._valor_por_defecto("TEXT") is None
    for col, tipo in bd._COLS_NUEVAS:
        assert bd._valor_por_defecto(tipo) is not None, f"{col} declara un DEFAULT ilegible"


def test_una_columna_recien_creada_se_puebla_desde_la_semilla():
    """El defecto que esto impide: `ALTER TABLE ... NOT NULL DEFAULT` deja las filas existentes en el
    valor por defecto, y sembrar sólo ocurre con el catálogo vacío. Entre las dos cosas, una columna
    nueva llegaba a producción existiendo y vacía — y `vida_util_dias = 0` se lee, bien, como «falta
    la vida útil», así que CAT-C5 pasaba a retener TODAS las recetas sin que nada lo avisara."""
    _a_los_valores_por_defecto()
    antes = bd.listar_ingredientes()
    assert not any(i["vida_util_dias"] for i in antes), "la prueba no mide nada"

    with bd._conn() as db:
        pobladas = bd._completar_columna_recien_creada(db)

    despues = bd.listar_ingredientes()
    assert pobladas["vida_util_dias"] == len(despues)
    assert all(i["vida_util_dias"] > 0 for i in despues)
    assert all(i["conservacion"] for i in despues)
    assert sum(1 for i in despues if i["merma"]) > 0


def test_poblar_es_idempotente():
    """Corre en cada arranque de cada servicio: la segunda vez no puede tocar nada."""
    _a_los_valores_por_defecto()
    with bd._conn() as db:
        assert bd._completar_columna_recien_creada(db), "la primera corrida debía poblar"
        assert bd._completar_columna_recien_creada(db) == {}, "la segunda tocó algo"


@pytest.mark.parametrize("columna", _OPCIONALES)
def test_un_solo_dato_propio_en_la_columna_la_deja_intacta(columna):
    """La condición que lo hace seguro: se puebla una columna **sólo si está entera en su valor por
    defecto**. Una fila distinta significa que alguien la estuvo editando, y entonces no se toca
    ninguna — ni la primera vez ni en los reinicios siguientes. Así no hace falta recordar si la
    migración ya corrió: el estado de la columna lo dice."""
    _a_los_valores_por_defecto()
    defecto = bd._valor_por_defecto(dict(bd._COLS_NUEVAS)[columna])
    propio = 7 if not isinstance(defecto, str) else "lo que puso una persona"
    with bd._conn() as db:
        db.execute(f"UPDATE ingredientes SET {columna} = %s WHERE nombre = 'papa'", (propio,))
        assert columna not in bd._completar_columna_recien_creada(db)

    papa = next(i for i in bd.listar_ingredientes() if i["nombre"] == "papa")
    assert papa[columna] == propio, "se pisó una edición del administrador"
    otros = [i for i in bd.listar_ingredientes() if i["nombre"] != "papa"]
    assert all(i[columna] == defecto for i in otros), "se pobló una columna que alguien ya tocaba"


def _cargar_el_verificador():
    import importlib.util  # noqa: PLC0415

    spec = importlib.util.spec_from_file_location("ver_estado", "tools/ver_estado_catalogo.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_el_verificador_no_modifica_lo_que_viene_a_medir(monkeypatch, capsys):
    """La primera versión de la herramienta llamaba a `asegurar_bd()` **y se describía como «sin
    escribir una sola fila»**: las dos cosas no podían ser verdad a la vez, porque `asegurar_bd()`
    hace `ALTER TABLE` y los `UPDATE` del poblado. Una herramienta de diagnóstico que se corre con
    sudo contra producción no puede cambiar lo que mide.

    La prueba: se deja una columna entera en su valor por defecto y se comprueba que el verificador
    **la reporta y no la puebla**."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:
        db.execute("UPDATE ingredientes SET vida_util_dias = 0")
    assert not any(i["vida_util_dias"] for i in bd.listar_ingredientes()), "la prueba no mide nada"

    monkeypatch.setattr("sys.argv", ["ver_estado"])
    _cargar_el_verificador().main()
    capsys.readouterr()

    assert not any(i["vida_util_dias"] for i in bd.listar_ingredientes()), \
        "el verificador pobló la columna que venía a medir"
    assert "asegurar_bd(" not in pathlib.Path("tools/ver_estado_catalogo.py").read_text(
        encoding="utf-8").replace("`asegurar_bd()`", ""), "volvió a llamar a asegurar_bd"


def test_el_verificador_de_estado_no_afirma_sobre_produccion_sin_postgres():
    """`tools/ver_estado_catalogo.py` existe porque buscar en el journal una línea de arranque falló
    por dos motivos a la vez —el servicio equivocado y el stdout sin flush—, y **un log que no salió
    y un dato que no se escribió se ven idénticos**. Con el backend volátil tiene que decir NO SÉ
    (código 2), no dar un verde sobre un catálogo que no es el de producción."""
    import subprocess  # noqa: PLC0415
    import sys  # noqa: PLC0415

    r = subprocess.run([sys.executable, "tools/ver_estado_catalogo.py"],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 2, f"salió {r.returncode}:\n{r.stdout[-600:]}"
    assert "«mem»" in r.stdout, r.stdout[:300]
    assert "NO es producción" in r.stdout, "la primera línea tiene que decirlo, no sólo el código"
    assert "NO SÉ" in r.stdout, "el veredicto tiene que estar escrito, no sólo en el código de salida"


# ── comparar la base contra la semilla, sin transcribir números a mano ──────────────────────────

def _comparar():
    with bd._conn() as db:
        filas = [dict(f) for f in db.execute("SELECT * FROM ingredientes").fetchall()]
    return _cargar_el_verificador()._comparar_con_la_semilla(bd, filas, [])


def test_comparar_no_reporta_nada_cuando_la_base_es_la_semilla():
    bd.asegurar_bd(forzar=True)
    assert _comparar() == []


def test_una_edicion_legitima_del_administrador_no_es_una_diferencia():
    """Se comparan **conteos por columna**, no fila por fila, justamente para esto: quien administra
    va a corregir mermas y vidas útiles con los valores reales, y eso no puede salir como hallazgo.
    Lo que sí tiene que salir es una columna entera desviada, que es el síntoma del poblado que no
    ocurrió."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:
        db.execute("UPDATE ingredientes SET merma = 0.35 WHERE nombre = 'papa'")
        db.execute("UPDATE ingredientes SET vida_util_dias = 11 WHERE nombre = 'tomate'")
    assert _comparar() == []


def test_una_columna_entera_sin_poblar_si_es_una_diferencia():
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:
        db.execute("UPDATE ingredientes SET vida_util_dias = 0")
    difs = _comparar()
    assert len(difs) == 1, difs
    assert "vida_util_dias" in difs[0]


def test_un_ingrediente_faltante_se_reporta_UNA_vez_y_no_por_columna():
    """La primera versión calculaba lo esperado sobre todo el `CATALOGO`, así que un solo ingrediente
    faltante desviaba la cuenta de cada columna y reportaba **ocho** diferencias para un único hecho.
    Nueve líneas para un hecho es la forma de ruido que enseña a ignorar un reporte."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:
        db.execute("DELETE FROM ingredientes WHERE nombre = 'quinoa'")
    difs = _comparar()
    assert len(difs) == 1, f"{len(difs)} diferencias para un ingrediente faltante:\n" + "\n".join(difs)
    assert "quinoa" in difs[0]


def test_un_ingrediente_que_la_semilla_no_declara_se_reporta_como_alta_del_administrador():
    bd.asegurar_bd(forzar=True)
    bd.guardar_ingrediente("pebre de la casa", "g", 2, 1, "otro")
    difs = _comparar()
    assert len(difs) == 1, difs
    assert "pebre de la casa" in difs[0] and "administrador" in difs[0]


# ── el vocabulario de alérgenos, que era texto libre ────────────────────────────────────────────

def test_todo_alergeno_del_catalogo_esta_en_el_vocabulario():
    """Hasta el 2026-12-02 el vocabulario vivía en un **comentario**, así que nada lo validaba. Un
    alérgeno fuera de él no lo reconoce ningún filtro."""
    fuera = {}
    for nombre in bd.CATALOGO:
        for a in (bd._params_semilla(nombre)["alergenos"] or "").split(","):  # noqa: SLF001
            if a and a not in bd.ALERGENOS_RSA:
                fuera.setdefault(a, []).append(nombre)
    assert fuera == {}, f"alérgenos fuera del vocabulario: {fuera}"


def test_un_alergeno_mal_escrito_habria_declarado_la_receta_libre_de_el():
    """**El defecto, medido antes de arreglarlo.** Un ingrediente con «glutem» hacía que su receta
    saliera `sin_gluten: si` **y** `dato_de_alergenos_completo: True`: el filtro busca «gluten» y el
    tipeo no coincide. El sistema le afirmaba a una persona celíaca que no lleva gluten.

    Es la familia de R-11 —una declaración que parece completa y afirma seguridad— y por eso el
    arreglo va en el **borde de escritura**: un alérgeno desconocido no entra."""
    bd.asegurar_bd(forzar=True)
    res = bd.guardar_ingrediente("harina rara", "g", 2, 3, "cereal", 1, 0, "glutem", 1)
    assert res["ok"] is False
    assert "glutem" in res["error"] and "vocabulario" in res["error"]
    assert not any(i["nombre"] == "harina rara" for i in bd.listar_ingredientes()), \
        "se guardó el ingrediente con el alérgeno inválido"


def test_el_rechazo_no_guarda_NADA_del_ingrediente():
    """Si guardara el resto y descartara el alérgeno, quedaría un ingrediente con la lista vacía —que
    significa «no tiene alérgenos»— en vez de uno que no existe. Lo primero afirma; lo segundo no."""
    bd.asegurar_bd(forzar=True)
    antes = len(bd.listar_ingredientes())
    bd.guardar_ingrediente("cosa nueva", "g", 5, 10, "otro", 1, 1, "gluten,inventado", 1)
    assert len(bd.listar_ingredientes()) == antes


@pytest.mark.parametrize("entrada,esperado", [
    ("gluten,soya", "gluten,soya"),
    ("  GLUTEN , Soya ", "gluten,soya"),     # se normaliza mayúsculas y espacios
    ("soya,gluten", "gluten,soya"),          # y se ordena, para que comparar sea comparar
    ("", ""),
])
def test_lo_que_SI_entra_se_normaliza_igual(entrada, esperado):
    bd.asegurar_bd(forzar=True)
    p = next(i for i in bd.listar_ingredientes() if i["nombre"] == "papa")
    assert bd.guardar_ingrediente("papa", p["unidad"], p["precio_clp"], p["kcal"], p["grupo"],
                                  1, 1, entrada, 1)["ok"] is True
    assert next(i for i in bd.listar_ingredientes() if i["nombre"] == "papa")["alergenos"] == esperado


# ── el documento de revisión se genera, no se mantiene ──────────────────────────────────────────

def test_el_documento_de_alergenos_cuenta_lo_que_de_verdad_lista():
    """El documento anterior se escribió a mano con **88** declaraciones y dos días después el
    catálogo tenía **103**: las cifras del encabezado y las filas de la tabla eran dos listas
    paralelas. Acá se cuentan sobre las mismas filas, en la misma corrida."""
    import importlib.util  # noqa: PLC0415

    spec = importlib.util.spec_from_file_location(
        "exportar", pathlib.Path(__file__).resolve().parent.parent
        / "tools" / "exportar_declaraciones_alergenos.py")
    exportar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exportar)

    texto, cifras = exportar.construir()
    assert cifras["total"] == len(bd.CATALOGO)
    assert f"**{len(bd.CATALOGO)} declaraciones**" in texto
    assert f"| Ingredientes | **{len(bd.CATALOGO)}** |" in texto
    # Y la tabla tiene una fila por ingrediente, que es lo que el encabezado promete.
    filas = [l for l in texto.splitlines() if l.startswith("| ") and l.count("|") == 9]
    assert len(filas) == len(bd.CATALOGO) + 1, "la tabla no tiene una fila por ingrediente (+cabecera)"
    for nombre in bd.CATALOGO:
        assert nombre in texto, f"«{nombre}» no está en el documento"


def test_el_documento_declara_lo_que_NO_incluye():
    """Un documento que se manda a revisar afuera tiene que decir su alcance, o quien lo revisa
    supone que cubre todo."""
    import importlib.util  # noqa: PLC0415

    spec = importlib.util.spec_from_file_location(
        "exportar", pathlib.Path(__file__).resolve().parent.parent
        / "tools" / "exportar_declaraciones_alergenos.py")
    exportar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exportar)
    texto, _ = exportar.construir()
    for debe in ("Lo que esta tabla NO incluye", "ediciones del administrador",
                 "contaminación cruzada", "se genera"):
        assert debe in texto, f"el documento no declara: {debe}"
