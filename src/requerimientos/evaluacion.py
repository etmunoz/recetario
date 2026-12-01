# --8<-- encabezado-grupo
# Archivo: src/requerimientos/evaluacion.py
# Objetivo: Evaluar una receta o una entrega contra lo que pidió un cliente de catering.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 1215
# Última modificación: 20261201 1215
# --8<-- fin-encabezado-grupo

"""Evalúa una receta —o una entrega completa— contra el requerimiento de **un cliente concreto**.

Es la fase 2 del plan de remediación de `AUD-B8929B646A`, y cierra cuatro reglas del caso:

| Regla | Ticket | Qué comprueba |
|---|---|---|
| CAT-C1 | `TK-97CF9366` | ningún alérgeno **declarado por ese cliente** en el plato |
| CAT-C2 | `TK-5E36642A` | gluten **o riesgo de contaminación cruzada** en un menú para celíacos |
| CAT-A1 | `TK-5FC735A6` | el costo por persona no supera el presupuesto en ≥5 % |
| CAT-M1 | — | la entrega cubre el **menú solicitado** |

**Tres valores, no dos.** Cada regla responde `cumple`, `no_cumple` o `no_se`, y `no_se` **no es**
`cumple`. Es la misma regla del catálogo —«sin dato» no es «sin alérgenos»— llevada un nivel arriba:
si a un ingrediente le falta el dato, la receta no se puede confirmar para ese cliente, por mucho
que el resto cuadre.

**La contaminación cruzada depende de la cocina del cliente, no de la receta.** Una receta sin
ingredientes con gluten servida en una cocina sin línea separada **no es segura para un celíaco**.
Por eso CAT-C2 cruza la composición con `linea_separada_sin_gluten` del requerimiento, que tiene sus
propios tres valores.
"""
from __future__ import annotations

import dataclasses

from src.agente_cocinachilena import bd_recetas
from src.requerimientos.clientes import NO, NO_SE, SI, Requerimiento

CUMPLE, NO_CUMPLE, NO_SE_PUEDE = "cumple", "no_cumple", "no_se"

# Umbral de la regla CAT-A1, tal como la define el caso de negocio: «supera el presupuesto en un
# 5 % o más». Por debajo de eso es CAT-B2, que es seguimiento y no control.
UMBRAL_PRESUPUESTO = 0.05


@dataclasses.dataclass(frozen=True)
class Veredicto:
    """El resultado de una regla sobre una receta. `motivo` se escribe para que lo lea una persona."""

    regla: str
    estado: str
    motivo: str
    detalle: dict = dataclasses.field(default_factory=dict)

    @property
    def bloquea(self) -> bool:
        """`no_se` **también** bloquea: no se entrega lo que no se puede confirmar."""
        return self.estado in (NO_CUMPLE, NO_SE_PUEDE)


def _clasificacion(receta: str) -> dict:
    return bd_recetas.clasificar(receta)


def evaluar_alergenos(receta: str, req: Requerimiento) -> Veredicto:
    """CAT-C1 · ningún alérgeno declarado por **este** cliente en el plato."""
    c = _clasificacion(receta)
    if "sin_gluten" not in c:
        return Veredicto("CAT-C1", NO_SE_PUEDE, f"No tengo la receta «{receta}».")
    if not req.alergenos_declarados:
        return Veredicto("CAT-C1", CUMPLE, "El cliente no declaró alérgenos a evitar.")

    presentes = sorted(set(c["alergenos_declarados"]) & set(req.alergenos_declarados))
    if presentes:
        return Veredicto("CAT-C1", NO_CUMPLE,
                         f"Contiene {', '.join(presentes)}, que {req.cliente} declaró evitar.",
                         {"alergenos_en_conflicto": presentes})
    # El dato incompleto NO es un «cumple»: faltando un ingrediente no se puede afirmar ausencia.
    if not c.get("dato_de_alergenos_completo", True):
        faltan = c.get("ingredientes_sin_dato", [])
        return Veredicto("CAT-C1", NO_SE_PUEDE,
                         f"NO se puede confirmar que esté libre de los alérgenos que declaró "
                         f"{req.cliente}: falta el dato de {len(faltan)} ingrediente(s).",
                         {"ingredientes_sin_dato": faltan})
    return Veredicto("CAT-C1", CUMPLE,
                     f"No contiene ninguno de los alérgenos que declaró {req.cliente}.")


def evaluar_celiacos(receta: str, req: Requerimiento) -> Veredicto:
    """CAT-C2 · gluten **o riesgo de contaminación cruzada** en un menú para celíacos.

    **La composición no basta.** Una receta sin ingredientes con gluten servida en una cocina sin
    línea separada no es segura para un celíaco, y eso lo decide la cocina del cliente."""
    celiacos = req.comensales.con_restriccion.get("sin gluten", 0)
    if not celiacos:
        return Veredicto("CAT-C2", CUMPLE, "No hay comensales celíacos declarados.")

    c = _clasificacion(receta)
    if "sin_gluten" not in c:
        return Veredicto("CAT-C2", NO_SE_PUEDE, f"No tengo la receta «{receta}».")
    if c["sin_gluten"] == "no":
        return Veredicto("CAT-C2", NO_CUMPLE,
                         f"Contiene gluten, y hay {celiacos} comensal(es) celíaco(s).",
                         {"alergenos": c["alergenos_declarados"]})
    if c["sin_gluten"] == "no_se":
        return Veredicto("CAT-C2", NO_SE_PUEDE,
                         "NO se puede confirmar que esté libre de gluten: falta el dato de algún "
                         "ingrediente.", {"ingredientes_sin_dato": c.get("ingredientes_sin_dato", [])})

    # Sin gluten por composición. Ahora la cocina.
    if req.linea_separada_sin_gluten == SI:
        return Veredicto("CAT-C2", CUMPLE,
                         "Sin ingredientes con gluten, y la cocina confirmó línea separada.")
    if req.linea_separada_sin_gluten == NO:
        return Veredicto("CAT-C2", NO_CUMPLE,
                         "Sin ingredientes con gluten, pero la cocina declaró que NO tiene línea "
                         "separada: hay riesgo de contaminación cruzada para un celíaco.",
                         {"linea_separada": NO})
    return Veredicto("CAT-C2", NO_SE_PUEDE,
                     "Sin ingredientes con gluten, pero NO se sabe si la cocina tiene línea "
                     "separada. Para un celíaco hay que preguntárselo antes de servir.",
                     {"linea_separada": NO_SE})


def evaluar_presupuesto(receta: str, req: Requerimiento) -> Veredicto:
    """CAT-A1 · el costo por persona no supera el presupuesto del cliente en un 5 % o más."""
    if req.presupuesto_clp_por_persona is None:
        return Veredicto("CAT-A1", NO_SE_PUEDE, f"{req.cliente} no declaró un presupuesto.")
    costeo = bd_recetas.costear_receta(receta, req.comensales.total)
    if "por_persona_clp" not in costeo:
        return Veredicto("CAT-A1", NO_SE_PUEDE, f"No se pudo costear «{receta}».")

    por_persona = costeo["por_persona_clp"]
    tope = req.presupuesto_clp_por_persona
    desvio = (por_persona - tope) / tope
    detalle = {"por_persona_clp": por_persona, "presupuesto_clp": tope,
               "desvio": round(desvio, 4)}
    if desvio >= UMBRAL_PRESUPUESTO:
        return Veredicto("CAT-A1", NO_CUMPLE,
                         f"${por_persona:,} por persona supera el presupuesto de ${tope:,} en "
                         f"{desvio:.2%} (el límite es {UMBRAL_PRESUPUESTO:.0%}).".replace(",", "."),
                         detalle)
    if desvio > 0:
        # CAT-B2: desvío menor al 5 %. Es seguimiento, no control — se informa y no bloquea.
        # Dos decimales a propósito: con uno, un desvío de 4,98 % se imprimía «5.0 % … dentro del
        # margen del 5 %», que se lee como una contradicción y hace dudar del resultado correcto.
        return Veredicto("CAT-A1", CUMPLE,
                         f"${por_persona:,} por persona, {desvio:.2%} sobre el presupuesto: dentro "
                         f"del margen del {UMBRAL_PRESUPUESTO:.0%}.".replace(",", "."), detalle)
    return Veredicto("CAT-A1", CUMPLE,
                     f"${por_persona:,} por persona, dentro del presupuesto de "
                     f"${tope:,}.".replace(",", "."), detalle)


def evaluar_menu(recetas: list[str], req: Requerimiento) -> Veredicto:
    """CAT-M1 · la entrega cubre el menú solicitado, categoría por categoría."""
    if not req.menu_solicitado:
        return Veredicto("CAT-M1", NO_SE_PUEDE, f"{req.cliente} no declaró un menú.")
    entregadas = set()
    desconocidas = []
    for nombre in recetas:
        r = bd_recetas.ver_receta(nombre)
        if "categoria" in r:
            entregadas.add(r["categoria"])
        else:
            desconocidas.append(nombre)
    faltan = [c for c in req.menu_solicitado if c not in entregadas]
    detalle = {"solicitado": list(req.menu_solicitado), "cubierto": sorted(entregadas),
               "falta": faltan, "recetas_desconocidas": desconocidas}
    if desconocidas:
        return Veredicto("CAT-M1", NO_SE_PUEDE,
                         f"No tengo {len(desconocidas)} de las recetas de la entrega, así que no "
                         "puedo saber qué cubre.", detalle)
    if faltan:
        return Veredicto("CAT-M1", NO_CUMPLE,
                         f"Falta {', '.join(faltan)} del menú que pidió {req.cliente}.", detalle)
    return Veredicto("CAT-M1", CUMPLE,
                     f"Cubre las {len(req.menu_solicitado)} categorías del menú solicitado.", detalle)


def evaluar_receta(receta: str, req: Requerimiento) -> dict:
    """Objetivo: las reglas por-receta sobre una receta, para un cliente.
    Salida: dict — {receta, cliente, apta (bool), veredictos: [...]}.

    **`apta` es True sólo si ninguna regla bloquea**, y `no_se` bloquea igual que `no_cumple`: no se
    entrega lo que no se puede confirmar."""
    veredictos = [evaluar_alergenos(receta, req),
                  evaluar_celiacos(receta, req),
                  evaluar_presupuesto(receta, req)]
    return {
        "receta": receta,
        "cliente": req.cliente,
        "apta": not any(v.bloquea for v in veredictos),
        "veredictos": [dataclasses.asdict(v) for v in veredictos],
    }


def evaluar_entrega(recetas: list[str], req: Requerimiento) -> dict:
    """Objetivo: la entrega completa — cada receta más la cobertura del menú.
    Salida: dict — {cliente, evento, entregable (bool), menu, recetas: [...], motivos_de_bloqueo}."""
    por_receta = [evaluar_receta(n, req) for n in recetas]
    menu = evaluar_menu(recetas, req)
    bloqueos = [f"{r['receta']}: {v['motivo']}"
                for r in por_receta for v in r["veredictos"]
                if v["estado"] in (NO_CUMPLE, NO_SE_PUEDE)]
    if menu.bloquea:
        bloqueos.append(f"menú: {menu.motivo}")
    return {
        "cliente": req.cliente,
        "evento": req.evento,
        "fecha_evento": req.fecha_evento.isoformat(),
        "entregable": not bloqueos,
        "menu": dataclasses.asdict(menu),
        "recetas": por_receta,
        "motivos_de_bloqueo": bloqueos,
    }
