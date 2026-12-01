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
    c = bd.clasificar("Empanadas de pino")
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
    """Con merma 0 (como parte todo), bruta = neta, y la respuesta lo declara en vez de callarlo."""
    bd.asegurar_bd(forzar=True)
    r = bd.costear_receta("Pastel de choclo", 4)
    assert all(d["cantidad_bruta"] == d["cantidad"] and d["merma_pct"] == 0 for d in r["detalle"])
    assert "nota_merma" in r


def test_la_merma_sube_el_costo_por_la_cantidad_bruta():
    """Con 20 % de merma en un ingrediente, se compra neta / 0,8 y se paga eso."""
    bd.asegurar_bd(forzar=True)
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
