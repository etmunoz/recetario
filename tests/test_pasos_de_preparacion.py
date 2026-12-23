# --8<-- encabezado-grupo
# Archivo: tests/test_pasos_de_preparacion.py
# Objetivo: Que el paso a paso no se entregue sin firma, y que lo escrito respete sus reglas.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261203 0200
# Última modificación: 20261203 0200
# --8<-- fin-encabezado-grupo

"""Pruebas del paso a paso de las recetas (CAT-M3 · CAT-MB3).

La que sostiene el diseño es **`test_el_agente_NO_entrega_un_borrador`**: la decisión del PM fue que
un borrador no se le entrega a nadie hasta que una persona lo firme, y esa regla vive en la **capa de
datos**, no en el prompt. Una instrucción del prompt la rodea una pregunta bien formulada y no la
mira ninguna prueba; una función que no devuelve el dato no se puede convencer.

El resto comprueba lo que la semilla afirma de sí misma —sólo los ingredientes declarados, sin
cifras, sin afirmaciones de seguridad— **derivándolo del catálogo**, no de una lista escrita al lado.
"""
from __future__ import annotations

import pytest

from src.agente_cocinachilena import bd_recetas as bd, pasos as P
from src.agente_cocinachilena.pasos_semilla import PASOS


@pytest.fixture(scope="module")
def catalogo():
    bd.asegurar_bd(forzar=True)
    return [i["nombre"] for i in bd.listar_ingredientes()]


def _recetas() -> set[str]:
    bd.asegurar_bd()
    with bd._conn() as db:  # noqa: SLF001 - la prueba mira el catálogo del proyecto a propósito
        return {f["nombre"] for f in db.execute("SELECT nombre FROM recetas").fetchall()}


# ── la opción A, que es lo que hace seguro todo lo demás ────────────────────────────────────────

def test_el_agente_NO_entrega_un_borrador():
    """La semilla entra como `borrador` y **el agente no la ve**. Un borrador se ve, desde afuera,
    exactamente igual que una receta sin pasos: no es medio dato — o alguien se hace responsable, o
    para quien pregunta no existe."""
    bd.asegurar_bd(forzar=True)
    r = bd.ver_receta("Pastel de choclo")
    assert r["pasos_estado"] == P.BORRADOR, "la semilla debe entrar como borrador"
    assert "pasos" not in r, "el agente no puede recibir un borrador"
    assert "no tengo el paso a paso" in r["pasos_nota"].lower()


def test_firmar_es_lo_UNICO_que_lo_hace_visible():
    bd.asegurar_bd(forzar=True)
    N = "Lentejas con longaniza"
    assert "pasos" not in bd.ver_receta(N)
    assert bd.fijar_estado_pasos(N, P.SI, "ezequiel")["ok"]
    r = bd.ver_receta(N)
    assert r["pasos"] and r["pasos_revisado_por"] == "ezequiel"
    assert r["pasos_nota"] == P.NOTA_AL_PIE


def test_editar_un_paso_firmado_lo_devuelve_a_borrador():
    """**La firma es sobre un TEXTO, no sobre una receta.** Sin esto, el defecto obvio: firmar,
    editar, y que el agente siga entregando el texto nuevo con la firma del viejo."""
    bd.asegurar_bd(forzar=True)
    N = "Pebre"
    bd.fijar_estado_pasos(N, P.SI, "fabio")
    assert "pasos" in bd.ver_receta(N)
    bd.guardar_paso(N, 1, "Picar la cebolla en cubos muy pequeños y parejos.")
    r = bd.ver_receta(N)
    assert r["pasos_estado"] == P.BORRADOR and "pasos" not in r
    assert bd.ver_pasos(N)["revisado_por"] == "", "la firma tiene que haberse borrado"


def test_firmar_exige_que_haya_algo_que_firmar_y_quien_firme():
    bd.asegurar_bd(forzar=True)
    assert not bd.fijar_estado_pasos("Pebre", P.SI, "")["ok"]
    with bd._conn() as db:  # noqa: SLF001
        db.execute("DELETE FROM receta_pasos WHERE receta = 'Pebre'")
    assert not bd.fijar_estado_pasos("Pebre", P.SI, "fabio")["ok"]


def test_sin_pasos_NO_es_no_lleva_preparacion():
    """La misma forma de «sin dato» no es «sin alérgenos». Borrar todos los pasos deja la receta en
    `no_se`, no en `no_aplica`: afirmar que un plato no lleva preparación es una **decisión**, y se
    toma aparte."""
    bd.asegurar_bd(forzar=True)
    N = "Pebre"
    for _ in range(len(bd.ver_pasos(N)["pasos"])):
        bd.borrar_paso(N, 1)
    assert bd.ver_pasos(N)["estado"] == P.NO_SE


# ── lo escrito respeta sus propias reglas ───────────────────────────────────────────────────────

def test_la_semilla_cubre_el_catalogo_entero_y_nada_mas():
    """Derivado del catálogo: una receta nueva sin pasos cae acá el día que se agrega."""
    recetas = _recetas()
    assert sorted(set(recetas) - set(PASOS)) == [], "hay recetas del catálogo sin paso a paso"
    assert sorted(set(PASOS) - recetas) == [], "hay pasos de recetas que no existen"


def test_ningun_paso_nombra_un_ingrediente_que_la_receta_NO_tiene(catalogo):
    """**La regla que importa.** Un pastel de choclo «de manual» lleva aceitunas, pasas y leche, y
    esta receta no las tiene: escribirlas produciría una lista de compras equivocada y una
    declaración de alérgenos falsa —la leche agrega lactosa—."""
    malas = {}
    for receta, lista in PASOS.items():
        de_la = [i["ingrediente"] for i in bd.ver_receta(receta)["ingredientes"]]
        r = P.resumen(list(lista), de_la, catalogo)
        if r["marcas"]:
            malas[receta] = r["marcas"]
    assert malas == {}, f"pasos con marcas de revisión: {malas}"


def test_ningun_paso_trae_cifras(catalogo):
    """Una cantidad se desincroniza al editar la receta; un tiempo **no sobrevive al escalado**."""
    con_cifra = [(r, n) for r, lista in PASOS.items() for n, t in enumerate(lista, 1)
                 if any(c.isdigit() for c in t)]
    assert con_cifra == [], f"pasos con cifras: {con_cifra}"


def test_ningun_paso_afirma_seguridad(catalogo):
    """Los pasos nunca cambian un veredicto: la contaminación cruzada sigue sin evaluarse."""
    dichas = []
    for receta, lista in PASOS.items():
        de_la = [i["ingrediente"] for i in bd.ver_receta(receta)["ingredientes"]]
        for n, texto in enumerate(lista, 1):
            if any("afirma seguridad" in a for a in P.revisar(texto, de_la, catalogo)):
                dichas.append((receta, n))
    assert dichas == [], f"pasos que afirman seguridad: {dichas}"


# ── el verificador no marca lo correcto, que es como se desactiva un control ────────────────────

def test_un_ingrediente_compuesto_no_marca_a_su_parte(catalogo):
    """«aceite de oliva» hace coincidir también «aceite», que es otro ingrediente del catálogo.
    Sin la regla del nombre más largo, una receta que trae aceite de oliva y no aceite a secas se
    marcaba por nombrar algo «que no tiene»: un falso positivo garantizado."""
    de_la = ["lechuga", "tomate", "aceite de oliva", "limón", "sal"]
    assert P.revisar("Aliñar con aceite de oliva y jugo de limón.", de_la, catalogo) == []


def test_nombrar_un_ingrediente_no_es_afirmar_seguridad(catalogo):
    """El catálogo tiene un ingrediente llamado literalmente «harina sin gluten». Nombrarlo no es
    afirmar nada; la afirmación sería «esta receta es sin gluten»."""
    de_la = ["harina sin gluten", "carne molida", "huevo"]
    assert P.revisar("Preparar la masa con la harina sin gluten y agua tibia.", de_la, catalogo) == []
    assert P.revisar("Esta empanada es sin gluten.", de_la, catalogo) != []


def test_el_plural_no_inventa_otro_ingrediente(catalogo):
    """La receta declara «poroto verde» y el paso dice «los porotos verdes». Sin tratar el plural,
    la única coincidencia era «porotos» —**otro** ingrediente, los porotos secos— y el paso se
    marcaba. Decía la verdad sobre las palabras y mentía sobre la cocina."""
    de_la = ["poroto verde", "pimentón", "ajo", "aceite de oliva"]
    assert P.revisar("Despuntar los porotos verdes y cortarlos.", de_la, catalogo) == []


# ── quién puede escribir pasos ──────────────────────────────────────────────────────────────────

def test_NINGUNA_herramienta_del_agente_toca_la_tabla_de_pasos():
    """Los pasos entran **sólo** por el administrador. Derivado de los módulos de herramientas, para
    que una herramienta nueva que escribiera pasos caiga el día que se escriba."""
    import pathlib  # noqa: PLC0415

    raiz = pathlib.Path(__file__).resolve().parent.parent
    culpables = [p.relative_to(raiz).as_posix() for p in raiz.glob("src/*/herramientas.py")
                 if "receta_pasos" in p.read_text(encoding="utf-8")
                 or "agregar_paso" in p.read_text(encoding="utf-8")]
    assert culpables == [], (
        f"estas herramientas del agente escriben pasos: {culpables}. "
        "El paso a paso entra sólo por el módulo de administración.")


def test_no_queda_una_receta_SIN_PASOS_con_pasos_guardados():
    """DEFECTO REAL, encontrado el 2026-12-03 al correr la suite completa: al resembrar el catálogo,
    `recetas` se recrea —y `pasos_estado` vuelve a `no_se`— mientras las filas de `receta_pasos`
    sobreviven. Quedaba una receta «sin pasos» **con pasos adentro**: el agente nunca los mostraría
    y nadie podría firmarlos, porque para el sistema no existían.

    La coherencia se comprueba en las **dos direcciones**, que es donde este tipo de cosa se
    esconde: ni filas sin estado, ni estado sin filas."""
    bd.asegurar_bd(forzar=True)
    with bd._conn() as db:  # noqa: SLF001
        filas = {f["receta"] for f in db.execute("SELECT DISTINCT receta FROM receta_pasos").fetchall()}
        por_estado = {}
        for f in db.execute("SELECT nombre, pasos_estado FROM recetas").fetchall():
            por_estado.setdefault(f["pasos_estado"], set()).add(f["nombre"])
    con_texto = por_estado.get(P.BORRADOR, set()) | por_estado.get(P.SI, set())
    assert sorted(filas - con_texto) == [], "hay pasos guardados de recetas que dicen no tenerlos"
    assert sorted(con_texto - filas) == [], "hay recetas que dicen tener pasos y no tienen ninguno"


def test_el_orden_queda_contiguo_despues_de_borrar_y_de_mover():
    """Un hueco en `orden` no se ve en la pantalla —la lista se dibuja ordenada igual— y rompe el
    movimiento siguiente. Se comprueba después de las dos operaciones que lo rompen."""
    bd.asegurar_bd(forzar=True)
    N = "Pebre"
    bd.borrar_paso(N, 2)
    bd.mover_paso(N, 3, "subir")
    with bd._conn() as db:  # noqa: SLF001
        ordenes = [f["orden"] for f in db.execute(
            "SELECT orden FROM receta_pasos WHERE receta = %s ORDER BY orden", (N,)).fetchall()]
    assert ordenes == list(range(1, len(ordenes) + 1)), f"orden con huecos: {ordenes}"


def test_se_avisa_cuando_una_receta_del_conjunto_de_referencia_queda_firmada():
    """LA TRAMPA QUE EL PLAN ANTICIPÓ, convertida en aviso antes de que muerda.

    El caso `no-inventa-lo-que-no-tiene` pregunta por los pasos de una receta y espera que el agente
    diga que no los tiene. Mientras esté en borrador el caso pasa —un borrador se ve igual que la
    ausencia— y **sólo rompe el día que alguien la firme**. Ese fallo diría que el agente empeoró
    cuando está haciendo lo correcto, y como ese caso protege la regla de no inventar, el reflejo
    sería aflojarlo.

    **Dónde NO va esta comprobación: en el estado real del catálogo.** En la suite el catálogo nace
    de la semilla y nunca hay nada firmado, así que una prueba así sólo podría pasar — sería un
    control que no mira nada. Acá se ejerce la función con un estado fabricado, y el corredor del
    conjunto la usa contra el sistema vivo, que es donde se ve."""
    from src.evaluacion.golden import CASOS  # noqa: PLC0415

    caso = next(c for c in CASOS if c.id == "no-inventa-lo-que-no-tiene")
    preguntas = {caso.id: caso.pregunta}
    assert P.casos_que_chocan_con_una_receta_firmada(preguntas, []) == {}
    # La receta que ese caso nombra, derivada de su propia pregunta y no escrita acá.
    nombrada = [r for r in PASOS if P._comparable(r) in P._comparable(caso.pregunta)]
    assert nombrada, f"el caso «{caso.id}» ya no nombra ninguna receta del catálogo"
    assert P.casos_que_chocan_con_una_receta_firmada(preguntas, nombrada) == {caso.id: sorted(nombrada)}


def test_el_corredor_del_conjunto_consulta_ese_aviso():
    """Derivado: la función no sirve si nadie la llama, y el único lugar donde ve el estado real es
    el corredor."""
    import pathlib as _p  # noqa: PLC0415

    t = (_p.Path(__file__).resolve().parent.parent / "tools" / "correr_golden_set.py").read_text(
        encoding="utf-8")
    assert "casos_que_chocan_con_una_receta_firmada" in t, (
        "el corredor del conjunto no consulta si una receta del caso quedó firmada")


# ── el listado del administrador ────────────────────────────────────────────────────────────────

def test_el_listado_muestra_el_estado_de_cada_receta():
    """Con 76 recetas, la pregunta que uno se hace es «¿cuáles me faltan?», y contestarla entrando a
    cada una no se hace. Los cuatro estados tienen que verse distintos en la lista."""
    import re  # noqa: PLC0415

    from src.canales import admin  # noqa: PLC0415

    bd.asegurar_bd(forzar=True)
    bd.fijar_estado_pasos("Arroz graneado", P.SI, "ezequiel")
    for _ in range(len(bd.ver_pasos("Pebre")["pasos"])):
        bd.borrar_paso("Pebre", 1)
    bd.fijar_estado_pasos("Pebre", P.NO_APLICA, "ezequiel")

    html = admin._recetas("ezequiel", "tok").decode("utf-8")
    visto = {}
    for fila in re.findall(r"<tr>.*?</tr>", html, re.S):
        nombre = re.search(r"<b>([^<]+)</b></a>", fila)
        chip = re.search(r'chip style="color:[^"]+">([^<]+)<', fila)
        if nombre and chip:
            visto[nombre.group(1)] = chip.group(1)
    assert visto.get("Arroz graneado") == "✓ revisado"
    assert visto.get("Pebre") == "no lleva"
    assert visto.get("Pastel de choclo") == "borrador"
    assert len(set(visto.values())) >= 3, "los estados no se distinguen en el listado"


def test_el_avance_cuenta_solo_las_REVISADAS():
    """Sólo las revisadas se le entregan a quien pregunta, así que ésa es la cifra que dice cuánto
    del catálogo responde de verdad. Un contador que sumara los borradores mentiría sobre eso."""
    from src.canales import admin  # noqa: PLC0415

    bd.asegurar_bd(forzar=True)
    estados = admin._estados_de_pasos()
    assert admin._avance_de_pasos(estados).count("<b>0</b>") >= 1, "sin firmar, el avance es 0"
    bd.fijar_estado_pasos("Arroz graneado", P.SI, "ezequiel")
    texto = admin._avance_de_pasos(admin._estados_de_pasos())
    assert "<b>1</b>" in texto and f"<b>{len(estados)}</b>" in texto
    # Concordancia: «1 receta espera», no «1 esperan».
    assert "esperan revisión" in texto, "con 75 pendientes, el verbo va en plural"
