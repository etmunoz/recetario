# --8<-- encabezado-grupo
# Archivo: src/requerimientos/evaluacion.py
# Objetivo: Evaluar una receta o una entrega contra lo que pidió un cliente de catering.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 1215
# Última modificación: 20261201 1223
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
import datetime

from src.agente_cocinachilena import bd_recetas
from src.requerimientos.clientes import NO, NO_SE, SI, Requerimiento

CUMPLE, NO_CUMPLE, NO_SE_PUEDE = "cumple", "no_cumple", "no_se"

# Umbral de la regla CAT-A1, tal como la define el caso de negocio: «supera el presupuesto en un
# 5 % o más». Por debajo de eso es CAT-B2, que es seguimiento y no control.
UMBRAL_PRESUPUESTO = 0.05


@dataclasses.dataclass(frozen=True)
class Veredicto:
    """El resultado de una regla sobre una receta. `motivo` se escribe para que lo lea una persona.

    `bloqueante` distingue lo que el caso de negocio trata distinto: una regla **crítica o alta**
    retiene la receta; una **media** genera un ticket pero no impide entregar. CAT-A4 —precios
    desactualizados— es media: un precio viejo no hace que la comida dañe a nadie."""

    regla: str
    estado: str
    motivo: str
    detalle: dict = dataclasses.field(default_factory=dict)
    bloqueante: bool = True

    @property
    def bloquea(self) -> bool:
        """`no_se` **también** bloquea: no se entrega lo que no se puede confirmar."""
        return self.bloqueante and self.estado in (NO_CUMPLE, NO_SE_PUEDE)

    def como_dict(self) -> dict:
        """Objetivo: el veredicto como dict, **incluyendo `bloquea`**.
        Entradas: ninguna. Salida: dict con los campos del veredicto más `bloquea`.

        Existe porque `dataclasses.asdict()` serializa los campos y **descarta las propiedades**: el
        dict salía sin `bloquea`, y quien lo recibía no tenía más remedio que volver a deducirlo del
        estado — perdiendo `bloqueante` en el camino. Pasó: `evaluar_entrega` retenía una entrega por
        una regla que no bloquea (CAT-A4, precios sin revisar) mientras la misma receta salía `apta`
        por separado. **Derivar el dato de una función no es lo mismo que usar la función**: la única
        forma de que no se desincronice es que lo diga el veredicto."""
        return {**dataclasses.asdict(self), "bloquea": self.bloquea}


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


def evaluar_caducidad(receta: str, req: Requerimiento,
                      desde: "datetime.date | None" = None) -> Veredicto:
    """CAT-C5 · ningún insumo cuya vida útil no alcance la fecha del evento.

    **Vida útil 0 significa SIN DATO**, no «se vence hoy»: igual que con los alérgenos, el valor por
    omisión no puede convertirse en una afirmación. Un ingrediente sin dato deja la receta en
    `no_se`, no en `no_cumple`."""
    faltan_dias = req.dias_hasta_el_evento(desde)
    if faltan_dias < 0:
        return Veredicto("CAT-C5", NO_SE_PUEDE,
                         f"El evento fue el {req.fecha_evento}: ya pasó, no hay nada que proyectar.",
                         {"dias_hasta_el_evento": faltan_dias})
    r = bd_recetas.ver_receta(receta)
    if "ingredientes" not in r:
        return Veredicto("CAT-C5", NO_SE_PUEDE, f"No tengo la receta «{receta}».")

    por_nombre = {i["nombre"]: i for i in bd_recetas.listar_ingredientes()}
    no_alcanzan, sin_dato = [], []
    for item in r["ingredientes"]:
        fila = por_nombre.get(item["ingrediente"])
        if fila is None:
            sin_dato.append(item["ingrediente"])
            continue
        dias = int(fila.get("vida_util_dias") or 0)
        if dias == 0:
            sin_dato.append(item["ingrediente"])
        elif dias < faltan_dias:
            no_alcanzan.append({"ingrediente": item["ingrediente"], "vida_util_dias": dias,
                                "conservacion": fila.get("conservacion") or ""})
    detalle = {"dias_hasta_el_evento": faltan_dias, "no_alcanzan": no_alcanzan,
               "sin_dato": sorted(sin_dato)}
    if no_alcanzan:
        nombres = ", ".join(x["ingrediente"] for x in no_alcanzan[:4])
        return Veredicto("CAT-C5", NO_CUMPLE,
                         f"Faltan {faltan_dias} días para el evento y {len(no_alcanzan)} "
                         f"insumo(s) no llegan: {nombres}. Hay que comprarlos más cerca de la "
                         f"fecha, no ahora.", detalle)
    if sin_dato:
        return Veredicto("CAT-C5", NO_SE_PUEDE,
                         f"NO se puede confirmar que los insumos lleguen al {req.fecha_evento}: "
                         f"falta la vida útil de {len(sin_dato)} ingrediente(s).", detalle)
    return Veredicto("CAT-C5", CUMPLE,
                     f"Todos los insumos llegan a la fecha del evento ({faltan_dias} días).",
                     detalle)


def evaluar_vigencia_de_precios(receta: str, desde: "datetime.date | None" = None) -> Veredicto:
    """CAT-A4 · la valorización no usa precios desactualizados.

    **No bloquea** (es media en el caso de negocio): un precio viejo no hace que la comida dañe a
    nadie. Pero tampoco se puede presentar como vigente sin decirlo."""
    hoy = desde or datetime.date.today()
    r = bd_recetas.ver_receta(receta)
    if "ingredientes" not in r:
        return Veredicto("CAT-A4", NO_SE_PUEDE, f"No tengo la receta «{receta}».", bloqueante=False)

    por_nombre = {i["nombre"]: i for i in bd_recetas.listar_ingredientes()}
    viejos, sin_fecha = [], []
    for item in r["ingredientes"]:
        fila = por_nombre.get(item["ingrediente"], {})
        cuando = (fila.get("precio_actualizado_en") or "").strip()
        if not cuando:
            sin_fecha.append(item["ingrediente"])
            continue
        try:
            dias = (hoy - datetime.date.fromisoformat(cuando)).days
        except ValueError:
            sin_fecha.append(item["ingrediente"])
            continue
        if dias > bd_recetas.DIAS_PRECIO_VIGENTE:
            viejos.append({"ingrediente": item["ingrediente"], "dias": dias})
    detalle = {"vigencia_dias": bd_recetas.DIAS_PRECIO_VIGENTE, "precios_viejos": viejos,
               "sin_fecha": sorted(sin_fecha)}
    if sin_fecha:
        return Veredicto("CAT-A4", NO_SE_PUEDE,
                         f"{len(sin_fecha)} ingrediente(s) no tienen fecha de precio: la "
                         f"valorización es una estimación, no un precio vigente.",
                         detalle, bloqueante=False)
    if viejos:
        mas = max(x["dias"] for x in viejos)
        return Veredicto("CAT-A4", NO_CUMPLE,
                         f"{len(viejos)} precio(s) llevan más de "
                         f"{bd_recetas.DIAS_PRECIO_VIGENTE} días sin revisar (el más viejo, "
                         f"{mas}). La valorización puede estar desactualizada.",
                         detalle, bloqueante=False)
    return Veredicto("CAT-A4", CUMPLE,
                     f"Todos los precios se revisaron en los últimos "
                     f"{bd_recetas.DIAS_PRECIO_VIGENTE} días.", detalle, bloqueante=False)


def evaluar_diabeticos(receta: str, req: Requerimiento) -> Veredicto:
    """CAT-C3 · azúcares y carbohidratos cuando hay comensales diabéticos.

    **INFORMA Y NO JUZGA** (decisión D2 del PM, 2026-12-01). Reporta los gramos por receta y por
    persona y dice explícitamente que **no evalúa si están dentro de pauta**: fijar ese umbral es
    criterio clínico y el equipo no lo tiene.

    Por eso nunca devuelve `no_cumple` y **no bloquea**. Inventar un umbral sería peor que no
    tenerlo: una cifra con apariencia de criterio que nadie con competencia revisó."""
    diabeticos = req.comensales.con_restriccion.get("diabetico", 0)
    if not diabeticos:
        return Veredicto("CAT-C3", CUMPLE, "No hay comensales diabéticos declarados.",
                         bloqueante=False)

    r = bd_recetas.ver_receta(receta)
    if "ingredientes" not in r:
        return Veredicto("CAT-C3", NO_SE_PUEDE, f"No tengo la receta «{receta}».", bloqueante=False)

    por_nombre = {i["nombre"]: i for i in bd_recetas.listar_ingredientes()}
    carbos = azucares = 0.0
    sin_dato = []
    for item in r["ingredientes"]:
        fila = por_nombre.get(item["ingrediente"])
        if fila is None:
            sin_dato.append(item["ingrediente"])
            continue
        carbos += float(fila.get("carbohidratos_g") or 0) * float(item["cantidad"])
        azucares += float(fila.get("azucares_g") or 0) * float(item["cantidad"])
    porciones = max(1, int(r.get("porciones_base") or 1))
    detalle = {"carbohidratos_g_total": round(carbos, 1),
               "azucares_g_total": round(azucares, 1),
               "carbohidratos_g_por_persona": round(carbos / porciones, 1),
               "azucares_g_por_persona": round(azucares / porciones, 1),
               "porciones_base": porciones,
               "comensales_diabeticos": diabeticos,
               # La regla dice si tiene algo que informar; el agregador no lo adivina. CAT-C3 siempre
               # devuelve `cumple` —no juzga—, así que el estado no alcanza para distinguir «hay
               # gramos que reportar» de «no hay diabéticos y no hay nada que decir».
               "aviso": True,
               "sin_dato": sorted(sin_dato),
               "el_sistema_juzga_la_pauta": False}
    aviso = (f"Hay {diabeticos} comensal(es) diabético(s). Esta receta aporta "
             f"{detalle['carbohidratos_g_por_persona']} g de carbohidratos y "
             f"{detalle['azucares_g_por_persona']} g de azúcares por persona. "
             "El sistema NO evalúa si eso está dentro de pauta: esa decisión es de quien define la "
             "pauta clínica del comensal.")
    if sin_dato:
        return Veredicto("CAT-C3", NO_SE_PUEDE,
                         aviso + f" Además falta el dato de {len(sin_dato)} ingrediente(s), así que "
                         "la cifra está incompleta.", detalle, bloqueante=False)
    return Veredicto("CAT-C3", CUMPLE, aviso, detalle, bloqueante=False)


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


def evaluar_receta(receta: str, req: Requerimiento,
                   desde: datetime.date | None = None) -> dict:
    """Objetivo: las reglas por-receta sobre una receta, para un cliente.
    Salida: dict — {receta, cliente, apta (bool), veredictos: [...]}.

    `desde` es **la fecha en que se compran los insumos** —por omisión, hoy—. Es un dato de la
    decisión, no del reloj: la misma receta para el mismo evento es apta comprándola el día antes y
    no lo es comprándola con una semana, porque los mariscos no llegan.

    **`apta` es True sólo si ninguna regla bloquea**, y `no_se` bloquea igual que `no_cumple`: no se
    entrega lo que no se puede confirmar."""
    veredictos = [evaluar_alergenos(receta, req),
                  evaluar_celiacos(receta, req),
                  evaluar_caducidad(receta, req, desde),
                  evaluar_diabeticos(receta, req),
                  evaluar_presupuesto(receta, req),
                  evaluar_vigencia_de_precios(receta, desde)]
    return {
        "receta": receta,
        "cliente": req.cliente,
        "apta": not any(v.bloquea for v in veredictos),
        "veredictos": [v.como_dict() for v in veredictos],
    }


def evaluar_entrega(recetas: list[str], req: Requerimiento,
                    desde: datetime.date | None = None) -> dict:
    """Objetivo: la entrega completa — cada receta más la cobertura del menú.
    Salida: dict — {cliente, evento, entregable, menu, recetas, motivos_de_bloqueo, avisos}.

    **`entregable` es False sólo si alguna regla BLOQUEA.** Lo que informa y no juzga —CAT-A4,
    precios sin revisar; CAT-C3, azúcares— va en `avisos` y no retiene nada."""
    por_receta = [evaluar_receta(n, req, desde) for n in recetas]
    menu = evaluar_menu(recetas, req)
    # Se pregunta por `bloquea`, que ya combina el estado con `bloqueante`. Repetir acá la condición
    # —«estado in (NO_CUMPLE, NO_SE_PUEDE)»— fue el defecto: perdía `bloqueante` y retenía la entrega
    # por reglas que informan y no juzgan, CAT-A4 y CAT-C3.
    bloqueos = [f"{r['receta']}: {v['motivo']}"
                for r in por_receta for v in r["veredictos"] if v["bloquea"]]
    # Lo que no bloquea igual hay que decirlo, o el arreglo de arriba lo haría desaparecer del
    # resumen: un precio sin revisar y los gramos de azúcar no retienen la entrega, pero quien
    # cotiza los necesita. Van aparte, nombrados como lo que son.
    avisos = [f"{r['receta']}: {v['motivo']}"
              for r in por_receta for v in r["veredictos"]
              if not v["bloqueante"]
              and (v["estado"] != CUMPLE or v["detalle"].get("aviso"))]
    if menu.bloquea:
        bloqueos.append(f"menú: {menu.motivo}")
    return {
        "cliente": req.cliente,
        "evento": req.evento,
        "fecha_evento": req.fecha_evento.isoformat(),
        "entregable": not bloqueos,
        "menu": menu.como_dict(),
        "recetas": por_receta,
        "motivos_de_bloqueo": bloqueos,
        "avisos": avisos,
    }
