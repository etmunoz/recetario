# --8<-- encabezado-grupo
# Archivo: tests/test_actualizar_catalogo.py
# Objetivo: La herramienta que lleva un catálogo ya poblado a la semilla actual sin pisar lo humano.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 1430
# Última modificación: 20261130 1430
# --8<-- fin-encabezado-grupo

"""Pruebas de `tools/actualizar_catalogo.py`.

Lo que se verifica no es que "corra": es la regla que la hace segura — **agrega lo que falta y no
pisa lo que una persona declaró**. Si eso se rompe, la herramienta convierte el trabajo del
administrador en el del agente, en silencio y sobre datos de seguridad alimentaria.
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from src.agente_cocinachilena import bd_recetas as bd  # noqa: E402
from tools.actualizar_catalogo import _aplicar, _plan  # noqa: E402

# El catálogo tal como estaba en la VPS antes del 2026-11-30: 37 ingredientes, 20 recetas,
# sin compuestos ni sinónimos, y el dato de alérgenos derivado de un conjunto escrito a mano.
VIEJOS_ING = [
    "harina", "carne molida", "posta de vacuno", "trutro de pollo", "longaniza", "congrio",
    "cebolla", "ajo", "huevo", "aceite", "aceitunas", "pasas", "choclo", "albahaca", "zapallo",
    "porotos", "papa", "zanahoria", "tomate", "ají verde", "cilantro", "pan de completo",
    "vienesa", "palta", "mayonesa", "arroz", "lentejas", "pancutras", "leche", "azúcar",
    "huesillo", "mote", "comino", "vino tinto", "manteca", "polvos de hornear", "poroto verde",
]
VIEJAS_REC = [
    "Empanadas de pino", "Pastel de choclo", "Cazuela de vacuno", "Porotos granados", "Charquicán",
    "Humitas", "Sopaipillas", "Completo italiano", "Chorrillana", "Pebre", "Ensalada chilena",
    "Caldillo de congrio", "Lentejas", "Carbonada", "Pantrucas", "Ajiaco", "Mote con huesillo",
    "Leche asada", "Arroz graneado", "Tomaticán",
]
VIEJO_GLUTEN = {"harina", "pan de completo", "pancutras", "vienesa"}


def _como_estaba_la_vps(db) -> None:  # noqa: ANN001
    """Deja el catálogo como estaba en producción, más una edición humana que no se debe pisar."""
    marcas = ",".join(["%s"] * len(VIEJAS_REC))
    db.execute(f"DELETE FROM receta_items WHERE receta NOT IN ({marcas})", tuple(VIEJAS_REC))
    db.execute(f"DELETE FROM recetas WHERE nombre NOT IN ({marcas})", tuple(VIEJAS_REC))
    db.execute("DELETE FROM ingrediente_componentes")
    db.execute("DELETE FROM ingrediente_sinonimos")
    marcas_i = ",".join(["%s"] * len(VIEJOS_ING))
    db.execute(f"DELETE FROM ingredientes WHERE nombre NOT IN ({marcas_i})", tuple(VIEJOS_ING))
    for n in VIEJOS_ING:
        al = "gluten" if n in VIEJO_GLUTEN else ("lactosa" if n == "leche" else
                                                ("huevo" if n in ("huevo", "mayonesa") else ""))
        db.execute("UPDATE ingredientes SET alergenos=%s, alergenos_estado=%s, ficha_proveedor=0 "
                   "WHERE nombre=%s",
                   (al, bd.ESTADO_DECLARADO if al else bd.ESTADO_SIN_DATO, n))
    # Una persona declaró esto a mano en el administrador, y NO coincide con la semilla.
    db.execute("UPDATE ingredientes SET alergenos=%s, alergenos_estado=%s WHERE nombre='aceite'",
               ("soya", bd.ESTADO_DECLARADO))
    # Y creó un ingrediente propio, que no está en la semilla.
    db.execute("INSERT INTO ingredientes (nombre, unidad, precio_clp, kcal, grupo, "
               "apto_vegetariano, apto_vegano, alergenos, alergenos_estado, ficha_proveedor) "
               "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
               ("salsa de la casa", "ml", 6.0, 2.0, "condimento", 1, 1, "", bd.ESTADO_SIN_DATO, 1))


def test_el_plan_ve_lo_que_falta_y_no_escribe_nada():
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        _como_estaba_la_vps(db)
        antes_i = db.execute("SELECT COUNT(*) AS n FROM ingredientes").fetchone()["n"]
        antes_r = db.execute("SELECT COUNT(*) AS n FROM recetas").fetchone()["n"]
        p = _plan(db)
        # Lo que falta, lo ve.
        assert len(p["ingredientes_nuevos"]) == len(bd.CATALOGO) - len(VIEJOS_ING)
        assert len(p["recetas_nuevas"]) == len(bd.RECETAS) - len(VIEJAS_REC)
        assert p["componentes_nuevos"] and p["sinonimos_nuevos"]
        assert p["alergenos_a_completar"], "los que nadie declaró se completan"
        # La edición humana la reporta y NO la toca.
        assert ("aceite", "soya", "(ninguno)") in p["declarados_que_difieren"]
        # El ingrediente propio del administrador lo nombra y no lo borra.
        assert p["ingredientes_del_administrador"] == ["salsa de la casa"]
        # Y el plan no escribió nada.
        assert db.execute("SELECT COUNT(*) AS n FROM ingredientes").fetchone()["n"] == antes_i
        assert db.execute("SELECT COUNT(*) AS n FROM recetas").fetchone()["n"] == antes_r


def test_aplicar_agrega_lo_que_falta_sin_pisar_lo_que_declaro_una_persona():
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        _como_estaba_la_vps(db)
        _aplicar(db, _plan(db))
        ing = {f["nombre"]: f for f in db.execute(
            "SELECT nombre, alergenos, alergenos_estado, precio_clp FROM ingredientes").fetchall()}
        rec = {f["nombre"] for f in db.execute("SELECT nombre FROM recetas").fetchall()}

    # El catálogo quedó completo.
    assert len(ing) == len(bd.CATALOGO) + 1, "los 88 de la semilla más el del administrador"
    assert set(bd.RECETAS) <= rec
    assert not [n for n, f in ing.items()
                if f["alergenos_estado"] == bd.ESTADO_SIN_DATO and n in bd.CATALOGO], \
        "quedó un ingrediente de la semilla sin dato"

    # LO QUE IMPORTA: la declaración humana sobrevivió intacta.
    assert ing["aceite"]["alergenos"] == "soya", \
        "la herramienta pisó con la semilla un alérgeno que una persona declaró a mano"
    # Y el ingrediente propio del administrador sigue ahí, y sigue en sin_dato.
    assert ing["salsa de la casa"]["alergenos_estado"] == bd.ESTADO_SIN_DATO
    assert ing["salsa de la casa"]["precio_clp"] == 6.0, "le pisó el precio que puso una persona"


def test_aplicar_dos_veces_no_duplica_nada():
    """Tiene que poder correrse de nuevo sin pensar: la segunda pasada no encuentra nada que hacer."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        _como_estaba_la_vps(db)
        _aplicar(db, _plan(db))
        segundo = _plan(db)
        assert not segundo["ingredientes_nuevos"]
        assert not segundo["recetas_nuevas"]
        assert not segundo["componentes_nuevos"]
        assert not segundo["sinonimos_nuevos"]
        assert not segundo["alergenos_a_completar"]
        _aplicar(db, segundo)
        n = db.execute("SELECT COUNT(*) AS n FROM ingrediente_sinonimos").fetchone()["n"]
        assert n == len(bd.SINONIMOS), f"se duplicaron sinónimos: {n}"


def test_unir_alergenos_suma_y_nunca_quita():
    """La dirección segura, y la que importa que esté probada: sumar lo que la semilla conoce sin
    perder lo que una persona declaró. Declarar de más saca un plato de un menú; declarar de menos
    manda a alguien al hospital."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        _como_estaba_la_vps(db)
        _aplicar(db, _plan(db), unir=True)
        ing = {f["nombre"]: f["alergenos"] for f in db.execute(
            "SELECT nombre, alergenos FROM ingredientes").fetchall()}

    # Lo que la persona declaró NO se perdió...
    assert "soya" in ing["aceite"], "se perdió el alérgeno que declaró una persona"
    # ...y lo que la semilla sabe se sumó.
    for nombre, debe in (("pancutras", "huevo"), ("vienesa", "soya"), ("mayonesa", "mostaza")):
        assert debe in ing[nombre], f"«{nombre}» no recibió «{debe}»: {ing[nombre]}"
        assert "gluten" in ing[nombre] or nombre == "mayonesa", ing[nombre]
    # Y nunca se quita: todo lo que estaba sigue estando.
    assert "huevo" in ing["mayonesa"] and "gluten" in ing["vienesa"]
