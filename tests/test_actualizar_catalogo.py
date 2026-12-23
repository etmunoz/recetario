# --8<-- encabezado-grupo
# Archivo: tests/test_actualizar_catalogo.py
# Objetivo: La herramienta que lleva un catálogo ya poblado a la semilla actual sin pisar lo humano.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 1430
# Última modificación: 20261130 1624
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
    "Empanadas de pino con masa de trigo", "Pastel de choclo", "Cazuela de vacuno", "Porotos granados", "Charquicán de vacuno",
    "Humitas", "Sopaipillas fritas", "Completo italiano", "Chorrillana", "Pebre", "Ensalada chilena",
    "Caldillo de congrio", "Lentejas con longaniza", "Carbonada", "Pantrucas", "Ajiaco", "Mote con huesillo",
    "Leche asada", "Arroz graneado", "Tomaticán de vacuno",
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


def test_corrige_la_aptitud_porque_es_un_hecho_no_una_preferencia():
    """Defecto real, vivo en producción el 2026-11-30: `manteca` tenía apto_vegetariano=1 —el código
    viejo sólo marcaba como no vegetariano su conjunto CARNICOS, y la manteca no estaba ahí, sólo en
    ANIMALES— y el sistema ofrecía 5 recetas con manteca de cerdo **como vegetarianas**.

    La herramienta no pisa precios ni kcal, que son dato de quien administra. Una aptitud NO es eso:
    la manteca es de cerdo y no es vegetariana, se mire como se mire."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        _como_estaba_la_vps(db)
        # Como quedó en la VPS: la manteca, apta para vegetarianos.
        db.execute("UPDATE ingredientes SET apto_vegetariano=1, apto_vegano=0 WHERE nombre='manteca'")
        p = _plan(db)
        assert ("manteca", (1, 0), (0, 0)) in p["aptitudes_a_corregir"], p["aptitudes_a_corregir"]
        _aplicar(db, p)
        f = db.execute("SELECT apto_vegetariano, apto_vegano FROM ingredientes "
                       "WHERE nombre='manteca'").fetchone()
        assert (f["apto_vegetariano"], f["apto_vegano"]) == (0, 0), dict(f)

    # Y el efecto que importa: las recetas con manteca dejan de ofrecerse como vegetarianas.
    ofrecidas = {x["receta"] for x in bd.recetas_por_restriccion("vegetariano", 4).get("recetas", [])}
    con_manteca = {r for r, (_, _, items) in bd.RECETAS.items() if any(i == "manteca" for i, _ in items)}
    assert con_manteca, "la prueba no mide nada si ninguna receta usa manteca"
    assert not (ofrecidas & con_manteca), \
        f"se ofrecen como vegetarianas recetas con manteca de cerdo: {ofrecidas & con_manteca}"


def test_no_tocar_aptitudes_las_deja_como_estan():
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        _como_estaba_la_vps(db)
        db.execute("UPDATE ingredientes SET apto_vegetariano=1, apto_vegano=0 WHERE nombre='manteca'")
        _aplicar(db, _plan(db), sin_aptitudes=True)
        f = db.execute("SELECT apto_vegetariano FROM ingredientes WHERE nombre='manteca'").fetchone()
        assert f["apto_vegetariano"] == 1, "con --no-tocar-aptitudes no debe cambiarla"


def test_marca_la_ficha_de_proveedor_aunque_los_alergenos_no_cambien():
    """Hueco real (2026-11-30): `ficha_proveedor` sólo se escribía al unir alérgenos, así que un
    ingrediente cuya lista NO cambiaba se quedaba sin la marca para siempre. Lo destapó aplicar una
    revisión externa que marcaba ocho elaborados —queso, mantequilla, crema, manteca, merkén, los
    vinos— sin tocarles los alérgenos."""
    bd.asegurar_bd(forzar=True)
    sin_marca = ["queso", "mantequilla", "crema", "manteca", "merkén", "vino tinto"]
    with bd._conn() as db:  # noqa: SLF001
        for n in sin_marca:
            db.execute("UPDATE ingredientes SET ficha_proveedor=0 WHERE nombre=%s", (n,))
        p = _plan(db)
        assert set(sin_marca) <= set(p["fichas_a_marcar"]), p["fichas_a_marcar"]
        _aplicar(db, p)
        for n in sin_marca:
            f = db.execute("SELECT ficha_proveedor FROM ingredientes WHERE nombre=%s", (n,)).fetchone()
            assert f["ficha_proveedor"] == 1, f"«{n}» quedó sin la ficha del proveedor"


def test_la_ficha_se_marca_pero_nunca_se_desmarca():
    """La dirección segura: agregar «confirmá la ficha del proveedor» no le quita capacidad a nadie;
    quitarlo es asumir que la marca ya no importa, y eso no lo decide esta herramienta."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        # Un ingrediente íntegro que alguien marcó a mano como que necesita ficha.
        db.execute("UPDATE ingredientes SET ficha_proveedor=1 WHERE nombre='papa'")
        _aplicar(db, _plan(db))
        f = db.execute("SELECT ficha_proveedor FROM ingredientes WHERE nombre='papa'").fetchone()
        assert f["ficha_proveedor"] == 1, "le quitó una marca de ficha que había puesto una persona"


def test_quita_un_sinonimo_que_la_semilla_ya_no_declara():
    """Hueco real (2026-11-30): la herramienta sólo AGREGABA sinónimos, así que uno equivocado
    quedaba en producción para siempre. Y un sinónimo malo miente en silencio: «caldo de pollo»
    apuntaba a «caldo de verduras», que está marcado vegano."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        db.execute("INSERT INTO ingrediente_sinonimos (sinonimo, ingrediente) VALUES (%s,%s)",
                   ("caldo de pollo", "caldo de verduras"))
        p = _plan(db)
        assert "caldo de pollo" in p["sinonimos_obsoletos"], p["sinonimos_obsoletos"]
        _aplicar(db, p)
        r = db.execute("SELECT ingrediente FROM ingrediente_sinonimos "
                       "WHERE sinonimo='caldo de pollo'").fetchone()
        assert r is None, "el sinónimo equivocado siguió en la base"
    # Y el que sí corresponde resuelve al ingrediente propio, que NO es vegano.
    with bd._conn() as db:  # noqa: SLF001
        assert bd.resolver_ingrediente(db, "caldo de ave") == "caldo de pollo"
    assert bd.CATALOGO["caldo de pollo"][5] == 0, "el caldo de pollo no puede ser vegano"


def test_redirige_un_sinonimo_que_cambio_de_destino():
    """Tercer hueco real (2026-11-30): la herramienta miraba los sinónimos que FALTAN y los que
    SOBRAN, pero no los que **cambiaron de destino**. Y un sinónimo redirigido no se nota, porque
    sigue resolviendo a *algo*.

    El caso: al separar `manjar` de `leche condensada` en dos ingredientes, «dulce de leche» pasó a
    apuntar al manjar. En producción habría seguido apuntando a la leche condensada."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        db.execute("UPDATE ingrediente_sinonimos SET ingrediente='leche condensada' "
                   "WHERE sinonimo='dulce de leche'")
        p = _plan(db)
        assert ("dulce de leche", "leche condensada", "manjar") in p["sinonimos_redirigidos"], \
            p["sinonimos_redirigidos"]
        # Y no se confunde con las otras dos categorías.
        assert "dulce de leche" not in [s for s, _ in p["sinonimos_nuevos"]]
        assert "dulce de leche" not in p["sinonimos_obsoletos"]
        _aplicar(db, p)
        r = db.execute("SELECT ingrediente FROM ingrediente_sinonimos "
                       "WHERE sinonimo='dulce de leche'").fetchone()
        assert r["ingrediente"] == "manjar", f"siguió apuntando a {r['ingrediente']!r}"


def test_el_mismo_conjunto_en_otro_orden_no_es_una_diferencia():
    """Falso positivo real (2026-11-30): el plan comparaba los alérgenos como CADENAS, así que
    `gluten,lactosa,soya` y `gluten,soya,lactosa` figuraban como distintos. Cuatro ingredientes
    aparecían en cada corrida bajo «los declaró una persona y NO coinciden con la semilla», sin que
    nada estuviera mal. **Una alarma que siempre suena es una alarma que se aprende a ignorar.**"""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        db.execute("UPDATE ingredientes SET alergenos=%s WHERE nombre='longaniza'",
                   ("soya,gluten,lactosa",))   # el mismo conjunto, al revés
        db.execute("UPDATE ingredientes SET alergenos=%s WHERE nombre='mayonesa'",
                   (" soya , huevo ,mostaza",))  # y con espacios de más
        p = _plan(db)
        difieren = [n for n, _, _ in p["declarados_que_difieren"]]
        assert "longaniza" not in difieren, f"el orden se tomó como diferencia: {p['declarados_que_difieren']}"
        assert "mayonesa" not in difieren, f"los espacios se tomaron como diferencia: {difieren}"
