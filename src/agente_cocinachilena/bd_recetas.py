# --8<-- encabezado-grupo
# Archivo: src/agente_cocinachilena/bd_recetas.py
# Objetivo: Base de conocimiento (PostgreSQL) de recetas chilenas clásicas + costeo.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261110 2013
# Última modificación: 20261129 1609
# --8<-- fin-encabezado-grupo

"""Base de conocimiento (**PostgreSQL**) de recetas chilenas clásicas + costeo.

Idea clave (pedido del usuario): los **precios se guardan en función de la unidad que
usa la receta**, así NO hay que convertir: el costo por ingrediente es una simple
multiplicación `cantidad × precio_unitario`. Para costear una receta para N personas
se escala la cantidad por `N / porciones_base`.

Tablas:
  recetas(nombre, porciones_base, descripcion)
  ingredientes(nombre, unidad, precio_clp)        -- precio por 1 <unidad> (sin conversión)
  receta_items(receta, ingrediente, cantidad)      -- cantidad en la unidad del ingrediente

Persistencia: **PostgreSQL** (`PG_DSN`) con **fallback volátil InMem** si la conexión falla — ver
`src/memoria/almacen.py`. Antes era el archivo `data/recetas_cl.sqlite` (`BD_RECETAS`), ya retirado:
toda la persistencia del proyecto está en PostgreSQL.

La **fuente de verdad del catálogo son los diccionarios `INGREDIENTES` y `RECETAS` de este módulo**: el
catálogo se siembra solo la primera vez (`asegurar_bd`) en el backend activo. Por eso una caída de
Postgres no deja al agente sin datos: siembra el catálogo en memoria y sigue respondiendo. Precios en
CLP, aproximados/simulados.
"""
from __future__ import annotations

from dotenv import load_dotenv

from src.memoria.almacen import Almacen

load_dotenv()

_TABLAS = ("recetas", "ingredientes", "receta_items")


# Grupos de ingrediente que ofrece el administrador (etiqueta informativa y de filtrado).
GRUPOS = ("carne", "pescado", "lacteo", "huevo", "grasa_animal", "cereal", "verdura",
          "fruta", "legumbre", "condimento", "bebida", "otro")

# Columnas paramétricas que se agregaron a `ingredientes` (antes eran diccionarios en este módulo):
# kcal, grupo, apto_vegetariano, apto_vegano y alergenos. Se administran por el sitio de
# administración; aquí solo quedan como SEMILLA inicial (ver INGREDIENTES/KCAL/CARNICOS más abajo).
_COLS_NUEVAS = (
    ("kcal", "REAL NOT NULL DEFAULT 0"),
    ("grupo", "TEXT NOT NULL DEFAULT 'otro'"),
    ("apto_vegetariano", "INTEGER NOT NULL DEFAULT 1"),
    ("apto_vegano", "INTEGER NOT NULL DEFAULT 1"),
    ("alergenos", "TEXT NOT NULL DEFAULT ''"),
)


def _ddl(idcol: str = "") -> list[str]:  # noqa: ARG001 - estas tablas no llevan id autoincremental
    """DDL del catálogo (idéntico en PostgreSQL y en el fallback InMem)."""
    cols_extra = ", ".join(f"{c} {t}" for c, t in _COLS_NUEVAS)
    return [
        "CREATE TABLE IF NOT EXISTS recetas (nombre TEXT PRIMARY KEY, porciones_base INTEGER, "
        "descripcion TEXT)",
        f"CREATE TABLE IF NOT EXISTS ingredientes (nombre TEXT PRIMARY KEY, unidad TEXT, "
        f"precio_clp REAL, {cols_extra})",
        "CREATE TABLE IF NOT EXISTS receta_items (receta TEXT NOT NULL, ingrediente TEXT NOT NULL, "
        "cantidad REAL NOT NULL)",
    ]


_ALM = Almacen("recetas", _ddl)
_conn = _ALM.conn

# Catálogo ya verificado/sembrado en este proceso, por backend ('pg' | 'mem'): evita un COUNT por lectura.
_SEMBRADO: dict[str, bool] = {}

# ingrediente -> (unidad usada en las recetas, precio CLP por 1 unidad)
INGREDIENTES: dict[str, tuple[str, float]] = {
    "harina": ("g", 1.1), "carne molida": ("g", 8.0), "posta de vacuno": ("g", 9.0),
    "trutro de pollo": ("g", 4.5), "longaniza": ("g", 7.0), "congrio": ("g", 12.0),
    "cebolla": ("unidad", 300.0), "ajo": ("diente", 50.0), "huevo": ("unidad", 200.0),
    "aceite": ("ml", 3.0), "aceitunas": ("unidad", 80.0), "pasas": ("g", 6.0),
    "choclo": ("unidad", 500.0), "albahaca": ("g", 20.0), "zapallo": ("g", 1.5),
    "porotos": ("g", 3.0), "papa": ("g", 1.2), "zanahoria": ("unidad", 200.0),
    "tomate": ("unidad", 350.0), "ají verde": ("unidad", 150.0), "cilantro": ("g", 15.0),
    "pan de completo": ("unidad", 250.0), "vienesa": ("unidad", 300.0), "palta": ("unidad", 800.0),
    "mayonesa": ("g", 5.0), "arroz": ("g", 1.5), "lentejas": ("g", 2.5),
    "pancutras": ("g", 2.0), "leche": ("ml", 1.2), "azúcar": ("g", 1.3),
    "huesillo": ("unidad", 120.0), "mote": ("g", 3.0), "comino": ("g", 30.0),
    "vino tinto": ("ml", 2.0), "manteca": ("g", 4.0), "polvos de hornear": ("g", 20.0),
    "poroto verde": ("g", 3.0),
}

# nombre -> (porciones_base, descripcion, [(ingrediente, cantidad), ...])
RECETAS: dict[str, tuple[int, str, list[tuple[str, float]]]] = {
    "Empanadas de pino": (6, "Empanadas al horno rellenas de pino (carne, cebolla, huevo, aceituna).",
        [("harina", 500), ("carne molida", 300), ("cebolla", 3), ("huevo", 3), ("aceitunas", 6), ("pasas", 30), ("comino", 5), ("aceite", 50)]),
    "Pastel de choclo": (4, "Pastel de choclo con pino de carne y pollo.",
        [("choclo", 6), ("carne molida", 400), ("trutro de pollo", 300), ("cebolla", 2), ("huevo", 3), ("albahaca", 10), ("azúcar", 20)]),
    "Cazuela de vacuno": (4, "Cazuela con posta, papa, zapallo y choclo.",
        [("posta de vacuno", 500), ("papa", 600), ("zapallo", 400), ("choclo", 2), ("zanahoria", 2), ("arroz", 60), ("cilantro", 15)]),
    "Porotos granados": (4, "Porotos con mazamorra de choclo y zapallo.",
        [("porotos", 500), ("zapallo", 300), ("choclo", 2), ("cebolla", 1), ("albahaca", 10)]),
    "Charquicán": (4, "Guiso de carne con papa y zapallo, con huevo frito.",
        [("posta de vacuno", 300), ("papa", 500), ("zapallo", 400), ("cebolla", 1), ("choclo", 1), ("huevo", 4)]),
    "Humitas": (6, "Humitas de choclo molido cocidas en sus hojas.",
        [("choclo", 8), ("cebolla", 1), ("albahaca", 10), ("manteca", 50)]),
    "Sopaipillas": (6, "Sopaipillas de zapallo fritas.",
        [("harina", 500), ("zapallo", 300), ("manteca", 80), ("polvos de hornear", 10), ("aceite", 300)]),
    "Completo italiano": (4, "Completo con palta, tomate y mayonesa (colores de la bandera italiana).",
        [("pan de completo", 4), ("vienesa", 4), ("palta", 2), ("tomate", 2), ("mayonesa", 100)]),
    "Chorrillana": (4, "Papas fritas con carne, cebolla y huevo.",
        [("papa", 800), ("posta de vacuno", 400), ("cebolla", 2), ("huevo", 4), ("aceite", 200)]),
    "Pebre": (8, "Salsa fresca de tomate, cebolla, cilantro y ají.",
        [("tomate", 2), ("cebolla", 1), ("cilantro", 20), ("ají verde", 2), ("aceite", 30)]),
    "Ensalada chilena": (4, "Tomate y cebolla pluma con cilantro.",
        [("tomate", 4), ("cebolla", 2), ("cilantro", 15), ("aceite", 20)]),
    "Caldillo de congrio": (4, "Caldillo de congrio con papa y verduras.",
        [("congrio", 600), ("papa", 400), ("cebolla", 2), ("zanahoria", 1), ("tomate", 2), ("vino tinto", 100)]),
    "Lentejas": (4, "Guiso de lentejas con longaniza.",
        [("lentejas", 400), ("longaniza", 200), ("cebolla", 1), ("zanahoria", 1), ("papa", 300)]),
    "Carbonada": (4, "Sopa-guiso de carne en cubos con verduras y arroz.",
        [("posta de vacuno", 300), ("papa", 400), ("zapallo", 300), ("choclo", 1), ("zanahoria", 1), ("arroz", 50), ("poroto verde", 150)]),
    "Pantrucas": (4, "Sopa con láminas de masa (pancutras) y carne.",
        [("pancutras", 300), ("posta de vacuno", 200), ("cebolla", 1), ("zanahoria", 1), ("huevo", 2), ("cilantro", 10)]),
    "Ajiaco": (4, "Sopa de carne con papas en rodajas y huevo.",
        [("posta de vacuno", 300), ("papa", 500), ("cebolla", 2), ("huevo", 4), ("ají verde", 1), ("comino", 5)]),
    "Mote con huesillo": (6, "Bebida de mote de trigo con huesillos y jugo dulce.",
        [("mote", 200), ("huesillo", 12), ("azúcar", 150)]),
    "Leche asada": (6, "Postre horneado de leche, huevo y azúcar.",
        [("leche", 1000), ("huevo", 6), ("azúcar", 200)]),
    "Arroz graneado": (4, "Arroz graneado a la chilena con cebolla y zanahoria.",
        [("arroz", 400), ("cebolla", 1), ("aceite", 30), ("zanahoria", 1)]),
    "Tomaticán": (4, "Guiso de carne con tomate, cebolla y choclo.",
        [("posta de vacuno", 300), ("tomate", 4), ("cebolla", 2), ("choclo", 1), ("huevo", 2)]),
}


def _grupo_semilla(nombre: str) -> str:
    """Grupo inicial de un ingrediente, derivado de los conjuntos históricos de este módulo."""
    if nombre in ("carne molida", "posta de vacuno", "trutro de pollo", "longaniza", "vienesa"):
        return "carne"
    if nombre == "congrio":
        return "pescado"
    if nombre == "leche":
        return "lacteo"
    if nombre in ("huevo", "mayonesa"):
        return "huevo"
    if nombre == "manteca":
        return "grasa_animal"
    if nombre in ("harina", "pan de completo", "pancutras", "arroz", "mote"):
        return "cereal"
    if nombre in ("porotos", "lentejas"):
        return "legumbre"
    if nombre in ("palta", "huesillo", "pasas", "aceitunas", "tomate"):
        return "fruta"
    if nombre in ("aceite", "azúcar", "comino", "polvos de hornear"):
        return "condimento"
    if nombre == "vino tinto":
        return "bebida"
    if nombre in ("cebolla", "ajo", "choclo", "albahaca", "zapallo", "papa", "zanahoria",
                  "ají verde", "cilantro", "poroto verde"):
        return "verdura"
    return "otro"


def _alergenos_semilla(nombre: str) -> str:
    """Alérgenos iniciales (CSV), derivados de los conjuntos históricos de este módulo."""
    a = []
    if nombre in CON_GLUTEN:
        a.append("gluten")
    if nombre == "leche":
        a.append("lactosa")
    if nombre in ("huevo", "mayonesa"):
        a.append("huevo")
    return ",".join(a)


def _params_semilla(nombre: str) -> tuple:
    """Valores paramétricos iniciales de un ingrediente: (kcal, grupo, apto_veg, apto_vegano, alergenos)."""
    return (float(KCAL.get(nombre, 0)), _grupo_semilla(nombre),
            0 if nombre in CARNICOS else 1, 0 if nombre in ANIMALES else 1,
            _alergenos_semilla(nombre))


def _actualizar_esquema(db) -> None:  # noqa: ANN001
    """Agrega las columnas paramétricas a un catálogo ya existente (solo PostgreSQL; el fallback
    InMem se crea de cero con ellas). Idempotente: usa ADD COLUMN IF NOT EXISTS."""
    if not db.durable:
        return
    for col, tipo in _COLS_NUEVAS:
        db.execute(f"ALTER TABLE ingredientes ADD COLUMN IF NOT EXISTS {col} {tipo}")


def _rellenar_parametros(db) -> int:
    """Completa los parámetros de los ingredientes que siguen con los valores por defecto (grupo
    'otro' y kcal 0), es decir los de un catálogo migrado antes de que estas columnas existieran.
    No pisa nada que se haya editado en el administrador. Salida: filas completadas."""
    filas = db.execute("SELECT nombre FROM ingredientes WHERE grupo = 'otro' AND kcal = 0").fetchall()
    n = 0
    for f in filas:
        nombre = f["nombre"]
        kcal, grupo, veg, vegano, alerg = _params_semilla(nombre)
        if grupo == "otro" and kcal == 0 and not alerg and veg and vegano:
            continue  # nada que aportar desde la semilla
        db.execute("UPDATE ingredientes SET kcal=%s, grupo=%s, apto_vegetariano=%s, "
                   "apto_vegano=%s, alergenos=%s WHERE nombre=%s",
                   (kcal, grupo, veg, vegano, alerg, nombre))
        n += 1
    return n


def asegurar_bd(forzar: bool = False) -> str:
    """Objetivo: sembrar el catálogo en el backend activo si está vacío (o si `forzar`), y mantener
    el esquema al día (columnas paramétricas).
    Entradas: forzar (bool) para recrearlo desde los diccionarios del módulo.
    Salida: str — backend activo ('pg' durable | 'mem' volátil)."""
    with _conn() as db:
        if not forzar and _SEMBRADO.get(db.backend):
            return db.backend
        if forzar:
            for t in _TABLAS:
                db.execute(f"DROP TABLE IF EXISTS {t}")
            for stmt in _ddl():
                db.execute(stmt)
        else:
            _actualizar_esquema(db)
        if forzar or db.execute("SELECT COUNT(*) AS n FROM recetas").fetchone()["n"] == 0:
            for t in _TABLAS:
                db.execute(f"DELETE FROM {t}")
            for nombre, (unidad, precio) in INGREDIENTES.items():
                db.execute("INSERT INTO ingredientes (nombre, unidad, precio_clp, kcal, grupo, "
                           "apto_vegetariano, apto_vegano, alergenos) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                           (nombre, unidad, precio, *_params_semilla(nombre)))
            for nombre, (porciones, desc, items) in RECETAS.items():
                db.execute("INSERT INTO recetas (nombre, porciones_base, descripcion) VALUES (%s,%s,%s)",
                           (nombre, porciones, desc))
                for ing, cant in items:
                    db.execute("INSERT INTO receta_items (receta, ingrediente, cantidad) VALUES (%s,%s,%s)",
                               (nombre, ing, cant))
        else:
            _rellenar_parametros(db)
        _SEMBRADO[db.backend] = True
        return db.backend


def estado() -> dict:
    """Objetivo: backend activo del catálogo (para el monitor/diagnóstico).
    Entradas: ninguna. Salida: dict — {almacen, backend: 'pg'|'mem', durable: bool}."""
    return _ALM.estado()


def listar_recetas() -> list[dict]:
    """Objetivo: listar las recetas disponibles.
    Entradas: ninguna. Salida: list[dict] — {nombre, porciones_base, descripcion}."""
    asegurar_bd()
    with _conn() as db:
        return [dict(r) for r in db.execute(
            "SELECT nombre, porciones_base, descripcion FROM recetas").fetchall()]


def _buscar_receta(db, nombre: str):  # noqa: ANN001
    """Objetivo: buscar una receta por nombre exacto o parcial.
    Entradas: db (conexión activa), nombre (str). Salida: fila | None."""
    row = db.execute("SELECT * FROM recetas WHERE nombre = %s", (nombre,)).fetchone()
    if row:
        return row
    # lower(...) LIKE lower(...) y NO ILIKE: ILIKE no existe en SQLite, que es el motor del
    # fallback volatil. Motivo (2026-11-30): en SQLite LIKE no distingue mayusculas y en
    # PostgreSQL SI, asi que al migrar se perdio en silencio la busqueda insensible: preguntar
    # "pastel de choclo" en minusculas no encontraba «Pastel de choclo», que es el ejemplo del
    # propio README. La funcion muerta _resolver() si comparaba en minusculas; su reemplazo no.
    return db.execute("SELECT * FROM recetas WHERE lower(nombre) LIKE lower(%s)",
                      (f"%{nombre}%",)).fetchone()


def ver_receta(nombre: str) -> dict:
    """Objetivo: devolver una receta con sus ingredientes (cantidad y unidad).
    Entradas: nombre (str) exacto o parcial. Salida: dict — {nombre, porciones_base,
    descripcion, ingredientes:[...]} o {nota} si no existe."""
    asegurar_bd()
    with _conn() as db:
        r = _buscar_receta(db, nombre)
        if not r:
            return {"nota": f"No tengo la receta «{nombre}»."}
        items = db.execute(
            "SELECT i.ingrediente, i.cantidad, g.unidad FROM receta_items i "
            "JOIN ingredientes g ON g.nombre = i.ingrediente WHERE i.receta = %s", (r["nombre"],)).fetchall()
        return {"nombre": r["nombre"], "porciones_base": r["porciones_base"], "descripcion": r["descripcion"],
                "ingredientes": [{"ingrediente": it["ingrediente"], "cantidad": it["cantidad"], "unidad": it["unidad"]} for it in items]}


def costear_receta(nombre: str, personas: int = 4) -> dict:
    """Costo de producir una receta para `personas` (por defecto 4): costo por ingrediente
    (cantidad escalada × precio por su unidad), costo total y por persona, en CLP."""
    asegurar_bd()
    with _conn() as db:
        r = _buscar_receta(db, nombre)
        if not r:
            return {"nota": f"No tengo la receta «{nombre}». Usa listar_recetas para ver las disponibles."}
        base = r["porciones_base"] or personas
        factor = personas / base
        filas = db.execute(
            "SELECT i.ingrediente, i.cantidad, g.unidad, g.precio_clp FROM receta_items i "
            "JOIN ingredientes g ON g.nombre = i.ingrediente WHERE i.receta = %s", (r["nombre"],)).fetchall()
        detalle, total = [], 0.0
        for f in filas:
            cant = f["cantidad"] * factor
            costo = cant * f["precio_clp"]            # sin conversión: solo multiplicación
            total += costo
            detalle.append({"ingrediente": f["ingrediente"], "cantidad": round(cant, 2), "unidad": f["unidad"],
                            "precio_unitario_clp": f["precio_clp"], "costo_clp": round(costo)})
        return {"receta": r["nombre"], "personas": personas, "porciones_base": base,
                "detalle": detalle, "total_clp": round(total), "por_persona_clp": round(total / personas)}


# ── restricciones y nutrición ───────────────────────────────────────────────────────────────────
# IMPORTANTE: desde que el catálogo es administrable, la FUENTE DE VERDAD de estos parámetros es la
# tabla `ingredientes` (columnas kcal, grupo, apto_vegetariano, apto_vegano, alergenos). Lo que sigue
# es solo la SEMILLA con la que se puebla un catálogo nuevo (o se completa uno migrado).
CARNICOS = {"carne molida", "posta de vacuno", "trutro de pollo", "longaniza", "congrio", "vienesa"}
ANIMALES = CARNICOS | {"huevo", "leche", "mayonesa", "manteca"}
CON_GLUTEN = {"harina", "pan de completo", "pancutras", "vienesa"}
# kcal aproximadas por 1 unidad del ingrediente (según su unidad: g, ml, unidad, diente). Estimación.
KCAL: dict[str, float] = {
    "harina": 3.6, "carne molida": 2.5, "posta de vacuno": 1.4, "trutro de pollo": 2.1,
    "longaniza": 3.0, "congrio": 1.0, "cebolla": 40, "ajo": 4, "huevo": 78, "aceite": 8.8,
    "aceitunas": 5, "pasas": 3.0, "choclo": 120, "albahaca": 0.2, "zapallo": 0.4, "porotos": 3.3,
    "papa": 0.8, "zanahoria": 40, "tomate": 20, "ají verde": 15, "cilantro": 0.2,
    "pan de completo": 180, "vienesa": 150, "palta": 240, "mayonesa": 6.8, "arroz": 3.6,
    "lentejas": 3.5, "pancutras": 2.8, "leche": 0.6, "azúcar": 4.0, "huesillo": 90, "mote": 3.6,
    "comino": 3.8, "vino tinto": 0.85, "manteca": 9.0, "polvos de hornear": 0.5, "poroto verde": 0.3,
}


def _resolver(nombre: str) -> str | None:
    """Objetivo: resolver el nombre (exacto o parcial, sin distinguir mayúsculas) a una clave de RECETAS."""
    if nombre in RECETAS:
        return nombre
    n = nombre.lower().strip()
    return next((k for k in RECETAS if n in k.lower()), None)


def clasificar(nombre: str) -> dict:
    """Objetivo: marcar si una receta es vegetariana, vegana y/o sin gluten.
    Se deriva de los PARÁMETROS DE CADA INGREDIENTE en la base (`apto_vegetariano`, `apto_vegano`,
    `alergenos`), editables desde el sitio de administración — ya no de conjuntos en el código."""
    asegurar_bd()
    with _conn() as db:
        r = _buscar_receta(db, nombre)
        if not r:
            return {"nota": f"No tengo la receta «{nombre}»."}
        filas = db.execute(
            "SELECT g.apto_vegetariano, g.apto_vegano, g.alergenos FROM receta_items i "
            "JOIN ingredientes g ON g.nombre = i.ingrediente WHERE i.receta = %s", (r["nombre"],)).fetchall()
    return {
        "receta": r["nombre"],
        "vegetariano": all(f["apto_vegetariano"] for f in filas),
        "vegano": all(f["apto_vegano"] for f in filas),
        "sin_gluten": not any("gluten" in (f["alergenos"] or "") for f in filas),
        "alergenos": sorted({a.strip() for f in filas for a in (f["alergenos"] or "").split(",") if a.strip()}),
    }


def info_nutricional(nombre: str, personas: int = 4) -> dict:
    """Objetivo: estimación nutricional APROXIMADA (kcal) de una receta para `personas`.
    Las kcal por unidad de cada ingrediente viven en la base (columna `kcal`), administrables."""
    asegurar_bd()
    with _conn() as db:
        r = _buscar_receta(db, nombre)
        if not r:
            return {"nota": f"No tengo la receta «{nombre}». Usa listar_recetas para ver las disponibles."}
        base = r["porciones_base"] or personas
        factor = personas / base
        filas = db.execute(
            "SELECT i.cantidad, g.kcal FROM receta_items i JOIN ingredientes g "
            "ON g.nombre = i.ingrediente WHERE i.receta = %s", (r["nombre"],)).fetchall()
    total = sum((f["kcal"] or 0) * f["cantidad"] * factor for f in filas)
    return {"receta": r["nombre"], "personas": personas, "kcal_total_aprox": round(total),
            "kcal_por_persona_aprox": round(total / personas),
            "nota": "Estimación aproximada a partir de valores tipo; no es asesoría nutricional."}


def recetas_por_restriccion(restriccion: str, personas: int = 4, umbral_clp: int = 1500) -> dict:
    """Objetivo: recetas que cumplen una restricción: 'vegetariano', 'vegano', 'sin gluten' o
    'economica' (costo por persona <= umbral_clp). Salida: {restriccion, recetas:[...]} o {nota}."""
    r = restriccion.lower().strip()
    es_veg = "vegetarian" in r
    es_vegano = "vegan" in r
    es_sg = "gluten" in r
    es_eco = any(k in r for k in ("econom", "barat", "presupuesto"))
    if not (es_veg or es_vegano or es_sg or es_eco):
        return {"nota": "Restricciones que manejo: vegetariano, vegano, sin gluten, económica."}
    salida = []
    for nombre in RECETAS:
        c = clasificar(nombre)
        if es_vegano and not c["vegano"]:
            continue
        if es_veg and not c["vegetariano"]:
            continue
        if es_sg and not c["sin_gluten"]:
            continue
        por_persona = costear_receta(nombre, personas)["por_persona_clp"]
        if es_eco and por_persona > umbral_clp:
            continue
        salida.append({"receta": nombre, "por_persona_clp": por_persona})
    salida.sort(key=lambda x: x["por_persona_clp"])
    if not salida:
        return {"restriccion": r, "recetas": [], "nota": "No encontré recetas que cumplan esa restricción."}
    return {"restriccion": r, "personas": personas, "recetas": salida}


# ── administración del catálogo (CRUD del sitio de administración) ───────────────────────────────
# El catálogo es DATO PARAMÉTRICO: precios, kcal, grupos, alérgenos y las recetas mismas se editan
# desde `administradorrecetario.etmk.cl` (src/canales/admin.py), sin tocar código ni desplegar.
# Estas funciones validan y escriben; la capa HTTP solo presenta.

_MAX_NOMBRE = 80


def _texto(valor, maximo: int = _MAX_NOMBRE) -> str:
    """Normaliza un texto de formulario: recorta espacios y limita el largo."""
    return (valor or "").strip()[:maximo]


def _numero(valor, minimo: float = 0.0):
    """Convierte a float validando el mínimo. Salida: float o None si no es número válido."""
    try:
        n = float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    return n if n >= minimo else None


def listar_ingredientes() -> list[dict]:
    """Objetivo: todos los ingredientes con sus parámetros, para administrarlos.
    Entradas: ninguna. Salida: list[dict] ordenada por nombre."""
    asegurar_bd()
    with _conn() as db:
        return [dict(r) for r in db.execute(
            "SELECT nombre, unidad, precio_clp, kcal, grupo, apto_vegetariano, apto_vegano, alergenos "
            "FROM ingredientes ORDER BY nombre").fetchall()]


def usos_de_ingrediente(nombre: str) -> list[str]:
    """Objetivo: recetas que usan un ingrediente (para no borrarlo y dejarlas inconsistentes).
    Entradas: nombre (str). Salida: list[str] — nombres de receta."""
    asegurar_bd()
    with _conn() as db:
        return [r["receta"] for r in db.execute(
            "SELECT receta FROM receta_items WHERE ingrediente = %s ORDER BY receta", (nombre,)).fetchall()]


def guardar_ingrediente(nombre: str, unidad: str, precio_clp, kcal=0, grupo: str = "otro",
                        apto_vegetariano=1, apto_vegano=1, alergenos: str = "") -> dict:
    """Objetivo: crear o actualizar un ingrediente con todos sus parámetros.
    Entradas: nombre y unidad (texto), precio_clp y kcal (número ≥ 0), grupo (de GRUPOS),
    apto_vegetariano/apto_vegano (0|1), alergenos (CSV libre, p. ej. 'gluten,lactosa').
    Salida: dict — {ok: True, nombre} o {ok: False, error}."""
    nombre, unidad = _texto(nombre), _texto(unidad, 20)
    precio, kc = _numero(precio_clp), _numero(kcal)
    grupo = _texto(grupo, 20) or "otro"
    if not nombre:
        return {"ok": False, "error": "El nombre es obligatorio."}
    if not unidad:
        return {"ok": False, "error": "La unidad es obligatoria (g, ml, unidad, diente…)."}
    if precio is None:
        return {"ok": False, "error": "El precio debe ser un número mayor o igual a 0."}
    if kc is None:
        return {"ok": False, "error": "Las kcal deben ser un número mayor o igual a 0."}
    if grupo not in GRUPOS:
        return {"ok": False, "error": f"Grupo inválido. Opciones: {', '.join(GRUPOS)}."}
    # vegano implica vegetariano: si no es apto vegetariano, tampoco puede ser vegano
    veg = 1 if str(apto_vegetariano) in ("1", "True", "true", "on") else 0
    vegano = 1 if str(apto_vegano) in ("1", "True", "true", "on") else 0
    if vegano and not veg:
        return {"ok": False, "error": "Si no es apto vegetariano, no puede ser apto vegano."}
    alerg = ",".join(sorted({a.strip().lower() for a in (alergenos or "").split(",") if a.strip()}))
    asegurar_bd()
    with _conn() as db:
        db.execute("INSERT INTO ingredientes (nombre, unidad, precio_clp, kcal, grupo, "
                   "apto_vegetariano, apto_vegano, alergenos) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) "
                   "ON CONFLICT (nombre) DO UPDATE SET unidad=EXCLUDED.unidad, "
                   "precio_clp=EXCLUDED.precio_clp, kcal=EXCLUDED.kcal, grupo=EXCLUDED.grupo, "
                   "apto_vegetariano=EXCLUDED.apto_vegetariano, apto_vegano=EXCLUDED.apto_vegano, "
                   "alergenos=EXCLUDED.alergenos",
                   (nombre, unidad, precio, kc, grupo, veg, vegano, alerg))
    return {"ok": True, "nombre": nombre}


def borrar_ingrediente(nombre: str) -> dict:
    """Objetivo: borrar un ingrediente, siempre que ninguna receta lo use.
    Entradas: nombre (str). Salida: dict — {ok} o {ok: False, error, usos}."""
    nombre = _texto(nombre)
    usos = usos_de_ingrediente(nombre)
    if usos:
        return {"ok": False, "usos": usos,
                "error": f"No se puede borrar: lo usan {len(usos)} receta(s) ({', '.join(usos[:3])}"
                         f"{'…' if len(usos) > 3 else ''}). Quita primero el ingrediente de esas recetas."}
    with _conn() as db:
        cur = db.execute("DELETE FROM ingredientes WHERE nombre = %s", (nombre,))
        if cur.rowcount == 0:
            return {"ok": False, "error": f"No existe el ingrediente «{nombre}»."}
    return {"ok": True}


def guardar_receta(nombre: str, porciones_base, descripcion: str = "") -> dict:
    """Objetivo: crear o actualizar la cabecera de una receta.
    Entradas: nombre (str), porciones_base (entero ≥ 1), descripcion (str).
    Salida: dict — {ok: True, nombre} o {ok: False, error}."""
    nombre = _texto(nombre)
    desc = _texto(descripcion, 300)
    porciones = _numero(porciones_base, 1)
    if not nombre:
        return {"ok": False, "error": "El nombre de la receta es obligatorio."}
    if porciones is None:
        return {"ok": False, "error": "Las porciones base deben ser un número mayor o igual a 1."}
    asegurar_bd()
    with _conn() as db:
        db.execute("INSERT INTO recetas (nombre, porciones_base, descripcion) VALUES (%s,%s,%s) "
                   "ON CONFLICT (nombre) DO UPDATE SET porciones_base=EXCLUDED.porciones_base, "
                   "descripcion=EXCLUDED.descripcion", (nombre, int(porciones), desc))
    return {"ok": True, "nombre": nombre}


def borrar_receta(nombre: str) -> dict:
    """Objetivo: borrar una receta junto con sus ingredientes asociados.
    Entradas: nombre (str). Salida: dict — {ok} o {ok: False, error}."""
    nombre = _texto(nombre)
    asegurar_bd()
    with _conn() as db:
        db.execute("DELETE FROM receta_items WHERE receta = %s", (nombre,))
        cur = db.execute("DELETE FROM recetas WHERE nombre = %s", (nombre,))
        if cur.rowcount == 0:
            return {"ok": False, "error": f"No existe la receta «{nombre}»."}
    return {"ok": True}


def guardar_item(receta: str, ingrediente: str, cantidad) -> dict:
    """Objetivo: fijar la cantidad de un ingrediente dentro de una receta (lo crea o lo actualiza).
    Entradas: receta e ingrediente (deben existir), cantidad (número > 0, en la unidad del ingrediente).
    Salida: dict — {ok} o {ok: False, error}."""
    receta, ingrediente = _texto(receta), _texto(ingrediente)
    cant = _numero(cantidad)
    if cant is None or cant <= 0:
        return {"ok": False, "error": "La cantidad debe ser un número mayor que 0."}
    asegurar_bd()
    with _conn() as db:
        if not db.execute("SELECT 1 AS x FROM recetas WHERE nombre = %s", (receta,)).fetchone():
            return {"ok": False, "error": f"No existe la receta «{receta}»."}
        if not db.execute("SELECT 1 AS x FROM ingredientes WHERE nombre = %s", (ingrediente,)).fetchone():
            return {"ok": False, "error": f"No existe el ingrediente «{ingrediente}»."}
        # sin clave primaria en receta_items: se reemplaza la fila (sirve igual en PostgreSQL e InMem)
        db.execute("DELETE FROM receta_items WHERE receta = %s AND ingrediente = %s", (receta, ingrediente))
        db.execute("INSERT INTO receta_items (receta, ingrediente, cantidad) VALUES (%s,%s,%s)",
                   (receta, ingrediente, cant))
    return {"ok": True}


def borrar_item(receta: str, ingrediente: str) -> dict:
    """Objetivo: quitar un ingrediente de una receta.
    Entradas: receta, ingrediente. Salida: dict — {ok} o {ok: False, error}."""
    asegurar_bd()
    with _conn() as db:
        cur = db.execute("DELETE FROM receta_items WHERE receta = %s AND ingrediente = %s",
                         (_texto(receta), _texto(ingrediente)))
        if cur.rowcount == 0:
            return {"ok": False, "error": "Ese ingrediente no estaba en la receta."}
    return {"ok": True}


def resumen_catalogo() -> dict:
    """Objetivo: cifras del catálogo para el panel de administración.
    Entradas: ninguna. Salida: dict — {ingredientes, recetas, items, backend, esquema, sin_parametros}."""
    asegurar_bd()
    with _conn() as db:
        n_i = db.execute("SELECT COUNT(*) AS n FROM ingredientes").fetchone()["n"]
        n_r = db.execute("SELECT COUNT(*) AS n FROM recetas").fetchone()["n"]
        n_it = db.execute("SELECT COUNT(*) AS n FROM receta_items").fetchone()["n"]
        sin_p = db.execute("SELECT COUNT(*) AS n FROM ingredientes WHERE kcal = 0").fetchone()["n"]
        huerf = db.execute("SELECT COUNT(*) AS n FROM recetas r WHERE NOT EXISTS "
                           "(SELECT 1 FROM receta_items i WHERE i.receta = r.nombre)").fetchone()["n"]
    e = _ALM.estado()
    return {"ingredientes": n_i, "recetas": n_r, "items": n_it, "sin_kcal": sin_p,
            "recetas_sin_ingredientes": huerf, "backend": e["backend"],
            "durable": e["durable"], "esquema": e.get("esquema", "-")}
