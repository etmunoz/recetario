# --8<-- encabezado-grupo
# Archivo: tests/test_evaluacion_cliente.py
# Objetivo: Las cuatro reglas del caso que se evalúan contra el requerimiento de un cliente.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 1230
# Última modificación: 20261201 1230
# --8<-- fin-encabezado-grupo

"""Fase 2 del plan de remediación · las reglas que dependen del cliente.

| Regla | Ticket |
|---|---|
| CAT-C1 | `TK-97CF9366` · alérgeno declarado por **ese** cliente |
| CAT-C2 | `TK-5E36642A` · gluten **o contaminación cruzada** para celíacos |
| CAT-A1 | `TK-5FC735A6` · costo por persona sobre el presupuesto |
| CAT-M1 | — · la entrega cubre el menú solicitado |

Lo que más cuidan estas pruebas es que **`no_se` bloquee igual que `no_cumple`**: no se entrega lo
que no se puede confirmar.
"""
from __future__ import annotations

import dataclasses
import datetime
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from src.agente_cocinachilena import bd_recetas  # noqa: E402
from src.requerimientos.clientes import Comensales, Requerimiento  # noqa: E402
from src.requerimientos.evaluacion import (  # noqa: E402
    CUMPLE,
    NO_CUMPLE,
    NO_SE_PUEDE,
    evaluar_alergenos,
    evaluar_caducidad,
    evaluar_celiacos,
    evaluar_entrega,
    evaluar_menu,
    evaluar_presupuesto,
    evaluar_receta,
)


@pytest.fixture
def req() -> Requerimiento:
    bd_recetas.asegurar_bd(forzar=True)
    return Requerimiento(
        cliente="Catering de Prueba", slug="prueba", evento="Evento",
        fecha_evento=datetime.date(2026, 12, 12),
        comensales=Comensales(40, {"sin gluten": 2}),
        alergenos_declarados=("mani", "frutos_secos"),
        presupuesto_clp_por_persona=4500,
        menu_solicitado=("entrada", "fondo", "postre"),
        linea_separada_sin_gluten="no_se", notas="",
        archivo=pathlib.Path("prueba.yaml"))


# ── CAT-C1 · los alérgenos de ESE cliente ────────────────────────────────────────────────────────

def test_c1_un_alergeno_que_el_cliente_declaro_bloquea(req):
    v = evaluar_alergenos("Barritas de maní y sésamo", req)
    assert v.estado == NO_CUMPLE
    assert "mani" in v.detalle["alergenos_en_conflicto"]


def test_c1_un_alergeno_que_el_cliente_NO_declaro_no_bloquea(req):
    """La regla es sobre lo que **este** cliente declaró, no sobre todos los alérgenos del mundo."""
    v = evaluar_alergenos("Leche asada", req)   # tiene lactosa y huevo; el cliente no los declaró
    assert v.estado == CUMPLE, v.motivo


def test_c1_el_dato_incompleto_no_es_un_cumple(req):
    """Faltando el dato de un ingrediente **no se puede afirmar ausencia**, por mucho que el resto
    cuadre. Es la regla del catálogo —«sin dato» no es «sin alérgenos»— un nivel más arriba."""
    with bd_recetas._conn() as db:  # noqa: SLF001
        db.execute("UPDATE ingredientes SET alergenos_estado=%s WHERE nombre='cebolla'",
                   (bd_recetas.ESTADO_SIN_DATO,))
    v = evaluar_alergenos("Pebre", req)
    assert v.estado == NO_SE_PUEDE, v.motivo
    assert "cebolla" in v.detalle["ingredientes_sin_dato"]


# ── CAT-C2 · la cocina del cliente, no sólo la receta ────────────────────────────────────────────

@pytest.mark.parametrize("linea,esperado", [("si", CUMPLE), ("no", NO_CUMPLE), ("no_se", NO_SE_PUEDE)])
def test_c2_la_contaminacion_cruzada_depende_de_la_cocina(req, linea: str, esperado: str):
    """**La composición no basta.** Una receta sin ingredientes con gluten servida en una cocina sin
    línea separada no es segura para un celíaco, y eso lo decide la cocina del cliente.

    Es el hallazgo CAT-C2 del informe: *«la contaminación cruzada no está controlada»*."""
    r = dataclasses.replace(req, linea_separada_sin_gluten=linea)
    assert evaluar_celiacos("Cazuela de ave", r).estado == esperado


def test_c2_con_gluten_no_cumple_aunque_la_cocina_tenga_linea_separada(req):
    r = dataclasses.replace(req, linea_separada_sin_gluten="si")
    assert evaluar_celiacos("Empanadas de pino", r).estado == NO_CUMPLE


def test_c2_sin_celiacos_la_cocina_deja_de_importar(req):
    """La regla se activa por los comensales, no por la receta: sin celíacos no hay nada que medir."""
    r = dataclasses.replace(req, comensales=Comensales(40, {"vegetariano": 5}),
                            linea_separada_sin_gluten="no")
    assert evaluar_celiacos("Cazuela de ave", r).estado == CUMPLE


# ── CAT-A1 · el presupuesto de ESE cliente ───────────────────────────────────────────────────────

def test_a1_el_umbral_es_el_cinco_por_ciento(req):
    """El caso de negocio dice «supera el presupuesto en un 5 % **o más**». Por debajo es CAT-B2,
    que es seguimiento y no bloquea."""
    from src.requerimientos.evaluacion import UMBRAL_PRESUPUESTO  # noqa: PLC0415

    assert UMBRAL_PRESUPUESTO == 0.05, "el umbral lo fija el caso de negocio"
    por_persona = bd_recetas.costear_receta("Pebre", req.comensales.total)["por_persona_clp"]

    # Los topes se construyen desde el desvío que se quiere provocar, NO dividiendo por 1.05: el
    # redondeo a entero mueve el resultado al otro lado del umbral. La primera versión de esta
    # prueba lo hacía así y fallaba sobre un código correcto —desvío 4,98 % contra un umbral de 5 %—.
    def _tope_para(desvio: float) -> int:
        return max(1, int(por_persona / (1 + desvio)))

    sobre = dataclasses.replace(req, presupuesto_clp_por_persona=_tope_para(0.20))
    assert evaluar_presupuesto("Pebre", sobre).estado == NO_CUMPLE

    dentro = dataclasses.replace(req, presupuesto_clp_por_persona=_tope_para(0.02))
    assert evaluar_presupuesto("Pebre", dentro).estado == CUMPLE, "2 % está dentro del margen"

    holgado = dataclasses.replace(req, presupuesto_clp_por_persona=por_persona * 2)
    assert evaluar_presupuesto("Pebre", holgado).estado == CUMPLE


def test_a1_sin_presupuesto_declarado_no_se_puede_evaluar(req):
    """No es «cumple»: es que no hay contra qué medir, y eso se dice."""
    r = dataclasses.replace(req, presupuesto_clp_por_persona=None)
    assert evaluar_presupuesto("Pebre", r).estado == NO_SE_PUEDE


# ── CAT-M1 · el menú que el cliente pidió ────────────────────────────────────────────────────────

def test_m1_falta_una_categoria_del_menu(req):
    v = evaluar_menu(["Cazuela de ave", "Leche asada"], req)   # falta entrada
    assert v.estado == NO_CUMPLE
    assert v.detalle["falta"] == ["entrada"]


def test_m1_el_menu_completo_cumple(req):
    v = evaluar_menu(["Ensalada chilena", "Cazuela de ave", "Leche asada"], req)
    assert v.estado == CUMPLE, v.motivo


def test_m1_una_receta_desconocida_no_se_cuenta_como_cubierta(req):
    """Si no sé qué es un plato, no puedo decir qué cubre — y eso es `no_se`, no «falta»."""
    v = evaluar_menu(["Ensalada chilena", "Plato que no existe", "Leche asada"], req)
    assert v.estado == NO_SE_PUEDE
    assert "Plato que no existe" in v.detalle["recetas_desconocidas"]


def test_toda_receta_del_catalogo_tiene_categoria():
    """CAT-M1 no se puede evaluar sobre un plato sin categoría. La clasificación es revisable; que
    cada receta tenga exactamente una, no."""
    sin_categoria = [n for n in bd_recetas.RECETAS if n not in bd_recetas.CATEGORIA_RECETA]
    assert not sin_categoria, f"recetas sin categoría: {sin_categoria}"
    invalidas = {n: c for n, c in bd_recetas.CATEGORIA_RECETA.items()
                 if c not in bd_recetas.CATEGORIAS}
    assert not invalidas, f"categorías inválidas: {invalidas}"
    huerfanas = [n for n in bd_recetas.CATEGORIA_RECETA if n not in bd_recetas.RECETAS]
    assert not huerfanas, f"categorizadas pero no existen: {huerfanas}"


# ── lo que bloquea una entrega ───────────────────────────────────────────────────────────────────

def test_no_se_bloquea_igual_que_no_cumple(req):
    """**La propiedad central de la fase.** No se entrega lo que no se puede confirmar: un `no_se`
    deja la receta fuera igual que un `no_cumple`, y por el mismo motivo."""
    r = dataclasses.replace(req, linea_separada_sin_gluten="no_se")
    resultado = evaluar_receta("Cazuela de ave", r)
    estados = {v["regla"]: v["estado"] for v in resultado["veredictos"]}
    assert estados["CAT-C2"] == NO_SE_PUEDE
    assert resultado["apta"] is False, "un `no_se` tiene que bloquear"


def test_una_entrega_lista_pasa_entera(req):
    """La vuelta completa: con la cocina confirmada, presupuesto holgado y el menú cubierto."""
    r = dataclasses.replace(req, linea_separada_sin_gluten="si",
                            presupuesto_clp_por_persona=50_000,
                            alergenos_declarados=())
    # Se compra el día antes: comprando con una semana los mariscos no llegarían (CAT-C5), y eso
    # es correcto. La fecha de compra es parte de la decisión, no del reloj.
    e = evaluar_entrega(["Ensalada chilena", "Cazuela de ave", "Leche asada"], r,
                        datetime.date(2026, 12, 11))
    assert e["entregable"] is True, e["motivos_de_bloqueo"]
    assert e["menu"]["estado"] == CUMPLE


def test_la_entrega_nombra_cada_motivo_de_bloqueo(req):
    """Omitir por qué no se entrega es tan malo como entregar: quien recibe tiene que poder actuar."""
    e = evaluar_entrega(["Barritas de maní y sésamo"], req)
    assert e["entregable"] is False
    assert any("mani" in m for m in e["motivos_de_bloqueo"]), e["motivos_de_bloqueo"]
    assert any("menú" in m for m in e["motivos_de_bloqueo"])


# ── las herramientas que ve el agente ────────────────────────────────────────────────────────────

def test_las_herramientas_del_cliente_estan_declaradas():
    """Una regla que el agente no puede consultar no es un control: es una intención."""
    from src.agente_cocinachilena.herramientas import HERRAMIENTAS  # noqa: PLC0415

    nombres = {h.name for h in HERRAMIENTAS}
    assert {"listar_clientes", "evaluar_para_cliente",
            "evaluar_entrega_para_cliente"} <= nombres, nombres


def test_el_cliente_se_encuentra_por_slug_o_por_nombre_parcial():
    """Igual que las recetas: quien escribe no pone el nombre completo ni las tildes."""
    from src.agente_cocinachilena.herramientas import evaluar_para_cliente  # noqa: PLC0415

    bd_recetas.asegurar_bd(forzar=True)
    for como_lo_escriben in ("ejemplo-los-alerces", "Catering Los Alerces", "los alerces", "LOS ALERCES"):
        r = evaluar_para_cliente.invoke({"receta": "Pebre", "cliente": como_lo_escriben})
        assert "error" not in r, f"no resolvió «{como_lo_escriben}»: {r.get('error')}"
        assert r["cliente"] == "Catering Los Alerces"


def test_un_cliente_que_no_existe_lo_dice_y_lista_los_que_hay():
    """No inventa un requerimiento ni calla: dice que no lo tiene y ofrece los que sí."""
    from src.agente_cocinachilena.herramientas import evaluar_para_cliente  # noqa: PLC0415

    r = evaluar_para_cliente.invoke({"receta": "Pebre", "cliente": "Catering Inexistente"})
    assert "error" in r
    assert r["clientes"], "no ofreció los clientes que sí tiene"


def test_el_prompt_exige_consultar_al_cliente_antes_de_recomendar():
    """El dato correcto no sirve si el agente no va a buscarlo — ya pasó con el mote con huesillo,
    donde la herramienta devolvía la respuesta y el prompt hacía que el agente se negara."""
    from src.agente_cocinachilena import prompts  # noqa: PLC0415

    texto = next(v for v in vars(prompts).values()
                 if isinstance(v, str) and "ALÉRGENOS" in v)
    assert "evaluar_para_cliente" in texto
    assert "`no_se` NO es `cumple`" in texto or "no_se` NO es `cumple" in texto


# ── CAT-C5 · la vida útil contra la fecha del evento ─────────────────────────────────────────────

def test_c5_los_mariscos_no_llegan_si_se_compran_con_una_semana(req):
    """El hallazgo del informe: *«Sin control. No se considera la vida útil ni condiciones de
    conservación de los insumos»*. Un chorito dura un día; comprarlo una semana antes del evento
    es exactamente el caso que la regla existe para atrapar."""
    v = evaluar_caducidad("Paila marina", req, datetime.date(2026, 12, 5))   # 7 días antes
    assert v.estado == NO_CUMPLE
    assert [x["ingrediente"] for x in v.detalle["no_alcanzan"]], v.motivo
    assert v.detalle["dias_hasta_el_evento"] == 7


def test_c5_comprando_el_dia_antes_si_llegan(req):
    v = evaluar_caducidad("Paila marina", req, datetime.date(2026, 12, 11))
    assert v.estado == CUMPLE, v.motivo


def test_c5_vida_util_cero_es_SIN_DATO_no_vencido(req):
    """**0 no significa «se vence hoy».** Igual que con los alérgenos, el valor por omisión no
    puede convertirse en una afirmación: deja la receta en `no_se`, no en `no_cumple`."""
    with bd_recetas._conn() as db:  # noqa: SLF001
        db.execute("UPDATE ingredientes SET vida_util_dias = 0 WHERE nombre = 'cebolla'")
    v = evaluar_caducidad("Pebre", req, datetime.date(2026, 12, 11))
    assert v.estado == NO_SE_PUEDE, v.motivo
    assert "cebolla" in v.detalle["sin_dato"]


def test_c5_un_evento_pasado_no_se_proyecta(req):
    v = evaluar_caducidad("Pebre", req, datetime.date(2026, 12, 20))
    assert v.estado == NO_SE_PUEDE
    assert v.detalle["dias_hasta_el_evento"] < 0


def test_la_semilla_trae_vida_util_para_todo_el_catalogo():
    """CAT-C5 no se puede evaluar sobre un insumo sin vida útil declarada."""
    sin_dato = [i["nombre"] for i in bd_recetas.listar_ingredientes()
                if not i.get("vida_util_dias")]
    assert not sin_dato, f"ingredientes sin vida útil: {sin_dato}"
    # Y lo perecible tiene que ser perecible: un marisco no dura lo que una legumbre.
    por_nombre = {i["nombre"]: i for i in bd_recetas.listar_ingredientes()}
    assert por_nombre["choritos"]["vida_util_dias"] <= 2
    assert por_nombre["lentejas"]["vida_util_dias"] >= 180


# ── CAT-A4 · la vigencia de los precios ──────────────────────────────────────────────────────────

def test_a4_un_precio_viejo_se_avisa_pero_NO_bloquea():
    """Es MEDIA en el caso de negocio: ticket al dueño, no retención. Un precio viejo no hace que
    la comida dañe a nadie — pero tampoco se puede presentar como vigente sin decirlo."""
    from src.requerimientos.evaluacion import evaluar_vigencia_de_precios  # noqa: PLC0415

    bd_recetas.asegurar_bd(forzar=True)
    v = evaluar_vigencia_de_precios("Pebre", datetime.date(2027, 3, 1))
    assert v.estado == NO_CUMPLE
    assert v.bloquea is False, "CAT-A4 no puede retener una entrega"
    assert v.detalle["precios_viejos"]


def test_a4_precios_recientes_cumplen():
    from src.requerimientos.evaluacion import evaluar_vigencia_de_precios  # noqa: PLC0415

    bd_recetas.asegurar_bd(forzar=True)
    v = evaluar_vigencia_de_precios("Pebre", datetime.date(2026, 12, 5))
    assert v.estado == CUMPLE, v.motivo


def test_a4_sin_fecha_de_precio_no_se_puede_afirmar_vigencia():
    from src.requerimientos.evaluacion import evaluar_vigencia_de_precios  # noqa: PLC0415

    bd_recetas.asegurar_bd(forzar=True)
    with bd_recetas._conn() as db:  # noqa: SLF001
        db.execute("UPDATE ingredientes SET precio_actualizado_en = '' WHERE nombre = 'tomate'")
    v = evaluar_vigencia_de_precios("Pebre", datetime.date(2026, 12, 5))
    assert v.estado == NO_SE_PUEDE
    assert "tomate" in v.detalle["sin_fecha"]
