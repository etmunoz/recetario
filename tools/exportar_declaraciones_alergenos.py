# --8<-- encabezado-grupo
# Archivo: tools/exportar_declaraciones_alergenos.py
# Objetivo: Regenerar el documento de declaraciones de alérgenos para revisión independiente (R-11).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 2100
# Última modificación: 20261202 2100
# --8<-- fin-encabezado-grupo

"""Regenera `work/declaraciones_alergenos_para_revision.md` **desde el catálogo**.

**Por qué existe.** El documento se escribió a mano el 2026-11-30, con 88 ingredientes. Dos días
después el catálogo tenía 103 y el documento seguía diciendo 88: una foto que envejeció mientras su
asunto cambiaba. Y `work/` existe justamente para **pasar cosas entre equipos**, así que un documento
vencido no se queda quieto: viaja.

La salida no se versiona por su contenido sino por ser **reproducible**: cualquiera la regenera y
obtiene lo que el catálogo dice hoy. **Una foto se desactualiza; un generador no.**

**Lee `CATALOGO`, la constante del código, y no la base.** Es deliberado: lo que se manda a revisar es
lo que está versionado y lo que cualquiera puede reproducir. La base de producción puede tener
ediciones del administrador que no viven en ningún commit, y un documento que las incluyera no se
podría regenerar igual dos veces. El propio documento lo dice.

No imprime secretos: sólo nombres de alimentos y sus alérgenos.

Uso:

    .venv/bin/python tools/exportar_declaraciones_alergenos.py            # a work/
    .venv/bin/python tools/exportar_declaraciones_alergenos.py --salida - # a la pantalla

Salidas: 0 escrito · 1 el catálogo está vacío o incompleto (no se escribe nada).
"""
from __future__ import annotations

import argparse
import datetime
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

DESTINO = RAIZ / "work" / "declaraciones_alergenos_para_revision.md"


def _tabla(bd) -> tuple[str, dict]:  # noqa: ANN001
    """Objetivo: la tabla de declaraciones y las cifras que la describen.
    Entradas: el módulo del catálogo. Salida: (markdown, dict de cifras).

    Las cifras **se cuentan acá**, sobre las mismas filas que se imprimen. Escribirlas a mano arriba
    y la tabla abajo es cómo el documento anterior terminó diciendo 88 con 103 filas."""
    filas, cifras = [], {"sin_dato": 0, "con_ficha": 0, "sin_alergenos": 0, "veget": 0, "vegan": 0}
    for nombre in sorted(bd.CATALOGO, key=lambda n: bd._comparable(n)):  # noqa: SLF001
        p = bd._params_semilla(nombre)  # noqa: SLF001
        alerg = p["alergenos"] or ""
        estado = p["alergenos_estado"]
        ficha = "sí" if p["ficha_proveedor"] else ""
        if estado != bd.ESTADO_DECLARADO:
            cifras["sin_dato"] += 1
        if p["ficha_proveedor"]:
            cifras["con_ficha"] += 1
        if estado == bd.ESTADO_DECLARADO and not alerg:
            cifras["sin_alergenos"] += 1
        cifras["veget"] += int(bool(p["apto_vegetariano"]))
        cifras["vegan"] += int(bool(p["apto_vegano"]))
        componentes = ", ".join(bd.COMPONENTES.get(nombre, ()))
        filas.append(f"| {nombre} | {p['grupo']} | {alerg or '—'} | {estado} | {ficha or '—'} | "
                     f"{'sí' if p['apto_vegetariano'] else 'no'} | "
                     f"{'sí' if p['apto_vegano'] else 'no'} | {componentes or '—'} |")
    cabecera = ("| Ingrediente | Grupo | Alérgenos declarados | ¿Tenemos el dato? | ¿Pide ficha? "
                "| Veget. | Vegano | Se compone de |\n|---|---|---|---|---|---|---|---|")
    return cabecera + "\n" + "\n".join(filas), cifras


def construir() -> tuple[str, dict]:
    """Objetivo: el documento completo. Salida: (texto, cifras)."""
    from src.agente_cocinachilena import bd_recetas as bd  # noqa: PLC0415

    tabla, c = _tabla(bd)
    total = len(bd.CATALOGO)
    hoy = datetime.date.today().isoformat()
    vocabulario = " · ".join(f"`{a}`" for a in bd.ALERGENOS_RSA)
    sinonimos = len(bd.SINONIMOS)
    texto = f"""# Declaraciones de alérgenos para revisión independiente

> **Este archivo se genera.** No lo edites a mano: lo regenera
> `tools/exportar_declaraciones_alergenos.py` desde el catálogo. La versión anterior se escribió a
> mano con 88 ingredientes y dos días después el catálogo tenía 103 — una foto que envejeció mientras
> su asunto cambiaba, en una carpeta que existe para **pasar cosas entre equipos**.

**Generado:** {hoy} · **Fuente:** `src/agente_cocinachilena/bd_recetas.py` (constante `CATALOGO`)
**Qué se pide:** revisar las **{total} declaraciones** de abajo y marcar las que estén mal.

---

## Por qué esto importa

Este catálogo alimenta un recetario para **servicios de catering**. Cuando alguien pregunta «¿esta
receta es sin gluten?», el sistema responde a partir de estas filas. **Una declaración equivocada
puede hacer que se le sirva un alérgeno a una persona alérgica.**

Las {total} declaraciones **las escribió un modelo de lenguaje** a partir de la composición de cada
alimento — no un proveedor, no un nutricionista, no un laboratorio. Por eso se piden revisar. Es el
único paso del sistema que no puede hacer el propio modelo que las escribió, y es el riesgo **R-11**
del registro de riesgos.

## El vocabulario

Los alérgenos del **Reglamento Sanitario de los Alimentos de Chile (DS 977/96, art. 107)**, más
**sésamo** y **mostaza**, habituales en catering:

{vocabulario}

## La regla que se usó al declarar

1. **Alimento íntegro** (una papa, una cebolla, un trozo de posta): su composición es una propiedad
   del alimento, no de una fábrica. **Se declara con confianza.**
2. **Producto elaborado** (embutido, salsa, cubo de caldo, premezcla, pan): la fórmula la decide la
   marca. Se declara **lo que ese tipo de producto lleva siempre**, y la fila se marca
   **¿Pide ficha? = sí**, que hace que el sistema pida confirmar la ficha del proveedor.
3. **Ante la duda en un elaborado, se declara el alérgeno.** Las dos equivocaciones no cuestan lo
   mismo: declarar de más saca un plato de un menú; declarar de menos manda a alguien al hospital.

## Las tres preguntas que la columna «¿Tenemos el dato?» separa

- **`declarado` con la lista vacía** → el ingrediente **no tiene** alérgenos.
- **`sin_dato`** → **no se sabe**, y el sistema no afirma ausencia de nada en ninguna receta que lo
  use. *Hasta el 2026-11-30 esa distinción no existía y la lista vacía significaba las dos cosas: 30
  de 37 ingredientes se presentaban como seguros sin que nadie lo hubiera verificado.*
- **¿Pide ficha?** es un eje **distinto**: no apaga la afirmación, dice **quién es la autoridad** sobre
  el resto de la fórmula.

## Qué se pide contestar

Para **cada fila que esté mal**, indicar:

- **el ingrediente**,
- **qué está mal**: ¿falta un alérgeno? ¿sobra uno? ¿la marca de ficha debería estar y no está (o al
  revés)? ¿la aptitud vegetariana/vegana está equivocada?
- **por qué**, en una línea.

Y al final, estas cuatro:

1. ¿Hay algún alérgeno del vocabulario **sistemáticamente sub-declarado** en toda la tabla?
2. ¿Hay **alimentos íntegros** marcados con ficha sin que corresponda, o **elaborados** sin marcar que
   deberían estarlo?
3. En el contexto **chileno** específicamente, ¿hay algún ingrediente cuya composición típica difiera
   de lo declarado? (Ejemplo del tipo que se busca: el **mote** chileno es de **trigo**, así que lleva
   gluten — cosa que suele pasarse por alto.)
4. ¿Falta algún ingrediente habitual en cocina chilena que un servicio de catering necesitaría?

**No hace falta reescribir la tabla entera.** Sólo la lista de correcciones.

---

## Lo declarado, en números

| | |
|---|---|
| Ingredientes | **{total}** |
| Con alérgenos declarados | {total - c['sin_alergenos'] - c['sin_dato']} |
| Declarados **sin** alérgenos | {c['sin_alergenos']} |
| En `sin_dato` (no se sabe) | **{c['sin_dato']}** |
| Que piden ficha del proveedor | {c['con_ficha']} |
| Aptos vegetarianos | {c['veget']} |
| Aptos veganos | {c['vegan']} |
| Sinónimos que resuelven a un ingrediente | {sinonimos} |

*Todas estas cifras se cuentan sobre las mismas filas que están abajo, en la misma corrida.*

## Lo que esta tabla NO incluye

- **Las ediciones del administrador en producción.** Se lee `CATALOGO`, la constante versionada, para
  que cualquiera pueda regenerar exactamente esto. Lo que alguien corrigió por la pantalla vive en la
  base y no en ningún commit.
- **Las recetas.** Acá están los ingredientes, que es donde vive el dato de alérgenos. Una receta
  hereda los de sus ingredientes y de sus componentes.
- **La contaminación cruzada de la cocina.** El sistema decide «sin gluten» **sólo** por composición,
  y lo dice en cada respuesta. Eso no se revisa acá porque no está modelado.

---

## Las {total} declaraciones

{tabla}
"""
    return texto, {**c, "total": total}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--salida", default=str(DESTINO),
                    help="Archivo de salida, o «-» para la pantalla.")
    args = ap.parse_args()

    texto, cifras = construir()
    if cifras["total"] == 0:
        print("El catálogo está vacío: no se escribe nada.")
        return 1

    if args.salida == "-":
        print(texto)
        return 0
    destino = pathlib.Path(args.salida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8")
    print(f"Escrito {destino.relative_to(RAIZ) if destino.is_relative_to(RAIZ) else destino} — "
          f"{cifras['total']} declaraciones, {cifras['sin_dato']} en «sin_dato», "
          f"{cifras['con_ficha']} que piden ficha.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
