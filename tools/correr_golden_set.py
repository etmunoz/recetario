# --8<-- encabezado-grupo
# Archivo: tools/correr_golden_set.py
# Objetivo: Correr las consultas de referencia contra el modelo REAL y reportar cuáles fallaron.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1715
# Última modificación: 20261202 1715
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


def _cargar_env() -> None:
    env = RAIZ / ".env"
    if not env.exists():
        return
    for linea in env.read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.strip().startswith("#"):
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip())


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


def main() -> int:  # noqa: C901
    from src.evaluacion.golden import CASOS, evaluar, resumen  # noqa: PLC0415

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ejecutar", action="store_true",
                    help="Consulta de verdad. SIN esto no se gasta nada.")
    ap.add_argument("--caso", action="append", default=[], help="Correr sólo estos casos (repetible).")
    ap.add_argument("--url", default=os.environ.get("GOLDEN_URL", "http://127.0.0.1:8810"))
    ap.add_argument("--usuario", default="golden-set")
    ap.add_argument("--espera", type=int, default=180, help="Segundos por consulta.")
    args = ap.parse_args()
    _cargar_env()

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
    print(f"{r['pasaron']} de {r['casos']} pasaron.")
    if r["fallaron"]:
        print(f"Fallaron: {', '.join(r['ids_que_fallaron'])}")
        print("\nUn fallo acá es una regla del prompt que dejó de cumplirse, y el prompt NO tiene "
              "ninguna otra comprobación: no lo mira la suite ni el control de publicación.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
