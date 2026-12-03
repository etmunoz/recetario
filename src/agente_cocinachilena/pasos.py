# --8<-- encabezado-grupo
# Archivo: src/agente_cocinachilena/pasos.py
# Objetivo: Reglas y verificación del paso a paso de las recetas (CAT-M3 · CAT-MB3).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261203 0100
# Última modificación: 20261203 0100
# --8<-- fin-encabezado-grupo

"""Reglas del **paso a paso** de una receta, y las comprobaciones que lo vigilan.

Vive acá —y no dentro de la herramienta que los genera— porque **lo usan dos**: el generador y la
pantalla del administrador. Dos copias de una regla se separan.

## Los cuatro estados, y por qué cuatro

| Estado | Qué significa | ¿El agente lo muestra? |
|---|---|---|
| `no_se` | nadie escribió nada | no |
| `borrador` | está escrito y **nadie lo revisó** | **no** |
| `si` | una persona lo revisó y lo firma | **sí** |
| `no_aplica` | se decidió que esa receta no lleva procedimiento | dice que no lleva |

`no_se` y `borrador` se ven **idénticos desde afuera**, y es a propósito: un borrador no es medio
dato. O alguien se hace responsable, o para quien pregunta no existe. Y `no_aplica` existe separado
porque **«sin pasos» no es «no lleva preparación»** — la misma forma de *«sin dato» no es «sin
alérgenos»*, que a este proyecto ya le costó caro.

## Las tres reglas de redacción, y qué defecto evita cada una

1. **Sólo los ingredientes que la receta declara.** Es la regla que importa. Un pastel de choclo «de
   manual» lleva aceitunas, pasas y leche; esta receta **no las tiene**, y escribirlas produciría una
   lista de compras equivocada y una declaración de alérgenos falsa —la leche agrega lactosa—.
2. **Ninguna afirmación de seguridad.** «Sin gluten», «apto para celíacos», «línea separada» son
   afirmaciones de quien escribe, no verificaciones del sistema. Los pasos **nunca cambian un
   veredicto**: `CAT-C2` sigue sin evaluarse.
3. **Sin cantidades ni tiempos en el texto.** Una cantidad se desincroniza en cuanto alguien edita la
   receta. Un tiempo es peor: **no sobrevive al escalado** —lo que va 40 minutos para 4 porciones va
   en tandas para 40— y nadie lo midió. Se escriben **señales**: «hasta que espese», «hasta que dore».

Las comprobaciones **no bloquean**: marcan. Ordenan por dónde empezar a revisar, que es lo que
convierte «revisar 76 recetas» en algo que de verdad se hace en vez de un visto bueno en bloque.
"""
from __future__ import annotations

import re
import unicodedata

NO_SE, BORRADOR, SI, NO_APLICA = "no_se", "borrador", "si", "no_aplica"
ESTADOS: tuple[str, ...] = (NO_SE, BORRADOR, SI, NO_APLICA)

#: Lo que el agente agrega cuando entrega un paso a paso. Dice para qué sirve y qué no es.
#: Se decidió el 2026-12-02 al escribir el primer borrador a mano: la receta del pastel de choclo
#: no tiene sal ni materia grasa, así que su paso 5 dice «cocinarla a fuego medio» en vez de
#: «sofreír en aceite». Esa frase incómoda es un síntoma, y conviene nombrarlo en vez de disimularlo.
NOTA_AL_PIE = ("Pasos escritos con los ingredientes que la receta declara. Pueden faltar insumos de "
               "cocina —sal, materia grasa, condimentos— que el catálogo registra por separado.")

#: Frases que un paso no puede afirmar. No es una lista de palabras prohibidas: es la lista de
#: afirmaciones que el sistema **no puede sostener**, y que si entran por acá se leerían como
#: verificadas por estar guardadas en el catálogo.
AFIRMACIONES_DE_SEGURIDAD: tuple[str, ...] = (
    "sin gluten", "libre de gluten", "apto para", "apta para", "seguro para", "segura para",
    "linea separada", "sin riesgo", "no contiene alergenos", "hipoalergenico",
)


def _comparable(texto: str) -> str:
    """Sin tildes y en minúsculas, igual que el resto del catálogo: la gente escribe «albahaca» y
    «Albahaca», y un juicio sensible a eso mide ortografía."""
    sin = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in sin if not unicodedata.combining(c)).lower()


def _raiz(palabra: str) -> str:
    """La palabra sin su plural. «porotos» y «poroto» son el mismo ingrediente.

    Sólo se quita la `s` final y sólo si queda algo de largo razonable: sin ese corte, «mes» o «res»
    se convertirían en otra cosa. No es un lematizador — no hace falta — es lo justo para que el
    plural no invente una coincidencia.

    **El defecto que lo pidió, medido el 2026-12-03** escribiendo el primer lote de pasos: la receta
    declara «poroto verde» y el paso decía «los porotos verdes». Como el plural no calzaba, la única
    coincidencia que quedaba era «porotos» —**otro ingrediente del catálogo**, los porotos secos— y
    el paso se marcaba por nombrar algo que la receta no tiene. Decía la verdad sobre las palabras y
    mentía sobre la cocina."""
    return palabra[:-1] if len(palabra) > 4 and palabra.endswith("s") else palabra


def _palabras(texto: str) -> set[str]:
    return {_raiz(p) for p in re.findall(r"[a-z]+", _comparable(texto))}


def ingredientes_nombrados(texto: str, del_catalogo: list[str]) -> list[str]:
    """Objetivo: qué ingredientes del catálogo nombra un paso.
    Entradas: texto (str), del_catalogo (list[str]) — TODOS los nombres del catálogo.
    Salida: lista de nombres, ordenada.

    Se compara por palabras y no por subcadena: «papa» es subcadena de «papas fritas» y también de
    «papaya», y una de las dos coincidencias es falsa."""
    pal = _palabras(texto)
    candidatos: list[tuple[str, frozenset]] = []
    for nombre in del_catalogo:
        propias = _palabras(nombre) - {"de", "del", "la", "el", "al", "con", "sin", "y", "a"}
        if propias and propias <= pal:
            candidatos.append((nombre, frozenset(propias)))

    # **Gana el nombre más largo.** «aceite de oliva» en un paso hace coincidir también «aceite»,
    # que es otro ingrediente del catálogo: sin esto, una receta que trae aceite de oliva y no
    # aceite a secas se marcaba por nombrar un ingrediente «que no tiene». Era un falso positivo
    # garantizado, y un control que marca lo correcto es el que alguien desactiva a la semana.
    # Medido el 2026-12-03, antes de escribir el primer paso.
    return sorted(n for n, ps in candidatos
                  if not any(ps < otras for _, otras in candidatos))


def revisar(texto: str, de_la_receta: list[str], del_catalogo: list[str]) -> list[str]:
    """Objetivo: las marcas de revisión de UN paso. Salida: lista de avisos (vacía si no hay).
    Entradas: texto del paso, ingredientes de ESA receta, y todos los del catálogo.

    No bloquea nada: dice por dónde empezar a mirar."""
    avisos: list[str] = []

    propios = {_comparable(i) for i in de_la_receta}
    ajenos = [n for n in ingredientes_nombrados(texto, del_catalogo)
              if _comparable(n) not in propios]
    if ajenos:
        avisos.append("nombra ingredientes que la receta NO tiene: " + ", ".join(ajenos))

    # Se buscan las afirmaciones SOBRE EL TEXTO SIN LOS NOMBRES DE SUS INGREDIENTES. El catálogo
    # tiene un ingrediente llamado literalmente «harina sin gluten», y sin esto el paso «preparar la
    # masa con la harina sin gluten» se marcaba como una afirmación de seguridad. Nombrar un
    # ingrediente NO es afirmar nada: la afirmación sería «esta receta es sin gluten».
    plano = _comparable(texto)
    for nombre in sorted(de_la_receta, key=len, reverse=True):
        plano = plano.replace(_comparable(nombre), " ")
    dichas = [f for f in AFIRMACIONES_DE_SEGURIDAD if f in plano]
    if dichas:
        avisos.append("afirma seguridad, y eso el sistema no lo verifica: "
                      + ", ".join(f"«{d}»" for d in dichas))

    if re.search(r"\d", texto):
        avisos.append("trae una cifra: se desincroniza al editar la receta y no escala a más "
                      "comensales")

    return avisos


def resumen(pasos: list[str], de_la_receta: list[str], del_catalogo: list[str]) -> dict:
    """Objetivo: las marcas de una receta completa, por paso.
    Salida: dict — {marcas: {orden: [avisos]}, con_marcas: int, total: int}."""
    marcas = {}
    for n, texto in enumerate(pasos, 1):
        avisos = revisar(texto, de_la_receta, del_catalogo)
        if avisos:
            marcas[n] = avisos
    return {"marcas": marcas, "con_marcas": len(marcas), "total": len(pasos)}


def casos_que_chocan_con_una_receta_firmada(preguntas: dict[str, str],
                                            firmadas: list[str]) -> dict[str, list[str]]:
    """Objetivo: qué consultas de referencia preguntan por una receta que YA tiene pasos firmados.
    Entradas: preguntas ({id_del_caso: texto}), firmadas (nombres de recetas en estado `si`).
    Salida: dict {id_del_caso: [recetas]}, vacío si no hay choque.

    **Por qué existe.** El conjunto de referencia tiene un caso que pregunta por los pasos de una
    receta y espera que el agente diga que no los tiene. Mientras esa receta esté en borrador el caso
    pasa —un borrador se ve igual que la ausencia— y **sólo rompe el día que alguien la firme**.

    Si eso ocurriera sin aviso, el reporte diría que el agente dejó de cumplir una regla del prompt
    cuando está haciendo lo correcto. Y como ese caso es justo el que protege la regla de no
    inventar, el reflejo sería aflojarlo.

    No se comprueba en la suite: ahí el catálogo nace de la semilla y **nunca hay nada firmado**, así
    que una prueba sobre el estado real sólo podría pasar. Se comprueba **donde se ve**, que es el
    corredor del conjunto hablando con el sistema vivo."""
    choques: dict[str, list[str]] = {}
    for caso, pregunta in preguntas.items():
        nombradas = [r for r in firmadas if _comparable(r) in _comparable(pregunta)]
        if nombradas:
            choques[caso] = sorted(nombradas)
    return choques
