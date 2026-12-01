# --8<-- encabezado-grupo
# Archivo: tools/ver_pii_guardada.py
# Objetivo: Comprobar en la base real que los datos personales quedaron enmascarados al guardarse.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 0115
# Última modificación: 20261201 2211
# --8<-- fin-encabezado-grupo

"""Comprueba, **sobre la base real**, que `conversaciones` no guarda datos personales en claro.

Existe porque la verificación de DOC-G05/G08 no se puede hacer mirando el chat: la burbuja del
navegador muestra lo que la persona tecleó —vive en su `sessionStorage`—, no lo que el gateway
guardó. Y tampoco alcanza con que el agente *parezca* no haber visto el dato: eso es inferencia.

**Sólo lee.** No escribe, no borra, no modifica nada.

Uso (en el servidor, con el entorno cargado):

    .venv/bin/python tools/ver_pii_guardada.py              # últimos 10 mensajes
    .venv/bin/python tools/ver_pii_guardada.py --cuantos 30
    .venv/bin/python tools/ver_pii_guardada.py --usuario ezequiel
"""
from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

def _marcas() -> tuple[str, ...]:
    """Objetivo: las marcas que deja el enmascarado, **derivadas del guardrail**.
    Entradas: ninguna. Salida: tuple[str] — p. ej. ('[TARJETA]', '[RUT]', …).

    No se escriben a mano: si allá se agrega un tipo de dato, acá aparece solo. Una lista paralela
    daría verde sobre un dato que el guardrail enmascara y esta herramienta no sabe buscar."""
    from src.coordinador import guardrails  # noqa: PLC0415

    return tuple(marca for _, _, marca in guardrails._PII)  # noqa: SLF001


def _en_claro(texto: str) -> list[str]:
    """Objetivo: los tipos de dato personal que quedaron SIN enmascarar en un texto.
    Entradas: texto (str). Salida: list[str] — los tipos que el guardrail todavía enmascararía.

    **Se le PREGUNTA al guardrail, no se lo imita.** El texto guardado ya pasó por el enmascarado;
    si volver a pasarlo todavía cambia algo, eso es una fuga de verdad.

    La primera versión recorría los PATRONES del guardrail —buena intuición, pero insuficiente—. La
    exención del buzón propio no vive en los patrones sino dentro de `enmascarar_pii()`, así que
    esta herramienta reportaba como «dato en claro» la dirección publicada del servicio. Falló una
    hora después de escribirla, en la primera corrida contra producción: **un verificador que
    reimplementa la lógica que verifica se desincroniza de ella.**"""
    from src.coordinador import guardrails  # noqa: PLC0415

    _, encontrados = guardrails.enmascarar_pii(texto)
    return encontrados


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cuantos", type=int, default=10, help="Cuántos mensajes revisar (def. 10).")
    ap.add_argument("--usuario", default=None, help="Filtrar por el usuario dueño del hilo.")
    args = ap.parse_args()

    from src.memoria import bd as memoria

    with memoria._conn() as db:  # noqa: SLF001
        backend = db.backend
        if args.usuario:
            filas = db.execute(
                "SELECT sesion, rol, contenido FROM conversaciones WHERE sesion LIKE %s "
                "ORDER BY id DESC LIMIT %s", (f"{args.usuario}:%", args.cuantos)).fetchall()
        else:
            filas = db.execute("SELECT sesion, rol, contenido FROM conversaciones "
                               "ORDER BY id DESC LIMIT %s", (args.cuantos,)).fetchall()

    print(f"Store: {'PostgreSQL (durable)' if backend == 'pg' else 'InMem VOLÁTIL'}")
    if backend != "pg":
        print("\n  OJO: esto no es la base de producción. Revisa PG_DSN en el entorno.\n")
    esperadas = _marcas()
    print(f"Revisando los últimos {len(filas)} mensajes guardados.")
    print(f"Marcas que busca, derivadas del guardrail: {', '.join(esperadas)}\n" + "─" * 70)

    con_marca, en_claro = 0, []
    for f in filas:
        texto = str(f["contenido"] or "")
        marcas = [m for m in esperadas if m in texto]
        sueltos = _en_claro(texto)
        if marcas:
            con_marca += 1
        if sueltos:
            en_claro.append((f["sesion"], f["rol"], sueltos, texto[:90]))
        if marcas or sueltos:
            estado = "✓ enmascarado" if marcas and not sueltos else "✗ EN CLARO"
            print(f"  {estado}  [{f['rol']}] {texto[:110]}")

    print("─" * 70)
    print(f"  mensajes con marca de enmascarado : {con_marca}")
    print(f"  mensajes con dato personal EN CLARO: {len(en_claro)}")

    if en_claro:
        print("\n  ✗ FALLA — quedaron datos sin enmascarar:")
        for sesion, rol, tipos, muestra in en_claro:
            print(f"      {sesion} [{rol}] {tipos}: {muestra}")
        return 1
    if con_marca == 0:
        # Distinguir «no hay datos personales» de «el enmascarado no corre» no lo puede hacer esta
        # herramienta: los dos se ven igual desde acá. Se dice, en vez de dar un verde que no mide.
        print("\n  NO SÉ: ningún mensaje de la muestra traía datos personales, así que esto no")
        print("  prueba que el enmascarado funcione. Manda una consulta con un RUT de prueba")
        print("  (12.345.678-5) y vuelve a correrlo.")
        return 2
    print("\n  ✓ Ningún dato personal en claro, y el enmascarado dejó marca.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
