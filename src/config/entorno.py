# --8<-- encabezado-grupo
# Archivo: src/config/entorno.py
# Objetivo: El ÚNICO cargador del .env para las herramientas de tools/.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1950
# Última modificación: 20261202 2055
# --8<-- fin-encabezado-grupo

"""El **único** cargador del `.env` para las herramientas de `tools/`.

La aplicación usa `dotenv` y no necesita esto. Las herramientas sí: corren fuera de los servicios y
tienen que leer el `.env` **sin pisar el entorno real**, porque en el servidor manda
`/etc/recetario.env`. Esa combinación —archivo sí, entorno no— es la que cada herramienta se escribía
sola.

## El defecto que lo hizo necesario, medido el 2026-12-02

Había **cuatro** copias de este cargador, una por herramienta. Dos aplicaban `setdefault` **línea por
línea**, con lo que **dentro del archivo ganaba la PRIMERA** aparición de una clave. `dotenv` hace lo
contrario: gana la **última**.

El `.env` local traía `A2A_BASE` dos veces (`:2026` y `:2024`), así que **el mismo archivo resolvía a
dos valores distintos según quién lo leyera**: la aplicación apuntaba a un puerto y la herramienta
comprobaba el otro. Lo encontró `tools/correr_golden_set.py` al negarse a correr contra un servicio
que, según él, tenía las fichas mal.

Lo que lo vuelve grave no es la comprobación equivocada: dos de esas herramientas **borran datos**
—`reset_evaluador.py` y `purgar_datos_antiguos.py`—. Con un `PG_DSN` duplicado en el archivo,
borrarían en la base que no era.

Y había una quinta diferencia silenciosa: una copia leía `.env` **relativo al directorio actual** en
vez de a la raíz del repositorio, así que fallaba —sin decir nada— al correrla desde otra carpeta.

> *Un cargador propio al lado del que ya usa el proyecto es la misma forma de defecto que una lista
> mantenida a mano al lado de lo que enumera.* Cuatro copias no divergen porque alguien se
> equivoque: divergen porque son cuatro.

## Por qué esto NO parsea el archivo

La primera versión de este módulo traía su propio bucle —**un quinto parser**, escrito para eliminar
cuatro—. Sólo que ahora el criterio «gana la última» quedaba afirmado en dos lugares: acá y en
`dotenv`, que es quien lo decide de verdad para la aplicación. El día que uno cambiara, el otro
seguiría afirmando lo anterior, que es exactamente el defecto que se estaba corrigiendo.

Así que **delega en `python-dotenv`**, que el proyecto ya usa. Lo que agrega es lo que `dotenv` no
hace: fijar la ruta a la raíz del repositorio —una de las copias leía `.env` relativo al directorio
actual y fallaba callada desde otra carpeta— y `claves_duplicadas`, que necesita ver el archivo
crudo porque `dotenv` ya colapsó los duplicados.

`tests/test_entorno_de_herramientas.py` comprueba que ninguna herramienta vuelva a escribirse el
suyo.
"""
from __future__ import annotations

import os
import pathlib

from dotenv import dotenv_values, load_dotenv

RAIZ = pathlib.Path(__file__).resolve().parent.parent.parent


def leer_env(ruta: pathlib.Path | None = None) -> dict[str, str]:
    """Objetivo: el contenido del `.env` como diccionario, **con la última línea ganando**.
    Entradas: ruta (Path, opcional) — por omisión el `.env` de la raíz del repositorio.
    Salida: dict {clave: valor}; vacío si el archivo no existe.

    Que gane la última no es un detalle de gusto: es lo que hace `dotenv`, y por tanto lo que ve la
    aplicación. Un cargador que resuelva distinto convierte el mismo archivo en dos configuraciones.
    """
    env = ruta or (RAIZ / ".env")
    if not env.exists():
        return {}
    # Lo parsea `dotenv`, no nosotros: que gane la última es SU criterio, y es el que ve la
    # aplicación. Reimplementarlo acá sería afirmarlo en un segundo lugar.
    return {k: (v or "") for k, v in dotenv_values(env).items()}


def cargar_env(ruta: pathlib.Path | None = None) -> dict[str, str]:
    """Objetivo: volcar el `.env` al entorno **sin pisar** lo que ya esté definido.
    Entradas: ruta (Path, opcional). Salida: dict con lo que se leyó del archivo.

    El `setdefault` es contra el **entorno real**, que siempre gana: en el servidor las herramientas
    corren con `/etc/recetario.env` cargado y el `.env` del repositorio no debe tener voz."""
    env = ruta or (RAIZ / ".env")
    if not env.exists():
        return {}
    # `override=False` es el valor por omisión de dotenv y es justo lo que hace falta: el entorno
    # real gana. Se escribe explícito porque de eso depende no borrar en la base equivocada.
    load_dotenv(env, override=False)
    return leer_env(env)


# Las claves que deciden **dónde** se borra. No es una lista de «claves importantes»: es la lista de
# las que, duplicadas, hacen que una herramienta destructiva pueda actuar sobre otra base o sobre
# otro esquema del que su operador cree. `tests/test_entorno_de_herramientas.py` comprueba que sean
# las que la capa de persistencia lee de verdad, para que un renombre no las deje colgando.
CLAVES_QUE_DECIDEN_DONDE_SE_BORRA = ("PG_DSN", "PG_SCHEMA")


def claves_duplicadas(ruta: pathlib.Path | None = None) -> dict[str, list[int]]:
    """Objetivo: las claves que el `.env` define más de una vez, con las líneas donde se definen.
    Entradas: ruta (Path, opcional). Salida: dict {clave: [líneas]}, vacío si no hay ninguna.

    **Devuelve líneas y no valores a propósito:** `PG_DSN` lleva la contraseña de la base, y esto lo
    consumen herramientas que imprimen avisos en pantalla. Un número de línea ubica el problema sin
    filtrar nada (regla 3 de `AGENTS.md`).

    No se corrige sola —el `.env` es de cada máquina y puede tener un duplicado a propósito, para
    alternar un valor comentando líneas—, pero una herramienta que vaya a **borrar** puede avisar
    antes. Un duplicado invisible fue la mitad del defecto del 2026-12-02; la otra mitad fue que dos
    cargadores lo resolvieran distinto."""
    env = ruta or (RAIZ / ".env")
    if not env.exists():
        return {}
    lineas: dict[str, list[int]] = {}
    for n, linea in enumerate(env.read_text(encoding="utf-8").splitlines(), 1):
        if "=" in linea and not linea.strip().startswith("#"):
            lineas.setdefault(linea.split("=", 1)[0].strip(), []).append(n)
    return {k: v for k, v in lineas.items() if len(v) > 1}


def avisar_de_duplicadas(que_hace: str, ruta: pathlib.Path | None = None) -> bool:
    """Objetivo: avisar por pantalla de las claves duplicadas antes de una operación destructiva.
    Entradas: que_hace (str) — qué va a hacer la herramienta, para el mensaje; ruta (Path, opcional).
    Salida: **True si alguna duplicada decide dónde se borra** (o sea, hay que detenerse).

    No decide por la herramienta: informa y devuelve el hecho. Quién se detiene y con qué bandera se
    fuerza es decisión de cada una, porque no todas corren con alguien mirando."""
    duplicadas = claves_duplicadas(ruta)
    if not duplicadas:
        return False
    peligrosas = {k: v for k, v in duplicadas.items() if k in CLAVES_QUE_DECIDEN_DONDE_SE_BORRA}
    inocuas = sorted(set(duplicadas) - set(peligrosas))

    # Una duplicada inocua se resuelve en UNA línea, no en un bloque. El motivo es concreto: un
    # `.env` puede tener un duplicado legítimo y permanente —un bloque «sólo local» que pisa el
    # puerto del servidor, por ejemplo—, y entonces el bloque completo saldría en CADA corrida
    # destructiva, para siempre, diciendo algo que no cambia y que no decide nada.
    # *Un aviso que siempre aparece por un motivo legítimo enseña a ignorar el aviso*, y el que
    # importa —el de la clave que decide dónde se borra— viaja en el mismo canal.
    if not peligrosas:
        print(f"AVISO: el .env define más de una vez: {', '.join(inocuas)}. "
              "Manda la ÚLTIMA, y ninguna decide dónde se borra.")
        return False

    print(f"AVISO: el .env define {len(duplicadas)} clave(s) más de una vez. Manda la ÚLTIMA.")
    for clave, lineas in sorted(peligrosas.items()):
        # Líneas, nunca valores: PG_DSN lleva la contraseña de la base.
        print(f"  · {clave}: líneas {', '.join(map(str, lineas))} — manda la {lineas[-1]}"
              "  ← DECIDE DÓNDE SE BORRA")
    if inocuas:
        # Las otras no se esconden: se nombran sin ocupar el espacio de las que importan.
        verbo = "decide" if len(inocuas) == 1 else "deciden"
        print(f"  (y {len(inocuas)} que no {verbo} dónde se borra: {', '.join(inocuas)})")
    print(f"\n  {que_hace} depende de esas claves, y están definidas dos veces. "
          "Cuál manda es determinista,\n  pero no es evidente al leer el archivo, y esto borra.")
    return True
