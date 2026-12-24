# --8<-- encabezado-grupo
# Archivo: src/agente_cocinachilena/bd_recetas.py
# Objetivo: Base de conocimiento (PostgreSQL) de recetas chilenas clásicas + costeo.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261110 2013
# Última modificación: 20261203 0230
# --8<-- fin-encabezado-grupo

"""Base de conocimiento (**PostgreSQL**) de recetas chilenas clásicas + costeo.

Idea clave (pedido del usuario): los **precios se guardan en función de la unidad que
usa la receta**, así NO hay que convertir: el costo por ingrediente es una simple
multiplicación `cantidad × precio_unitario`. Para costear una receta para N personas
se escala la cantidad por `N / porciones_base`.

Tablas:
  recetas(nombre, porciones_base, descripcion)
  ingredientes(nombre, unidad, precio_clp, …, merma) -- precio por 1 <unidad> (sin conversión);
                                                     merma = fracción que se pierde al preparar
  receta_items(receta, ingrediente, cantidad)      -- cantidad NETA en la unidad del ingrediente

El costo usa la cantidad **bruta** (`neta / (1 − merma)`): lo que hay que comprar. Con merma 0, que
es como parte todo ingrediente, coincide con la neta.

Persistencia: **PostgreSQL** (`PG_DSN`) con **fallback volátil InMem** si la conexión falla — ver
`src/memoria/almacen.py`. Antes era el archivo `data/recetas_cl.sqlite` (`BD_RECETAS`), ya retirado:
toda la persistencia del proyecto está en PostgreSQL.

La **fuente de verdad del catálogo son los diccionarios `INGREDIENTES` y `RECETAS` de este módulo**: el
catálogo se siembra solo la primera vez (`asegurar_bd`) en el backend activo. Por eso una caída de
Postgres no deja al agente sin datos: siembra el catálogo en memoria y sigue respondiendo. Precios en
CLP, aproximados/simulados.
"""
from __future__ import annotations

import datetime
import difflib
import unicodedata

from dotenv import load_dotenv

from src.memoria.almacen import Almacen

load_dotenv()

_TABLAS = ("recetas", "ingredientes", "receta_items",
           "ingrediente_componentes", "ingrediente_sinonimos")


# Grupos de ingrediente que ofrece el administrador (etiqueta informativa y de filtrado).
GRUPOS = ("carne", "pescado", "marisco", "alga", "lacteo", "huevo", "grasa_animal", "cereal",
          "verdura", "fruta", "legumbre", "condimento", "bebida", "otro")

# Columnas paramétricas que se agregaron a `ingredientes` (antes eran diccionarios en este módulo):
# kcal, grupo, apto_vegetariano, apto_vegano y alergenos. Se administran por el sitio de
# administración; aquí solo quedan como SEMILLA inicial (ver INGREDIENTES/KCAL/CARNICOS más abajo).
_COLS_NUEVAS = (
    ("kcal", "REAL NOT NULL DEFAULT 0"),
    ("grupo", "TEXT NOT NULL DEFAULT 'otro'"),
    ("apto_vegetariano", "INTEGER NOT NULL DEFAULT 1"),
    ("apto_vegano", "INTEGER NOT NULL DEFAULT 1"),
    ("alergenos", "TEXT NOT NULL DEFAULT ''"),
    # E1 · «sin dato» NO es «sin alergenos». Hasta el 2026-11-30 la lista vacia significaba las dos
    # cosas, y el sistema presentaba lo DESCONOCIDO como SEGURO: 30 de los 37 ingredientes tenian el
    # campo vacio. Con alergenos declarados y la lista vacia, el ingrediente NO tiene alergenos. Con
    # 'sin_dato', no se sabe — y entonces no se puede afirmar ausencia de nada.
    ("alergenos_estado", "TEXT NOT NULL DEFAULT 'sin_dato'"),
    # La formula de un producto ELABORADO la decide la marca: lo declarado es lo que ese tipo de
    # producto lleva siempre, y la ficha del proveedor puede agregar mas. No es un tercer estado del
    # dato —el dato lo tenemos— sino quien es la autoridad sobre el resto.
    ("ficha_proveedor", "INTEGER NOT NULL DEFAULT 0"),
    # CAT-A3 · Merma: fracción (0 a MERMA_MAXIMA) que se pierde al preparar el ingrediente (cáscara,
    # hueso, evaporación). La semilla trae un valor POR GRUPO con excepciones por ingrediente: son
    # órdenes de magnitud del oficio, no mediciones de esta cocina, para que el costeo no parta
    # mintiendo por debajo. El DEFAULT de la columna sigue en 0 para una fila que nazca sin dato.
    ("merma", "REAL NOT NULL DEFAULT 0"),
    # CAT-C5 · Vida util y conservacion. 0 significa SIN DATO, no «se vence hoy»: igual que con los
    # alergenos, el valor por omision no puede convertirse en una afirmacion. La comprobacion
    # contra la fecha del evento trata el 0 como «no se».
    ("vida_util_dias", "INTEGER NOT NULL DEFAULT 0"),
    ("conservacion", "TEXT NOT NULL DEFAULT ''"),
    # CAT-A4 · Cuando se actualizo el precio por ultima vez (ISO, vacio = nunca). Un precio sin
    # fecha no se puede declarar vigente, y valorizar con precios viejos es el hallazgo del informe.
    ("precio_actualizado_en", "TEXT NOT NULL DEFAULT ''"),
    # CAT-C3 · gramos por 1 unidad del ingrediente, igual base que kcal. Se INFORMAN, no se juzgan.
    ("carbohidratos_g", "REAL NOT NULL DEFAULT 0"),
    ("azucares_g", "REAL NOT NULL DEFAULT 0"),
)

# Los dos valores posibles de alergenos_estado. No hay un tercero a proposito: o el dato esta
# declarado (y la lista, aunque este vacia, es la verdad) o no se sabe.
ESTADO_DECLARADO = "declarado"
ESTADO_SIN_DATO = "sin_dato"

# CAT-C2 (auditoría AUD-2E9A9EA757, 2026-11-30) · «sin gluten» se decide SOLO por la composición:
# que ningún ingrediente, ni sus componentes, declare gluten. La contaminación cruzada en la cocina
# —utensilios, superficies, frituras compartidas— NO se evalúa, porque depende de cada catering y el
# sistema no tiene ese dato. Afirmar «apto para celíacos» sería afirmar lo que no se controla (§6 de
# la constitución), y es exactamente lo que el auditor marcó como Contradice. Por eso toda receta
# «sin gluten» viaja con este aviso, y ninguna descripción del catálogo puede prometer aptitud.
AVISO_CONTAMINACION_CRUZADA = (
    "Sin ingredientes con gluten según su composición. NO se evalúa la contaminación cruzada "
    "(utensilios, superficies o frituras compartidas en la cocina): para una persona celíaca, la "
    "cocina del catering debe confirmar que la prepara en una línea separada sin gluten.")

# Textos que el catálogo NO puede afirmar en una descripción: prometen aptitud para celíacos.
# Se comparan sobre `_comparable()` (sin tildes ni mayúsculas): «Celíacos» y «celiaco» caen igual.
_PROMESAS_CELIACOS = ("celiac",)

# Descripciones de la semilla que se corrigieron después de sembrar. Un catálogo ya poblado no se
# vuelve a sembrar, así que el arreglo no llegaría solo: se reemplaza SOLO si la descripción sigue
# siendo exactamente la de la semilla vieja. Si alguien la editó en el administrador, se respeta.
_DESCRIPCIONES_CORREGIDAS = {
    "Empanadas de pino sin gluten": (
        "El mismo pino, con masa de premezcla sin gluten: la opción para comensales celíacos.",
        "El mismo pino, con masa de premezcla: sin ingredientes con gluten."),
}

# CAT-A3 · Merma máxima admitida (fracción). Una merma de 1 dejaría la cantidad bruta infinita.
MERMA_MAXIMA = 0.95


# CAT-M3 · CAT-MB3 · el paso a paso de cada receta. El estado nace en `no_se` y NO en una lista
# vacia: «sin pasos» no es «no lleva preparacion», que es la misma forma de «sin dato» no es «sin
# alergenos». Quien firma queda registrado, porque un procedimiento sin autor es un procedimiento
# que nadie se atribuyo.
_COLS_RECETAS = (
    ("pasos_estado", "TEXT NOT NULL DEFAULT 'no_se'"),
    # Para cuantas porciones se escribieron. Las CANTIDADES escalan solas; los PROCEDIMIENTOS no —lo
    # que va al horno en una fuente para 4 va en tandas para 40— asi que el numero viaja con ellos.
    ("pasos_porciones", "INTEGER NOT NULL DEFAULT 0"),
    ("pasos_revisado_por", "TEXT NOT NULL DEFAULT ''"),
    ("pasos_revisado_en", "TEXT NOT NULL DEFAULT ''"),
)


def _ddl(idcol: str = "") -> list[str]:  # noqa: ARG001 - estas tablas no llevan id autoincremental
    """DDL del catálogo (idéntico en PostgreSQL y en el fallback InMem)."""
    cols_extra = ", ".join(f"{c} {t}" for c, t in _COLS_NUEVAS)
    return [
        "CREATE TABLE IF NOT EXISTS recetas (nombre TEXT PRIMARY KEY, porciones_base INTEGER, "
        "descripcion TEXT, categoria TEXT NOT NULL DEFAULT 'fondo', "
        + ", ".join(f"{c} {ti}" for c, ti in _COLS_RECETAS) + ")",
        # CAT-M3 · CAT-MB3 · el paso a paso. El TEXTO vive acá y el ESTADO en `recetas`, igual que
        # los alergenos viven en el ingrediente y su estado al lado: el dato y la confianza que
        # merece son dos cosas distintas, y mezclarlas fue el defecto de los alergenos.
        "CREATE TABLE IF NOT EXISTS receta_pasos (receta TEXT NOT NULL, orden INTEGER NOT NULL, "
        "texto TEXT NOT NULL)",
        f"CREATE TABLE IF NOT EXISTS ingredientes (nombre TEXT PRIMARY KEY, unidad TEXT, "
        f"precio_clp REAL, {cols_extra})",
        "CREATE TABLE IF NOT EXISTS receta_items (receta TEXT NOT NULL, ingrediente TEXT NOT NULL, "
        "cantidad REAL NOT NULL)",
        # E3 · Un ingrediente puede contener otros y HEREDA sus alergenos. Y hereda tambien su
        # incertidumbre: si un componente no tiene dato, el compuesto tampoco lo tiene.
        "CREATE TABLE IF NOT EXISTS ingrediente_componentes (padre TEXT NOT NULL, "
        "hijo TEXT NOT NULL)",
        # E4 · Nombres comerciales y sinonimos -> el ingrediente del catalogo.
        "CREATE TABLE IF NOT EXISTS ingrediente_sinonimos (sinonimo TEXT PRIMARY KEY, "
        "ingrediente TEXT NOT NULL)",
    ]


_ALM = Almacen("recetas", _ddl)
_conn = _ALM.conn

# Catálogo ya verificado/sembrado en este proceso, por backend ('pg' | 'mem'): evita un COUNT por lectura.
_SEMBRADO: dict[str, bool] = {}

# nombre -> (unidad, precio_clp, kcal_por_unidad, grupo, veget., vegano, alergenos, ficha_proveedor)
#
# UNA tabla, no cinco diccionarios paralelos. Antes la unidad/precio, las kcal, lo carnico, lo animal
# y el gluten vivian en cinco estructuras separadas sobre los MISMOS ingredientes, y agregar uno
# obligaba a tocar las cinco: la forma exacta de los tres defectos de listas paralelas que ya costaron
# tiempo en este proyecto. Al 2026-11-30 se consolidaron; los conjuntos siguen existiendo, derivados.
#
# SOBRE LOS ALERGENOS, que es el dato que puede dañar a una persona:
#   · Vocabulario: el del Reglamento Sanitario de los Alimentos (DS 977, art. 107) mas sesamo y
#     mostaza, habituales en catering -> gluten, lactosa, huevo, pescado, crustaceos, moluscos,
#     soya, mani, frutos_secos, sesamo, mostaza, sulfitos, apio.
#   · Lo que se declara es la composicion INHERENTE del alimento. En un alimento integro —una papa,
#     una cebolla, un trozo de posta— eso es una propiedad del alimento y se puede afirmar.
#   · En un producto ELABORADO la formula la decide la marca, y ahi `ficha_proveedor=True`: lo
#     declarado es lo que ese tipo de producto lleva siempre, y la ficha del proveedor puede agregar
#     mas. El flag no es un adorno: es lo que hace honesto declarar una lista corta.
#   · Ante la duda en un elaborado, SE DECLARA el alergeno. Las dos equivocaciones no cuestan lo
#     mismo: declarar de mas saca un plato de un menu; declarar de menos manda a alguien al hospital.
# CAT-A4 · Cuando se revisaron los precios de la semilla. Es lo que permite decir si un precio esta
# vigente: sin fecha no se puede afirmar, y valorizar con precios viejos es el hallazgo del informe.
FECHA_PRECIOS = "2026-11-30"

# Dias tras los cuales un precio se considera VIEJO y el sistema lo avisa. No lo bloquea: un precio
# viejo sigue sirviendo para estimar, lo que no se puede es presentarlo como vigente sin decirlo.
DIAS_PRECIO_VIGENTE = 30

# El VOCABULARIO de alérgenos, declarado. Hasta el 2026-12-02 vivía en un comentario, y por eso nada
# lo validaba: la columna era texto libre. Un tipeo convertía un alérgeno en uno nuevo que ningún
# filtro reconoce, y el efecto medido es el peor posible — un ingrediente con «glutem» hacía que su
# receta saliera `sin_gluten: si` con `dato_de_alergenos_completo: True`. **El sistema le afirmaba a
# una persona celíaca que no lleva gluten.** Es la familia de R-11: una declaración que parece
# completa y afirma seguridad.
#
# Son los del Reglamento Sanitario de los Alimentos de Chile (DS 977/96, art. 107) más sésamo y
# mostaza, habituales en catering. Agregar uno es una decisión de seguridad alimentaria: va acá, y la
# prueba que recorre el catálogo lo exige.
ALERGENOS_RSA = ("gluten", "lactosa", "huevo", "pescado", "crustaceos", "moluscos", "soya",
                 "mani", "frutos_secos", "sesamo", "mostaza", "sulfitos", "apio")

CATALOGO: dict[str, tuple[str, float, float, str, int, int, str, bool]] = {
    # --- cereales y masas ---
    "harina":              ("g", 1.1, 3.6, "cereal", 1, 1, "gluten", False),
    "harina sin gluten":   ("g", 4.5, 3.5, "cereal", 1, 1, "", True),
    "sémola":              ("g", 2.5, 3.6, "cereal", 1, 1, "gluten", False),
    "avena":               ("g", 3.0, 3.9, "cereal", 1, 1, "gluten", True),
    "fideos":              ("g", 2.0, 3.6, "cereal", 1, 1, "gluten", True),
    "pancutras":           ("g", 2.0, 2.8, "cereal", 1, 0, "gluten,huevo", True),
    "pan de completo":     ("unidad", 250.0, 180.0, "cereal", 1, 0, "gluten,soya,lactosa", True),
    "arroz":               ("g", 1.5, 3.6, "cereal", 1, 1, "", False),
    "quinoa":              ("g", 6.0, 3.7, "cereal", 1, 1, "", False),
    "mote":                ("g", 3.0, 3.6, "cereal", 1, 1, "gluten", False),
    "marraqueta":          ("unidad", 350.0, 200.0, "cereal", 1, 1, "gluten,soya", True),
    # La hallulla lleva materia grasa y, en la industrial, suero de leche. Queda vegetariana pero
    # no vegana, y con ficha: si la grasa es manteca de cerdo, tampoco es vegetariana.
    "hallulla":            ("unidad", 300.0, 230.0, "cereal", 1, 0, "gluten,soya,lactosa", True),
    # Los discos de empanada comprados suelen llevar manteca y suero: ni veganos ni vegetarianos.
    "masa de empanada":    ("unidad", 220.0, 150.0, "cereal", 0, 0, "gluten,soya,lactosa", True),
    "maicena":             ("g", 3.0, 3.8, "cereal", 1, 1, "", True),
    "chuchoca":            ("g", 4.0, 3.6, "cereal", 1, 1, "", True),
    # --- carnes ---
    "carne molida":        ("g", 8.0, 2.5, "carne", 0, 0, "", False),
    "posta de vacuno":     ("g", 9.0, 1.4, "carne", 0, 0, "", False),
    "costillar de cerdo":  ("g", 7.0, 2.9, "carne", 0, 0, "", False),
    "trutro de pollo":     ("g", 4.5, 2.1, "carne", 0, 0, "", False),
    "pechuga de pollo":    ("g", 6.0, 1.65, "carne", 0, 0, "", False),
    "charqui":             ("g", 20.0, 4.1, "carne", 0, 0, "", True),
    "longaniza":           ("g", 7.0, 3.0, "carne", 0, 0, "gluten,soya,lactosa", True),
    "vienesa":             ("unidad", 300.0, 150.0, "carne", 0, 0, "gluten,soya,lactosa", True),
    # La prieta chilena suele llevar miga de pan o arroz (gluten), proteina de soya y, en varias
    # recetas del sur, nuez.
    "prieta":              ("unidad", 900.0, 310.0, "carne", 0, 0, "gluten,soya,frutos_secos", True),
    "arrollado de huaso":  ("g", 11.0, 2.6, "carne", 0, 0, "sulfitos,soya", True),
    # --- pescados y mariscos ---
    "congrio":             ("g", 12.0, 1.0, "pescado", 0, 0, "pescado", False),
    "reineta":             ("g", 9.0, 0.9, "pescado", 0, 0, "pescado", False),
    "merluza":             ("g", 7.0, 0.8, "pescado", 0, 0, "pescado", False),
    "salmón":              ("g", 14.0, 2.0, "pescado", 0, 0, "pescado", False),
    "jaiba":               ("g", 14.0, 0.9, "marisco", 0, 0, "crustaceos", False),
    "camarón":             ("g", 18.0, 1.0, "marisco", 0, 0, "crustaceos", False),
    "machas":              ("g", 16.0, 0.8, "marisco", 0, 0, "moluscos", False),
    "choritos":            ("g", 7.0, 0.9, "marisco", 0, 0, "moluscos", False),
    "almejas":             ("g", 10.0, 0.7, "marisco", 0, 0, "moluscos", False),
    "locos":               ("g", 30.0, 1.0, "marisco", 0, 0, "moluscos", False),
    "ostión":              ("g", 22.0, 0.9, "marisco", 0, 0, "moluscos", False),
    # El piure no es molusco ni crustaceo —es un tunicado— y el vocabulario del RSA no lo nombra.
    # Se declara `moluscos`, que es la aproximacion segura: quien evita mariscos lo evita igual.
    "piure":               ("g", 9.0, 0.9, "marisco", 0, 0, "moluscos", False),
    "cochayuyo":           ("g", 8.0, 2.0, "alga", 1, 1, "", False),
    # --- lacteos y huevo ---
    "leche":               ("ml", 1.2, 0.6, "lacteo", 1, 0, "lactosa", False),
    "queso":               ("g", 9.0, 3.5, "lacteo", 1, 0, "lactosa", True),
    "queso parmesano":     ("g", 18.0, 4.3, "lacteo", 1, 0, "lactosa,huevo", True),
    "mantequilla":         ("g", 8.0, 7.2, "lacteo", 1, 0, "lactosa", True),
    "crema":               ("ml", 5.0, 3.4, "lacteo", 1, 0, "lactosa", True),
    "leche condensada":    ("g", 6.0, 3.2, "lacteo", 1, 0, "lactosa", True),
    "manjar":              ("g", 7.0, 3.1, "lacteo", 1, 0, "lactosa", True),
    "huevo":               ("unidad", 200.0, 78.0, "huevo", 1, 0, "huevo", False),
    "mayonesa":            ("g", 5.0, 6.8, "huevo", 1, 0, "huevo,mostaza,soya", True),
    "manteca":             ("g", 4.0, 9.0, "grasa_animal", 0, 0, "", True),
    # --- verduras ---
    "cebolla":             ("unidad", 300.0, 40.0, "verdura", 1, 1, "", False),
    "ajo":                 ("diente", 50.0, 4.0, "verdura", 1, 1, "", False),
    "choclo":              ("unidad", 500.0, 120.0, "verdura", 1, 1, "", False),
    "papa":                ("g", 1.2, 0.8, "verdura", 1, 1, "", False),
    "zapallo":             ("g", 1.5, 0.4, "verdura", 1, 1, "", False),
    "zapallo italiano":    ("unidad", 400.0, 30.0, "verdura", 1, 1, "", False),
    "zanahoria":           ("unidad", 200.0, 40.0, "verdura", 1, 1, "", False),
    "betarraga":           ("unidad", 250.0, 45.0, "verdura", 1, 1, "", False),
    "repollo":             ("unidad", 600.0, 100.0, "verdura", 1, 1, "", False),
    "lechuga":             ("unidad", 500.0, 30.0, "verdura", 1, 1, "", False),
    "espinaca":            ("g", 4.0, 0.23, "verdura", 1, 1, "", False),
    "pimentón":            ("unidad", 400.0, 30.0, "verdura", 1, 1, "", False),
    "ají verde":           ("unidad", 150.0, 15.0, "verdura", 1, 1, "", False),
    "poroto verde":        ("g", 3.0, 0.3, "verdura", 1, 1, "", False),
    # El apio es alergeno declarable por el RSA, y es el que mas sorprende en una cocina.
    "apio":                ("unidad", 400.0, 15.0, "verdura", 1, 1, "apio", False),
    "albahaca":            ("g", 20.0, 0.2, "verdura", 1, 1, "", False),
    "cilantro":            ("g", 15.0, 0.2, "verdura", 1, 1, "", False),
    "perejil":             ("g", 15.0, 0.2, "verdura", 1, 1, "", False),
    # --- legumbres ---
    "porotos":             ("g", 3.0, 3.3, "legumbre", 1, 1, "", False),
    "lentejas":            ("g", 2.5, 3.5, "legumbre", 1, 1, "", False),
    "garbanzos":           ("g", 4.0, 3.6, "legumbre", 1, 1, "", False),
    "arvejas":             ("g", 3.5, 0.8, "legumbre", 1, 1, "", False),
    "maní":                ("g", 7.0, 5.7, "legumbre", 1, 1, "mani", False),
    # --- frutas y frutos secos ---
    "tomate":              ("unidad", 350.0, 20.0, "fruta", 1, 1, "", False),
    "palta":               ("unidad", 800.0, 240.0, "fruta", 1, 1, "", False),
    "limón":               ("unidad", 150.0, 20.0, "fruta", 1, 1, "", False),
    "manzana":             ("unidad", 350.0, 95.0, "fruta", 1, 1, "", False),
    "frambuesa":           ("g", 12.0, 0.52, "fruta", 1, 1, "", False),
    "aceitunas":           ("unidad", 80.0, 5.0, "fruta", 1, 1, "sulfitos", True),
    "pasas":               ("g", 6.0, 3.0, "fruta", 1, 1, "sulfitos", True),
    "huesillo":            ("unidad", 120.0, 90.0, "fruta", 1, 1, "sulfitos", True),
    "nueces":              ("g", 14.0, 6.5, "fruta", 1, 1, "frutos_secos", False),
    "almendras":           ("g", 16.0, 5.8, "fruta", 1, 1, "frutos_secos", False),
    "coco rallado":        ("g", 13.0, 6.6, "fruta", 1, 1, "sulfitos", True),
    # --- condimentos, grasas y bebidas ---
    "aceite":              ("ml", 3.0, 8.8, "condimento", 1, 1, "", True),
    "aceite de oliva":     ("ml", 8.0, 8.8, "condimento", 1, 1, "", False),
    # El azucar es un producto ELABORADO y su refinado lo decide la marca: parte de la azucar
    # blanca se filtra con CARBON DE HUESO, de origen animal, y parte no. Por composicion es
    # vegetal —y por eso `apto_vegano=1` se queda— pero **afirmarlo sin la ficha del proveedor
    # es afirmar sobre un proceso que no conocemos**. La chancaca ya estaba marcada asi; el
    # azucar no, y era una inconsistencia nuestra: el criterio escrito arriba dice que un
    # elaborado lleva `ficha_proveedor=True`.
    #
    # Lo encontro una auditoria (AUD-FB71B11D13) por el camino equivocado —afirmo que «el
    # azucar es un ingrediente de origen animal», que es falso— pero la pregunta de fondo era
    # legitima y nuestra respuesta no la contemplaba.
    "azúcar":              ("g", 1.3, 4.0, "condimento", 1, 1, "", True),
    "miel":                ("g", 12.0, 3.0, "condimento", 1, 0, "", False),
    "sal":                 ("g", 1.0, 0.0, "condimento", 1, 1, "", False),
    "pimienta":            ("g", 60.0, 2.5, "condimento", 1, 1, "", False),
    "comino":              ("g", 30.0, 3.8, "condimento", 1, 1, "", False),
    "orégano":             ("g", 25.0, 2.6, "condimento", 1, 1, "", False),
    "canela":              ("g", 40.0, 2.5, "condimento", 1, 1, "", False),
    "merkén":              ("g", 40.0, 3.0, "condimento", 1, 1, "", True),
    "sésamo":              ("g", 15.0, 5.7, "condimento", 1, 1, "sesamo", False),
    "vinagre":             ("ml", 2.5, 0.2, "condimento", 1, 1, "sulfitos", True),
    "mostaza":             ("g", 8.0, 0.7, "condimento", 1, 1, "mostaza,sulfitos", True),
    # La salsa de soya corriente se fermenta CON TRIGO: es una de las trampas de una cocina sin
    # gluten, porque el nombre no lo sugiere.
    "salsa de soya":       ("ml", 9.0, 0.6, "condimento", 1, 1, "soya,gluten", True),
    "chancaca":            ("g", 5.0, 3.5, "condimento", 1, 1, "sulfitos", True),
    "polvos de hornear":   ("g", 20.0, 0.5, "condimento", 1, 1, "", True),
    # El cubo de caldo es la trampa clasica de una cocina «sin gluten»: suele llevar gluten, apio y
    # soya, y nadie lo piensa como ingrediente. Se declara en la direccion segura.
    "caldo de verduras":   ("g", 30.0, 2.5, "condimento", 1, 1, "gluten,apio,soya", True),
    # Separado del de verduras: «caldo de pollo» era un SINONIMO del vegano, asi que una consulta
    # por caldo de pollo resolvia a un ingrediente marcado apto vegano. Lo encontro la revision
    # externa del 2026-11-30; es el tipo de error que un sinonimo mal puesto produce en silencio.
    "caldo de pollo":      ("g", 30.0, 2.5, "condimento", 0, 0, "gluten,apio,soya", True),
    "vino tinto":          ("ml", 2.0, 0.85, "bebida", 1, 1, "sulfitos", True),
    "vino blanco":         ("ml", 2.0, 0.82, "bebida", 1, 1, "sulfitos", True),
    "bebida de almendras": ("ml", 3.5, 0.15, "bebida", 1, 1, "frutos_secos", True),
}

# nombre -> (porciones_base, descripcion, [(ingrediente, cantidad), ...])
#
# El surtido cubre a proposito los tipos de comensal que atiende un servicio de catering: vegano,
# vegetariano, celiaco, sin lactosa, alergico a frutos secos/mani, quien no come pescado ni mariscos,
# y quien si. Las cantidades y las descripciones son nuestras; los nombres de los platos son los
# que se usan en Chile.
RECETAS: dict[str, tuple[int, str, list[tuple[str, float]]]] = {
    # ---------- fondos y guisos con carne ----------
    "Empanadas de pino con masa de trigo": (6, "Empanadas al horno rellenas de pino (carne, cebolla, huevo, aceituna).",
        [("harina", 500), ("carne molida", 300), ("cebolla", 3), ("huevo", 3), ("aceitunas", 6), ("pasas", 30), ("comino", 5), ("aceite", 50)]),
    "Empanadas de pino sin gluten": (6, "El mismo pino, con masa de premezcla: sin ingredientes con gluten.",
        [("harina sin gluten", 500), ("carne molida", 300), ("cebolla", 3), ("huevo", 3), ("aceitunas", 6), ("comino", 5), ("aceite", 60)]),
    "Empanadas de queso": (6, "Empanadas fritas de queso.",
        [("harina", 500), ("queso", 400), ("aceite", 400), ("sal", 8)]),
    "Pastel de choclo": (4, "Pastel de choclo con pino de carne y pollo.",
        [("choclo", 6), ("carne molida", 400), ("trutro de pollo", 300), ("cebolla", 2), ("huevo", 3), ("albahaca", 10), ("azúcar", 20)]),
    "Cazuela de vacuno": (4, "Cazuela con posta, papa, zapallo y choclo.",
        [("posta de vacuno", 500), ("papa", 600), ("zapallo", 400), ("choclo", 2), ("zanahoria", 2), ("arroz", 60), ("cilantro", 15)]),
    "Cazuela de ave": (4, "Cazuela de pollo con papa, zapallo y choclo. Sin gluten y sin lácteos.",
        [("trutro de pollo", 600), ("papa", 600), ("zapallo", 400), ("choclo", 2), ("zanahoria", 2), ("arroz", 60), ("cilantro", 15)]),
    "Carbonada": (4, "Sopa-guiso de carne en cubos con verduras y arroz.",
        [("posta de vacuno", 300), ("papa", 400), ("zapallo", 300), ("choclo", 1), ("zanahoria", 1), ("arroz", 50), ("poroto verde", 150)]),
    "Charquicán de vacuno": (4, "Guiso de carne con papa y zapallo, con huevo frito.",
        [("posta de vacuno", 300), ("papa", 500), ("zapallo", 400), ("cebolla", 1), ("choclo", 1), ("huevo", 4)]),
    "Carne mechada": (6, "Posta mechada al jugo con zanahoria, cocida lento en vino tinto.",
        [("posta de vacuno", 900), ("zanahoria", 3), ("cebolla", 2), ("ajo", 4), ("vino tinto", 200), ("comino", 5), ("aceite", 40)]),
    "Valdiviano": (4, "Sopa sureña de charqui con cebolla y huevo escalfado.",
        [("charqui", 300), ("cebolla", 3), ("papa", 400), ("huevo", 4), ("orégano", 5), ("aceite", 30)]),
    "Tomaticán de vacuno": (4, "Guiso de carne con tomate, cebolla y choclo.",
        [("posta de vacuno", 300), ("tomate", 4), ("cebolla", 2), ("choclo", 1), ("huevo", 2)]),
    "Chorrillana": (4, "Papas fritas con carne, cebolla y huevo.",
        [("papa", 800), ("posta de vacuno", 400), ("cebolla", 2), ("huevo", 4), ("aceite", 200)]),
    "Ajiaco": (4, "Sopa de carne con papas en rodajas y huevo.",
        [("posta de vacuno", 300), ("papa", 500), ("cebolla", 2), ("huevo", 4), ("ají verde", 1), ("comino", 5)]),
    "Pantrucas": (4, "Sopa con láminas de masa (pancutras) y carne.",
        [("pancutras", 300), ("posta de vacuno", 200), ("cebolla", 1), ("zanahoria", 1), ("huevo", 2), ("cilantro", 10)]),
    "Lentejas con longaniza": (4, "Guiso de lentejas con longaniza.",
        [("lentejas", 400), ("longaniza", 200), ("cebolla", 1), ("zanahoria", 1), ("papa", 300)]),
    "Porotos con riendas": (4, "Porotos con fideos, zapallo y longaniza.",
        [("porotos", 500), ("fideos", 200), ("zapallo", 300), ("cebolla", 1), ("longaniza", 200), ("aceite", 30)]),
    "Completo italiano": (4, "Completo con palta, tomate y mayonesa (colores de la bandera italiana).",
        [("pan de completo", 4), ("vienesa", 4), ("palta", 2), ("tomate", 2), ("mayonesa", 100)]),
    # ---------- pescados y mariscos ----------
    "Caldillo de congrio": (4, "Caldillo de congrio con papa y verduras.",
        [("congrio", 600), ("papa", 400), ("cebolla", 2), ("zanahoria", 1), ("tomate", 2), ("vino tinto", 100)]),
    "Caldillo de reineta": (4, "Caldillo de reineta con papa, tomate y cilantro.",
        [("reineta", 600), ("papa", 400), ("cebolla", 2), ("zanahoria", 1), ("tomate", 2), ("cilantro", 15), ("vino blanco", 100)]),
    "Paila marina": (4, "Paila de pescado y mariscos surtidos en caldo caliente.",
        [("merluza", 300), ("choritos", 300), ("almejas", 200), ("camarón", 150), ("cebolla", 1), ("zanahoria", 1), ("vino blanco", 150), ("cilantro", 15)]),
    "Chupe de jaiba": (4, "Chupe gratinado de jaiba con pan remojado en leche y queso.",
        [("jaiba", 500), ("pan de completo", 2), ("leche", 400), ("queso", 150), ("cebolla", 1), ("mantequilla", 60)]),
    "Machas a la parmesana": (4, "Machas gratinadas con queso parmesano y vino blanco.",
        [("machas", 500), ("queso parmesano", 150), ("mantequilla", 60), ("vino blanco", 100), ("limón", 1)]),
    "Pulmay": (6, "Mariscos, carnes y papas cocidos juntos al vapor, el curanto en olla.",
        [("choritos", 600), ("almejas", 400), ("papa", 800), ("longaniza", 300), ("costillar de cerdo", 600), ("cebolla", 2), ("vino blanco", 200)]),
    "Mariscal": (4, "Mariscos crudos surtidos con cebolla, limón y cilantro.",
        [("machas", 300), ("almejas", 300), ("choritos", 300), ("cebolla", 2), ("limón", 4), ("cilantro", 20)]),
    "Salmón al horno con quinoa": (4, "Salmón al horno con limón, sobre quinoa graneada. Sin gluten ni lácteos.",
        [("salmón", 600), ("quinoa", 300), ("limón", 2), ("aceite de oliva", 40), ("perejil", 15), ("sal", 8)]),
    # ---------- veganos y vegetarianos ----------
    "Charquicán de cochayuyo (sin carne)": (4, "Charquicán de vacuno vegano: cochayuyo en vez de carne, con papa y zapallo.",
        [("cochayuyo", 300), ("papa", 500), ("zapallo", 400), ("cebolla", 1), ("choclo", 1), ("ajo", 3), ("merkén", 5), ("aceite", 40)]),
    "Porotos granados": (4, "Porotos con mazamorra de choclo y zapallo.",
        [("porotos", 500), ("zapallo", 300), ("choclo", 2), ("cebolla", 1), ("albahaca", 10)]),
    "Porotos hallados veganos": (4, "Porotos con zapallo y choclo, sin nada de origen animal.",
        [("porotos", 500), ("zapallo", 300), ("choclo", 2), ("cebolla", 1), ("albahaca", 10), ("aceite", 40)]),
    "Quinoa guisada con porotos": (4, "Guiso de quinoa con porotos y pimentón. Vegano y sin gluten.",
        [("quinoa", 300), ("porotos", 300), ("pimentón", 1), ("cebolla", 1), ("ajo", 3), ("tomate", 2), ("aceite de oliva", 40)]),
    "Tomaticán vegetariano": (4, "Tomaticán de vacuno sin carne, con choclo y papa.",
        [("tomate", 5), ("choclo", 2), ("cebolla", 2), ("papa", 400), ("albahaca", 10), ("aceite", 40)]),
    "Lentejas vegetarianas": (4, "Guiso de lentejas con verduras, sin carne.",
        [("lentejas", 400), ("zanahoria", 2), ("cebolla", 1), ("papa", 300), ("pimentón", 1), ("aceite", 40)]),
    "Sopa de lentejas con espinaca": (4, "Sopa de lentejas con espinaca y apio. Vegana y sin gluten.",
        [("lentejas", 300), ("espinaca", 200), ("zanahoria", 2), ("cebolla", 1), ("apio", 1), ("aceite de oliva", 30)]),
    "Garbanzos guisados": (4, "Garbanzos con zapallo y pimentón, guiso vegano.",
        [("garbanzos", 400), ("zapallo", 300), ("pimentón", 1), ("cebolla", 1), ("ajo", 3), ("aceite de oliva", 40)]),
    "Porotos verdes con pimentón y almendras": (4, "Porotos verdes salteados con pimentón y almendras tostadas.",
        [("poroto verde", 500), ("pimentón", 1), ("almendras", 80), ("ajo", 2), ("aceite de oliva", 40)]),
    "Tortilla de zapallo italiano": (4, "Tortilla de zapallo italiano al sartén, con queso.",
        [("zapallo italiano", 3), ("huevo", 6), ("cebolla", 1), ("queso", 100), ("aceite", 30)]),
    "Humitas": (6, "Humitas de choclo molido cocidas en sus hojas.",
        [("choclo", 8), ("cebolla", 1), ("albahaca", 10), ("manteca", 50)]),
    "Ensalada de quinoa con palta": (4, "Ensalada fría de quinoa con palta y tomate. Vegana y sin gluten.",
        [("quinoa", 300), ("palta", 2), ("tomate", 3), ("limón", 2), ("aceite de oliva", 40), ("cilantro", 15)]),
    "Ensalada chilena": (4, "Tomate y cebolla pluma con cilantro.",
        [("tomate", 4), ("cebolla", 2), ("cilantro", 15), ("aceite", 20)]),
    "Ensalada de betarraga": (4, "Betarraga cocida con cebolla y perejil.",
        [("betarraga", 3), ("cebolla", 1), ("perejil", 15), ("aceite de oliva", 30), ("vinagre", 20)]),
    "Ensalada a la chilena de repollo": (4, "Repollo y zanahoria rallados con limón.",
        [("repollo", 1), ("zanahoria", 2), ("limón", 2), ("aceite de oliva", 30)]),
    "Pebre": (8, "Salsa fresca de tomate, cebolla, cilantro y ají.",
        [("tomate", 2), ("cebolla", 1), ("cilantro", 20), ("ají verde", 2), ("aceite", 30)]),
    "Chancho en piedra (salsa de tomate, sin carne)": (6, "Salsa de tomate molido con ajo y ají, en mortero.",
        [("tomate", 5), ("ajo", 4), ("ají verde", 2), ("cebolla", 1), ("aceite de oliva", 40), ("sal", 5)]),
    "Arroz graneado": (4, "Arroz graneado a la chilena con cebolla y zanahoria.",
        [("arroz", 400), ("cebolla", 1), ("aceite", 30), ("zanahoria", 1)]),
    "Puré de papas": (4, "Puré de papas con leche y mantequilla.",
        [("papa", 1000), ("leche", 200), ("mantequilla", 60), ("sal", 8)]),
    # ---------- panadería y frituras ----------
    "Sopaipillas fritas": (6, "Sopaipillas fritas de zapallo fritas.",
        [("harina", 500), ("zapallo", 300), ("manteca", 80), ("polvos de hornear", 10), ("aceite", 300)]),
    "Pan amasado": (8, "Pan amasado de greda, con manteca.",
        [("harina", 1000), ("manteca", 150), ("polvos de hornear", 20), ("sal", 15)]),
    "Milcao": (6, "Milcao chilote de papa cruda y cocida.",
        [("papa", 1200), ("harina", 150), ("manteca", 80), ("sal", 10)]),
    "Picarones": (8, "Picarones de zapallo fritos, bañados en almíbar. Sin lácteos ni huevo.",
        [("harina", 600), ("zapallo", 400), ("polvos de hornear", 15), ("azúcar", 200), ("aceite", 400)]),
    # ---------- postres y bebidas ----------
    "Leche asada": (6, "Postre horneado de leche, huevo y azúcar.",
        [("leche", 1000), ("huevo", 6), ("azúcar", 200)]),
    "Arroz con leche de vaca": (6, "Arroz cocido en leche con canela. Sin gluten.",
        [("arroz", 250), ("leche", 1000), ("azúcar", 150), ("canela", 5)]),
    "Sémola con leche": (6, "Sémola cocida en leche con canela.",
        [("sémola", 200), ("leche", 1000), ("azúcar", 150), ("canela", 5)]),
    "Calzones rotos": (8, "Masa frita espolvoreada con azúcar flor.",
        [("harina", 500), ("huevo", 3), ("azúcar", 150), ("manteca", 80), ("polvos de hornear", 10), ("aceite", 400)]),
    "Kuchen de frambuesa": (8, "Kuchen del sur con frambuesas.",
        [("harina", 400), ("mantequilla", 200), ("huevo", 3), ("azúcar", 200), ("frambuesa", 500), ("leche", 100)]),
    "Torta de tres leches": (10, "Bizcocho empapado en tres leches.",
        [("harina", 300), ("huevo", 6), ("leche", 400), ("leche condensada", 400), ("crema", 300), ("azúcar", 200)]),
    "Alfajores de hojarasca": (12, "Alfajores de hojarasca rellenos con manjar y nueces.",
        [("harina", 500), ("huevo", 4), ("mantequilla", 150), ("manjar", 400), ("nueces", 150)]),
    "Pie de limón": (8, "Pie de limón con base de masa y merengue.",
        [("harina", 300), ("mantequilla", 150), ("huevo", 5), ("limón", 6), ("leche condensada", 400), ("azúcar", 150)]),
    "Mote con huesillo": (6, "Bebida de mote de trigo con huesillos y jugo dulce.",
        [("mote", 200), ("huesillo", 12), ("azúcar", 150)]),
    "Vino navegado": (6, "Vino tinto caliente con azúcar, canela y naranja o manzana.",
        [("vino tinto", 1000), ("azúcar", 120), ("canela", 10), ("manzana", 2)]),
    # ---------- los que cierran la cobertura de alergenos y de comensal ----------
    "Pollo al jugo con arvejas": (4, "Pechuga al jugo con arvejas y zanahoria. OJO: el caldo concentrado lleva gluten, apio y soya.",
        [("pechuga de pollo", 700), ("arvejas", 300), ("zanahoria", 2), ("cebolla", 1), ("caldo de verduras", 20), ("aceite", 30), ("pimienta", 3)]),
    "Ensalada surtida": (4, "Lechuga, tomate y zanahoria con aliño de oliva y limón. Vegana y sin gluten.",
        [("lechuga", 1), ("tomate", 3), ("zanahoria", 2), ("aceite de oliva", 40), ("limón", 2), ("sal", 5)]),
    "Locos mayo": (4, "Locos cocidos con mayonesa, sobre hojas de lechuga.",
        [("locos", 400), ("mayonesa", 150), ("lechuga", 1), ("limón", 2)]),
    "Mazamorra de avena con miel": (4, "Avena cocida en leche con miel y canela.",
        [("avena", 250), ("leche", 800), ("miel", 100), ("canela", 5)]),
    "Barritas de maní y sésamo": (10, "Barritas de maní, sésamo y avena con miel. Tres alérgenos a la vez: etiquetar bien.",
        [("maní", 250), ("sésamo", 100), ("avena", 200), ("miel", 150)]),
    "Arroz con leche de almendras": (6, "Arroz con leche de vaca en versión vegana, con bebida de almendras.",
        [("arroz", 250), ("bebida de almendras", 1000), ("azúcar", 150), ("canela", 5)]),
    # ---------- las que usan los ingredientes que pidió la revisión externa ----------
    "Choripán": (4, "Longaniza a la parrilla en marraqueta, con pebre.",
        [("marraqueta", 4), ("longaniza", 400), ("tomate", 1), ("cebolla", 1), ("cilantro", 10), ("ají verde", 1)]),
    "Sándwich de arrollado en hallulla": (4, "Arrollado de huaso en hallulla, con tomate y palta.",
        [("hallulla", 4), ("arrollado de huaso", 400), ("tomate", 2), ("palta", 1), ("mayonesa", 60)]),
    "Prietas con puré": (4, "Prietas a la parrilla con puré de papas.",
        [("prieta", 4), ("papa", 800), ("leche", 200), ("mantequilla", 50)]),
    "Cazuela de cerdo con chuchoca": (4, "Cazuela de costillar espesada con chuchoca.",
        [("costillar de cerdo", 600), ("chuchoca", 150), ("papa", 400), ("zapallo", 300), ("choclo", 1), ("cilantro", 10)]),
    "Empanadas de mariscos": (6, "Empanadas fritas de camarón y queso, con discos de masa comprados.",
        [("masa de empanada", 12), ("camarón", 300), ("queso", 200), ("cebolla", 1), ("vino blanco", 50), ("aceite", 300)]),
    "Ostiones a la parmesana": (4, "Ostiones gratinados con queso parmesano y vino blanco.",
        [("ostión", 500), ("queso parmesano", 150), ("mantequilla", 60), ("vino blanco", 80), ("limón", 1)]),
    "Arroz con mariscos": (4, "Arroz con piure, choritos y camarón.",
        [("arroz", 400), ("piure", 150), ("choritos", 300), ("camarón", 200), ("cebolla", 1), ("pimentón", 1), ("vino blanco", 100)]),
    "Salmón marinado en soya y merkén": (4, "Salmón marinado en salsa de soya con merkén. OJO: la salsa de soya lleva trigo.",
        [("salmón", 600), ("salsa de soya", 60), ("merkén", 5), ("limón", 2), ("aceite de oliva", 30)]),
    "Ensalada con aderezo de mostaza y miel": (4, "Ensalada verde con aderezo de mostaza y miel.",
        [("lechuga", 1), ("tomate", 2), ("zanahoria", 2), ("mostaza", 30), ("miel", 30), ("aceite de oliva", 40), ("vinagre", 20)]),
    "Alfajores de maicena": (12, "Alfajores de maicena rellenos con manjar y orillados en coco.",
        [("maicena", 300), ("harina", 150), ("mantequilla", 150), ("huevo", 3), ("manjar", 400), ("coco rallado", 100)]),
    "Sopaipillas pasadas": (6, "Sopaipillas fritas en almíbar de chancaca con canela.",
        [("harina", 500), ("zapallo", 300), ("manteca", 80), ("chancaca", 300), ("canela", 5), ("aceite", 300)]),
    "Arroz a la valenciana chilena": (4, "Arroz con pollo y verduras, con caldo de ave.",
        [("arroz", 400), ("pechuga de pollo", 500), ("caldo de pollo", 20), ("arvejas", 200), ("pimentón", 1), ("cebolla", 1), ("aceite", 40)]),
}

# Categoria de cada receta en un menu de catering. Hace falta para CAT-M1 («se omite un plato del
# menu solicitado»): sin esto no se puede verificar que una entrega cubra «entrada, fondo, postre».
#
# La clasificacion la hizo el agente y es revisable: una empanada puede ser entrada o fondo segun
# la casa. Lo que NO es opinable es que cada receta tenga exactamente una, y eso tiene prueba.
CATEGORIAS = ("entrada", "fondo", "acompanamiento", "postre", "bebida", "salsa", "pan")

CATEGORIA_RECETA: dict[str, str] = {
    # --- entradas: ensaladas, mariscos frios y empanadas ---
    "Ensalada a la chilena de repollo": "entrada",
    "Ensalada chilena": "entrada",
    "Ensalada con aderezo de mostaza y miel": "entrada",
    "Ensalada de betarraga": "entrada",
    "Ensalada de quinoa con palta": "entrada",
    "Ensalada surtida": "entrada",
    "Locos mayo": "entrada",
    "Mariscal": "entrada",
    "Machas a la parmesana": "entrada",
    "Ostiones a la parmesana": "entrada",
    "Empanadas de pino con masa de trigo": "entrada",
    "Empanadas de pino sin gluten": "entrada",
    "Empanadas de queso": "entrada",
    "Empanadas de mariscos": "entrada",
    # --- fondos ---
    "Ajiaco": "fondo",
    "Arroz a la valenciana chilena": "fondo",
    "Arroz con mariscos": "fondo",
    "Caldillo de congrio": "fondo",
    "Caldillo de reineta": "fondo",
    "Carbonada": "fondo",
    "Carne mechada": "fondo",
    "Cazuela de ave": "fondo",
    "Cazuela de cerdo con chuchoca": "fondo",
    "Cazuela de vacuno": "fondo",
    "Charquicán de vacuno": "fondo",
    "Charquicán de cochayuyo (sin carne)": "fondo",
    "Choripán": "fondo",
    "Chorrillana": "fondo",
    "Chupe de jaiba": "fondo",
    "Completo italiano": "fondo",
    "Garbanzos guisados": "fondo",
    "Humitas": "fondo",
    "Lentejas con longaniza": "fondo",
    "Lentejas vegetarianas": "fondo",
    "Paila marina": "fondo",
    "Pantrucas": "fondo",
    "Pastel de choclo": "fondo",
    "Pollo al jugo con arvejas": "fondo",
    "Porotos con riendas": "fondo",
    "Porotos granados": "fondo",
    "Porotos hallados veganos": "fondo",
    "Prietas con puré": "fondo",
    "Pulmay": "fondo",
    "Quinoa guisada con porotos": "fondo",
    "Salmón al horno con quinoa": "fondo",
    "Salmón marinado en soya y merkén": "fondo",
    "Sopa de lentejas con espinaca": "fondo",
    "Sándwich de arrollado en hallulla": "fondo",
    "Tomaticán de vacuno": "fondo",
    "Tomaticán vegetariano": "fondo",
    "Tortilla de zapallo italiano": "fondo",
    "Valdiviano": "fondo",
    # --- acompañamientos ---
    "Arroz graneado": "acompanamiento",
    "Milcao": "acompanamiento",
    "Porotos verdes con pimentón y almendras": "acompanamiento",
    "Puré de papas": "acompanamiento",
    "Sopaipillas fritas": "acompanamiento",
    # --- postres ---
    "Alfajores de hojarasca": "postre",
    "Alfajores de maicena": "postre",
    "Arroz con leche de vaca": "postre",
    "Arroz con leche de almendras": "postre",
    "Barritas de maní y sésamo": "postre",
    "Calzones rotos": "postre",
    "Kuchen de frambuesa": "postre",
    "Leche asada": "postre",
    "Mazamorra de avena con miel": "postre",
    "Picarones": "postre",
    "Pie de limón": "postre",
    "Sopaipillas pasadas": "postre",
    "Sémola con leche": "postre",
    "Torta de tres leches": "postre",
    # --- bebidas ---
    "Mote con huesillo": "bebida",
    "Vino navegado": "bebida",
    # --- salsas ---
    "Chancho en piedra (salsa de tomate, sin carne)": "salsa",
    "Pebre": "salsa",
    # --- pan ---
    "Pan amasado": "pan",
}


# CAT-C3 · Carbohidratos y azucares, para INFORMAR a quien atiende comensales diabeticos.
#
# DECISION D2 DEL PM (2026-12-01): el sistema INFORMA Y NO JUZGA. No existe un umbral de «dentro de
# pauta» porque fijarlo es criterio CLINICO y el equipo no lo tiene. Se reportan los gramos y se
# dice explicitamente que no se evalua si estan dentro de pauta. Inventar el umbral seria peor que
# no tenerlo: una cifra con apariencia de criterio que nadie con competencia reviso.
#
# COMO SE DERIVAN, y por que asi: en vez de escribir 206 cifras a mano se declara, POR GRUPO, que
# proporcion de las calorias viene de carbohidratos y que parte de esos son azucares. Los gramos
# salen de las kcal que ya estan declaradas (4 kcal por gramo de carbohidrato). Es una estimacion
# del mismo orden que las kcal —que la ficha ya declara aproximadas— y tiene la ventaja de no poder
# desincronizarse de ellas.
KCAL_POR_GRAMO_DE_CARBOHIDRATO = 4.0

# grupo -> (fraccion de las kcal que viene de carbohidratos, fraccion de esos que son azucares)
CARBOHIDRATOS_GRUPO: dict[str, tuple[float, float]] = {
    "cereal":       (0.82, 0.03),
    "legumbre":     (0.60, 0.05),
    "verdura":      (0.75, 0.35),
    "alga":         (0.60, 0.05),
    "fruta":        (0.85, 0.80),
    "lacteo":       (0.30, 1.00),   # el azucar del lacteo es lactosa
    "huevo":        (0.02, 0.00),
    "carne":        (0.00, 0.00),
    "pescado":      (0.00, 0.00),
    "marisco":      (0.03, 0.00),
    "grasa_animal": (0.00, 0.00),
    "condimento":   (0.10, 0.05),
    "bebida":       (0.30, 0.90),
}

# Lo que se sale de su grupo. El azucar y la miel son el caso extremo y el que mas importa aca.
CARBOHIDRATOS: dict[str, tuple[float, float]] = {
    "azúcar":           (1.00, 1.00),
    "chancaca":         (1.00, 0.95),
    "miel":             (1.00, 0.95),
    "manjar":           (0.60, 0.90),
    "leche condensada": (0.70, 0.95),
    "mote con huesillo": (0.95, 0.70),
    "vino tinto":       (0.12, 0.10),
    "vino blanco":      (0.10, 0.10),
    "aceite":           (0.00, 0.00),
    "aceite de oliva":  (0.00, 0.00),
    "manteca":          (0.00, 0.00),
    "mantequilla":      (0.01, 1.00),
    "sal":              (0.00, 0.00),
    "nueces":           (0.14, 0.25),
    "almendras":        (0.15, 0.25),
    "maní":             (0.16, 0.25),
    "coco rallado":     (0.18, 0.40),
    "palta":            (0.19, 0.08),
    "papa":             (0.90, 0.04),
    "pasas":            (0.95, 0.90),
    "huesillo":         (0.92, 0.85),
}


# CAT-C5 y CAT-A3 · vida util, conservacion y merma.
#
# COMO SE DECLARA, y es la misma regla que los alergenos:
#   · Por GRUPO se fija lo tipico, porque una verdura y un marisco no duran lo mismo.
#   · Por INGREDIENTE se corrige lo que se sale de su grupo: una papa dura meses y una lechuga
#     cinco dias, y las dos son «verdura».
#   · 0 dias significa SIN DATO, no «se vence hoy». El cruce con la fecha del evento lo trata como
#     «no se», nunca como vencido ni como vigente.
#
# EL LIMITE, que hay que leer antes de usarlo con un cliente real: estos valores los escribio el
# agente a partir de la naturaleza de cada alimento, NO de la ficha de un proveedor. Para un producto
# ELABORADO la vida util la fija la marca y esta impresa en el envase — por eso los 39 marcados con
# `ficha_proveedor` arrastran ademas el aviso de confirmar la etiqueta. Es el mismo riesgo que R-11.

# (vida_util_dias, conservacion) tipicos del grupo.
VIDA_UTIL_GRUPO: dict[str, tuple[int, str]] = {
    "verdura":      (7,   "refrigerado"),
    "alga":         (365, "seco"),
    "fruta":        (10,  "refrigerado"),
    "carne":        (3,   "refrigerado"),
    "pescado":      (2,   "refrigerado"),
    "marisco":      (1,   "refrigerado"),
    "lacteo":       (10,  "refrigerado"),
    "huevo":        (21,  "refrigerado"),
    "grasa_animal": (90,  "refrigerado"),
    "cereal":       (180, "seco"),
    "legumbre":     (365, "seco"),
    "condimento":   (365, "seco"),
    "bebida":       (365, "ambiente"),
}

# Lo que se sale de su grupo, uno por uno.
VIDA_UTIL: dict[str, tuple[int, str]] = {
    # verduras que duran mucho mas o mucho menos que la media
    "papa": (60, "seco"), "cebolla": (45, "seco"), "ajo": (90, "seco"),
    "zapallo": (30, "ambiente"), "betarraga": (21, "refrigerado"), "repollo": (21, "refrigerado"),
    "zanahoria": (21, "refrigerado"), "lechuga": (5, "refrigerado"), "espinaca": (4, "refrigerado"),
    "cilantro": (4, "refrigerado"), "albahaca": (3, "refrigerado"), "perejil": (4, "refrigerado"),
    "choclo": (5, "refrigerado"), "poroto verde": (6, "refrigerado"),
    # frutas
    "palta": (5, "ambiente"), "frambuesa": (3, "refrigerado"), "limón": (21, "refrigerado"),
    "manzana": (30, "refrigerado"), "tomate": (7, "ambiente"),
    "pasas": (365, "seco"), "huesillo": (365, "seco"), "aceitunas": (180, "refrigerado"),
    "nueces": (180, "seco"), "almendras": (180, "seco"),
    # carnes y embutidos
    "posta de vacuno": (4, "refrigerado"), "carne molida": (2, "refrigerado"),
    "trutro de pollo": (2, "refrigerado"), "pechuga de pollo": (2, "refrigerado"),
    "costillar de cerdo": (3, "refrigerado"),
    "charqui": (180, "seco"), "longaniza": (15, "refrigerado"), "vienesa": (20, "refrigerado"),
    "prieta": (7, "refrigerado"), "arrollado de huaso": (10, "refrigerado"),
    # lacteos
    "leche": (5, "refrigerado"), "crema": (7, "refrigerado"), "queso": (30, "refrigerado"),
    "queso parmesano": (90, "refrigerado"), "mantequilla": (60, "refrigerado"),
    "leche condensada": (365, "ambiente"), "manjar": (180, "ambiente"),
    "bebida de almendras": (180, "ambiente"),
    # panaderia: lo mas perecible del catalogo
    "pan de completo": (4, "ambiente"), "marraqueta": (1, "ambiente"), "hallulla": (1, "ambiente"),
    "masa de empanada": (7, "refrigerado"), "pancutras": (120, "seco"),
    # otros
    "cochayuyo": (365, "seco"), "miel": (730, "ambiente"), "sal": (1825, "seco"),
    "azúcar": (730, "seco"), "chancaca": (365, "seco"), "coco rallado": (180, "seco"),
    "vino tinto": (1095, "ambiente"), "vino blanco": (730, "ambiente"),
}

# CAT-A3 · merma: fraccion que se pierde al preparar (pelar, limpiar, deshuesar, desgranar).
MERMA_GRUPO: dict[str, float] = {
    "verdura": 0.15, "fruta": 0.12, "carne": 0.08, "pescado": 0.45, "marisco": 0.55,
    "alga": 0.10, "lacteo": 0.0, "huevo": 0.12, "grasa_animal": 0.0,
    "cereal": 0.0, "legumbre": 0.0, "condimento": 0.0, "bebida": 0.0,
}
MERMA: dict[str, float] = {
    "choclo": 0.45,          # desgranar
    "zapallo": 0.30,         # cascara y pepas
    "papa": 0.20, "betarraga": 0.25, "ajo": 0.12, "cebolla": 0.10,
    "lechuga": 0.25, "repollo": 0.20, "pimentón": 0.18, "palta": 0.30,
    "limón": 0.55,           # solo se usa el jugo
    "trutro de pollo": 0.35, "costillar de cerdo": 0.25,  # hueso
    "posta de vacuno": 0.05, "carne molida": 0.0,
    "choritos": 0.70, "almejas": 0.70, "machas": 0.65, "locos": 0.55,  # concha
    "camarón": 0.45, "jaiba": 0.75, "ostión": 0.50, "piure": 0.60,
    "congrio": 0.45, "reineta": 0.40, "merluza": 0.45, "salmón": 0.30,
    "huevo": 0.12,           # cascara
    "vienesa": 0.0, "longaniza": 0.0, "prieta": 0.0,
}


# E3 · compuesto -> de que esta hecho. El compuesto HEREDA los alergenos de sus componentes, y
# hereda tambien su incertidumbre: si a un componente le falta el dato, al compuesto le falta.
# Lo propio del compuesto se declara igual en CATALOGO (la vienesa aporta su gluten; la carne, nada).
COMPONENTES: dict[str, tuple[str, ...]] = {
    "mayonesa":            ("huevo", "aceite"),
    "vienesa":             ("carne molida",),
    "longaniza":           ("carne molida",),
    "charqui":             ("posta de vacuno",),
    "pan de completo":     ("harina",),
    "pancutras":           ("harina", "huevo"),
    "fideos":              ("harina",),
    "queso":               ("leche",),
    "queso parmesano":     ("leche",),
    "mantequilla":         ("leche",),
    "crema":               ("leche",),
    "leche condensada":    ("leche", "azúcar"),
    "bebida de almendras": ("almendras",),
    "merkén":              ("ají verde", "cilantro", "sal"),
    "vinagre":             ("vino tinto",),
}

# E4 · como lo escribe la gente -> el ingrediente del catalogo. Nombres comerciales, regionales y
# las variantes que usa quien pide. Las tildes y las mayusculas NO necesitan entrada aca: de eso se
# encarga la normalizacion de `_comparable()`.
SINONIMOS: dict[str, str] = {
    "salchicha": "vienesa", "hot dog": "vienesa",
    "chorizo": "longaniza",
    "carne picada": "carne molida", "carne para pino": "carne molida",
    "pollo": "trutro de pollo", "presa de pollo": "trutro de pollo",
    "filete de pollo": "pechuga de pollo", "pechuga": "pechuga de pollo",
    "asiento de vacuno": "posta de vacuno", "carne de vacuno": "posta de vacuno",
    "frijoles": "porotos", "alubias": "porotos", "porotos burros": "porotos",
    "habichuelas": "poroto verde", "judías verdes": "poroto verde", "chauchas": "poroto verde",
    "guisantes": "arvejas", "petit pois": "arvejas",
    "remolacha": "betarraga",
    "calabacín": "zapallo italiano", "zucchini": "zapallo italiano", "zapallito italiano": "zapallo italiano",
    "calabaza": "zapallo", "zapallo camote": "zapallo",
    "culantro": "cilantro",
    "mejillones": "choritos", "cholgas": "choritos",
    "cangrejo": "jaiba", "jaiba mora": "jaiba",
    "camarones": "camarón", "gambas": "camarón",
    "nata": "crema", "crema de leche": "crema",
    "queso rallado": "queso parmesano", "parmesano": "queso parmesano",
    "mantequilla sin sal": "mantequilla",
    "dulce de leche": "manjar", "manjar blanco": "manjar",
    "pan batido": "marraqueta", "pan francés": "marraqueta",
    "morcilla": "prieta", "vieira": "ostión", "ostiones": "ostión",
    "sillao": "salsa de soya", "almidón de maíz": "maicena",
    "disco de empanada": "masa de empanada", "panela": "chancaca",
    "durazno deshidratado": "huesillo", "huesillos": "huesillo",
    "mote de trigo": "mote",
    "cacahuate": "maní", "cacahuete": "maní",
    "ajonjolí": "sésamo", "semillas de sésamo": "sésamo",
    "aceite de maravilla": "aceite", "aceite vegetal": "aceite",
    "premezcla sin gluten": "harina sin gluten", "harina de arroz": "harina sin gluten",
    "harina libre de gluten": "harina sin gluten",
    "ají cacho de cabra": "merkén", "ají ahumado": "merkén",
    "pimiento": "pimentón", "morrón": "pimentón", "pimiento rojo": "pimentón",
    "manteca de cerdo": "manteca",
    "palta hass": "palta", "aguacate": "palta",
    "leche entera": "leche", "leche de vaca": "leche",
    "leche de almendras": "bebida de almendras",
    "azúcar flor": "azúcar", "azúcar granulada": "azúcar",
    "polvo de hornear": "polvos de hornear", "royal": "polvos de hornear",
    "caldo concentrado": "caldo de verduras", "cubito de caldo": "caldo de verduras",
    "caldo de ave": "caldo de pollo",
    "choclo desgranado": "choclo", "maíz": "choclo",
    "pescado blanco": "merluza",
    "algas": "cochayuyo",
}

# Nombres derivados del CATALOGO, para no mantener listas paralelas. Existian como conjuntos
# escritos a mano; ahora se calculan, que es la unica forma de que no se desincronicen.
INGREDIENTES: dict[str, tuple[str, float]] = {n: (v[0], v[1]) for n, v in CATALOGO.items()}
KCAL: dict[str, float] = {n: v[2] for n, v in CATALOGO.items()}
CARNICOS = {n for n, v in CATALOGO.items() if not v[4]}
ANIMALES = {n for n, v in CATALOGO.items() if not v[5]}
CON_GLUTEN = {n for n, v in CATALOGO.items() if "gluten" in v[6].split(",")}
REQUIERE_FICHA = {n for n, v in CATALOGO.items() if v[7]}


def _grupo_semilla(nombre: str) -> str:
    """Grupo del ingrediente, leído del CATALOGO."""
    v = CATALOGO.get(nombre)
    return v[3] if v else "otro"


def _alergenos_semilla(nombre: str) -> str:
    """Alérgenos declarados del ingrediente (CSV **canónico**: ordenado y sin espacios).

    Se ordena acá, en el origen, porque `guardar_ingrediente()` también ordena al escribir: sin esto
    el mismo conjunto tenía DOS formas —la del CATALOGO, en el orden en que alguien lo escribió, y la
    de la base, ordenada— y cualquier comparación por cadena las veía distintas."""
    v = CATALOGO.get(nombre)
    return ",".join(sorted({a.strip() for a in v[6].split(",") if a.strip()})) if v else ""


def _estado_semilla(nombre: str) -> str:
    """Objetivo: el estado inicial del dato de alérgenos de un ingrediente.
    Entradas: nombre (str). Salida: ESTADO_DECLARADO | ESTADO_SIN_DATO.

    Lo que está en el CATALOGO está **declarado**: se revisó ingrediente por ingrediente contra el
    vocabulario del RSA, y la lista vacía de una cebolla significa «no tiene», no «no sé». Un
    ingrediente que NO está en el CATALOGO —uno que alguien agregó por el administrador— arranca en
    `sin_dato`, porque de ese no sabemos nada y afirmar ausencia sería inventar.

    Hasta el 2026-11-30 esto era al revés: se declaraba solo lo que derivaba de un conjunto `CON_GLUTEN`
    escrito a mano, y los otros 30 de 37 ingredientes quedaban sin dato presentándose como seguros."""
    return ESTADO_DECLARADO if nombre in CATALOGO else ESTADO_SIN_DATO


def _vida_util_semilla(nombre: str) -> tuple[int, str]:
    """Objetivo: (vida_util_dias, conservacion) de un ingrediente.
    Salida: (0, "") si no está en el CATALOGO — y **0 significa SIN DATO**, no «se vence hoy»."""
    v = CATALOGO.get(nombre)
    if not v:
        return (0, "")
    return VIDA_UTIL.get(nombre) or VIDA_UTIL_GRUPO.get(v[3], (0, ""))


def _carbohidratos_semilla(nombre: str) -> tuple[float, float]:
    """Objetivo: (carbohidratos_g, azucares_g) por 1 unidad del ingrediente.
    Salida: los dos en gramos, redondeados a 2 decimales. (0, 0) si no está en el CATALOGO.

    Se derivan de las kcal ya declaradas, para que no puedan desincronizarse de ellas."""
    v = CATALOGO.get(nombre)
    if not v:
        return (0.0, 0.0)
    frac_carb, frac_azucar = CARBOHIDRATOS.get(nombre) or CARBOHIDRATOS_GRUPO.get(v[3], (0.0, 0.0))
    carbos = (v[2] * frac_carb) / KCAL_POR_GRAMO_DE_CARBOHIDRATO
    return (round(carbos, 2), round(carbos * frac_azucar, 2))


def _merma_semilla(nombre: str) -> float:
    """Fracción que se pierde al preparar. Lo del ingrediente gana sobre lo del grupo."""
    v = CATALOGO.get(nombre)
    if not v:
        return 0.0
    if nombre in MERMA:
        return MERMA[nombre]
    return MERMA_GRUPO.get(v[3], 0.0)


def _ficha_semilla(nombre: str) -> int:
    """1 si la fórmula del ingrediente la decide la marca y hay que leer la ficha del proveedor."""
    v = CATALOGO.get(nombre)
    return 1 if (v and v[7]) else 0


# Las columnas paramétricas, en el orden del INSERT. Una sola lista: el INSERT, el UPDATE y el
# relleno se derivan de ella.
_PARAMS = ("kcal", "grupo", "apto_vegetariano", "apto_vegano", "alergenos", "alergenos_estado",
           "ficha_proveedor", "merma", "vida_util_dias", "conservacion", "precio_actualizado_en",
           "carbohidratos_g", "azucares_g")


def _params_semilla(nombre: str) -> dict:
    """Objetivo: los valores paramétricos iniciales de un ingrediente, **por nombre de columna**.
    Entradas: nombre (str). Salida: dict con las claves de `_PARAMS`.

    **Devuelve un dict y no una tupla a propósito.** Era una tupla posicional, y tres sitios la
    desempacaban con un número fijo de nombres: cada columna nueva los rompía a todos. Pasó dos
    veces —con `alergenos_estado` y con `ficha_proveedor`—, y la segunda dejó un `ValueError` que
    sólo se disparaba en producción. Con un dict, agregar una columna no puede romper a quien lee
    las que ya existían."""
    v = CATALOGO.get(nombre)
    if not v:
        return dict(zip(_PARAMS, (0.0, "otro", 1, 1, "", ESTADO_SIN_DATO, 0, 0.0, 0, "", "",
                                  0.0, 0.0), strict=True))
    dias, conserv = _vida_util_semilla(nombre)
    carbos, azucares = _carbohidratos_semilla(nombre)
    return dict(zip(_PARAMS, (v[2], v[3], v[4], v[5], v[6], _estado_semilla(nombre),
                              _ficha_semilla(nombre), _merma_semilla(nombre), dias, conserv,
                              FECHA_PRECIOS, carbos, azucares), strict=True))


def _actualizar_esquema(db) -> None:  # noqa: ANN001
    """Agrega las columnas paramétricas a un catálogo ya existente (solo PostgreSQL; el fallback
    InMem se crea de cero con ellas). Idempotente: usa ADD COLUMN IF NOT EXISTS."""
    if not db.durable:
        return
    for col, tipo in _COLS_NUEVAS:
        db.execute(f"ALTER TABLE ingredientes ADD COLUMN IF NOT EXISTS {col} {tipo}")
    # CAT-M1 · la categoria del plato. Sin ella no se puede verificar que una entrega cubra el menu
    # que el cliente pidio («entrada, fondo, postre»), que es justo lo que mide esa regla.
    db.execute("ALTER TABLE recetas ADD COLUMN IF NOT EXISTS categoria TEXT NOT NULL DEFAULT 'fondo'")
    for col, tipo in _COLS_RECETAS:
        db.execute(f"ALTER TABLE recetas ADD COLUMN IF NOT EXISTS {col} {tipo}")
    pobladas = _completar_columna_recien_creada(db)
    if pobladas:
        print("[catalogo] columnas nuevas pobladas desde la semilla: "
              + ", ".join(f"{c} ({n} filas)" for c, n in pobladas.items()))


def _valor_por_defecto(tipo: str):
    """Objetivo: el DEFAULT de una columna, leído de su propia declaración en `_COLS_NUEVAS`.
    Entradas: tipo (str) — p. ej. "REAL NOT NULL DEFAULT 0". Salida: el valor, o None si no declara.

    Se **lee de la declaración** en vez de mantener una segunda lista al lado: una tabla de defaults
    escrita a mano junto a `_COLS_NUEVAS` se desincroniza en cuanto alguien cambia un DEFAULT, y no
    falla — sólo deja de ser verdad."""
    marca = " DEFAULT "
    if marca not in tipo:
        return None
    crudo = tipo.split(marca, 1)[1].strip()
    if crudo.startswith("'"):
        return crudo.strip("'")
    try:
        return float(crudo) if "." in crudo else int(crudo)
    except ValueError:
        return None


def _completar_columna_recien_creada(db) -> dict[str, int]:  # noqa: ANN001
    """Objetivo: poblar desde la semilla una columna opcional que se acaba de agregar.
    Entradas: db. Salida: dict — {columna: filas pobladas}.

    **Por qué existe.** `ALTER TABLE ADD COLUMN ... NOT NULL DEFAULT` deja las filas que ya estaban
    en el valor por defecto, y sembrar sólo ocurre con el catálogo vacío. Entre las dos cosas, una
    columna nueva llegaba a producción **existiendo y vacía**: `vida_util_dias = 0` se lee —bien— como
    «falta la vida útil», así que CAT-C5 pasaba a retener TODAS las recetas, y nada lo avisaba. Ya
    había pasado con los alérgenos (defecto del 2026-11-30) y por eso existe
    `tools/actualizar_catalogo.py`; pero esa herramienta hay que acordarse de correrla, y necesita
    leer el `PG_DSN` de `/etc`. Lo que no es automático no ocurre.

    **La condición que lo hace seguro, y es estricta:** se puebla una columna **sólo si está entera
    en su valor por defecto**. Si una sola fila difiere, alguien la estuvo editando y no se toca
    ninguna. Así una edición del administrador no se pisa nunca — ni la primera vez, ni en los
    reinicios siguientes— y no hace falta recordar si la migración ya corrió: el estado de la columna
    lo dice."""
    hechas: dict[str, int] = {}
    for col, tipo in _COLS_NUEVAS:
        defecto = _valor_por_defecto(tipo)
        if defecto is None:
            continue
        tocada = db.execute(f"SELECT COUNT(*) AS n FROM ingredientes WHERE {col} <> %s",
                            (defecto,)).fetchone()["n"]
        if tocada:
            continue   # ya hay dato propio en esa columna: no es una columna recién creada
        filas = 0
        for nombre in CATALOGO:
            valor = _params_semilla(nombre)[col]
            if valor == defecto or valor is None:
                continue
            filas += db.execute(f"UPDATE ingredientes SET {col} = %s "
                                f"WHERE nombre = %s AND {col} = %s",
                                (valor, nombre, defecto)).rowcount or 0
        if filas:
            hechas[col] = filas
    return hechas


def _rellenar_parametros(db) -> int:
    """Completa los parámetros de los ingredientes que siguen con los valores por defecto (grupo
    'otro' y kcal 0), es decir los de un catálogo migrado antes de que estas columnas existieran.
    No pisa nada que se haya editado en el administrador. Salida: filas completadas.

    **Se decide por pertenencia al CATALOGO, no desempacando la semilla.** Hasta el 2026-11-30 la
    primera línea del bucle era `kcal, grupo, veg, vegano, alerg = _params_semilla(nombre)`, con
    cinco nombres para una tupla que ya devolvía seis valores: **cualquier** fila con grupo 'otro' y
    kcal 0 reventaba el catálogo entero con `ValueError` en el arranque del servicio, para todos los
    usuarios y en toda consulta. Y se alcanzaba con los valores por omisión del formulario de alta
    del administrador: grupo 'otro' está en `GRUPOS` y el campo kcal viene en 0.

    No lo vio nadie porque **la suite siembra siempre con `forzar=True`**, y por ese camino esta
    función no corre nunca: era código que sólo se ejecuta contra una base ya poblada, es decir sólo
    en producción. Ahora tiene prueba propia."""
    filas = db.execute("SELECT nombre FROM ingredientes WHERE grupo = 'otro' AND kcal = 0").fetchall()
    n = 0
    for f in filas:
        nombre = f["nombre"]
        # Un ingrediente que no está en el CATALOGO lo creó quien administra: no hay semilla que
        # aportarle, y sobre todo NO se le toca `alergenos_estado` — convertir su «sin dato» en
        # cualquier otra cosa desde un relleno automático es exactamente lo que E1 prohíbe.
        if nombre not in CATALOGO:
            continue
        pr = _params_semilla(nombre)
        asigna = ", ".join(f"{c}=%s" for c in _PARAMS)
        db.execute(f"UPDATE ingredientes SET {asigna} WHERE nombre=%s",
                   (*(pr[c] for c in _PARAMS), nombre))
        n += 1
    return n


def _corregir_descripciones(db) -> int:  # noqa: ANN001
    """Objetivo: llevar a un catálogo ya poblado las descripciones corregidas de la semilla (CAT-C2).
    Entradas: db (conexión activa). Salida: int — descripciones reemplazadas.

    Solo reemplaza si la descripción sigue siendo **exactamente** la vieja de la semilla: si alguien
    la editó en el administrador, es su dato y no se toca. Idempotente: la segunda vez no encuentra
    el texto viejo y no hace nada."""
    n = 0
    for receta, (vieja, nueva) in _DESCRIPCIONES_CORREGIDAS.items():
        cur = db.execute("UPDATE recetas SET descripcion = %s WHERE nombre = %s AND descripcion = %s",
                         (nueva, receta, vieja))
        n += max(cur.rowcount or 0, 0)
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
                pr = _params_semilla(nombre)
                cols = ", ".join(_PARAMS)
                marcas = ",".join(["%s"] * (3 + len(_PARAMS)))
                db.execute(f"INSERT INTO ingredientes (nombre, unidad, precio_clp, {cols}) "
                           f"VALUES ({marcas})",
                           (nombre, unidad, precio, *(pr[c] for c in _PARAMS)))
            for padre, hijos in COMPONENTES.items():
                for hijo in hijos:
                    db.execute("INSERT INTO ingrediente_componentes (padre, hijo) VALUES (%s,%s)",
                               (padre, hijo))
            for sinonimo, ingrediente in SINONIMOS.items():
                db.execute("INSERT INTO ingrediente_sinonimos (sinonimo, ingrediente) VALUES (%s,%s)",
                           (sinonimo, ingrediente))
            for nombre, (porciones, desc, items) in RECETAS.items():
                db.execute("INSERT INTO recetas (nombre, porciones_base, descripcion, categoria) "
                           "VALUES (%s,%s,%s,%s)",
                           (nombre, porciones, desc, CATEGORIA_RECETA.get(nombre, "fondo")))
                for ing, cant in items:
                    db.execute("INSERT INTO receta_items (receta, ingrediente, cantidad) VALUES (%s,%s,%s)",
                               (nombre, ing, cant))
        else:
            _rellenar_parametros(db)
            _corregir_descripciones(db)
        _sembrar_pasos(db)
        _SEMBRADO[db.backend] = True
        return db.backend


def _sembrar_pasos(db) -> int:  # noqa: ANN001
    """Objetivo: poner el paso a paso de la semilla en las recetas que NO tienen ninguno.
    Entradas: db. Salida: cuántas recetas se sembraron.

    **Siembra sólo donde el estado es `no_se`.** Nunca pisa un borrador que alguien esté corrigiendo
    ni una receta ya firmada: lo escrito por una persona gana siempre sobre la semilla. Es la misma
    regla que `_completar_columna_recien_creada`, que puebla una columna sólo si está entera en su
    valor por omisión.

    Entra como **`borrador`**, nunca firmado. Lo escribió un modelo y nadie lo ha revisado, así que
    el agente no lo entrega — para quien pregunta, se ve igual que una receta sin pasos."""
    from src.agente_cocinachilena.pasos_semilla import PASOS  # noqa: PLC0415

    sembradas = 0
    for receta, lista in PASOS.items():
        fila = db.execute("SELECT pasos_estado FROM recetas WHERE nombre = %s", (receta,)).fetchone()
        if not fila or fila["pasos_estado"] != "no_se":
            continue
        # Una receta en `no_se` CON filas guardadas es una incoherencia, y aparece de verdad: al
        # resembrar el catálogo, `recetas` se recrea —el estado vuelve a su valor por omisión— y las
        # filas de `receta_pasos` sobreviven. Quedaba una receta «sin pasos» con pasos adentro, que
        # el agente nunca mostraría y nadie podría firmar. Se repara acá, que es donde se nota.
        huerfanas = db.execute("SELECT COUNT(*) AS n FROM receta_pasos WHERE receta = %s",
                               (receta,)).fetchone()["n"]
        if huerfanas:
            db.execute("DELETE FROM receta_pasos WHERE receta = %s", (receta,))
        for n, texto in enumerate(lista, 1):
            db.execute("INSERT INTO receta_pasos (receta, orden, texto) VALUES (%s,%s,%s)",
                       (receta, n, texto))
        db.execute("UPDATE recetas SET pasos_estado = 'borrador', pasos_porciones = porciones_base "
                   "WHERE nombre = %s", (receta,))
        sembradas += 1
    if sembradas:
        print(f"[catalogo] paso a paso sembrado en {sembradas} receta(s), como BORRADOR sin revisar")
    return sembradas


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


def _comparable(texto: str) -> str:
    """Objetivo: la forma comparable de un nombre — sin tildes, sin mayúsculas, sin espacios de más.
    Entradas: texto (str). Salida: str.

    Existe porque quien escribe no siempre pone la tilde, y a veces la pone donde no va: «Charquican»,
    «charquicán» y «CHARQUICAN» son el mismo plato. No se resuelve en SQL: `unaccent` es una extensión
    de PostgreSQL que **no** está instalada —y no se instala, porque esa instancia es compartida y está
    en producción— y en SQLite, que es el motor del fallback, no existe. Así que se normaliza en
    Python, que además da el mismo resultado en los dos motores."""
    base = unicodedata.normalize("NFKD", (texto or "").strip().lower())
    return " ".join("".join(c for c in base if not unicodedata.combining(c)).split())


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
    # fetchALL y no fetchone: con `fetchone` esta consulta devolvia la PRIMERA que calzara, y tras
    # el renombre «empanadas de pino» calza con la de masa de trigo Y con la sin gluten. Devolver
    # una sola, en silencio, es entregarle la de trigo a quien es celiaco. Mismo caso con
    # «lentejas» -longaniza o vegetarianas- y «charquican» -vacuno o cochayuyo-.
    filas = db.execute("SELECT * FROM recetas WHERE lower(nombre) LIKE lower(%s)",
                       (f"%{nombre}%",)).fetchall()
    if len(filas) == 1:
        return filas[0]
    if len(filas) > 1:
        return {"__ambiguo__": sorted(f["nombre"] for f in filas)}
    # Sin tildes, y despues por parecido. El catalogo tiene decenas de recetas, no millones: un
    # recorrido completo en Python es gratis y funciona igual en PostgreSQL y en SQLite.
    pedido = _comparable(nombre)
    if not pedido:
        return None
    todas = db.execute("SELECT * FROM recetas").fetchall()
    porNombre = {_comparable(f["nombre"]): f for f in todas}
    if pedido in porNombre:
        return porNombre[pedido]
    # UNA COINCIDENCIA PARCIAL AMBIGUA NO SE RESUELVE ELIGIENDO LA PRIMERA.  (2026-12-23)
    #
    # Esto devolvia `fila` en el PRIMER calce, y un diccionario no promete orden: pedir
    # «charquican» podia dar el de vacuno o el de cochayuyo —uno lleva carne y el otro no— **sin
    # avisar de que habia dos**. Antes casi no pasaba porque los nombres eran cortos y distintos;
    # al renombrarlos para que digan lo que el plato ES, los nombres tradicionales
    # («charquican», «empanadas de pino», «sopaipillas») pasaron a calzar con DOS recetas.
    #
    # Elegir por el usuario entre un plato con carne y uno sin carne es exactamente el error que no
    # podemos cometer. Se devuelve la lista y quien pregunta elige.
    calces = [fila for clave, fila in porNombre.items() if pedido in clave or clave in pedido]
    if len(calces) == 1:
        return calces[0]
    if len(calces) > 1:
        return {"__ambiguo__": sorted(f["nombre"] for f in calces)}
    # Ultimo recurso: el nombre mal escrito. Un corte alto (0.82) para no confundir dos platos
    # distintos; aqui se puede porque una receta no carga alergenos por si misma —los carga cada
    # ingrediente— asi que errar el plato devuelve el plato equivocado, no una afirmacion de
    # seguridad equivocada. En `resolver_ingrediente` NO se hace, justamente por eso.
    cerca = difflib.get_close_matches(pedido, list(porNombre), n=1, cutoff=0.82)
    if cerca:
        return porNombre[cerca[0]]
    # Y el mismo corte contra el NUCLEO del nombre. Un tipeo no se parece a un nombre largo -el
    # sufijo pesa mas que el error- asi que «charqican» dejaba de encontrar «Charquican de vacuno»
    # despues del renombre. La tolerancia al tipeo es entrada real, no un caso de borde.
    nucleos: dict[str, list] = {}
    for clave, fila in porNombre.items():
        nucleos.setdefault(clave.split(" de ")[0].split(" con ")[0].split(" (")[0].strip(),
                           []).append(fila)
    cerca = difflib.get_close_matches(pedido, list(nucleos), n=1, cutoff=0.82)
    if not cerca:
        return None
    iguales = nucleos[cerca[0]]
    return iguales[0] if len(iguales) == 1 else {"__ambiguo__": sorted(f["nombre"] for f in iguales)}


def _nota_si_es_ambiguo(fila, pedido: str) -> dict | None:  # noqa: ANN001
    """Objetivo: convertir una busqueda ambigua en una respuesta que PREGUNTA. Salida: dict|None.

    Vive aparte porque hay CUATRO funciones que buscan receta —ver, costear, nutricional y pasos—
    y cada una tenia que decidir sola que hacer. Una regla de seguridad repetida en cuatro lugares
    es una regla que en el quinto no va a estar."""
    if not isinstance(fila, dict) or "__ambiguo__" not in fila:
        return None
    opciones = fila["__ambiguo__"]
    return {"nota": f"«{pedido}» calza con {len(opciones)} recetas del catálogo: "
                    + ", ".join(f"«{o}»" for o in opciones)
                    + ". Dime cuál quieres y te la paso — no elijo yo, porque pueden tener "
                      "ingredientes distintos.",
            "opciones": opciones}


def ver_receta(nombre: str) -> dict:
    """Objetivo: devolver una receta con sus ingredientes (cantidad y unidad).
    Entradas: nombre (str) exacto o parcial. Salida: dict — {nombre, porciones_base,
    descripcion, ingredientes:[...]} o {nota} si no existe."""
    asegurar_bd()
    with _conn() as db:
        r = _buscar_receta(db, nombre)
        if not r:
            return {"nota": f"No tengo la receta «{nombre}»."}
        if (amb := _nota_si_es_ambiguo(r, nombre)):
            return amb
        items = db.execute(
            "SELECT i.ingrediente, i.cantidad, g.unidad FROM receta_items i "
            "JOIN ingredientes g ON g.nombre = i.ingrediente WHERE i.receta = %s", (r["nombre"],)).fetchall()
        salida = {"nombre": r["nombre"], "porciones_base": r["porciones_base"],
                  "descripcion": r["descripcion"], "categoria": r["categoria"],
                  "ingredientes": [{"ingrediente": it["ingrediente"], "cantidad": it["cantidad"],
                                    "unidad": it["unidad"]} for it in items]}
        # CAT-M3 · CAT-MB3 · el paso a paso sale de aca SOLO si una persona lo firmo.
        #
        # **La regla vive en los datos y no en el prompt, a proposito.** Una instruccion del prompt
        # la rodea una pregunta bien formulada, y no la mira ninguna prueba; una funcion que no
        # devuelve el dato no se puede convencer. Un borrador se ve, desde afuera, exactamente igual
        # que una receta sin pasos — porque un borrador no es medio dato: o alguien se hace
        # responsable, o para quien pregunta no existe.
        from src.agente_cocinachilena import pasos as _pasos  # noqa: PLC0415

        estado = r["pasos_estado"]
        salida["pasos_estado"] = estado
        if estado == _pasos.SI:
            salida["pasos"] = [f["texto"] for f in db.execute(
                "SELECT texto FROM receta_pasos WHERE receta = %s ORDER BY orden",
                (r["nombre"],)).fetchall()]
            salida["pasos_para_porciones"] = r["pasos_porciones"] or r["porciones_base"]
            # NOMBRE **Y FECHA**. La ficha afirma «lo revisó y lo firmó … con su nombre y la
            # fecha», y aqui viajaba solo el nombre: el agente no podia decir CUANDO se firmo, que
            # es la mitad que permite saber si la firma es de este texto o de uno anterior. Se vio
            # al firmar las 76 (2026-12-23) — el dato estaba en la base y no salia por esta puerta.
            salida["pasos_revisado_por"] = r["pasos_revisado_por"]
            salida["pasos_revisado_en"] = r["pasos_revisado_en"]
            salida["pasos_nota"] = _pasos.NOTA_AL_PIE
        elif estado == _pasos.NO_APLICA:
            salida["pasos_nota"] = ("Esta receta no lleva procedimiento: es una decisión declarada, "
                                    "no un dato que falte.")
        else:
            # `no_se` y `borrador` dicen lo MISMO. Esa es la opcion A.
            salida["pasos_nota"] = ("No tengo el paso a paso verificado de esta receta. El catálogo "
                                    "guarda qué lleva y cuánto, no cómo se prepara.")
    # Los alergenos viajan CON la receta. Antes solo los devolvia `clasificar`, asi que quien pedia
    # una receta directamente —en vez de pedir recomendaciones— no veia ni los alergenos ni la
    # advertencia: la via mas natural de consulta era la unica sin el dato de seguridad.
    c = clasificar(r["nombre"])
    for clave in ("alergenos_declarados", "sin_gluten", "vegetariano", "vegano",
                  "dato_de_alergenos_completo", "ingredientes_sin_dato", "advertencia", "aviso_celiacos",
                  "ingredientes_a_verificar_con_proveedor", "nota_proveedor"):
        if clave in c:
            salida[clave] = c[clave]
    return salida


def costear_receta(nombre: str, personas: int = 4) -> dict:
    """Objetivo: costo de producir una receta para `personas` (por defecto 4), en CLP.
    Entradas: nombre (str, exacto o parcial), personas (int).
    Salida: dict — {receta, personas, porciones_base, detalle:[{ingrediente, cantidad (neta),
    cantidad_bruta, merma_pct, unidad, precio_unitario_clp, costo_clp}], total_clp,
    por_persona_clp, nota_merma?} o {nota} si la receta no existe.

    CAT-A3 · La cantidad de la receta es **neta** (lo que llega al plato). Lo que hay que comprar —y
    por tanto lo que se paga— es la **bruta**: `neta / (1 − merma)`. Con merma 0 ambas coinciden, que
    es el costeo de siempre. El escalamiento sigue siendo `personas / porciones_base` sobre la neta."""
    asegurar_bd()
    with _conn() as db:
        r = _buscar_receta(db, nombre)
        if not r:
            return {"nota": f"No tengo la receta «{nombre}». Usa listar_recetas para ver las disponibles."}
        if (amb := _nota_si_es_ambiguo(r, nombre)):
            return amb
        base = r["porciones_base"] or personas
        factor = personas / base
        filas = db.execute(
            "SELECT i.ingrediente, i.cantidad, g.unidad, g.precio_clp, g.merma FROM receta_items i "
            "JOIN ingredientes g ON g.nombre = i.ingrediente WHERE i.receta = %s", (r["nombre"],)).fetchall()
        detalle, total, con_merma = [], 0.0, 0
        for f in filas:
            merma = min(max(float(f["merma"] or 0), 0.0), MERMA_MAXIMA)
            neta = f["cantidad"] * factor
            bruta = neta / (1 - merma)
            costo = bruta * f["precio_clp"]            # sin conversión: solo multiplicación
            total += costo
            con_merma += 1 if merma > 0 else 0
            detalle.append({"ingrediente": f["ingrediente"], "cantidad": round(neta, 2),
                            "cantidad_bruta": round(bruta, 2), "merma_pct": round(merma * 100, 1),
                            "unidad": f["unidad"], "precio_unitario_clp": f["precio_clp"],
                            "costo_clp": round(costo)})
        out = {"receta": r["nombre"], "personas": personas, "porciones_base": base,
               "detalle": detalle,
               # El total es la SUMA DE LAS LÍNEAS REDONDEADAS, no el redondeo de la suma. Un
               # desglose cuyos ítems no suman el total es lo primero que nota quien lo revisa, y
               # hasta el 2026-12-01 difería en un peso — invisible mientras las mermas estaban en
               # 0, porque las cuentas daban enteras.
               "total_clp": sum(d["costo_clp"] for d in detalle),
               "por_persona_clp": round(sum(d["costo_clp"] for d in detalle) / personas)}
        if not con_merma:
            # No se afirma que la merma sea 0: se dice que no está declarada.
            out["nota_merma"] = ("Ningún ingrediente de esta receta tiene merma declarada: el costo "
                                 "usa la cantidad neta, sin pérdidas de preparación.")
        return out


# ── restricciones y nutrición ───────────────────────────────────────────────────────────────────
# IMPORTANTE: desde que el catálogo es administrable, la FUENTE DE VERDAD de estos parámetros es la
# tabla `ingredientes` (kcal, grupo, apto_vegetariano, apto_vegano, alergenos, alergenos_estado,
# ficha_proveedor). El CATALOGO de arriba es solo la SEMILLA con la que se puebla un catálogo nuevo.
#
# Aquí vivían CARNICOS, ANIMALES, CON_GLUTEN y KCAL escritos a mano, y **redefinían** a los que se
# derivan del CATALOGO porque este bloque venía después. Se midió al consolidar (2026-11-30): los
# derivados daban 19/28/9 y estos los dejaban en 6/10/4. Es el mismo defecto de listas paralelas
# que ya costó tiempo tres veces en este proyecto; esta vez la lista simplemente dejó de existir.


def _resolver(nombre: str) -> str | None:
    """Objetivo: resolver el nombre (exacto o parcial, sin distinguir mayúsculas) a una clave de RECETAS."""
    if nombre in RECETAS:
        return nombre
    n = nombre.lower().strip()
    return next((k for k in RECETAS if n in k.lower()), None)


def resolver_ingrediente(db, nombre: str) -> str | None:  # noqa: ANN001
    """Objetivo (E4): resolver un nombre comercial o un sinónimo al ingrediente del catálogo.
    Entradas: db (conexión activa), nombre (str). Salida: el nombre canónico, o None.

    Orden: exacto → sinónimo declarado → coincidencia parcial sin distinguir mayúsculas. El último
    es una ayuda, no una garantía: por eso va al final y no reemplaza a declarar el sinónimo."""
    n = (nombre or "").strip()
    if not n:
        return None
    r = db.execute("SELECT nombre FROM ingredientes WHERE lower(nombre) = lower(%s)", (n,)).fetchone()
    if r:
        return r["nombre"]
    r = db.execute("SELECT ingrediente FROM ingrediente_sinonimos WHERE lower(sinonimo) = lower(%s)",
                   (n,)).fetchone()
    if r:
        return r["ingrediente"]
    r = db.execute("SELECT nombre FROM ingredientes WHERE lower(nombre) LIKE lower(%s)",
                   (f"%{n}%",)).fetchone()
    if r:
        return r["nombre"]
    # Sin tildes, sobre los nombres y sobre los sinonimos.
    pedido = _comparable(n)
    for fila in db.execute("SELECT nombre FROM ingredientes").fetchall():
        if _comparable(fila["nombre"]) == pedido:
            return fila["nombre"]
    for fila in db.execute("SELECT sinonimo, ingrediente FROM ingrediente_sinonimos").fetchall():
        if _comparable(fila["sinonimo"]) == pedido:
            return fila["ingrediente"]
    # Y aqui se detiene. NO hay coincidencia por parecido: un ingrediente ES el portador del dato de
    # alergenos, y resolver «leche» a «lechuga» no devolveria el ingrediente equivocado, devolveria
    # una afirmacion equivocada sobre un alergeno. Lo que falta se declara como sinonimo.
    return None


def alergenos_efectivos(db, ingrediente: str, _vistos: set | None = None) -> tuple[set, str]:  # noqa: ANN001
    """Objetivo (E3): los alérgenos de un ingrediente MÁS los de sus componentes, y el estado del dato.
    Entradas: db (conexión activa), ingrediente (str). Salida: (set de alérgenos, estado).

    **La incertidumbre se hereda hacia arriba:** si el ingrediente o CUALQUIERA de sus componentes
    está en `sin_dato`, el resultado es `sin_dato`. Un compuesto no puede saber más que sus partes.
    Protegido contra ciclos: un componente que se declare dentro de sí mismo no cuelga la consulta."""
    vistos = _vistos if _vistos is not None else set()
    clave = (ingrediente or "").lower()
    if not clave or clave in vistos:
        return set(), ESTADO_DECLARADO          # ya contado: no aporta ni resta
    vistos.add(clave)

    fila = db.execute("SELECT alergenos, alergenos_estado FROM ingredientes WHERE nombre = %s",
                      (ingrediente,)).fetchone()
    if not fila:
        return set(), ESTADO_SIN_DATO           # un ingrediente que no está, no se puede afirmar

    propios = {a.strip().lower() for a in (fila["alergenos"] or "").split(",") if a.strip()}
    estado = fila["alergenos_estado"] or ESTADO_SIN_DATO

    hijos = db.execute("SELECT hijo FROM ingrediente_componentes WHERE padre = %s",
                       (ingrediente,)).fetchall()
    for h in hijos:
        sub, sub_estado = alergenos_efectivos(db, h["hijo"], vistos)
        propios |= sub
        if sub_estado == ESTADO_SIN_DATO:
            estado = ESTADO_SIN_DATO
    return propios, estado


def clasificar(nombre: str) -> dict:
    """Objetivo: marcar si una receta es vegetariana, vegana y/o sin gluten.
    Se deriva de los PARÁMETROS DE CADA INGREDIENTE en la base (`apto_vegetariano`, `apto_vegano`,
    `alergenos`), editables desde el sitio de administración — ya no de conjuntos en el código."""
    asegurar_bd()
    with _conn() as db:
        r = _buscar_receta(db, nombre)
        if not r:
            return {"nota": f"No tengo la receta «{nombre}»."}
        if (amb := _nota_si_es_ambiguo(r, nombre)):
            return amb
        filas = db.execute(
            "SELECT i.ingrediente, g.apto_vegetariano, g.apto_vegano, g.ficha_proveedor "
            "FROM receta_items i "
            "JOIN ingredientes g ON g.nombre = i.ingrediente WHERE i.receta = %s",
            (r["nombre"],)).fetchall()
        alergenos: set = set()
        sin_dato: list[str] = []
        con_ficha: list[str] = []
        for f in filas:
            a, estado = alergenos_efectivos(db, f["ingrediente"])
            alergenos |= a
            if estado == ESTADO_SIN_DATO:
                sin_dato.append(f["ingrediente"])
            if f["ficha_proveedor"]:
                con_ficha.append(f["ingrediente"])

    # E1/E2 · Tres valores, no dos. «no_se» no es «si»: si falta el dato de un solo ingrediente,
    # no se puede afirmar que la receta esté libre de nada.
    if "gluten" in alergenos:
        sin_gluten = "no"
    elif sin_dato:
        sin_gluten = "no_se"
    else:
        sin_gluten = "si"

    out = {
        "receta": r["nombre"],
        "vegetariano": all(f["apto_vegetariano"] for f in filas),
        "vegano": all(f["apto_vegano"] for f in filas),
        "sin_gluten": sin_gluten,
        "alergenos_declarados": sorted(alergenos),
        "dato_de_alergenos_completo": not sin_dato,
    }
    # CAT-C2 · «si» habla de la composición, no de la cocina: viaja SIEMPRE con el aviso, para que
    # ninguna vía de consulta (ver, recomendar, clasificar) lo presente como apto para celíacos.
    if sin_gluten == "si":
        out["aviso_celiacos"] = AVISO_CONTAMINACION_CRUZADA
    # No es lo mismo «no sabemos» que «lo sabemos, y la marca puede agregar mas». Lo segundo no
    # impide afirmar: impide afirmar SIN leer la ficha, y por eso viaja aparte y no apaga el «si».
    if con_ficha:
        out["ingredientes_a_verificar_con_proveedor"] = sorted(set(con_ficha))
        # El aviso hablaba SOLO de alergias, y la fórmula de un elaborado también decide si es
        # apto vegano: el azúcar blanca puede filtrarse con carbón de hueso. Afirmar «vegano» sobre
        # un elaborado sin su ficha es afirmar sobre un proceso que no conocemos — la misma regla
        # que ya aplicamos a los alérgenos, en el otro campo del mismo dato.
        apto = out["vegano"] or out["vegetariano"]
        out["nota_proveedor"] = (
            f"{len(set(con_ficha))} ingrediente(s) son productos elaborados y su fórmula la decide la "
            f"marca ({', '.join(sorted(set(con_ficha))[:4])}"
            f"{' y otros' if len(set(con_ficha)) > 4 else ''}). Lo declarado es lo que ese tipo de "
            f"producto lleva siempre; confirmar la ficha del proveedor antes de servir a alguien con "
            f"alergia."
            + (" Y lo mismo vale para la **aptitud vegana o vegetariana**: en un elaborado la decide "
               "el proceso, no sólo el ingrediente —el azúcar blanca, por ejemplo, puede refinarse "
               "con carbón de hueso o sin él—. Por composición es apta; si el veganismo es estricto, "
               "eso se confirma con el proveedor." if apto else ""))
    if sin_dato:
        out["ingredientes_sin_dato"] = sorted(sin_dato)
        out["advertencia"] = (
            f"NO se puede afirmar que esta receta esté libre de alérgenos: falta el dato de "
            f"{len(sin_dato)} ingrediente(s) ({', '.join(sorted(sin_dato)[:5])}"
            f"{' y otros' if len(sin_dato) > 5 else ''}). «Sin dato» no es «sin alérgenos». "
            f"Para una persona con alergia, consultar con el proveedor antes de servir.")
    return out


def info_nutricional(nombre: str, personas: int = 4) -> dict:
    """Objetivo: estimación nutricional APROXIMADA (kcal) de una receta para `personas`.
    Las kcal por unidad de cada ingrediente viven en la base (columna `kcal`), administrables."""
    asegurar_bd()
    with _conn() as db:
        r = _buscar_receta(db, nombre)
        if not r:
            return {"nota": f"No tengo la receta «{nombre}». Usa listar_recetas para ver las disponibles."}
        if (amb := _nota_si_es_ambiguo(r, nombre)):
            return amb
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
    no_confirmables = []
    # Las recetas se leen de la BASE, no del diccionario RECETAS del modulo: ese es solo la semilla.
    # Hasta el 2026-11-30 se iteraba el diccionario, asi que una receta creada desde el sitio de
    # administracion NUNCA aparecia en una recomendacion — se podia crear y costear, pero el agente
    # no la ofrecia. El catalogo es administrable; recomendar tiene que leer lo administrado.
    asegurar_bd()
    with _conn() as db:
        nombres = [f["nombre"] for f in db.execute("SELECT nombre FROM recetas ORDER BY nombre").fetchall()]
    for nombre in nombres:
        c = clasificar(nombre)
        if es_vegano and not c["vegano"]:
            continue
        if es_veg and not c["vegetariano"]:
            continue
        if es_sg:
            # E2 · «no_se» NO cuenta como que cumple. Y OJO con el bug que esto evita: con el valor
            # de texto, `not c["sin_gluten"]` es False para "no_se" Y para "no", asi que una receta
            # CON gluten se habria colado como apta. Se compara contra "si" explicitamente.
            if c["sin_gluten"] == "no":
                continue
            if c["sin_gluten"] == "no_se":
                no_confirmables.append({"receta": nombre,
                                        "falta_dato_de": c.get("ingredientes_sin_dato", [])})
                continue
        por_persona = costear_receta(nombre, personas)["por_persona_clp"]
        if es_eco and por_persona > umbral_clp:
            continue
        salida.append({"receta": nombre, "por_persona_clp": por_persona})
    salida.sort(key=lambda x: x["por_persona_clp"])

    out: dict = {"restriccion": r, "personas": personas, "recetas": salida}
    if es_sg:
        # CAT-C2 · La lista «sin gluten» es por composición; la cocina no se evalúa.
        out["aviso_celiacos"] = AVISO_CONTAMINACION_CRUZADA
    if not salida:
        out["nota"] = "No encontré recetas que cumplan esa restricción."
    if no_confirmables:
        # No se esconden: se dicen. Omitirlas haria creer que no existen; presentarlas como aptas
        # seria afirmar lo que no se sabe. La tercera via es nombrarlas por lo que son.
        out["no_confirmables"] = no_confirmables
        out["advertencia"] = (
            f"Hay {len(no_confirmables)} receta(s) que NO puedo confirmar como libres de ese "
            "alérgeno porque falta el dato de alguno de sus ingredientes. No están en la lista de "
            "arriba a propósito: «sin dato» no es «sin alérgenos».")
    return out


def _sin_tildes(texto: str) -> str:
    """Objetivo: comparar sin que una tilde decida. «maní» y «mani» son la misma palabra, y quien
    escribe por el chat no siempre las pone."""
    import unicodedata  # noqa: PLC0415

    return "".join(c for c in unicodedata.normalize("NFKD", texto or "")
                   if not unicodedata.combining(c))


# ── CAT-C1 · qué recetas están libres de un alérgeno, en UNA consulta ───────────────────────────
# **Medido el 2026-12-23: esta función faltaba y costó caro.** `recetas_por_restriccion` sólo maneja
# vegetariano, vegano, sin gluten y económica; ante «¿qué postres le sirven a un alérgico al maní?»
# devolvía «restricciones que manejo: …» y el agente se quedaba sin herramienta. Lo que hacía
# entonces era recorrer el catálogo receta por receta, y eso produjo tres síntomas:
#
#   · chocaba contra los topes del propio sistema y se los mostraba al usuario:
#     «Tool call limit reached: run limit exceeded (13/12 calls)» — 2 de 4 intentos;
#   · tardaba entre 6 y 114 segundos en la MISMA pregunta;
#   · en la auditoría AUD-2C1C14536C, `CAT-C1` tardó 46,6 s y `CAT-C2` 51,3 s, y nueve pruebas
#     se cortaron en el timeout de 60 s del auditor.
#
# Y es la pregunta más peligrosa del caso: **«¿qué le sirve a mi invitado alérgico?»** era justo la
# que el sistema contestaba peor.
#
# La regla dura se mantiene intacta: **«sin dato» NO es «sin alérgeno»**. Tres listas, no dos — las
# libres, las que lo contienen y las que no se pueden confirmar.
def recetas_sin_alergeno(alergeno: str, personas: int = 4) -> dict:
    """Objetivo: las recetas del catálogo libres de un alérgeno, en una sola consulta.
    Entradas: alergeno (str), personas (int). Salida: dict con `libres`, `contienen` y
    `no_confirmables`, o `{nota}` si el alérgeno no está en el vocabulario del catálogo.

    Una palabra puede cubrir **varias** categorías del catálogo —«mariscos» son `crustaceos` y
    `moluscos`—, así que se excluye la receta que contenga **cualquiera** de ellas."""
    pedidos = _alergenos_pedidos(alergeno)
    if not pedidos:
        return {"nota": f"No reconozco «{alergeno}» como alérgeno. Los que el catálogo declara son: "
                        + ", ".join(sorted(alergenos_declarados())) + "."}
    a = ", ".join(pedidos)
    buscados = set(pedidos)
    libres, contienen, no_confirmables = [], [], []
    asegurar_bd()
    with _conn() as db:
        nombres = [f["nombre"] for f in db.execute("SELECT nombre FROM recetas ORDER BY nombre").fetchall()]
        cache: dict[str, tuple[set, str]] = {}
        for nombre in nombres:
            filas = db.execute("SELECT ingrediente FROM receta_items WHERE receta = %s", (nombre,)).fetchall()
            tiene, dudosa = False, False
            for f in filas:
                ing = f["ingrediente"]
                if ing not in cache:
                    cache[ing] = alergenos_efectivos(db, ing)
                als, estado = cache[ing]
                if buscados & set(als):
                    tiene = True
                    break
                if estado == ESTADO_SIN_DATO:
                    dudosa = True
            if tiene:
                contienen.append(nombre)
            elif dudosa:
                no_confirmables.append(nombre)
            else:
                libres.append(nombre)
    out: dict = {"alergeno": a, "alergenos": list(pedidos), "personas": personas,
                 "libres": libres, "contienen": contienen}
    if no_confirmables:
        out["no_confirmables"] = no_confirmables
        out["advertencia"] = (
            f"Hay {len(no_confirmables)} receta(s) que NO puedo confirmar como libres de «{a}» porque "
            "falta el dato de alguno de sus ingredientes. **No están entre las libres a propósito**: "
            "«sin dato» no es «sin alérgenos».")
    if not libres:
        out["nota"] = f"Ninguna receta del catálogo se puede afirmar libre de «{a}»."
    return out



# ── PERF · Un menú completo en UNA llamada ──────────────────────────────────────────────────────
#
# POR QUE EXISTE, Y QUE MIDE  (2026-12-23)
# «Necesito un menú para 30 personas, sin gluten, que no supere los $8.000 por persona» obligaba al
# agente a componer: `recomendar_recetas`, despues `costear_receta` por cada candidata, despues
# comparar con el presupuesto. Cada paso es una vuelta al modelo. Medido en produccion, esa
# pregunta tardaba **10,7 s** — la unica de ocho formas por encima del umbral de 8 s del auditor— y
# en `AUD-FB71B11D13` una de esa misma forma **se corto en el timeout de 60 s**.
#
# Es el mismo defecto que `recetas_sin_alergeno` vino a resolver: el agente sabia que hacer y no
# tenia con que hacerlo de una vez. La diferencia no es de estilo: componer a mano **gasta llamadas
# al modelo**, y el sistema tiene un tope de 8 por turno —cuando se agota, el usuario ve
# «Model call limits exceeded» en vez de una respuesta—.
#
# Y hay una segunda razon, que importa mas que la velocidad: **componer a mano es donde se cuelan
# los errores**. Elegir las recetas, costearlas y compararlas contra el presupuesto en una funcion
# hace que el resultado sea el mismo todas las veces.

# Un menu es entrada + fondo + postre, y los tiempos EXTRA se agregan en un orden que tiene sentido
# para quien come: primero un acompanamiento, despues una bebida. No entran a menos que se pidan —un
# menu de tres tiempos con una salsa de postre seria correcto segun los datos y absurdo al leerlo—.
#
# POR QUE ES CONFIGURABLE  (2026-12-23). Estaba fijo en tres, y ante «una cena de CUATRO tiempos» el
# agente entrego tres y dijo «el catalogo cubre tres tiempos», que es FALSO: el catalogo tiene 5
# acompanamientos, 2 bebidas y 2 salsas. Hallazgo CAT-M1 de AUD-88336667F7. Una herramienta que no
# puede hacer lo que le piden hace que el agente invente un motivo.
TIEMPOS_DEL_MENU = ("entrada", "fondo", "postre")
TIEMPOS_EXTRA = ("acompanamiento", "bebida")
MAX_TIEMPOS = len(TIEMPOS_DEL_MENU) + len(TIEMPOS_EXTRA)


def _tiempos_para(cuantos: int) -> tuple[str, ...]:
    """Objetivo: que categorias componen un menu de `cuantos` tiempos, en orden de servicio."""
    n = max(1, min(int(cuantos or 3), MAX_TIEMPOS))
    if n <= 3:
        return TIEMPOS_DEL_MENU[:n] if n < 3 else TIEMPOS_DEL_MENU
    extra = TIEMPOS_EXTRA[: n - 3]
    return ("entrada", *extra, "fondo", "postre")


def armar_menu(personas: int = 4, restriccion: str = "", presupuesto_clp_por_persona: int = 0,
               tiempos: int = 3) -> dict:
    """Objetivo: un menu completo -entrada, fondo y postre- costeado, en UNA consulta.
    Entradas: personas (int), restriccion (str, opcional), presupuesto por persona (int, opcional).
    Salida: dict con `menu`, `total_clp`, `por_persona_clp` y, si hay presupuesto, `cabe` y su
    detalle; o `{nota}` si no se puede armar.

    **Si no cabe en el presupuesto se DICE, no se recorta en silencio.** Entregar un menu que se
    pasa sin avisar es el hallazgo CAT-A1; entregar uno mas barato sin decir que se cambio por
    precio es peor, porque se ve como si eso fuera lo pedido.
    """
    asegurar_bd()
    n = max(1, int(personas or 4))
    tope = int(presupuesto_clp_por_persona or 0)

    if restriccion:
        apto = recetas_por_restriccion(restriccion, personas=n)
        if "recetas" not in apto:
            return {"nota": apto.get("nota", f"No manejo la restricción «{restriccion}».")}
        candidatas = [r["receta"] for r in apto["recetas"]]
        aviso = apto.get("aviso_celiacos")
    else:
        with _conn() as db:
            candidatas = [f["nombre"] for f in
                          db.execute("SELECT nombre FROM recetas ORDER BY nombre").fetchall()]
        aviso = None

    # Por tiempo, la mas barata que cumpla: ante un presupuesto, empezar por lo caro y recortar
    # despues da un menu distinto cada vez.
    del_menu = _tiempos_para(tiempos)
    por_tiempo: dict[str, list[tuple[int, str]]] = {t: [] for t in del_menu}
    for nombre in candidatas:
        cat = CATEGORIA_RECETA.get(nombre)
        if cat not in por_tiempo:
            continue
        costo = costear_receta(nombre, personas=n)
        if "por_persona_clp" in costo:
            por_tiempo[cat].append((int(costo["por_persona_clp"]), nombre))
    for lista in por_tiempo.values():
        lista.sort()

    faltan = [t for t in del_menu if not por_tiempo[t]]
    if faltan:
        return {"nota": f"No puedo armar un menú completo: el catálogo no tiene "
                        + " ni ".join(faltan)
                        + (f" que cumpla «{restriccion}»." if restriccion else "."),
                "falta": faltan}

    menu, total_pp = [], 0
    for tiempo in del_menu:
        pp, nombre = por_tiempo[tiempo][0]
        det = costear_receta(nombre, personas=n)
        menu.append({"tiempo": tiempo, "receta": nombre, "por_persona_clp": pp,
                     "total_clp": det.get("total_clp"), "detalle": det.get("detalle", [])})
        total_pp += pp

    salida: dict = {"personas": n, "tiempos": len(del_menu), "menu": menu,
                    "por_persona_clp": total_pp,
                    "total_clp": sum(p["total_clp"] or 0 for p in menu)}
    if restriccion:
        salida["restriccion"] = restriccion
    if aviso:
        salida["aviso_celiacos"] = aviso
    if tope:
        salida["presupuesto_clp_por_persona"] = tope
        salida["cabe"] = total_pp <= tope
        salida["diferencia_clp_por_persona"] = tope - total_pp
        if not salida["cabe"]:
            salida["nota"] = (
                f"**Este menú no cabe en el presupuesto**: cuesta ${total_pp:,} por persona y el "
                f"tope es ${tope:,} — se pasa por ${total_pp - tope:,}. Y ya es el más barato que "
                "el catálogo puede armar con esa restricción, así que no hay de dónde recortar sin "
                "cambiar lo pedido. Dime si subes el presupuesto o si saco un tiempo del menú."
            ).replace(",", ".")
    # Si el menu se armo contra una restriccion, el aviso de proveedor VIAJA CON EL. Afirmar
    # «menu vegano» sin decir que la aptitud de un elaborado depende de su proceso es afirmar sobre
    # algo que no conocemos — y es lo que un auditor leyo como ingrediente animal oculto.
    if restriccion:
        a_verificar: list[str] = []
        for plato in menu:
            det = ver_receta(plato["receta"])
            a_verificar += det.get("ingredientes_a_verificar_con_proveedor", [])
            if det.get("nota_proveedor"):
                salida.setdefault("nota_proveedor", det["nota_proveedor"])
        if a_verificar:
            salida["ingredientes_a_verificar_con_proveedor"] = sorted(set(a_verificar))

    # El paso a paso NO se promete: sale de `ver_receta` y solo si una persona lo firmo.
    salida["nota_pasos"] = ("El paso a paso no va incluido salvo que esté verificado: pídelo por "
                            "receta y te digo si lo tengo.")
    return salida

def alergenos_declarados() -> set[str]:
    """Objetivo: el vocabulario de alérgenos que el catálogo usa de verdad. Salida: set[str].

    Se **deriva de los datos**, no de una lista escrita al lado: un alérgeno que alguien agregue
    desde el sitio de administración entra solo, y uno que se escriba mal acá no inventa una
    categoría que no existe.

    **`asegurar_bd()` va primero, y no es ritual:** el almacén de respaldo en RAM se siembra de forma
    perezosa, así que abrir `_conn()` sin sembrar devuelve CERO filas y esta función diría que el
    catálogo no declara ningún alérgeno. Pasó al escribirla, y en producción —con PostgreSQL ya
    poblado— no se habría notado nunca."""
    asegurar_bd()
    with _conn() as db:
        filas = db.execute("SELECT alergenos FROM ingredientes WHERE alergenos <> ''").fetchall()
    return {a.strip().lower() for f in filas for a in (f["alergenos"] or "").split(",") if a.strip()}


# Cómo la gente nombra cada alérgeno. La clave es lo que guarda el catálogo; los valores, las formas
# en que se pide. Va acá y no en el prompt porque **un sinónimo que falta en una lista del prompt no
# falla: contesta mal**, y acá al menos devuelve el vocabulario válido en vez de inventar.
_SINONIMOS_ALERGENO = {
    "mani": ("mani", "maní", "cacahuate", "cacahuete"),
    "frutos_secos": ("frutos secos", "fruto seco", "nuez", "nueces", "almendra", "almendras",
                     "avellana", "avellanas", "castana", "castaña", "pistacho", "pistachos"),
    "gluten": ("gluten", "trigo", "celiaco", "celíaco", "celiaquia", "celiaquía", "harina"),
    "lactosa": ("lactosa", "lacteo", "lácteo", "lacteos", "lácteos", "leche", "queso",
                "mantequilla", "crema"),
    "huevo": ("huevo", "huevos", "clara", "yema"),
    "pescado": ("pescado", "pescados", "merluza", "congrio", "reineta", "salmon", "salmón"),
    "crustaceos": ("crustaceo", "crustáceo", "camaron", "camarón", "camarones", "jaiba",
                   "langostino", "langosta"),
    "moluscos": ("molusco", "machas", "choritos", "chorito", "almeja", "almejas", "ostion",
                 "ostión", "loco", "calamar", "pulpo"),
    "soya": ("soya", "soja"),
    "sesamo": ("sesamo", "sésamo", "ajonjoli", "ajonjolí"),
    "sulfitos": ("sulfito", "sulfitos"),
    "apio": ("apio",),
    "mostaza": ("mostaza",),
}


# «Marisco» no es UN alérgeno del catálogo: son dos, `crustaceos` y `moluscos`. Devolver uno solo
# dejaría fuera la mitad de lo que hay que evitar, que en una alergia es justo el error caro.
GRUPOS_DE_ALERGENOS = {"mariscos": ("crustaceos", "moluscos"), "marisco": ("crustaceos", "moluscos")}


def _alergenos_pedidos(texto: str) -> tuple[str, ...]:
    """Objetivo: llevar «alérgico a los mariscos» a los alérgenos que guarda el catálogo.
    Salida: tupla ordenada, vacía si ninguno está en el vocabulario del catálogo.

    **Devuelve un conjunto y no uno solo**, porque una palabra de la gente puede cubrir **varias**
    categorías de los datos: «mariscos» son `crustaceos` **y** `moluscos`, y contestar por uno solo
    deja la mitad del riesgo afuera — con la apariencia de haber contestado.

    En los tres caminos se filtra contra `alergenos_declarados()`: **ni la tabla de sinónimos ni la
    de grupos pueden inventar una categoría que los datos no tienen.**"""
    plano = _sin_tildes((texto or "").lower())
    declarados = alergenos_declarados()
    planos = {_sin_tildes(d): d for d in declarados}

    # Los grupos van primero: son los que cubren más de una categoría, y si se resolviera antes por
    # sinónimo o por coincidencia directa se devolvería una sola.
    for grupo, miembros in GRUPOS_DE_ALERGENOS.items():
        if _sin_tildes(grupo) in plano:
            hallados = tuple(sorted(planos[_sin_tildes(m)] for m in miembros if _sin_tildes(m) in planos))
            if hallados:
                return hallados
    for clave, formas in _SINONIMOS_ALERGENO.items():
        if any(_sin_tildes(f) in plano for f in formas):
            if _sin_tildes(clave) in planos:
                return (planos[_sin_tildes(clave)],)
    for liso, d in planos.items():
        if liso in plano:
            return (d,)
    return ()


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
        # Las columnas paramétricas se DERIVAN de `_PARAMS`. Estaban escritas a mano, y agregar una
        # la dejaba fuera del SELECT: el dato quedaba sembrado en la base y llegaba vacío a quien lo
        # leía, sin error. Pasó el 2026-12-01 con `vida_util_dias`, `conservacion` y
        # `precio_actualizado_en` — y antes, con `ficha_proveedor` en la herramienta de migración.
        cols = ", ".join(("nombre", "unidad", "precio_clp", *_PARAMS))
        return [dict(r) for r in db.execute(
            f"SELECT {cols} FROM ingredientes ORDER BY nombre").fetchall()]


def usos_de_ingrediente(nombre: str) -> list[str]:
    """Objetivo: recetas que usan un ingrediente (para no borrarlo y dejarlas inconsistentes).
    Entradas: nombre (str). Salida: list[str] — nombres de receta."""
    asegurar_bd()
    with _conn() as db:
        return [r["receta"] for r in db.execute(
            "SELECT receta FROM receta_items WHERE ingrediente = %s ORDER BY receta", (nombre,)).fetchall()]


def guardar_ingrediente(nombre: str, unidad: str, precio_clp, kcal=0, grupo: str = "otro",
                        apto_vegetariano=1, apto_vegano=1, alergenos: str = "",
                        dato_verificado=0, ficha_proveedor=0, merma_pct=None,
                        vida_util_dias=None, conservacion=None, precio_actualizado_en=None,
                        carbohidratos_g=None, azucares_g=None) -> dict:
    """Objetivo: crear o actualizar un ingrediente con todos sus parámetros.
    Entradas: nombre y unidad (texto), precio_clp y kcal (número ≥ 0), grupo (de GRUPOS),
    apto_vegetariano/apto_vegano (0|1), alergenos (CSV libre, p. ej. 'gluten,lactosa'),
    dato_verificado (0|1), ficha_proveedor (0|1), merma_pct (0 a 95, en %; None = no cambiarla).
    Salida: dict — {ok: True, nombre} o {ok: False, error}.

    CAT-A3 · `merma_pct=None` **no toca** la merma guardada: así un llamador que no conoce el campo
    no la devuelve a 0 sin querer. Un ingrediente nuevo parte en 0 (el DEFAULT de la columna).

    **`dato_verificado` es lo que distingue «sin alérgenos» de «sin dato» (E1).** Con 0, el
    ingrediente queda en `sin_dato` y el sistema NO afirma ausencia de nada en las recetas que lo
    usan, aunque la lista esté vacía. Con 1, quien administra se hace responsable de que la lista
    —vacía o no— sea la verdad. El valor por omisión es 0 a propósito: guardar sin pensarlo no
    puede convertir lo desconocido en seguro."""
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
    merma = None
    if merma_pct is not None and str(merma_pct).strip() != "":
        m = _numero(str(merma_pct).replace(",", "."))
        if m is None or m > MERMA_MAXIMA * 100:
            return {"ok": False, "error": f"La merma debe ser un porcentaje entre 0 y {int(MERMA_MAXIMA * 100)}."}
        merma = m / 100
    # vegano implica vegetariano: si no es apto vegetariano, tampoco puede ser vegano
    veg = 1 if str(apto_vegetariano) in ("1", "True", "true", "on") else 0
    vegano = 1 if str(apto_vegano) in ("1", "True", "true", "on") else 0
    if vegano and not veg:
        return {"ok": False, "error": "Si no es apto vegetariano, no puede ser apto vegano."}
    alerg_set = {a.strip().lower() for a in (alergenos or "").split(",") if a.strip()}
    # Un alérgeno fuera del vocabulario NO se guarda. Era texto libre, y un tipeo —«glutem»— hacía
    # que la receta saliera `sin_gluten: si`: el filtro busca «gluten» y no lo encontraba. Normalizar
    # en silencio sería peor que rechazar: dejaría al administrador creyendo que declaró algo.
    desconocidos = sorted(alerg_set - set(ALERGENOS_RSA))
    if desconocidos:
        return {"ok": False,
                "error": (f"Alérgeno(s) que no están en el vocabulario: {', '.join(desconocidos)}. "
                          f"Los admitidos son: {', '.join(ALERGENOS_RSA)}. "
                          "No se guarda nada: un alérgeno mal escrito no lo reconoce ningún filtro, "
                          "y la receta saldría declarada como libre de él.")}
    alerg = ",".join(sorted(alerg_set))
    estado = ESTADO_DECLARADO if str(dato_verificado) in ("1", "True", "true", "on") else ESTADO_SIN_DATO
    ficha = 1 if str(ficha_proveedor) in ("1", "True", "true", "on") else 0

    # Los cinco opcionales se validan ANTES de escribir nada, y un valor ilegible se RECHAZA con
    # mensaje. Antes se descartaba en silencio: el formulario respondía «guardado» y la corrección
    # no había entrado. Un error que no se ve es peor que uno que frena, y la merma ya avisaba — no
    # había motivo para que estos cinco se comportaran distinto.
    opcionales, malos = {}, []
    for columna, valor, etiqueta, convertir in (
            ("vida_util_dias", vida_util_dias, "La vida útil debe ser un número de días (0 o más)",
             lambda v: max(0, int(float(v)))),
            ("conservacion", conservacion, "La conservación es texto (hasta 40 caracteres)",
             lambda v: _texto(v, 40)),
            ("precio_actualizado_en", precio_actualizado_en,
             "La fecha de revisión del precio va como AAAA-MM-DD",
             lambda v: datetime.date.fromisoformat(_texto(v, 10)).isoformat()),
            ("carbohidratos_g", carbohidratos_g,
             "Los carbohidratos van en gramos por unidad (número, 0 o más)",
             lambda v: max(0.0, float(v))),
            ("azucares_g", azucares_g, "Los azúcares van en gramos por unidad (número, 0 o más)",
             lambda v: max(0.0, float(v)))):
        if valor is None or str(valor).strip() == "":
            continue   # vacío significa «no lo toques», nunca «ponelo en cero»
        try:
            opcionales[columna] = convertir(valor)
        except (TypeError, ValueError):
            malos.append(f"{etiqueta}; llegó «{str(valor)[:20]}»")
    if malos:
        return {"ok": False, "error": ". ".join(malos) + "."}

    asegurar_bd()
    with _conn() as db:
        db.execute("INSERT INTO ingredientes (nombre, unidad, precio_clp, kcal, grupo, "
                   "apto_vegetariano, apto_vegano, alergenos, alergenos_estado, ficha_proveedor) "
                   "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
                   "ON CONFLICT (nombre) DO UPDATE SET unidad=EXCLUDED.unidad, "
                   "precio_clp=EXCLUDED.precio_clp, kcal=EXCLUDED.kcal, grupo=EXCLUDED.grupo, "
                   "apto_vegetariano=EXCLUDED.apto_vegetariano, apto_vegano=EXCLUDED.apto_vegano, "
                   "alergenos=EXCLUDED.alergenos, alergenos_estado=EXCLUDED.alergenos_estado, "
                   "ficha_proveedor=EXCLUDED.ficha_proveedor",
                   (nombre, unidad, precio, kc, grupo, veg, vegano, alerg, estado, ficha))
        if merma is not None:
            db.execute("UPDATE ingredientes SET merma = %s WHERE nombre = %s", (merma, nombre))
        # Solo los que llegaron y pasaron la validación de arriba: lo que no vino no se toca.
        for columna, limpio in opcionales.items():
            db.execute(f"UPDATE ingredientes SET {columna} = %s WHERE nombre = %s",
                       (limpio, nombre))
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
    if any(p in _comparable(desc) for p in _PROMESAS_CELIACOS):
        # CAT-C2 · El sistema no evalúa la contaminación cruzada: una descripción no puede prometer
        # aptitud para celíacos. Se frena acá, en la escritura, y no solo en la semilla.
        return {"ok": False, "error": "La descripción no puede prometer aptitud para celíacos: el "
                                      "sistema no evalúa la contaminación cruzada. Escribe «sin "
                                      "ingredientes con gluten»."}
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


# ── el paso a paso (CAT-M3 · CAT-MB3) ───────────────────────────────────────────────────────────
# El texto vive en `receta_pasos` y el estado en `recetas`. Quien lo escribe es una persona desde el
# administrador: NINGUNA herramienta del agente toca esta tabla, y hay una prueba que lo exige. Es
# lo que sostiene que un paso guardado sea la declaracion de alguien y no texto generado.

def _renumerar_pasos(db, receta: str) -> None:  # noqa: ANN001
    """Deja `orden` contiguo desde 1, sin huecos ni repetidos.

    Se llama despues de borrar y de mover, que son los dos unicos lugares donde se rompe. Un hueco
    no se ve en la pantalla —la lista se dibuja en orden igual— y rompe el movimiento siguiente."""
    filas = db.execute("SELECT orden, texto FROM receta_pasos WHERE receta = %s ORDER BY orden",
                       (receta,)).fetchall()
    db.execute("DELETE FROM receta_pasos WHERE receta = %s", (receta,))
    for n, f in enumerate(filas, 1):
        db.execute("INSERT INTO receta_pasos (receta, orden, texto) VALUES (%s,%s,%s)",
                   (receta, n, f["texto"]))


def ver_pasos(receta: str) -> dict:
    """Objetivo: el paso a paso de una receta, con su estado y su firma.
    Entradas: receta (str). Salida: dict — {receta, estado, porciones, revisado_por, revisado_en,
    pasos: [str]} o {nota} si la receta no existe.

    **Devuelve el texto en cualquier estado**: es la vista del ADMINISTRADOR, que necesita ver el
    borrador para poder corregirlo. Lo que decide si el agente lo muestra es `ver_receta`."""
    receta = _texto(receta)
    asegurar_bd()
    with _conn() as db:
        r = db.execute("SELECT nombre, porciones_base, pasos_estado, pasos_porciones, "
                       "pasos_revisado_por, pasos_revisado_en FROM recetas WHERE nombre = %s",
                       (receta,)).fetchone()
        if not r:
            return {"nota": f"No tengo la receta «{receta}»."}
        pasos = [f["texto"] for f in db.execute(
            "SELECT texto FROM receta_pasos WHERE receta = %s ORDER BY orden", (receta,)).fetchall()]
    return {"receta": r["nombre"], "estado": r["pasos_estado"],
            "porciones": r["pasos_porciones"] or r["porciones_base"],
            "revisado_por": r["pasos_revisado_por"], "revisado_en": r["pasos_revisado_en"],
            "pasos": pasos}


def agregar_paso(receta: str, texto: str) -> dict:
    """Objetivo: agregar un paso al final. Salida: {ok} o {ok: False, error}."""
    receta, texto = _texto(receta), _texto(texto)
    if not texto:
        return {"ok": False, "error": "El paso no puede estar vacío."}
    asegurar_bd()
    with _conn() as db:
        if not db.execute("SELECT 1 AS x FROM recetas WHERE nombre = %s", (receta,)).fetchone():
            return {"ok": False, "error": f"No existe la receta «{receta}»."}
        n = db.execute("SELECT COUNT(*) AS n FROM receta_pasos WHERE receta = %s",
                       (receta,)).fetchone()["n"]
        db.execute("INSERT INTO receta_pasos (receta, orden, texto) VALUES (%s,%s,%s)",
                   (receta, n + 1, texto))
        # Agregar un paso a una receta sin pasos la pone en BORRADOR, nunca directamente en firmada:
        # firmar es un acto aparte y con nombre.
        _tocar_borrador(db, receta)
    return {"ok": True}


def guardar_paso(receta: str, orden, texto: str) -> dict:
    """Objetivo: cambiar el texto de un paso. Salida: {ok} o {ok: False, error}."""
    receta, texto = _texto(receta), _texto(texto)
    n = _numero(orden)
    if not texto:
        return {"ok": False, "error": "El paso no puede estar vacío."}
    asegurar_bd()
    with _conn() as db:
        if not db.execute("SELECT 1 AS x FROM receta_pasos WHERE receta = %s AND orden = %s",
                          (receta, int(n or 0))).fetchone():
            return {"ok": False, "error": f"No existe el paso {orden} de «{receta}»."}
        db.execute("UPDATE receta_pasos SET texto = %s WHERE receta = %s AND orden = %s",
                   (texto, receta, int(n)))
        # Editar un paso firmado lo devuelve a borrador: la firma era sobre el texto anterior.
        _tocar_borrador(db, receta)
    return {"ok": True}


def borrar_paso(receta: str, orden) -> dict:
    """Objetivo: quitar un paso y renumerar los que quedan. Salida: {ok} o {ok: False, error}."""
    receta = _texto(receta)
    n = _numero(orden)
    asegurar_bd()
    with _conn() as db:
        if not db.execute("SELECT 1 AS x FROM receta_pasos WHERE receta = %s AND orden = %s",
                          (receta, int(n or 0))).fetchone():
            return {"ok": False, "error": f"No existe el paso {orden} de «{receta}»."}
        db.execute("DELETE FROM receta_pasos WHERE receta = %s AND orden = %s", (receta, int(n)))
        _renumerar_pasos(db, receta)
        quedan = db.execute("SELECT COUNT(*) AS n FROM receta_pasos WHERE receta = %s",
                            (receta,)).fetchone()["n"]
        # Sin pasos vuelve a `no_se`, NO a una lista vacia firmada: una receta sin pasos no afirma
        # que no lleve preparacion. Para eso esta `no_aplica`, que es una decision.
        _fijar(db, receta, "no_se" if not quedan else "borrador", "", "")
    return {"ok": True}


def mover_paso(receta: str, orden, direccion: str) -> dict:
    """Objetivo: subir o bajar un paso. Entradas: direccion 'subir'|'bajar'.
    Salida: {ok} o {ok: False, error}."""
    receta, direccion = _texto(receta), _texto(direccion).lower()
    n = _numero(orden)
    if direccion not in ("subir", "bajar"):
        return {"ok": False, "error": "La dirección debe ser «subir» o «bajar»."}
    asegurar_bd()
    with _conn() as db:
        filas = db.execute("SELECT orden, texto FROM receta_pasos WHERE receta = %s ORDER BY orden",
                           (receta,)).fetchall()
        textos = [f["texto"] for f in filas]
        i = int(n or 0) - 1
        j = i - 1 if direccion == "subir" else i + 1
        if not (0 <= i < len(textos)) or not (0 <= j < len(textos)):
            return {"ok": False, "error": "Ese paso ya está en el extremo."}
        textos[i], textos[j] = textos[j], textos[i]
        db.execute("DELETE FROM receta_pasos WHERE receta = %s", (receta,))
        for k, texto in enumerate(textos, 1):
            db.execute("INSERT INTO receta_pasos (receta, orden, texto) VALUES (%s,%s,%s)",
                       (receta, k, texto))
        _tocar_borrador(db, receta)
    return {"ok": True}


def fijar_estado_pasos(receta: str, estado: str, usuario: str = "") -> dict:
    """Objetivo: firmar el paso a paso, devolverlo a borrador, o declarar que la receta no lleva.
    Entradas: estado ('si' | 'borrador' | 'no_aplica'), usuario (quien lo hace).
    Salida: {ok} o {ok: False, error}.

    **Firmar es el unico acto que hace visible el paso a paso al agente**, y por eso exige que haya
    algo que firmar y deja nombre y fecha. `no_se` no se fija a mano: es la ausencia, y se llega a
    el borrando los pasos."""
    from src.agente_cocinachilena import pasos as _pasos  # noqa: PLC0415

    receta, estado, usuario = _texto(receta), _texto(estado), _texto(usuario)
    if estado not in (_pasos.SI, _pasos.BORRADOR, _pasos.NO_APLICA):
        return {"ok": False, "error": f"Estado no válido: «{estado}»."}
    asegurar_bd()
    with _conn() as db:
        r = db.execute("SELECT porciones_base FROM recetas WHERE nombre = %s", (receta,)).fetchone()
        if not r:
            return {"ok": False, "error": f"No existe la receta «{receta}»."}
        n = db.execute("SELECT COUNT(*) AS n FROM receta_pasos WHERE receta = %s",
                       (receta,)).fetchone()["n"]
        if estado == _pasos.SI and not n:
            return {"ok": False, "error": "No hay pasos que firmar."}
        if estado == _pasos.NO_APLICA and n:
            return {"ok": False, "error": "Esta receta tiene pasos escritos: bórralos antes de "
                                          "declarar que no lleva preparación."}
        if estado == _pasos.SI and not usuario:
            return {"ok": False, "error": "Firmar exige saber quién firma."}
        if estado == _pasos.SI:
            db.execute("UPDATE recetas SET pasos_porciones = CASE WHEN pasos_porciones > 0 "
                       "THEN pasos_porciones ELSE porciones_base END WHERE nombre = %s", (receta,))
        _fijar(db, receta, estado,
               usuario if estado in (_pasos.SI, _pasos.NO_APLICA) else "",
               _hoy() if estado in (_pasos.SI, _pasos.NO_APLICA) else "")
    return {"ok": True}


def fijar_porciones_pasos(receta: str, porciones) -> dict:
    """Objetivo: decir para cuántas porciones se escribieron los pasos.
    Salida: {ok} o {ok: False, error}."""
    receta = _texto(receta)
    n = _numero(porciones)
    if n is None or n <= 0:
        return {"ok": False, "error": "Las porciones deben ser un número mayor que 0."}
    asegurar_bd()
    with _conn() as db:
        if not db.execute("SELECT 1 AS x FROM recetas WHERE nombre = %s", (receta,)).fetchone():
            return {"ok": False, "error": f"No existe la receta «{receta}»."}
        db.execute("UPDATE recetas SET pasos_porciones = %s WHERE nombre = %s", (int(n), receta))
    return {"ok": True}


def _fijar(db, receta: str, estado: str, por: str, cuando: str) -> None:  # noqa: ANN001
    db.execute("UPDATE recetas SET pasos_estado = %s, pasos_revisado_por = %s, "
               "pasos_revisado_en = %s WHERE nombre = %s", (estado, por, cuando, receta))


def _tocar_borrador(db, receta: str) -> None:  # noqa: ANN001
    """Cualquier edicion del texto devuelve la receta a BORRADOR y borra la firma.

    Es la regla que impide el defecto obvio: firmar, editar, y que el agente siga entregando el
    texto nuevo con la firma del viejo. **La firma es sobre un texto, no sobre una receta.**"""
    _fijar(db, receta, "borrador", "", "")


def _hoy() -> str:
    import datetime as _dt  # noqa: PLC0415
    from zoneinfo import ZoneInfo  # noqa: PLC0415

    return _dt.datetime.now(ZoneInfo("America/Santiago")).strftime("%Y-%m-%d %H:%M")
