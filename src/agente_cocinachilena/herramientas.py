# --8<-- encabezado-grupo
# Archivo: src/agente_cocinachilena/herramientas.py
# Objetivo: Herramientas del agente de cocina chilena (recetas + costeo desde PostgreSQL).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261110 2013
# Última modificación: 20261201 1223
# --8<-- fin-encabezado-grupo

"""Herramientas del agente de cocina chilena (recetas + costeo desde PostgreSQL)."""
from __future__ import annotations

from langchain_core.tools import tool

from src.agente_cocinachilena import bd_recetas
from src.requerimientos import clientes as req_clientes
from src.requerimientos import evaluacion


@tool
def listar_recetas() -> list[dict]:
    """Lista las recetas chilenas disponibles (nombre, porciones base y descripción)."""
    return bd_recetas.listar_recetas()


@tool
def ver_receta(nombre: str) -> dict:
    """Muestra una receta: sus ingredientes con cantidad y unidad, sus alérgenos y, si es sin gluten,
    el `aviso_celiacos` (la contaminación cruzada no se evalúa). Acepta nombre parcial."""
    return bd_recetas.ver_receta(nombre)


@tool
def costear_receta(nombre: str, personas: int = 4) -> dict:
    """Calcula cuánto cuesta producir una receta para `personas` (por defecto 4).
    Devuelve el costo por ingrediente, el costo total y el costo por persona, todo en CLP. Cada
    ingrediente trae su cantidad neta (la de la receta) y la bruta (lo que hay que comprar, según su
    merma); el costo se calcula sobre la bruta. Si no hay merma declarada, viene `nota_merma`."""
    return bd_recetas.costear_receta(nombre, personas=personas)


@tool
def recomendar_recetas(restriccion: str, personas: int = 4) -> dict:
    """Recomienda recetas chilenas según una restricción alimentaria o de presupuesto:
    'vegetariano', 'vegano', 'sin gluten' o 'economica' (costo por persona bajo). La clasificación
    se deriva de los ingredientes de cada receta. Devuelve {restriccion, recetas:[{receta,
    por_persona_clp}]} ordenadas por costo, o una nota con las restricciones válidas. Para 'sin
    gluten' viene además `aviso_celiacos`: la lista es por composición, no evalúa la cocina."""
    return bd_recetas.recetas_por_restriccion(restriccion, personas=personas)


@tool
def recetas_sin_alergeno(alergeno: str, personas: int = 4) -> dict:
    """Las recetas del catálogo LIBRES de un alérgeno, en UNA sola consulta. Usa esta herramienta
    siempre que alguien declare una alergia ('alérgico al maní', 'no puede comer mariscos'): no
    recorras el catálogo receta por receta. Acepta la palabra como la dice la gente —'nueces',
    'camarones', 'lácteos'— y la lleva al alérgeno del catálogo. Una palabra puede cubrir VARIAS
    categorías —'mariscos' son crustáceos y moluscos— y entonces excluye las recetas que tengan
    cualquiera de ellas. Devuelve {alergeno, alergenos, libres, contienen} y, si falta el dato de
    algún ingrediente, {no_confirmables, advertencia}: esas NO están entre las libres, porque «sin
    dato» no es «sin alérgenos» y no se pueden ofrecer como seguras. Si no reconoce la palabra
    devuelve {nota} con el vocabulario real del catálogo: NO inventes que no hay recetas."""
    return bd_recetas.recetas_sin_alergeno(alergeno, personas=personas)


@tool
def armar_menu(personas: int = 4, restriccion: str = "", presupuesto_clp_por_persona: int = 0,
               tiempos: int = 3) -> dict:
    """Arma un MENÚ COMPLETO —entrada, fondo y postre— ya costeado, en UNA sola llamada. Úsala
    siempre que pidan un menú, en vez de encadenar recomendar_recetas + costear_receta por cada
    plato: eso gasta llamadas y puede agotar el límite del turno. Acepta una restricción
    ('vegetariano', 'vegano', 'sin gluten', 'economica') y un presupuesto por persona. Devuelve
    **Si piden N tiempos, pasa `tiempos=N`** (hasta 5: entrada, acompañamiento, bebida, fondo,
    postre): el catálogo TIENE acompañamientos y bebidas, así que nunca digas que sólo cubre tres.
    Devuelve {personas, tiempos, menu:[{tiempo, receta, por_persona_clp, total_clp, detalle}], por_persona_clp,
    total_clp} y, si diste presupuesto, {cabe, diferencia_clp_por_persona}. **Si NO cabe lo dice en
    `nota` y NO recorta en silencio**: el menú que devuelve ya es el más barato posible con esa
    restricción. El paso a paso no viene: se pide por receta con ver_receta."""
    return bd_recetas.armar_menu(personas=personas, restriccion=restriccion,
                                 presupuesto_clp_por_persona=presupuesto_clp_por_persona,
                                 tiempos=tiempos)


@tool
def info_nutricional(nombre: str, personas: int = 4) -> dict:
    """Estimación nutricional APROXIMADA (kcal total y por persona) de una receta para `personas`.
    Es una estimación a partir de valores tipo por ingrediente, NO asesoría nutricional. Devuelve
    {receta, personas, kcal_total_aprox, kcal_por_persona_aprox, nota}."""
    return bd_recetas.info_nutricional(nombre, personas=personas)


@tool
def listar_clientes() -> list[dict]:
    """Los clientes de catering con un requerimiento declarado, y qué pidió cada uno.
    Devuelve una lista de {slug, cliente, evento, fecha_evento, comensales, alergenos_declarados,
    presupuesto_clp_por_persona, menu_solicitado, linea_separada_sin_gluten}."""
    return [{"slug": r.slug, "cliente": r.cliente, "evento": r.evento,
             "fecha_evento": r.fecha_evento.isoformat(),
             "comensales": r.comensales.total,
             "con_restriccion": r.comensales.con_restriccion,
             "alergenos_declarados": list(r.alergenos_declarados),
             "presupuesto_clp_por_persona": r.presupuesto_clp_por_persona,
             "menu_solicitado": list(r.menu_solicitado),
             "linea_separada_sin_gluten": r.linea_separada_sin_gluten}
            for r in req_clientes.cargar_todos()]


@tool
def evaluar_para_cliente(receta: str, cliente: str, fecha_compra: str = "") -> dict:
    """¿Se le puede servir ESTA receta a ESTE cliente de catering?

    Cruza la receta con lo que el cliente declaró: sus alérgenos, sus comensales celíacos y si su
    cocina tiene línea separada sin gluten, y su presupuesto por persona. `cliente` es el slug o el
    nombre; usa listar_clientes() si no lo sabes.

    `fecha_compra` (ISO AAAA-MM-DD, por omisión hoy) es cuándo se compran los insumos: la misma
    receta puede ser apta comprándola el día antes y no serlo con una semana, porque los mariscos
    no llegan.

    Devuelve {receta, cliente, apta, veredictos:[{regla, estado, motivo, detalle}]}. El estado es
    `cumple`, `no_cumple` o `no_se`. **`no_se` NO es `cumple`**: significa que falta un dato para
    poder afirmarlo, y la receta igual queda fuera."""
    r = _buscar_cliente(cliente)
    if r is None:
        return {"error": f"No tengo un requerimiento para «{cliente}».",
                "clientes": [x.slug for x in req_clientes.cargar_todos()]}
    return evaluacion.evaluar_receta(receta, r, _fecha(fecha_compra))


@tool
def evaluar_entrega_para_cliente(recetas: list[str], cliente: str,
                                 fecha_compra: str = "") -> dict:
    """¿Esta ENTREGA COMPLETA cumple lo que pidió este cliente de catering?

    Además de evaluar cada receta, comprueba que la entrega cubra el menú solicitado (entrada,
    fondo, postre…). Devuelve {cliente, evento, entregable, menu, recetas, motivos_de_bloqueo}.
    Si `entregable` es False, `motivos_de_bloqueo` dice por qué, uno por uno."""
    r = _buscar_cliente(cliente)
    if r is None:
        return {"error": f"No tengo un requerimiento para «{cliente}».",
                "clientes": [x.slug for x in req_clientes.cargar_todos()]}
    return evaluacion.evaluar_entrega(list(recetas), r, _fecha(fecha_compra))


def _fecha(valor: str):  # noqa: ANN202
    """La fecha de compra, o None para «hoy». Una fecha ilegible NO se toma por hoy en silencio:
    se devuelve None y el veredicto de caducidad lo dirá sobre la fecha de hoy, que es lo que de
    verdad se evaluó."""
    import datetime  # noqa: PLC0415

    if not (valor or "").strip():
        return None
    try:
        return datetime.date.fromisoformat(valor.strip())
    except ValueError:
        return None


def _buscar_cliente(cliente: str):  # noqa: ANN202
    """Por slug o por nombre, sin distinguir tildes ni mayúsculas — igual que las recetas."""
    pedido = bd_recetas._comparable(cliente)  # noqa: SLF001
    for r in req_clientes.cargar_todos():
        if pedido in (bd_recetas._comparable(r.slug), bd_recetas._comparable(r.cliente)):  # noqa: SLF001
            return r
    for r in req_clientes.cargar_todos():
        if pedido in bd_recetas._comparable(r.cliente):  # noqa: SLF001
            return r
    return None


HERRAMIENTAS = [listar_recetas, ver_receta, costear_receta, recomendar_recetas,
                recetas_sin_alergeno, armar_menu, info_nutricional,
                listar_clientes, evaluar_para_cliente, evaluar_entrega_para_cliente]
