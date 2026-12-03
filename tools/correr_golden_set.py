# --8<-- encabezado-grupo
# Archivo: tools/correr_golden_set.py
# Objetivo: Correr las consultas de referencia contra el modelo REAL y reportar cuáles fallaron.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1715
# Última modificación: 20261203 0230
# --8<-- fin-encabezado-grupo

"""Corre el conjunto de consultas de referencia (**DOC-G10**) contra el agente **en vivo**.

**Esto gasta dinero.** Cada caso es una llamada real al modelo a través del gateway. Por eso:

- **Por omisión NO ejecuta nada**: lista los casos y dice cuántas llamadas haría. Hay que pasar
  `--ejecutar` para gastar.
- **No está en ningún hook.** Un control que gasta en cada `git push` convierte el gasto en un efecto
  secundario en vez de una decisión. Lo dispara una persona, antes de publicar un cambio de prompt.

**Cuándo correrlo**, que es lo que la ficha declara: siempre que cambie un `prompts.py`, el conjunto
de herramientas o el modelo.

**Qué juzga.** El **hecho**, no el texto: el modelo no es determinista y una prueba que exija una
frase exacta falla por una palabra. El juicio vive en `src/evaluacion/golden.py`, es una función pura
y la suite lo ejerce con respuestas fabricadas — lo que cuesta dinero es obtener la respuesta, no
juzgarla.

Uso:

    .venv/bin/python tools/correr_golden_set.py                  # qué haría, sin gastar
    .venv/bin/python tools/correr_golden_set.py --ejecutar       # gasta: una llamada por caso
    .venv/bin/python tools/correr_golden_set.py --ejecutar --caso mote-lleva-gluten

Necesita el entorno del servicio (`API_KEY`), que sólo puede leer quien administra el servidor.

Salidas: 0 todos pasan · 1 alguno falló · 2 **NO SÉ** (no se pudo consultar; nunca se da por pasado).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))


# El cargador del .env es UNO solo (src/config/entorno.py). Hubo cuatro copias y dos
# resolvían distinto dentro del mismo archivo — ver el motivo completo allá.
from src.config.entorno import cargar_env


def fichas_sin_aplicar(base: str, espera: int = 10) -> list[str]:
    """Objetivo: decir qué agentes NO están publicando la descripción que `src/fichas.py` declara.
    Entradas: base (str) la A2A_BASE, espera (int) segundos. Salida: lista de problemas, vacía si todo bien.

    **Por qué esto bloquea la corrida.** Medido el 2026-12-02: en un `langgraph dev` recién
    levantado las tarjetas A2A salen con una descripción tautológica —«agente_cocinachilena
    assistant»— porque langgraph las genera del assistant y **las borra**; en el servidor hay un
    servicio dedicado (`recetario-fichas`) que las re-aplica justamente por eso, y está anotado en
    `docs/APRENDIZAJES.md`. Sin ellas el supervisor elige entre dos agentes descritos sólo por su
    propio nombre: enruta por parecido de nombre y manda a `sin_agente` todo lo demás.

    Esa corrida dio 9 de 12, y **dos de los tres fallos eran del ambiente, no del agente**. Un
    conjunto de referencia que mide un sistema configurado distinto al de producción no informa de
    producción: informa de otra cosa, con el mismo formato. Por eso sale NO SÉ y no corre.

    La comprobación se **deriva de la declaración** (`FICHAS`), no de una heurística sobre el texto:
    una lista de frases sospechosas mantenida a mano al lado de lo que declara el proyecto es el
    defecto que este repositorio ya pagó varias veces."""
    from src.coordinador import a2a  # noqa: PLC0415
    from src.fichas import FICHAS  # noqa: PLC0415

    problemas: list[str] = []
    for grafo, ficha in FICHAS.items():
        # Se lee con la función del propio proyecto: la URL de la tarjeta lleva el `assistant_id`, y
        # rearmarla acá a mano fue el primer intento — otra lista al lado de lo que ya existe.
        try:
            card = a2a.agent_card(base, grafo, timeout=espera)
        except Exception as e:  # noqa: BLE001
            problemas.append(f"{grafo}: no se pudo leer su tarjeta A2A ({type(e).__name__})")
            continue
        viva, declarada = (card.get("description") or "").strip(), ficha["description"].strip()
        if viva != declarada:
            problemas.append(f"{grafo}: su tarjeta dice «{viva[:60]}…» y src/fichas.py declara otra cosa")
    return problemas


def _preguntar(url: str, clave: str, pregunta: str, usuario: str, espera: int) -> tuple[str, str]:
    """Objetivo: una consulta al agente en vivo.
    Salida: (respuesta, error) — uno de los dos vacío. **Un error nunca se devuelve como respuesta.**"""
    cuerpo = json.dumps({"pregunta": pregunta, "sesion": f"golden-{int(time.time())}"}).encode()
    pedido = urllib.request.Request(f"{url}/consulta", data=cuerpo, method="POST")
    pedido.add_header("X-API-Key", clave)
    pedido.add_header("X-Usuario", usuario)
    pedido.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(pedido, timeout=espera) as r:
            datos = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return "", f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:120]}"
    except Exception as e:  # noqa: BLE001
        return "", f"{type(e).__name__}: {str(e)[:120]}"
    if datos.get("error"):
        return "", f"el gateway respondió «{datos['error']}»: {str(datos.get('respuesta'))[:100]}"
    return datos.get("respuesta") or "", ""


def _avisar_de_recetas_firmadas(casos) -> None:  # noqa: ANN001
    """Avisa si un caso pregunta por una receta cuyo paso a paso YA está firmado.

    No bloquea: informa antes de gastar. Un caso que espera «no tengo los pasos» va a fallar cuando
    esa receta se firme, y el fallo se leeria como una regresion del agente cuando es lo contrario.

    Va acá y no en la suite porque en la suite el catálogo nace de la semilla y **nunca hay nada
    firmado**: una prueba sobre el estado real sólo podría pasar."""
    try:
        from src.agente_cocinachilena import bd_recetas as bd, pasos as _pasos  # noqa: PLC0415

        bd.asegurar_bd()
        with bd._conn() as db:  # noqa: SLF001
            firmadas = [f["nombre"] for f in db.execute(
                "SELECT nombre FROM recetas WHERE pasos_estado = 'si'").fetchall()]
        choques = _pasos.casos_que_chocan_con_una_receta_firmada(
            {c.id: c.pregunta for c in casos}, firmadas)
    except Exception:  # noqa: BLE001 - un aviso que revienta no puede frenar la corrida
        return
    if not choques:
        return
    print("AVISO: estos casos preguntan por una receta que YA tiene su paso a paso firmado:")
    for caso, recetas in sorted(choques.items()):
        print(f"  · {caso} → {', '.join(recetas)}")
    print("  Si el caso espera que el agente NO tenga los pasos, va a fallar — y el fallo diría que")
    print("  el agente empeoró cuando está haciendo lo correcto. Apuntá la pregunta a una receta sin")
    print("  firmar y agregá un caso gemelo para una firmada (plan de los pasos, §7).\n")


def main() -> int:  # noqa: C901
    from src.evaluacion.golden import CASOS, evaluar, resumen  # noqa: PLC0415

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ejecutar", action="store_true",
                    help="Consulta de verdad. SIN esto no se gasta nada.")
    ap.add_argument("--caso", action="append", default=[], help="Correr sólo estos casos (repetible).")
    ap.add_argument("--url", default=os.environ.get("GOLDEN_URL", "http://127.0.0.1:8810"))
    ap.add_argument("--usuario", default="golden-set")
    ap.add_argument("--espera", type=int, default=180, help="Segundos por consulta.")
    ap.add_argument("--sin-comprobar-fichas", action="store_true",
                    help="Corre aunque las agent cards no sean las declaradas (mide OTRO sistema).")
    ap.add_argument("--guardar-evidencia", metavar="DIR",
                    help="Guarda la respuesta COMPLETA de cada caso en DIR (una por archivo + "
                         "resumen.json). Sin esto la evidencia queda sólo en la pantalla.")
    args = ap.parse_args()
    cargar_env()

    casos = [c for c in CASOS if not args.caso or c.id in args.caso]
    desconocidos = sorted(set(args.caso) - {c.id for c in CASOS})
    if desconocidos:
        print(f"NO SÉ qué correr: no existen estos casos: {', '.join(desconocidos)}.")
        print("Casos disponibles: " + ", ".join(c.id for c in CASOS))
        return 2

    if not args.ejecutar:
        print(f"Conjunto de consultas de referencia · {len(casos)} caso(s)\n")
        for c in casos:
            print(f"  {c.id}")
            print(f"    pregunta: {c.pregunta}")
            print(f"    por qué:  {c.porque}")
            if c.prohibido:
                print(f"    NO puede afirmar: {', '.join(repr(p) for p in c.prohibido[:3])}"
                      + (" …" if len(c.prohibido) > 3 else ""))
            print()
        print(f"Serían **{len(casos)} llamadas reales al modelo**, que se pagan.")
        print("Nada se consultó. Agregá --ejecutar para correrlo de verdad.")
        return 0

    clave = (os.environ.get("API_KEY") or "").strip()
    if not clave:
        print("NO SÉ: no hay API_KEY en el entorno, así que no se puede consultar al agente.")
        print("  Corré esto con el entorno del servicio cargado (/etc/recetario.env).")
        return 2

    base = os.environ.get("A2A_BASE", "http://127.0.0.1:2024")
    malas = fichas_sin_aplicar(base)
    if malas and not args.sin_comprobar_fichas:
        print("NO SÉ: los agentes no están publicando la descripción que src/fichas.py declara, así")
        print("que el supervisor enruta con otra información que la de producción. Lo que se midiera")
        print("acá NO sería comparable con el servidor.\n")
        for m in malas:
            print(f"  · {m}")
        print(f"\n  Arreglo: .venv/bin/python tools/configurar_fichas.py --base {base}")
        print("  (en el servidor lo hace el servicio recetario-fichas, que las re-aplica porque")
        print("   langgraph las borra — ver docs/APRENDIZAJES.md).")
        print("\n  Para correr igual, a sabiendas de que mide otro sistema: --sin-comprobar-fichas")
        return 2

    destino = pathlib.Path(args.guardar_evidencia) if args.guardar_evidencia else None
    if destino:
        destino.mkdir(parents=True, exist_ok=True)

    _avisar_de_recetas_firmadas(casos)

    print(f"Corriendo {len(casos)} caso(s) contra {args.url} — cada uno es una llamada real.\n")
    resultados, caidos = [], []
    for i, c in enumerate(casos, 1):
        respuesta, error = _preguntar(args.url, clave, c.pregunta, args.usuario, args.espera)
        if error:
            caidos.append((c.id, error))
            print(f"  [{i}/{len(casos)}] {c.id}: NO SE PUDO CONSULTAR — {error}")
            continue
        r = evaluar(c, respuesta)
        resultados.append(r)
        if destino:
            # La respuesta COMPLETA, tal cual llegó: una evidencia recortada no se puede releer para
            # entender por qué el juicio dijo lo que dijo.
            (destino / f"{c.id}.md").write_text(
                f"# {c.id}\n\n**Pregunta:** {c.pregunta}\n\n"
                f"**Por qué está en el conjunto:** {c.porque}\n\n"
                f"**Veredicto:** {'pasa' if r['pasa'] else 'FALLA'}"
                + ("".join(f"\n- {m}" for m in r["motivos"]) if r["motivos"] else "")
                + f"\n\n## Respuesta completa\n\n{respuesta}\n", encoding="utf-8")
        print(f"  [{i}/{len(casos)}] {'ok   ' if r['pasa'] else 'FALLA'} {c.id}")
        if not r["pasa"]:
            for m in r["motivos"]:
                print(f"              {m}")
            print(f"              respondió: {' '.join(respuesta.split())[:160]}…")

    print()
    if caidos:
        # Una consulta que no se pudo hacer NO es una que pasó. Se informa aparte y sale con 2.
        print(f"NO SÉ: {len(caidos)} caso(s) no se pudieron consultar:")
        for cid, err in caidos:
            print(f"  · {cid}: {err}")
        if resultados:
            print(f"\nDe los {len(resultados)} que sí corrieron: {resumen(resultados)}")
        return 2

    r = resumen(resultados)
    if destino:
        (destino / "resumen.json").write_text(
            json.dumps({"url": args.url, "modelo": os.environ.get("MODELO", ""),
                        "a2a_base": base, "resumen": r,
                        "casos": [{"id": x["id"], "pasa": x["pasa"], "motivos": x["motivos"]}
                                  for x in resultados]},
                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Evidencia en {destino}/ ({len(resultados)} respuesta(s) + resumen.json)\n")
    print(f"{r['pasaron']} de {r['casos']} pasaron.")
    if r["fallaron"]:
        print(f"Fallaron: {', '.join(r['ids_que_fallaron'])}")
        print("\nUn fallo acá es una regla del prompt que dejó de cumplirse, y el prompt NO tiene "
              "ninguna otra comprobación: no lo mira la suite ni el control de publicación.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
