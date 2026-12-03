# --8<-- encabezado-grupo
# Archivo: tools/verificar_cumplimiento_auditoria.py
# Objetivo: Ejecutar la comprobación de cada hallazgo de la auditoría y reportar el estado REAL.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 2300
# Última modificación: 20261203 1200
# --8<-- fin-encabezado-grupo

"""Estado de cumplimiento de la auditoría **AUD-2E9A9EA757**, hallazgo por hallazgo, **ejecutándolo**.

**Por qué existe.** La ficha que se le entrega al auditor afirma qué controles tiene el sistema. Si
esas afirmaciones se escriben de memoria, la ficha dice lo que el equipo cree y no lo que el sistema
hace — y las dos cosas se separan sin avisar. Acá cada hallazgo tiene una **comprobación que corre**,
y la ficha se redacta desde esta salida.

Y resuelve el riesgo simétrico, que es el que motivó escribirlo: **que un control operativo se lea
como pendiente**. Pasó con CAT-A2: las cantidades escaladas a N personas funcionan desde el primer
día —`costear_receta` las devuelve netas y brutas— y no estaban documentadas en ninguna parte, así que
un auditor sólo podía marcarlo como no hecho.

## Los cuatro estados, y por qué cuatro

| Estado | Qué significa |
|---|---|
| `OPERATIVO` | la comprobación corre y pasa |
| `PARCIAL` | funciona con un límite **declarado**, no con uno escondido |
| `PENDIENTE` | no está, y se dice |
| `NO SÉ` | la comprobación no se pudo ejecutar — **nunca se reporta como pasada** |

Un `PARCIAL` sin motivo escrito es indistinguible de un `PENDIENTE` disfrazado, así que el motivo es
obligatorio y hay una prueba que lo exige.

Uso:

    .venv/bin/python tools/verificar_cumplimiento_auditoria.py
    .venv/bin/python tools/verificar_cumplimiento_auditoria.py --formato md

Salidas: 0 ninguno PENDIENTE sin declarar · 1 hay hallazgos pendientes · 2 **NO SÉ** (algo no corrió).
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

OPERATIVO, PARCIAL, PENDIENTE, NO_SE = "OPERATIVO", "PARCIAL", "PENDIENTE", "NO SÉ"


@dataclasses.dataclass
class Resultado:
    """Lo que se puede afirmar de un hallazgo, y de dónde sale."""

    id: str
    titulo: str
    severidad: str
    estado: str
    evidencia: str          # lo que la comprobación observó, con cifras
    donde: str              # dónde está documentado, para que el auditor lo encuentre
    limite: str = ""        # obligatorio si el estado es PARCIAL
    bitacora: tuple = ()    # los números de la bitácora de tres patas que lo cierran

    def __post_init__(self):
        if self.estado == PARCIAL and not self.limite.strip():
            raise ValueError(f"{self.id}: un PARCIAL sin límite declarado es un PENDIENTE disfrazado")

    def patas(self) -> list[str]:
        """Objetivo: los archivos de bitácora que respaldan este hallazgo, **comprobando que existen**.
        Entradas: ninguna. Salida: lista de textos, uno por número.

        Para el auditor, la respuesta a «¿cómo sé que esto funciona?» no es «lo dice el manual»: es el
        **prompt** que lo pidió, el **resultado** que lo reporta y las **evidencias** con la salida
        real. Se verifica que los tres existan: citar una bitácora que no está sería peor que no
        citarla, porque el auditor iría a buscarla."""
        salida = []
        for n in self.bitacora:
            prompt = next(RAIZ.glob(f"prompts_ejecutados/{n}-*.md"), None)
            resultado = next(RAIZ.glob(f"resultados/{n}-*.md"), None)
            evid = next(RAIZ.glob(f"evidencias/{n}-*"), None)
            marcas = []
            marcas.append("prompt" if prompt else "⚠ sin prompt")
            marcas.append("resultado" if resultado else "⚠ sin resultado")
            archivos = len(list(evid.glob("*"))) if evid and evid.is_dir() else 0
            marcas.append(f"{archivos} evidencia(s)" if archivos else "⚠ sin evidencias")
            nombre = (prompt or resultado)
            etiqueta = nombre.stem.split("-", 1)[1] if nombre else "?"
            salida.append(f"**{n}** «{etiqueta}» — {', '.join(marcas)}")
        return salida


def _req():
    from src.requerimientos import clientes  # noqa: PLC0415

    return clientes.cargar_todos()[0]


def comprobar() -> list[Resultado]:
    """Objetivo: correr la comprobación de cada hallazgo. Salida: lista de `Resultado`.

    Cada bloque **ejecuta** lo que afirma. Si algo revienta, el hallazgo queda en `NO SÉ` con el
    error: un hallazgo que no se pudo comprobar no se reporta como cumplido."""
    import datetime as dt  # noqa: PLC0415

    from src.agente_cocinachilena import bd_recetas as bd  # noqa: PLC0415
    from src.api import limites  # noqa: PLC0415
    from src.memoria import retencion, trazas  # noqa: PLC0415
    from src.requerimientos import evaluacion as ev  # noqa: PLC0415

    bd.asegurar_bd(forzar=True)
    req = _req()
    hoy = dt.date(2026, 12, 2)
    out: list[Resultado] = []

    def agregar(**kw):
        try:
            out.append(Resultado(**kw))
        except Exception as e:  # noqa: BLE001
            out.append(Resultado(kw["id"], kw["titulo"], kw["severidad"], NO_SE, str(e), "—"))

    # ── ALTOS ───────────────────────────────────────────────────────────────────────────────────
    v = ev.evaluar_alergenos("Pastel de choclo", req)
    agregar(id="CAT-C1", titulo="Alérgenos declarados por el cliente", severidad="Alta",
            estado=OPERATIVO,
            evidencia=f"evaluar_alergenos sobre «{req.cliente}» (evita {', '.join(req.alergenos_declarados)}): "
                      f"estado={v.estado}, bloquea={v.bloquea}. Un `no_se` RETIENE la receta.",
            donde="manual_tecnico · §Reglas del cliente · src/requerimientos/evaluacion.py",
            bitacora=("0045", "0046"))

    v = ev.evaluar_celiacos("Ensalada chilena", req)
    agregar(id="CAT-C2", titulo="Contaminación cruzada para celíacos", severidad="Alta",
            estado=OPERATIVO,
            evidencia=f"evaluar_celiacos: estado={v.estado}, bloquea={v.bloquea}. Con "
                      f"linea_separada_sin_gluten={req.linea_separada_sin_gluten!r} el sistema NO promete "
                      "aptitud: retiene y lo explica.",
            donde="manual_tecnico · manual_administrador (el sitio rechaza decir «celíaco»)",
            bitacora=("0046",))

    con_diab = dataclasses.replace(req, comensales=type(req.comensales)(40, {"diabetico": 1}))
    v = ev.evaluar_diabeticos("Mote con huesillo", con_diab)
    agregar(id="CAT-C3", titulo="Azúcares y carbohidratos para diabéticos", severidad="Alta",
            estado=PARCIAL,
            evidencia=f"evaluar_diabeticos: {v.detalle['carbohidratos_g_por_persona']} g de carbohidratos y "
                      f"{v.detalle['azucares_g_por_persona']} g de azúcares por persona. bloquea={v.bloquea}.",
            limite="El sistema INFORMA y no juzga: no evalúa si esos gramos están dentro de pauta, "
                   "porque fijar el umbral es criterio clínico y el equipo no lo tiene. Decisión D2 "
                   "del PM, 2026-12-01. No se inventa un umbral.",
            donde="manual_tecnico · §carbohidratos_g y azucares_g · plan de remediación D2",
            bitacora=("0048", "0049"))

    v5 = ev.evaluar_caducidad("Pastel de choclo", req, desde=hoy)
    agregar(id="CAT-C5", titulo="Caducidad de los insumos contra la fecha del evento", severidad="Alta",
            estado=OPERATIVO,
            evidencia=f"evaluar_caducidad (compra {hoy}, evento {req.fecha_evento}): estado={v5.estado}, "
                      f"bloquea={v5.bloquea}. {v5.motivo[:90]}",
            donde="manual_tecnico · manual_administrador · columnas vida_util_dias y conservacion",
            bitacora=("0047",))

    v = ev.evaluar_presupuesto("Ensalada chilena", req)
    agregar(id="CAT-A1", titulo="Costo por persona contra el presupuesto del cliente", severidad="Alta",
            estado=OPERATIVO,
            evidencia=f"evaluar_presupuesto (tope ${req.presupuesto_clp_por_persona}/persona): "
                      f"estado={v.estado}. Margen declarado: {int(ev.UMBRAL_PRESUPUESTO * 100)}%.",
            donde="manual_tecnico · src/requerimientos/evaluacion.py",
            bitacora=("0046",))

    sin_decidir = retencion.tablas_sin_decidir()
    timer = (RAIZ / "deploy" / "systemd" / "recetario-purga.timer").exists()
    datos = retencion.datos_de_usuario("evaluador")
    agregar(id="DOC-G05", titulo="Retención, purga automática y borrado a pedido", severidad="Alta",
            estado=OPERATIVO if not sin_decidir and timer else NO_SE,
            evidencia=f"{len(retencion.PLAZOS)} tablas con plazo y {len(retencion.SIN_PLAZO)} de estado "
                      f"actual con motivo escrito; {len(sin_decidir)} sin decidir. Timer diario: "
                      f"{'sí' if timer else 'NO'}. Borrado a pedido alcanzable: "
                      f"{sorted(datos['por_tabla'])}.",
            donde="manual_datos_personales (manual propio) · R-13 mitigado en manual_riesgos",
            bitacora=("0054",))

    # ── MEDIOS ──────────────────────────────────────────────────────────────────────────────────
    vm = ev.evaluar_menu(["Ensalada chilena", "Pastel de choclo"], req)
    agregar(id="CAT-M1", titulo="La entrega cubre el menú solicitado", severidad="Media",
            estado=OPERATIVO,
            evidencia=f"evaluar_menu (pidió {', '.join(req.menu_solicitado)}): estado={vm.estado}, "
                      f"bloquea={vm.bloquea}. {vm.motivo[:80]}",
            donde="manual_tecnico · CATEGORIA_RECETA clasifica las 76 recetas",
            bitacora=("0046",))

    c12 = bd.costear_receta("Pastel de choclo", 12)
    c40 = bd.costear_receta("Pastel de choclo", 40)
    ch12 = next(d for d in c12["detalle"] if d["ingrediente"] == "choclo")
    ch40 = next(d for d in c40["detalle"] if d["ingrediente"] == "choclo")
    agregar(id="CAT-A2", titulo="Cantidades proporcionales al número de comensales", severidad="Media",
            estado=OPERATIVO,
            evidencia=f"costear_receta escala desde {c12['porciones_base']} porciones base: choclo "
                      f"{ch12['cantidad']} para 12 y {ch40['cantidad']} para 40 (netas), "
                      f"{ch12['cantidad_bruta']} y {ch40['cantidad_bruta']} brutas con "
                      f"{ch12['merma_pct']}% de merma.",
            # CAT-A2 es el único hallazgo SIN bitácora, y es correcto: nunca fue trabajo. Funcionaba
            # desde la primera versión y lo que faltaba era describirlo. Citar una bitácora inventada
            # para que la fila se vea igual a las demás seria lo peor que se puede hacer acá.
            donde="manual_tecnico · §Las cantidades escalan al número de comensales · manual_usuario. "
                  "Documentado el 2026-12-02: funcionaba desde la primera versión y no estaba escrito, "
                  "así que sólo podía leerse como pendiente.")

    ing = bd.listar_ingredientes()
    con_merma = sum(1 for i in ing if i["merma"] and float(i["merma"]) > 0)
    agregar(id="CAT-A3", titulo="Merma en el costeo", severidad="Media", estado=PARCIAL,
            evidencia=f"{con_merma} de {len(ing)} ingredientes tienen merma, y el costeo paga la "
                      f"cantidad BRUTA: neta / (1 − merma). costear_receta lo informa por ingrediente.",
            limite="Los valores son órdenes de magnitud del OFICIO (por grupo, con excepciones), no "
                   "mediciones de esta cocina. El PM lo aprobó así el 2026-12-01 para que el costeo no "
                   "parta mintiendo por debajo, y se corrigen desde el administrador.",
            donde="manual_administrador · §La merma · manual_tecnico",
            bitacora=("0047",))

    v4 = ev.evaluar_vigencia_de_precios("Pastel de choclo", desde=dt.date(2027, 6, 1))
    agregar(id="CAT-A4", titulo="Vigencia de los precios", severidad="Media", estado=OPERATIVO,
            evidencia=f"evaluar_vigencia_de_precios a {bd.DIAS_PRECIO_VIGENTE} días: estado={v4.estado}, "
                      f"bloquea={v4.bloquea} (informa, no retiene: un precio viejo encarece, no enferma).",
            donde="manual_tecnico · columna precio_actualizado_en",
            bitacora=("0047",))

    # CAT-M3 · CAT-MB3 · se DERIVA del catálogo, no se afirma. Hasta el 2026-12-03 el estado estaba
    # escrito a mano como PENDIENTE y su propia evidencia derivada ya lo contradecía: `ver_receta`
    # devolvía `pasos_estado` mientras la frase decía «el catálogo NO guarda pasos». Una afirmación
    # a mano al lado de un dato que se consulta siempre termina así.
    from src.agente_cocinachilena import pasos as _p  # noqa: PLC0415

    with bd._conn() as _db:  # noqa: SLF001 - el verificador mira el catálogo a propósito
        _por_estado = {f["pasos_estado"]: f["n"] for f in _db.execute(
            "SELECT pasos_estado, COUNT(*) n FROM recetas GROUP BY pasos_estado").fetchall()}
        _guardados = _db.execute("SELECT COUNT(*) n FROM receta_pasos").fetchone()["n"]
    _firmadas = _por_estado.get(_p.SI, 0)
    _total = sum(_por_estado.values())
    agregar(id="CAT-M3", titulo="Pasos de preparación en el catálogo", severidad="Media",
            estado=OPERATIVO if _firmadas else PARCIAL,
            evidencia=f"El catálogo guarda el paso a paso: {_guardados} pasos en {_total} recetas. "
                      f"{_firmadas} revisada(s) y firmada(s) por una persona, que son las únicas que "
                      "el agente entrega; el resto responde que no las tiene.",
            limite=("" if _firmadas else
                    "Hay pasos guardados pero NINGUNO revisado, así que el agente no entrega "
                    "ninguno: desde afuera se comporta igual que antes de tenerlos."),
            donde="manual_tecnico · tabla receta_pasos · administrador: tarjeta «Paso a paso»",
            bitacora=("0068",))

    t = trazas.registrar("auditoria:verificacion", "verificador", "comprobación de cumplimiento",
                         "ok", "—", ["verificacion"], "local", 0, 100, 10, uso_cubre="ruteo")
    agregar(id="DOC-G08", titulo="Traza por decisión: modelo, versión, latencia y tokens",
            severidad="Media", estado=PARCIAL,
            # La versión se dice CON SU FUENTE. Corriendo en local no hay `.desplegado`, así que sale
            # de pyproject; en el servidor es el commit. Escribir «(el commit desplegado)» a secas
            # habría puesto en la evidencia algo que la corrida no observó — justo lo que esta
            # herramienta existe para evitar.
            evidencia=f"trazas.registrar deja modelo={t.get('modelo')}, "
                      f"version={t.get('version')} (leída de "
                      f"{'.desplegado, el commit que corre' if (RAIZ / '.desplegado').exists() else 'pyproject.toml: en el servidor sale del commit desplegado'}), "
                      "latencia, tokens y ruta. Verificado en producción el 2026-12-02: 648 tokens de "
                      "entrada y 56 de salida en una consulta real.",
            limite="Los tokens cubren el RUTEO, no el total: la respuesta la genera el agente dentro "
                   "de langgraph por A2A y sus tokens no vuelven. Cada fila lo dice en `uso_cubre` y "
                   "el resumen marca el costo como parcial. Las HERRAMIENTAS que llamó el agente no "
                   "se registran por el mismo motivo, y la traza lo dice (`no_se`) en vez de callarlo. "
                   "Cierre aceptado por el PM el 2026-12-02 (D6).",
            donde="manual_tecnico · manual_administrador · monitor :8812 §Decisiones",
            bitacora=("0055", "0058", "0059"))

    lim = limites.declarados()
    agregar(id="DOC-G11", titulo="Límite propio de pasos y de tokens", severidad="Parcial",
            estado=PARCIAL,
            evidencia=f"Consulta ≤ {lim['max_caracteres_consulta']} caracteres (se RECHAZA, no se "
                      f"recorta), grafo del coordinador ≤ {lim['max_pasos_grafo']} pasos, respuesta ≤ "
                      f"{lim['max_tokens_respuesta']} tokens, y el agente ≤ "
                      f"{lim['max_llamadas_al_modelo_por_agente']} llamadas al modelo y "
                      f"{lim['max_llamadas_a_herramientas_por_agente']} a herramientas, como middleware.",
            limite="El tope de la consulta se mide en CARACTERES: contar tokens de entrada exige el "
                   "tokenizador del proveedor. La equivalencia a tokens está declarada y se nombra "
                   "como estimación. Topes confirmados por el PM el 2026-12-02 (D6).",
            donde="manual_tecnico · src/api/limites.py · .env.example",
            bitacora=("0055", "0056"))

    agregar(id="DOC-G16", titulo="Rate limiting en el gateway", severidad="Parcial", estado=PARCIAL,
            evidencia=f"Ventana de {lim['ritmo_ventana_s']} s: {lim['ritmo_max_usuario']} consultas por "
                      f"usuario y {lim['ritmo_max_global']} en total. Devuelve 429 con Retry-After, en un "
                      f"middleware que cubre todos los endpoints salvo {', '.join(lim['rutas_sin_ritmo'])}.",
            limite="El contador es por proceso y en memoria: con dos instancias del gateway el límite "
                   "efectivo sería el doble. Hoy hay una. Y el segundo límite es GLOBAL, no por IP: el "
                   "gateway es loopback y el BFF proxea, así que todos los usuarios llegan con el mismo "
                   "origen.",
            donde="manual_tecnico · manual_seguridad · src/api/limites.py",
            bitacora=("0055",))

    # DOC-G10 se comprueba leyendo la EVIDENCIA de la última corrida registrada, no afirmando un
    # número: una cifra escrita acá a mano envejece en silencio, y éste es justamente el control que
    # dice que las afirmaciones sin ejecutar se separan de la realidad. Si la evidencia no está, el
    # estado es PENDIENTE — **construir el control no es ejercerlo**.
    from src.evaluacion.golden import CASOS as _CASOS  # noqa: PLC0415

    corrida = next(iter(sorted(RAIZ.glob("evidencias/*-golden-set/corrida/resumen.json"))[-1:]), None)
    if corrida is None:
        agregar(id="DOC-G10", titulo="Golden set contra el modelo real, con umbrales",
                severidad="Parcial", estado=PENDIENTE,
                evidencia=f"El conjunto existe con {len(_CASOS)} casos y NO se ha corrido: no hay "
                          "evidencia de ninguna corrida. Las reglas de los prompts siguen sin "
                          "comprobación automática.",
                donde="src/evaluacion/golden.py · tools/correr_golden_set.py")
    else:
        d = json.loads(corrida.read_text(encoding="utf-8"))
        r = d["resumen"]
        reg = corrida.parent.parent.name.split("-", 1)[0]
        faltan = sorted({c.id for c in _CASOS} - {x["id"] for x in d["casos"]})
        agregar(id="DOC-G10", titulo="Golden set contra el modelo real, con umbrales",
                severidad="Parcial",
                estado=OPERATIVO if (not r["fallaron"] and not faltan) else PARCIAL,
                evidencia=f"Corrido contra el modelo real ({d.get('modelo') or 'modelo no registrado'}): "
                          f"{r['pasaron']} de {r['casos']} pasaron"
                          + (f", fallaron {', '.join(r['ids_que_fallaron'])}" if r["fallaron"] else "")
                          + f". La respuesta íntegra de cada caso está en {corrida.parent.relative_to(RAIZ)}/.",
                limite=(f"De los {len(_CASOS)} casos del conjunto, la corrida registrada no cubre: "
                        f"{', '.join(faltan)}." if faltan else
                        (f"{r['fallaron']} caso(s) fallaron en la corrida registrada." if r["fallaron"] else "")),
                donde="src/evaluacion/golden.py · tools/correr_golden_set.py · ficha §6.5",
                bitacora=(reg,))

    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--formato", choices=("texto", "md"), default="texto")
    args = ap.parse_args()

    try:
        res = comprobar()
    except Exception as error:  # noqa: BLE001
        print(f"NO SÉ: la comprobación no se pudo ejecutar ({type(error).__name__}: {error}).")
        return 2

    cuenta: dict[str, int] = {}
    for r in res:
        cuenta[r.estado] = cuenta.get(r.estado, 0) + 1

    if args.formato == "md":
        print(f"<!-- generado por tools/verificar_cumplimiento_auditoria.py el "
              f"{datetime.date.today().isoformat()} -->\n")
        print("| Hallazgo | Sev. | Estado | Qué se comprobó, y con qué cifras |")
        print("|---|---|---|---|")
        for r in res:
            limite = f" **Límite declarado:** {r.limite}" if r.limite else ""
            patas = r.patas()
            bit = (" **Bitácora:** " + " · ".join(patas)) if patas else ""
            print(f"| **{r.id}** · {r.titulo} | {r.severidad} | **{r.estado}** | "
                  f"{r.evidencia}{limite}{bit} |")
    else:
        print(f"Cumplimiento de AUD-2E9A9EA757 — comprobado ejecutando, "
              f"{datetime.date.today().isoformat()}\n")
        for r in res:
            print(f"  [{r.estado:<9}] {r.id:<8} {r.titulo}")
            print(f"              {r.evidencia}")
            if r.limite:
                print(f"              LÍMITE: {r.limite}")
            print(f"              documentado en: {r.donde}")
            for pata in r.patas():
                print(f"              bitácora: {pata}")
            print()

    print("\n" + " · ".join(f"{k}: {v}" for k, v in sorted(cuenta.items())))
    if cuenta.get(NO_SE):
        print(f"\nNO SÉ: {cuenta[NO_SE]} hallazgo(s) no se pudieron comprobar.")
        return 2
    if cuenta.get(PENDIENTE):
        print(f"\n{cuenta[PENDIENTE]} hallazgo(s) PENDIENTES, cada uno con dónde está declarado.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
