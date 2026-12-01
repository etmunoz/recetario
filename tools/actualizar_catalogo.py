# --8<-- encabezado-grupo
# Archivo: tools/actualizar_catalogo.py
# Objetivo: Llevar un catálogo YA POBLADO a la semilla actual sin pisar lo que editó quien administra.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 1430
# Última modificación: 20261201 1223
# --8<-- fin-encabezado-grupo

"""Lleva un catálogo **ya poblado** a la semilla actual de ``bd_recetas.py``.

Existe porque ``asegurar_bd()`` sólo siembra si el catálogo está **vacío**: en un servidor que ya
tiene datos, agregar ingredientes o recetas a la semilla no cambia nada, y el sistema queda con el
catálogo viejo sin que nada lo avise. Al 2026-11-30 la semilla pasó de 37 a 88 ingredientes y de 20
a 64 recetas, y declaró el dato de alérgenos de todos: sin esta herramienta, nada de eso llega.

**La regla que decide qué se toca, y es la importante:**

- Lo que **falta**, se agrega. Ingredientes, recetas, sus cantidades, los compuestos y los sinónimos.
- Lo que **ya existe**, NO se pisa. Ni precios, ni kcal, ni grupos: eso lo edita quien administra y
  es su dato, no el de la semilla.
- Los alérgenos se completan **sólo donde el estado es ``sin_dato``** — es decir, donde nadie los
  declaró nunca. **Una declaración humana no se sobreescribe con la del agente**: si alguien marcó
  «dato verificado» en el sitio de administración, se respeta aunque la semilla diga otra cosa, y la
  diferencia se reporta para que una persona la mire.

Por omisión **no escribe nada**: muestra el plan. Para aplicarlo hay que pedirlo con ``--aplicar``.

Uso (desde la raíz del repo, con el venv y el .env del entorno que se quiere tocar):

    .venv/bin/python tools/actualizar_catalogo.py              # plan, sin escribir
    .venv/bin/python tools/actualizar_catalogo.py --aplicar    # lo aplica
"""
from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))


def _conjunto(csv: str | None) -> set:
    """Objetivo: el conjunto de alérgenos de un CSV, sin importar orden ni espacios."""
    return {a.strip() for a in (csv or "").split(",") if a.strip()}


def _plan(db) -> dict:  # noqa: ANN001, C901
    """Objetivo: qué habría que cambiar para que el catálogo coincida con la semilla.
    Entradas: db (conexión activa). Salida: dict con las listas de cada acción. **No escribe.**"""
    from src.agente_cocinachilena import bd_recetas as bd  # noqa: PLC0415

    hay_ing = {f["nombre"]: f for f in db.execute(
        "SELECT nombre, alergenos, alergenos_estado, apto_vegetariano, apto_vegano, "
        "ficha_proveedor FROM ingredientes").fetchall()}
    hay_rec = {f["nombre"] for f in db.execute("SELECT nombre FROM recetas").fetchall()}
    hay_comp = {(f["padre"], f["hijo"]) for f in db.execute(
        "SELECT padre, hijo FROM ingrediente_componentes").fetchall()}
    hay_sin = {f["sinonimo"]: f["ingrediente"] for f in db.execute(
        "SELECT sinonimo, ingrediente FROM ingrediente_sinonimos").fetchall()}

    p: dict = {"ingredientes_nuevos": [], "alergenos_a_completar": [], "declarados_que_difieren": [],
               "recetas_nuevas": [], "componentes_nuevos": [], "sinonimos_nuevos": [],
               "ingredientes_del_administrador": [], "aptitudes_a_corregir": [],
               "fichas_a_marcar": [], "sinonimos_obsoletos": [], "sinonimos_redirigidos": []}

    for nombre in bd.CATALOGO:
        if nombre not in hay_ing:
            p["ingredientes_nuevos"].append(nombre)
            continue
        fila = hay_ing[nombre]
        semilla = bd._alergenos_semilla(nombre)  # noqa: SLF001
        if fila["alergenos_estado"] == bd.ESTADO_SIN_DATO:
            p["alergenos_a_completar"].append((nombre, semilla or "(ninguno)"))
        # Una aptitud es un HECHO sobre el origen del ingrediente, no una preferencia: la manteca
        # es de cerdo y no es vegetariana, se mire como se mire. Por eso esto sí se corrige, y no
        # se queda esperando a que alguien lo decida. Precedente (2026-11-30): en producción
        # `manteca` tenía apto_vegetariano=1 —el código viejo solo marcaba su conjunto CARNICOS, y
        # la manteca no estaba ahí— y el sistema ofrecía 5 recetas con manteca de cerdo como
        # vegetarianas.
        pr = bd._params_semilla(nombre)  # noqa: SLF001
        veg, vegano = pr["apto_vegetariano"], pr["apto_vegano"]
        if (fila["apto_vegetariano"], fila["apto_vegano"]) != (veg, vegano):
            p["aptitudes_a_corregir"].append(
                (nombre, (fila["apto_vegetariano"], fila["apto_vegano"]), (veg, vegano)))
        # La ficha del proveedor, por separado. Hasta el 2026-11-30 sólo se escribía al unir
        # alérgenos, así que un ingrediente cuya lista NO cambiaba —queso, mantequilla, crema,
        # manteca, merkén, los vinos— se quedaba sin la marca para siempre. Lo destapó aplicar una
        # revisión externa que marcaba ocho elaborados sin tocarles los alérgenos.
        # Sólo se MARCA, nunca se desmarca: agregar el aviso de «confirmá la ficha» es la dirección
        # segura; quitarlo es asumir que la marca ya no importa, y eso no lo decide esta herramienta.
        if bd._ficha_semilla(nombre) and not fila["ficha_proveedor"]:  # noqa: SLF001
            p["fichas_a_marcar"].append(nombre)
        if fila["alergenos_estado"] == bd.ESTADO_SIN_DATO:
            pass  # ya está en alergenos_a_completar
        # Se comparan CONJUNTOS, no cadenas. `gluten,lactosa,soya` y `gluten,soya,lactosa` son lo
        # mismo, y compararlos como texto producía un falso positivo PERMANENTE: cuatro ingredientes
        # aparecían en cada corrida como «los declaró una persona y no coinciden», sin que nada
        # estuviera mal. Una alarma que siempre suena es una alarma que se aprende a ignorar.
        elif _conjunto(fila["alergenos"]) != _conjunto(semilla):
            # Alguien lo declaró a mano y no coincide con la semilla. NO se toca: se reporta.
            p["declarados_que_difieren"].append((nombre, fila["alergenos"] or "(ninguno)",
                                                 semilla or "(ninguno)"))
    # Lo que existe en la base y no en la semilla lo creó quien administra: se nombra, no se borra.
    p["ingredientes_del_administrador"] = sorted(set(hay_ing) - set(bd.CATALOGO))
    p["recetas_nuevas"] = [n for n in bd.RECETAS if n not in hay_rec]
    p["componentes_nuevos"] = [(pa, hi) for pa, hijos in bd.COMPONENTES.items()
                               for hi in hijos if (pa, hi) not in hay_comp]
    p["sinonimos_nuevos"] = [(s, i) for s, i in bd.SINONIMOS.items() if s not in hay_sin]
    # Un sinónimo que la semilla ya no declara es uno que se decidió que estaba mal. La herramienta
    # sólo agregaba, así que uno equivocado quedaba en producción para siempre — y un sinónimo malo
    # miente en silencio: «caldo de pollo» resolvía a «caldo de verduras», que está marcado vegano.
    # Hoy esta tabla no tiene otro escritor que la semilla; si algún día el administrador los edita,
    # esto necesita distinguirlos.
    p["sinonimos_obsoletos"] = sorted(s for s in hay_sin if s not in bd.SINONIMOS)
    # Y el tercer caso, que es el que se escapa: el sinónimo EXISTE en los dos lados pero apunta a
    # otra cosa. Mirar sólo los que faltan y los que sobran deja pasar a los que cambiaron de
    # destino — y un sinónimo redirigido no se nota, porque sigue resolviendo a *algo*.
    # Precedente (2026-11-30): «dulce de leche» pasó de `leche condensada` a `manjar` al separarlos
    # en dos ingredientes, y la herramienta no lo veía.
    p["sinonimos_redirigidos"] = sorted(
        (s, hay_sin[s], bd.SINONIMOS[s]) for s in hay_sin
        if s in bd.SINONIMOS and hay_sin[s] != bd.SINONIMOS[s])
    return p


def _aplicar(db, p: dict, unir: bool = False, sin_aptitudes: bool = False) -> None:  # noqa: ANN001
    """Escribe el plan. Sólo agrega lo que falta y completa alérgenos donde el estado es sin_dato.

    Con `unir=True`, además **suma** a los ya declarados los alérgenos que la semilla conoce y a la
    fila le faltan — **nunca quita ninguno**. Es la dirección segura y la misma regla del catálogo:
    declarar de más saca un plato de un menú; declarar de menos manda a alguien al hospital. Se pide
    explícito porque toca filas que alguien pudo haber declarado a mano."""
    from src.agente_cocinachilena import bd_recetas as bd  # noqa: PLC0415

    for nombre in p["ingredientes_nuevos"]:
        unidad, precio = bd.INGREDIENTES[nombre]
        pr = bd._params_semilla(nombre)  # noqa: SLF001
        cols = ", ".join(bd._PARAMS)  # noqa: SLF001
        marcas = ",".join(["%s"] * (3 + len(bd._PARAMS)))  # noqa: SLF001
        db.execute(f"INSERT INTO ingredientes (nombre, unidad, precio_clp, {cols}) "
                   f"VALUES ({marcas})",
                   (nombre, unidad, precio, *(pr[c] for c in bd._PARAMS)))  # noqa: SLF001
    for nombre, _ in p["alergenos_a_completar"]:
        pr = bd._params_semilla(nombre)  # noqa: SLF001
        alerg, estado, ficha = pr["alergenos"], pr["alergenos_estado"], pr["ficha_proveedor"]
        db.execute("UPDATE ingredientes SET alergenos=%s, alergenos_estado=%s, ficha_proveedor=%s "
                   "WHERE nombre=%s AND alergenos_estado=%s",
                   (alerg, estado, ficha, nombre, bd.ESTADO_SIN_DATO))
    for nombre in p["fichas_a_marcar"]:
        db.execute("UPDATE ingredientes SET ficha_proveedor=1 WHERE nombre=%s", (nombre,))
    for sinonimo in p["sinonimos_obsoletos"]:
        db.execute("DELETE FROM ingrediente_sinonimos WHERE sinonimo=%s", (sinonimo,))
    for sinonimo, _, destino in p["sinonimos_redirigidos"]:
        db.execute("UPDATE ingrediente_sinonimos SET ingrediente=%s WHERE sinonimo=%s",
                   (destino, sinonimo))
    if not sin_aptitudes:
        for nombre, _, (veg, vegano) in p["aptitudes_a_corregir"]:
            db.execute("UPDATE ingredientes SET apto_vegetariano=%s, apto_vegano=%s WHERE nombre=%s",
                       (veg, vegano, nombre))
    for nombre in p["recetas_nuevas"]:
        porciones, desc, items = bd.RECETAS[nombre]
        db.execute("INSERT INTO recetas (nombre, porciones_base, descripcion) VALUES (%s,%s,%s)",
                   (nombre, porciones, desc))
        for ing, cant in items:
            db.execute("INSERT INTO receta_items (receta, ingrediente, cantidad) VALUES (%s,%s,%s)",
                       (nombre, ing, cant))
    for padre, hijo in p["componentes_nuevos"]:
        db.execute("INSERT INTO ingrediente_componentes (padre, hijo) VALUES (%s,%s)", (padre, hijo))
    for sinonimo, ingrediente in p["sinonimos_nuevos"]:
        db.execute("INSERT INTO ingrediente_sinonimos (sinonimo, ingrediente) VALUES (%s,%s)",
                   (sinonimo, ingrediente))
    if unir:
        for nombre, enbase, _ in p["declarados_que_difieren"]:
            actuales = {a for a in enbase.split(",") if a and a != "(ninguno)"}
            union = sorted(actuales | {a for a in bd._alergenos_semilla(nombre).split(",") if a})  # noqa: SLF001
            db.execute("UPDATE ingredientes SET alergenos=%s, ficha_proveedor=%s WHERE nombre=%s",
                       (",".join(union), bd._ficha_semilla(nombre), nombre))  # noqa: SLF001


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aplicar", action="store_true",
                    help="Escribe los cambios. Sin esto solo muestra el plan.")
    ap.add_argument("--no-tocar-aptitudes", action="store_true",
                    help="No corrige apto_vegetariano/apto_vegano de los ingredientes que ya "
                         "existen. Por omisión SÍ se corrigen: una aptitud es un hecho sobre el "
                         "origen del ingrediente, no una preferencia de quien administra.")
    ap.add_argument("--unir-alergenos", action="store_true",
                    help="En los ya declarados, SUMA los alérgenos que la semilla conoce y faltan. "
                         "Nunca quita ninguno. Es la dirección segura, pero toca filas que alguien "
                         "pudo declarar a mano: por eso se pide explícito.")
    args = ap.parse_args()

    from src.agente_cocinachilena import bd_recetas as bd

    backend = bd.asegurar_bd()
    print(f"Catálogo en «{backend}»" + ("  (PostgreSQL, durable)" if backend == "pg" else
                                        "  (InMem VOLÁTIL: sin PG_DSN o Postgres caído —"
                                        " lo que se escriba se pierde al reiniciar)"))
    if backend != "pg":
        print("\n  OJO: esto no es el catálogo de producción. Revisa PG_DSN en el .env.")

    with bd._conn() as db:  # noqa: SLF001
        p = _plan(db)

        print(f"\n{'PLAN (nada se escribió)' if not args.aplicar else 'APLICANDO'}\n" + "─" * 70)
        print(f"  ingredientes a agregar          : {len(p['ingredientes_nuevos'])}")
        print(f"  alérgenos a completar (sin_dato): {len(p['alergenos_a_completar'])}")
        print(f"  recetas a agregar               : {len(p['recetas_nuevas'])}")
        print(f"  compuestos a declarar           : {len(p['componentes_nuevos'])}")
        print(f"  sinónimos a declarar            : {len(p['sinonimos_nuevos'])}")
        print(f"  fichas de proveedor a marcar    : {len(p['fichas_a_marcar'])}")
        print(f"  sinónimos obsoletos a quitar    : {len(p['sinonimos_obsoletos'])}")
        print(f"  sinónimos que cambian de destino: {len(p['sinonimos_redirigidos'])}")
        if p["sinonimos_redirigidos"]:
            for s, antes, ahora in p["sinonimos_redirigidos"]:
                print(f"      · {s:<24} {antes}  ->  {ahora}")
        if p["fichas_a_marcar"]:
            print("    (sólo se marcan, nunca se desmarcan: agregar el aviso es la dirección segura)")
            print("      " + ", ".join(p["fichas_a_marcar"]))
        if p["sinonimos_obsoletos"]:
            print("    la semilla ya no los declara, así que se decidió que estaban mal:")
            print("      " + ", ".join(p["sinonimos_obsoletos"]))
        if p["aptitudes_a_corregir"]:
            print(f"\n  {len(p['aptitudes_a_corregir'])} aptitud(es) a corregir"
                  + (" — NO se tocan por --no-tocar-aptitudes:" if args.no_tocar_aptitudes
                     else " (una aptitud es un hecho sobre el ingrediente, no una preferencia):"))
            for nombre, (v0, g0), (v1, g1) in p["aptitudes_a_corregir"]:
                def _d(veg: int, vegano: int) -> str:
                    return ("vegano" if vegano else ("vegetariano" if veg else "ni veg. ni vegano"))
                print(f"      · {nombre:<20} {_d(v0, g0):<18} ->  {_d(v1, g1)}")

        if p["declarados_que_difieren"]:
            # El ternario envolvía TODA la concatenación, así que con --unir-alergenos se perdían
            # el conteo y el aviso y quedaba una línea suelta: «ya declarados con diferencias.».
            # Se vio en la salida real de producción, no leyendo el código.
            cuantos = len(p["declarados_que_difieren"])
            if args.unir_alergenos:
                print(f"\n  {cuantos} ingrediente(s) ya declarados con diferencias.\n"
                      "    Con --unir-alergenos se les SUMA lo que falta (nunca se quita nada):")
            else:
                print(f"\n  ⚠ {cuantos} ingrediente(s) los declaró una persona y NO coinciden con "
                      "la semilla.\n    NO se tocan — una declaración humana no se sobreescribe. "
                      "Que alguien las mire:")
            for nombre, enbase, ensemilla in p["declarados_que_difieren"]:
                actuales = {a for a in enbase.split(",") if a and a != "(ninguno)"}
                union = sorted(actuales | {a for a in bd._alergenos_semilla(nombre).split(",") if a})  # noqa: SLF001
                extra = f"  ->  {','.join(union)}" if args.unir_alergenos else ""
                print(f"      · {nombre:<22} en la base: {enbase:<22} semilla: {ensemilla}{extra}")
            if not args.unir_alergenos:
                print("    (--unir-alergenos les suma lo que falta, sin quitar nada)")

        if p["ingredientes_del_administrador"]:
            print(f"\n  {len(p['ingredientes_del_administrador'])} ingrediente(s) existen en la base "
                  "y no en la semilla (los creó quien administra).\n    No se tocan ni se borran: "
                  + ", ".join(p["ingredientes_del_administrador"][:8]))

        if args.aplicar:
            _aplicar(db, p, unir=args.unir_alergenos,
                     sin_aptitudes=args.no_tocar_aptitudes)
            print("\n✓ Aplicado.")
        else:
            print("\n(Nada se escribió. Agrega --aplicar para hacerlo.)")

    if args.aplicar:
        bd._SEMBRADO.clear()  # noqa: SLF001
        with bd._conn() as db:  # noqa: SLF001
            ing = db.execute("SELECT COUNT(*) AS n FROM ingredientes").fetchone()["n"]
            rec = db.execute("SELECT COUNT(*) AS n FROM recetas").fetchone()["n"]
            sin = db.execute("SELECT COUNT(*) AS n FROM ingredientes WHERE alergenos_estado=%s",
                             (bd.ESTADO_SIN_DATO,)).fetchone()["n"]
        print(f"\nQuedó: {ing} ingredientes ({sin} sin dato de alérgenos) · {rec} recetas")
        for restr in ("sin gluten", "vegano", "vegetariano"):
            r = bd.recetas_por_restriccion(restr, 4)
            print(f"  {restr:<14} {len(r.get('recetas', [])):>3} aptas, "
                  f"{len(r.get('no_confirmables', [])):>3} no confirmables")
        print("\nReinicia los servicios para que el cambio de esquema quede tomado por todos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
