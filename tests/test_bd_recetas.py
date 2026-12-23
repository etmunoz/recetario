# --8<-- encabezado-grupo
# Archivo: tests/test_bd_recetas.py
# Objetivo: Pruebas de la BD de recetas chilenas y el costeo. Sin API key ni servidor.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261110 2013
# Última modificación: 20261130 1624
# --8<-- fin-encabezado-grupo

"""Pruebas de la BD de recetas chilenas y el costeo. Sin API key ni servidor."""
from src.agente_cocinachilena import bd_recetas
from src.agente_cocinachilena.herramientas import costear_receta, listar_recetas, ver_receta


def test_el_catalogo_trae_un_surtido():
    """Prueba: el catalogo trae un surtido, no un puñado. Se afirma un minimo, no una cifra
    exacta: una cifra exacta convierte agregar una receta en un test roto."""
    bd_recetas.asegurar_bd(forzar=True)
    assert len(listar_recetas.invoke({})) >= 40


def test_ver_receta_trae_ingredientes_con_unidad():
    """Prueba: ver receta trae ingredientes con unidad."""
    r = ver_receta.invoke({"nombre": "Pastel de choclo"})
    assert r["nombre"] == "Pastel de choclo"
    assert all({"ingrediente", "cantidad", "unidad"} <= set(i) for i in r["ingredientes"])


def test_costeo_para_4_personas():
    """Prueba: costeo para 4 personas."""
    r = costear_receta.invoke({"nombre": "Pastel de choclo", "personas": 4})
    # el total es la suma de los costos por ingrediente
    assert r["total_clp"] == round(sum(d["costo_clp"] for d in r["detalle"]))
    assert r["por_persona_clp"] == round(r["total_clp"] / 4)


def test_escala_por_personas():
    """Prueba: escala por personas."""
    base = costear_receta.invoke({"nombre": "Cazuela de vacuno", "personas": 4})["total_clp"]
    doble = costear_receta.invoke({"nombre": "Cazuela de vacuno", "personas": 8})["total_clp"]
    assert abs(doble - 2 * base) <= 2  # el doble de personas ≈ el doble de costo


def test_receta_desconocida():
    """Prueba: receta desconocida."""
    assert "nota" in costear_receta.invoke({"nombre": "sushi"})


def test_clasificar_vegetariano():
    """Prueba: Pebre es vegetariano/vegano/sin gluten; Chorrillana no es vegetariana."""
    from src.agente_cocinachilena import bd_recetas
    assert bd_recetas.clasificar("Pebre")["vegetariano"] is True
    assert bd_recetas.clasificar("Chorrillana")["vegetariano"] is False


def test_recetas_por_restriccion_vegana():
    """Prueba: la recomendación vegana no incluye recetas con carne/huevo/leche."""
    from src.agente_cocinachilena import bd_recetas
    r = bd_recetas.recetas_por_restriccion("vegano")
    nombres = {x["receta"] for x in r["recetas"]}
    assert nombres and "Chorrillana" not in nombres and "Leche asada" not in nombres


def test_info_nutricional_aprox():
    """Prueba: la estimación nutricional entrega kcal por persona y la nota de 'aprox'."""
    from src.agente_cocinachilena import bd_recetas
    r = bd_recetas.info_nutricional("Cazuela de vacuno", personas=4)
    assert r["kcal_por_persona_aprox"] > 0 and "aproximada" in r["nota"].lower()


def test_restriccion_desconocida():
    """Prueba: una restricción no soportada devuelve nota con las válidas."""
    from src.agente_cocinachilena import bd_recetas
    r = bd_recetas.recetas_por_restriccion("kosher")
    assert "nota" in r and "vegetariano" in r["nota"]


def test_buscar_receta_no_distingue_mayusculas():
    """Regresion (2026-11-30): preguntar en minusculas tiene que encontrar la receta.

    En SQLite `LIKE` no distingue mayusculas; en PostgreSQL SI. Al migrar la persistencia se
    perdio esa propiedad sin que nada lo avisara, y «ingredientes del pastel de choclo» —el
    ejemplo del propio README— respondia que la receta no estaba en el catalogo, con la receta
    cargada. Se arreglo con `lower(nombre) LIKE lower(%s)`, que funciona en los dos motores.
    """
    from src.agente_cocinachilena import bd_recetas

    bd_recetas.asegurar_bd()
    exacto = bd_recetas.ver_receta("Pastel de choclo")
    assert "nombre" in exacto, f"no encontro la receta por su nombre exacto: {exacto}"

    for variante in ("pastel de choclo", "PASTEL DE CHOCLO", "Pastel De Choclo", "choclo"):
        r = bd_recetas.ver_receta(variante)
        assert "nombre" in r, f"«{variante}» no encontro la receta: {r}"
        assert r["nombre"] == exacto["nombre"], f"«{variante}» encontro otra: {r['nombre']}"


# ── E1/E2/E3/E4 · «sin dato» no es «sin alérgenos» ───────────────────────────────────────────────
# Contexto (2026-11-30, requisitos E1-E4 de analisis.md, riesgo R-11): la columna `alergenos` era
# un CSV donde la lista vacia significaba DOS cosas —no tiene, y no se sabe— y el sistema leia las
# dos como «no tiene». Medido entonces: 30 de los 37 ingredientes del catalogo tenian el campo
# vacio, o sea el 81% de lo DESCONOCIDO se presentaba como SEGURO. Es el unico riesgo del registro
# cuyo daño es fisico.

def _catalogo_limpio():
    from src.agente_cocinachilena import bd_recetas as bd
    bd.asegurar_bd(forzar=True)
    return bd


def test_e1_lo_que_no_esta_en_el_catalogo_arranca_sin_dato():
    """Lo que el modulo no conoce queda en sin_dato, no en «sin alergenos».

    OJO con como se prueba esto. La primera version afirmaba «algun ingrediente de la semilla esta
    en sin_dato», y pasaba porque la semilla estaba incompleta. Al completarla —que era el objetivo—
    el test fallo sin que nada se hubiera roto: media el estado del catalogo, no la propiedad. La
    propiedad es que un ingrediente DESCONOCIDO arranca sin dato, y para probarla hay que traer uno."""
    bd = _catalogo_limpio()
    assert bd._estado_semilla("no existe este ingrediente") == bd.ESTADO_SIN_DATO  # noqa: SLF001
    # Y el catalogo propio si esta declarado: se reviso ingrediente por ingrediente.
    ing = bd.listar_ingredientes()
    assert ing, "el catalogo quedo vacio"
    sin_dato = [i["nombre"] for i in ing if i["alergenos_estado"] == bd.ESTADO_SIN_DATO]
    assert not sin_dato, f"el catalogo sembrado deberia venir completo; sin dato: {sin_dato}"


def test_e2_no_se_afirma_ausencia_cuando_falta_el_dato():
    """clasificar() tiene TRES valores. Con UN SOLO ingrediente sin dato, no se afirma nada.

    El dato se quita a proposito en el test en vez de depender de que el catalogo este incompleto:
    asi la prueba sigue midiendo la propiedad cuando el catalogo este completo."""
    bd = _catalogo_limpio()
    assert bd.clasificar("Pastel de choclo")["sin_gluten"] == "si", "parte del catalogo completo"
    with bd._conn() as db:  # noqa: SLF001
        db.execute("UPDATE ingredientes SET alergenos_estado = %s WHERE nombre = %s",
                   (bd.ESTADO_SIN_DATO, "choclo"))
    c = bd.clasificar("Pastel de choclo")
    assert c["sin_gluten"] == "no_se", f"un ingrediente sin dato debe bastar para no afirmar: {c}"
    assert c["dato_de_alergenos_completo"] is False
    assert c["ingredientes_sin_dato"] == ["choclo"], "deberia nombrar de cual falta el dato"
    assert "advertencia" in c and "no es" in c["advertencia"].lower()


def test_e2_con_gluten_declarado_dice_no():
    """Si el alergeno esta declarado presente, la respuesta es «no», no «no_se»."""
    bd = _catalogo_limpio()
    c = bd.clasificar("Empanadas de pino con masa de trigo")       # lleva harina
    assert c["sin_gluten"] == "no", f"{c}"
    assert "gluten" in c["alergenos_declarados"]


def test_e2_con_todo_declarado_si_se_puede_afirmar():
    """Declarado todo y sin gluten, la respuesta pasa a «si». El control no es un «no» perpetuo."""
    bd = _catalogo_limpio()
    with bd._conn() as db:  # noqa: SLF001 - la prueba prepara el estado del catalogo a proposito
        nombres = [f["ingrediente"] for f in db.execute(
            "SELECT ingrediente FROM receta_items WHERE receta = %s", ("Ensalada chilena",)).fetchall()]
        for n in nombres:
            db.execute("UPDATE ingredientes SET alergenos='', alergenos_estado=%s WHERE nombre=%s",
                       (bd.ESTADO_DECLARADO, n))
    assert bd.clasificar("Ensalada chilena")["sin_gluten"] == "si"


def test_e2_una_receta_con_gluten_no_se_cuela_como_apta():
    """La trampa concreta que esto evita: con el valor de TEXTO, `not c["sin_gluten"]` es False
    tanto para «no_se» como para «no», asi que una receta CON gluten se habria colado en la lista
    de aptas. Se compara el valor, no su veracidad."""
    bd = _catalogo_limpio()
    r = bd.recetas_por_restriccion("sin gluten", 4)
    aptas = {x["receta"] for x in r.get("recetas", [])}
    con_gluten = {n for n in bd.RECETAS if bd.clasificar(n)["sin_gluten"] == "no"}  # la semilla sirve de muestra
    assert con_gluten, "la prueba no mide nada si ninguna receta tiene gluten declarado"
    assert not (aptas & con_gluten), f"recetas CON gluten ofrecidas como aptas: {aptas & con_gluten}"


def test_e2_las_no_confirmables_se_dicen_no_se_esconden():
    """Omitirlas haria creer que no existen; presentarlas como aptas seria afirmar lo que no se sabe."""
    bd = _catalogo_limpio()
    with bd._conn() as db:  # noqa: SLF001
        db.execute("UPDATE ingredientes SET alergenos_estado = %s WHERE nombre = %s",
                   (bd.ESTADO_SIN_DATO, "papa"))
    r = bd.recetas_por_restriccion("sin gluten", 4)
    assert r.get("no_confirmables"), "una receta con un ingrediente sin dato no es confirmable"
    assert "advertencia" in r
    aptas = {x["receta"] for x in r.get("recetas", [])}
    nc = {x["receta"] for x in r["no_confirmables"]}
    assert not (aptas & nc), "una receta no puede estar a la vez como apta y como no confirmable"


def test_e3_un_compuesto_hereda_los_alergenos_de_sus_componentes():
    bd = _catalogo_limpio()
    with bd._conn() as db:  # noqa: SLF001
        db.execute("INSERT INTO ingredientes (nombre, unidad, precio_clp, kcal, grupo, "
                   "apto_vegetariano, apto_vegano, alergenos, alergenos_estado) "
                   "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                   ("salsa compuesta", "ml", 5.0, 1.0, "otro", 1, 1, "", bd.ESTADO_DECLARADO))
        db.execute("INSERT INTO ingrediente_componentes (padre, hijo) VALUES (%s,%s)",
                   ("salsa compuesta", "harina"))
        alerg, estado = bd.alergenos_efectivos(db, "salsa compuesta")
        assert "gluten" in alerg, f"no heredo el gluten de la harina: {alerg}"
        assert estado == bd.ESTADO_DECLARADO


def test_e3_la_incertidumbre_se_hereda_hacia_arriba():
    """Un compuesto no puede saber mas que sus partes: si a un componente le falta el dato,
    al compuesto tambien. Es la propiedad que hace que la herencia sea segura y no cosmetica."""
    bd = _catalogo_limpio()
    with bd._conn() as db:  # noqa: SLF001
        db.execute("INSERT INTO ingredientes (nombre, unidad, precio_clp, kcal, grupo, "
                   "apto_vegetariano, apto_vegano, alergenos, alergenos_estado) "
                   "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                   ("mezcla opaca", "g", 1.0, 1.0, "otro", 1, 1, "", bd.ESTADO_DECLARADO))
        db.execute("INSERT INTO ingredientes (nombre, unidad, precio_clp, kcal, grupo, "
                   "apto_vegetariano, apto_vegano, alergenos, alergenos_estado) "
                   "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                   ("componente sin dato", "g", 1.0, 1.0, "otro", 1, 1, "", bd.ESTADO_SIN_DATO))
        db.execute("INSERT INTO ingrediente_componentes (padre, hijo) VALUES (%s,%s)",
                   ("mezcla opaca", "componente sin dato"))
        _, estado = bd.alergenos_efectivos(db, "mezcla opaca")
        assert estado == bd.ESTADO_SIN_DATO, \
            "el compuesto se declaro conocido teniendo un componente sin dato"


def test_e3_un_ciclo_no_cuelga_la_consulta():
    """Un componente declarado dentro de si mismo no puede colgar el sistema."""
    bd = _catalogo_limpio()
    with bd._conn() as db:  # noqa: SLF001
        for n in ("ciclo a", "ciclo b"):
            db.execute("INSERT INTO ingredientes (nombre, unidad, precio_clp, kcal, grupo, "
                       "apto_vegetariano, apto_vegano, alergenos, alergenos_estado) "
                       "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                       (n, "g", 1.0, 1.0, "otro", 1, 1, "", bd.ESTADO_DECLARADO))
        db.execute("INSERT INTO ingrediente_componentes (padre, hijo) VALUES (%s,%s)", ("ciclo a", "ciclo b"))
        db.execute("INSERT INTO ingrediente_componentes (padre, hijo) VALUES (%s,%s)", ("ciclo b", "ciclo a"))
        alerg, estado = bd.alergenos_efectivos(db, "ciclo a")   # no debe colgarse
        assert isinstance(alerg, set) and estado in (bd.ESTADO_DECLARADO, bd.ESTADO_SIN_DATO)


def test_e4_los_sinonimos_resuelven_al_ingrediente_del_catalogo():
    bd = _catalogo_limpio()
    with bd._conn() as db:  # noqa: SLF001
        db.execute("INSERT INTO ingrediente_sinonimos (sinonimo, ingrediente) VALUES (%s,%s)",
                   ("Maizena", "harina"))
        assert bd.resolver_ingrediente(db, "Maizena") == "harina"
        assert bd.resolver_ingrediente(db, "MAIZENA") == "harina", "deberia ignorar mayusculas"
        assert bd.resolver_ingrediente(db, "harina") == "harina", "el exacto tiene prioridad"
        assert bd.resolver_ingrediente(db, "no existe nada asi") is None


def test_e1_guardar_sin_marcar_no_convierte_lo_desconocido_en_seguro():
    """El valor por omision es sin_dato: guardar sin pensarlo no puede afirmar ausencia."""
    bd = _catalogo_limpio()
    bd.guardar_ingrediente("ingrediente nuevo x", "g", 10, 1, "otro", 1, 1, "")
    i = [x for x in bd.listar_ingredientes() if x["nombre"] == "ingrediente nuevo x"][0]
    assert i["alergenos_estado"] == bd.ESTADO_SIN_DATO
    # Y marcando la casilla —incluido el "on" que manda un formulario HTML— pasa a declarado.
    for valor in (1, "1", "on"):
        bd.guardar_ingrediente("ingrediente nuevo x", "g", 10, 1, "otro", 1, 1, "", dato_verificado=valor)
        i = [x for x in bd.listar_ingredientes() if x["nombre"] == "ingrediente nuevo x"][0]
        assert i["alergenos_estado"] == bd.ESTADO_DECLARADO, f"con dato_verificado={valor!r}"


# ── como escribe la gente ────────────────────────────────────────────────────────────────────────

def test_el_nombre_se_encuentra_sin_tilde_y_mal_escrito():
    """Quien pide no siempre pone la tilde, y a veces se equivoca tecleando.

    Motivo (2026-11-30): al medir E1 se vio que «Charquican» sin tilde no encontraba el charquicán,
    y el sistema contestaba que no tenia la receta. No es un caso de borde: es como se escribe.

    **Actualizada el 2026-12-23, con el renombre del catálogo.** Ahora hay DOS charquicanes —de
    vacuno y de cochayuyo (sin carne)—, así que «charquicán» a secas **ya no se resuelve: se
    pregunta**. Elegir por el usuario entre un plato con carne y uno sin carne es exactamente el
    error que no podemos cometer. Lo que esta prueba sigue exigiendo es que **el tipeo llegue igual
    a las opciones correctas**: la tolerancia a tildes y errores no se perdió con el renombre."""
    bd = _catalogo_limpio()
    for pedido in ("Charquican", "charquican", "CHARQUICAN", "charqicán", "  charquican  "):
        r = bd.ver_receta(pedido)
        assert r.get("opciones"), f"«{pedido}» no ofreció las opciones: {r}"
        assert set(r["opciones"]) == {"Charquicán de vacuno",
                                      "Charquicán de cochayuyo (sin carne)"}, r["opciones"]
    for pedido in ("Charquicán de vacuno", "charquican de vacuno", "  CHARQUICAN DE VACUNO  "):
        assert bd.ver_receta(pedido).get("nombre") == "Charquicán de vacuno", f"no resolvio «{pedido}»"
    # Y tambien una letra cambiada de lugar, que es el error de tipeo mas comun.
    assert bd.ver_receta("porotos granaods").get("nombre") == "Porotos granados"


def test_resolver_ingrediente_no_adivina_por_parecido():
    """El parecido NO se usa para ingredientes, y es a proposito.

    Una receta mal resuelta devuelve el plato equivocado. Un INGREDIENTE mal resuelto devuelve una
    afirmacion equivocada sobre un alergeno, porque el ingrediente es el que carga el dato. Asi que
    para ingredientes: exacto, sinonimo declarado, parcial y sin tildes — nunca «se parece a»."""
    bd = _catalogo_limpio()
    with bd._conn() as db:  # noqa: SLF001
        assert bd.resolver_ingrediente(db, "leche") == "leche"
        assert bd.resolver_ingrediente(db, "lechuga") == "lechuga"
        # Un nombre que no existe no se resuelve a lo mas parecido: se devuelve None.
        assert bd.resolver_ingrediente(db, "lechee") is None
        assert bd.resolver_ingrediente(db, "zzzz") is None


def test_los_sinonimos_sembrados_resuelven():
    """E4 con datos reales, no solo con el mecanismo: nombres comerciales y regionales."""
    bd = _catalogo_limpio()
    with bd._conn() as db:  # noqa: SLF001
        for pedido, esperado in (("salchicha", "vienesa"), ("frijoles", "porotos"),
                                 ("zucchini", "zapallo italiano"), ("cacahuate", "maní"),
                                 ("MEJILLONES", "choritos"), ("cubito de caldo", "caldo de verduras"),
                                 # El manjar dejó de ser alias de la leche condensada el
                                 # 2026-11-30: son dos productos distintos y ahora cada uno es
                                 # un ingrediente. «dulce de leche» sí es otro nombre del manjar.
                                 ("dulce de leche", "manjar"), ("Royal", "polvos de hornear"),
                                 ("pan batido", "marraqueta"), ("morcilla", "prieta"),
                                 ("sillao", "salsa de soya"), ("vieira", "ostión")):
            assert bd.resolver_ingrediente(db, pedido) == esperado, f"«{pedido}» no resolvio"


# ── integridad del catalogo ──────────────────────────────────────────────────────────────────────

def test_toda_receta_usa_ingredientes_que_existen():
    """Una receta que nombra un ingrediente inexistente no se puede costear ni clasificar, y el
    JOIN de clasificar() la deja sin ese ingrediente EN SILENCIO — es decir, sin sus alergenos."""
    usados = {i for _, _, items in bd_recetas.RECETAS.values() for i, _ in items}
    faltan = sorted(usados - set(bd_recetas.CATALOGO))
    assert not faltan, f"recetas que usan ingredientes que no estan en el catalogo: {faltan}"


def test_los_sinonimos_no_chocan_ni_apuntan_a_nada():
    sin_destino = sorted({v for v in bd_recetas.SINONIMOS.values()} - set(bd_recetas.CATALOGO))
    assert not sin_destino, f"sinonimos que apuntan a un ingrediente inexistente: {sin_destino}"
    choques = sorted(set(bd_recetas.SINONIMOS) & set(bd_recetas.CATALOGO))
    assert not choques, f"un sinonimo no puede llamarse igual que un ingrediente real: {choques}"


def test_los_componentes_apuntan_a_ingredientes_reales():
    malos = sorted(
        ({p for p in bd_recetas.COMPONENTES} | {h for hs in bd_recetas.COMPONENTES.values() for h in hs})
        - set(bd_recetas.CATALOGO))
    assert not malos, f"componentes que apuntan a un ingrediente inexistente: {malos}"


def test_el_mote_lleva_gluten():
    """El mote es de TRIGO. «Mote con huesillo» se ofrece en todas partes como si fuera inocuo, y
    para una persona celiaca no lo es. Queda como prueba para que nadie lo «corrija» sin pensar."""
    bd = _catalogo_limpio()
    assert "gluten" in bd.clasificar("Mote con huesillo")["alergenos_declarados"]
    assert bd.clasificar("Mote con huesillo")["sin_gluten"] == "no"


def test_el_cubo_de_caldo_arrastra_gluten_apio_y_soya():
    """La trampa clasica de una cocina «sin gluten»: nadie piensa el caldo concentrado como
    ingrediente, y suele llevar gluten, apio y soya."""
    bd = _catalogo_limpio()
    c = bd.clasificar("Pollo al jugo con arvejas")
    assert {"gluten", "apio", "soya"} <= set(c["alergenos_declarados"]), c["alergenos_declarados"]
    assert c["sin_gluten"] == "no"


# ── el surtido, que es lo que el cliente de catering compra ──────────────────────────────────────

def test_hay_surtido_para_cada_tipo_de_comensal():
    """Un recetario honesto que no puede ofrecerle nada a un comensal vegano no sirve de nada.
    Estos minimos son del servicio, no del codigo: si una receta se borra y el surtido baja, el
    test falla y obliga a decidirlo, en vez de que el menu se adelgace sin que nadie lo note."""
    bd = _catalogo_limpio()
    minimos = {"vegano": 15, "vegetariano": 25, "sin gluten": 30}
    for restriccion, minimo in minimos.items():
        r = bd.recetas_por_restriccion(restriccion, 4)
        cuantas = len(r.get("recetas", []))
        assert cuantas >= minimo, f"«{restriccion}»: {cuantas} recetas, se esperaban {minimo} o mas"
        assert not r.get("no_confirmables"), \
            f"«{restriccion}» tiene no confirmables: el catalogo sembrado deberia estar completo"


def test_recomendar_lee_la_base_y_no_el_diccionario_del_modulo():
    """Defecto real (2026-11-30): se iteraba RECETAS del modulo, asi que una receta creada desde el
    sitio de administracion se podia costear pero el agente NUNCA la ofrecia."""
    bd = _catalogo_limpio()
    bd.guardar_receta("Ensalada de prueba", 4, "solo para la prueba")
    bd.guardar_item("Ensalada de prueba", "lechuga", 1)
    bd.guardar_item("Ensalada de prueba", "limón", 1)
    assert "Ensalada de prueba" not in bd.RECETAS, "la prueba no mide nada si esta en el diccionario"
    ofrecidas = {x["receta"] for x in bd.recetas_por_restriccion("vegano", 4).get("recetas", [])}
    assert "Ensalada de prueba" in ofrecidas, "una receta administrada no llego a la recomendacion"


def test_el_producto_elaborado_pide_confirmar_la_ficha():
    """Declarar los alergenos de un embutido no es lo mismo que declararlos de una papa: la formula
    la decide la marca. Eso viaja aparte y NO apaga la afirmacion."""
    bd = _catalogo_limpio()
    c = bd.clasificar("Completo italiano")
    assert c["ingredientes_a_verificar_con_proveedor"], c
    assert "ficha del proveedor" in c["nota_proveedor"]
    # Y una receta de puro alimento integro no arrastra la nota.
    assert "nota_proveedor" not in bd.clasificar("Ensalada surtida")


# ── el camino que solo corre en produccion ───────────────────────────────────────────────────────

def test_arrancar_contra_un_catalogo_ya_poblado_no_revienta():
    """`_rellenar_parametros` solo corre cuando el catalogo YA tiene filas, y la suite siembra
    siempre con forzar=True: era codigo que se ejecutaba unicamente en produccion.

    Defecto real (2026-11-30): desempacaba 5 nombres de una tupla de 6, asi que CUALQUIER fila con
    grupo 'otro' y kcal 0 reventaba el catalogo entero con ValueError en el arranque del servicio
    —para todos los usuarios y en toda consulta—. Y se alcanzaba con los valores por omision del
    formulario de alta del administrador: 'otro' esta en GRUPOS y el campo kcal viene en 0."""
    bd = _catalogo_limpio()
    assert bd.guardar_ingrediente("salsa de la casa", "ml", 5, kcal=0, grupo="otro")["ok"]
    bd._SEMBRADO.clear()  # noqa: SLF001 - simula el arranque de un proceso nuevo
    bd.asegurar_bd()      # <- aqui reventaba
    # Y lo que el administrador creo no se toca: su «sin dato» sigue siendo «sin dato».
    fila = {i["nombre"]: i for i in bd.listar_ingredientes()}["salsa de la casa"]
    assert fila["alergenos_estado"] == bd.ESTADO_SIN_DATO, \
        "un relleno automatico convirtio en conocido un dato que nadie verifico"
    assert fila["ficha_proveedor"] == 0


def test_rellenar_parametros_completa_un_catalogo_migrado():
    """El otro lado: un ingrediente del CATALOGO que quedo con los valores por defecto (una base
    migrada de antes de que existieran estas columnas) SI se completa desde la semilla."""
    bd = _catalogo_limpio()
    with bd._conn() as db:  # noqa: SLF001
        db.execute("UPDATE ingredientes SET grupo='otro', kcal=0, alergenos='', "
                   "alergenos_estado=%s, ficha_proveedor=0 WHERE nombre='harina'",
                   (bd.ESTADO_SIN_DATO,))
    bd._SEMBRADO.clear()  # noqa: SLF001
    bd.asegurar_bd()
    fila = {i["nombre"]: i for i in bd.listar_ingredientes()}["harina"]
    assert fila["grupo"] == "cereal", fila
    assert "gluten" in fila["alergenos"]
    assert fila["alergenos_estado"] == bd.ESTADO_DECLARADO


def test_el_grupo_del_ingrediente_y_su_aptitud_no_se_contradicen():
    """Un ingrediente de origen animal no puede estar marcado como apto para vegetarianos.

    Esto es el control de la CLASE, no de un caso. El 2026-11-30 `manteca` estaba en producción
    marcada apta para vegetarianos —el conjunto escrito a mano que decidía la aptitud no la
    incluía— y el sistema ofrecía 5 recetas con manteca de cerdo como vegetarianas. El conjunto
    desapareció al consolidar el catálogo; esta prueba impide que la contradicción vuelva por otra
    vía, porque el grupo y la aptitud son dos campos y nada los ataba."""
    NI_VEGETARIANO = ("carne", "pescado", "marisco", "grasa_animal")
    NI_VEGANO = (*NI_VEGETARIANO, "lacteo", "huevo")
    malos_veg = [n for n, v in bd_recetas.CATALOGO.items() if v[3] in NI_VEGETARIANO and v[4]]
    malos_vgn = [n for n, v in bd_recetas.CATALOGO.items() if v[3] in NI_VEGANO and v[5]]
    assert not malos_veg, f"de origen animal y marcados aptos para vegetarianos: {malos_veg}"
    assert not malos_vgn, f"de origen animal y marcados aptos para veganos: {malos_vgn}"
    # Y al revés: lo que NO es de origen animal no puede estar marcado como no vegano sin motivo.
    # Hay tres motivos legítimos, y los tres se declaran:
    #   · la miel, que es de origen animal sin que su grupo lo diga;
    #   · declarar un alérgeno de origen animal (huevo, lactosa, pescado, crustaceos, moluscos);
    #   · tener un componente que no es vegano.
    # Este último es el que faltaba, y por eso `pancutras` —grupo `cereal`, con huevo declarado Y
    # como componente— pasaba marcada apta para veganos. Lo encontró una revisión externa, no esta
    # prueba: miraba el grupo contra la aptitud, y un ingrediente animal dentro de un grupo vegetal
    # se cuela por el medio.
    ANIMAL = {"huevo", "lactosa", "pescado", "crustaceos", "moluscos"}
    # De origen animal, pero clasificados por su FUNCIÓN en la cocina y no por su origen. Cada uno
    # con su motivo, que es obligatorio: una excepción sin motivo es una excepción que nadie puede
    # revisar después.
    POR_FUNCION = {
        "miel": "la produce un animal; el grupo `condimento` describe para qué se usa",
        "caldo de pollo": "es caldo de ave; el grupo `condimento` describe para qué se usa",
    }
    def _justificado(n: str) -> bool:
        v = bd_recetas.CATALOGO[n]
        if n in POR_FUNCION or (ANIMAL & set(v[6].split(","))):
            return True
        return any(not bd_recetas.CATALOGO[h][5]
                   for h in bd_recetas.COMPONENTES.get(n, ()) if h in bd_recetas.CATALOGO)
    raros = [n for n, v in bd_recetas.CATALOGO.items()
             if v[3] not in NI_VEGANO and not v[5] and not _justificado(n)]
    assert not raros, f"marcados no veganos sin que nada lo justifique: {raros}"


def test_ningun_ingrediente_con_alergeno_animal_es_vegano():
    """La invariante simétrica, y la que faltaba.

    Si un ingrediente declara `huevo`, `lactosa`, `pescado`, `crustaceos` o `moluscos` —o hereda de
    un componente que no es vegano— **no puede estar marcado apto para veganos**. Es una
    contradicción interna del dato, no un juicio de dominio: se comprueba sin saber de cocina.

    Precedente (2026-11-30): `pancutras` declaraba `gluten,huevo`, tenía `huevo` en COMPONENTES, y
    estaba marcada `apto_vegano = 1`. La prueba que existía cruzaba el GRUPO con la aptitud, y
    `pancutras` es grupo `cereal`: el huevo entraba por dentro y nadie lo veía. Lo encontró una
    revisión externa del catálogo."""
    ANIMAL = {"huevo", "lactosa", "pescado", "crustaceos", "moluscos"}
    malos = [(n, v[6]) for n, v in bd_recetas.CATALOGO.items()
             if v[5] and (ANIMAL & set(v[6].split(",")))]
    assert not malos, f"declaran un alérgeno de origen animal y están marcados veganos: {malos}"

    heredan = [(n, h) for n, hijos in bd_recetas.COMPONENTES.items()
               for h in hijos
               if n in bd_recetas.CATALOGO and h in bd_recetas.CATALOGO
               and bd_recetas.CATALOGO[n][5] and not bd_recetas.CATALOGO[h][5]]
    assert not heredan, f"son veganos pero tienen un componente que no lo es: {heredan}"


def test_un_sinonimo_no_puede_cambiar_la_aptitud_del_ingrediente():
    """Un sinónimo es OTRO NOMBRE de la misma cosa, así que no puede alterar lo que la cosa es.

    Precedente (2026-11-30): `"caldo de pollo": "caldo de verduras"`. El caldo de verduras está
    marcado apto vegetariano y vegano, así que preguntar por caldo de pollo devolvía un ingrediente
    vegano. Lo encontró una revisión externa.

    La comprobación es una heurística —busca palabras de origen animal en el sinónimo— y eso basta
    para la clase: un sinónimo que nombra un animal no puede resolver a algo marcado vegano."""
    ANIMALES_EN_EL_NOMBRE = ("pollo", "ave", "carne", "vacuno", "cerdo", "res", "pescado",
                             "jamón", "jamon", "leche", "queso", "huevo", "mantequilla")
    # Nombres que contienen una palabra de la lista pero NO son de origen animal, cada uno con su
    # motivo. Son el falso positivo propio de una heurística por palabras, y declararlos es más
    # honesto que afinar la expresión hasta que calce con los casos de hoy.
    VEGETALES_QUE_SUENAN_ANIMAL = {
        "leche de almendras": "es bebida vegetal; «leche» acá es la forma, no el origen",
    }
    malos = [(s, d) for s, d in bd_recetas.SINONIMOS.items()
             if s not in VEGETALES_QUE_SUENAN_ANIMAL
             and any(p in s.lower() for p in ANIMALES_EN_EL_NOMBRE)
             and bd_recetas.CATALOGO[d][5]]
    assert not malos, f"sinónimos de origen animal que resuelven a un ingrediente vegano: {malos}"


def test_la_longaniza_y_la_vienesa_declaran_lo_de_un_embutido_elaborado():
    """Los embutidos comerciales chilenos llevan ligantes con gluten, proteína de soya y caseinato
    lácteo. La longaniza declaraba NINGÚN alérgeno, así que `Lentejas con longaniza` y `Pulmay` se ofrecían como
    sin gluten. Lo corrigió la revisión externa del 2026-11-30 aplicando la regla del catálogo:
    ante la duda en un elaborado, se declara el alérgeno."""
    for nombre in ("longaniza", "vienesa"):
        v = bd_recetas.CATALOGO[nombre]
        declarados = set(v[6].split(","))
        assert {"gluten", "soya", "lactosa"} <= declarados, f"«{nombre}» declara {declarados}"
        assert v[7], f"«{nombre}» es un elaborado y debe pedir la ficha del proveedor"


def test_los_alergenos_de_la_semilla_salen_en_forma_canonica():
    """Ordenados y sin espacios, igual que los escribe `guardar_ingrediente()`.

    Sin esto el mismo conjunto tenía DOS formas —la del CATALOGO, en el orden en que alguien lo
    escribió, y la de la base, ordenada— y cualquier comparación por cadena las veía distintas.
    El 2026-11-30 eso hizo que la herramienta de migración reportara cuatro ingredientes como
    «declarados por una persona y distintos de la semilla» **en cada corrida**, sin que nada
    estuviera mal: `gluten,lactosa,soya` contra `gluten,soya,lactosa`."""
    for nombre in bd_recetas.CATALOGO:
        csv = bd_recetas._alergenos_semilla(nombre)  # noqa: SLF001
        partes = [a for a in csv.split(",") if a]
        assert partes == sorted(partes), f"«{nombre}» devuelve {csv!r}, sin ordenar"
        assert all(a == a.strip() for a in partes), f"«{nombre}» devuelve {csv!r}, con espacios"
