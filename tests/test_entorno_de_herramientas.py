# --8<-- encabezado-grupo
# Archivo: tests/test_entorno_de_herramientas.py
# Objetivo: Que el .env lo lea UN solo cargador, y que resuelva igual que la aplicación.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1950
# Última modificación: 20261202 1950
# --8<-- fin-encabezado-grupo

"""Que el `.env` lo lea **un solo** cargador, y que resuelva igual que la aplicación.

**El defecto, del 2026-12-02.** Había cuatro copias del cargador en `tools/`, y dos aplicaban
`setdefault` línea por línea: dentro del archivo ganaba la **primera** aparición de una clave, al
revés que `dotenv`, que es lo que usa la aplicación. El `.env` local traía `A2A_BASE` dos veces, así
que el mismo archivo resolvía a dos valores distintos según quién lo leyera.

Dos de esas herramientas **borran datos**. Con un `PG_DSN` duplicado, borrarían en la base que no era.

Las dos pruebas que importan son de clase distinta, y las dos hacen falta:

- una comprueba el **comportamiento** (gana la última, como `dotenv`);
- otra comprueba que **no haya vuelto a aparecer una copia**, derivando de `tools/` en vez de llevar
  una lista a mano. Sin ésta, el comportamiento correcto vive en un archivo y los otros tres siguen
  haciendo lo suyo.
"""
from __future__ import annotations

import pathlib
import re

import pytest

from src.config.entorno import cargar_env, claves_duplicadas, leer_env

RAIZ = pathlib.Path(__file__).resolve().parent.parent
HERRAMIENTAS = sorted(RAIZ.glob("tools/*.py"))


def test_dentro_del_archivo_gana_la_ultima_como_dotenv(tmp_path):
    """EL DEFECTO, exactamente como se dio: `A2A_BASE` dos veces, `:2026` y después `:2024`.
    `dotenv` —y por tanto la aplicación— se queda con `:2024`. El cargador viejo daba `:2026`."""
    env = tmp_path / ".env"
    env.write_text("A2A_BASE=http://127.0.0.1:2026\nOTRA=x\nA2A_BASE=http://127.0.0.1:2024\n",
                   encoding="utf-8")
    assert leer_env(env)["A2A_BASE"] == "http://127.0.0.1:2024"


def test_lo_mismo_que_dotenv_sobre_el_mismo_archivo(tmp_path):
    """No se afirma «como dotenv»: se compara **contra dotenv**. Si la librería cambiara de criterio,
    esta prueba lo diría en vez de dejar las dos lecturas separándose en silencio."""
    dotenv_values = pytest.importorskip("dotenv").dotenv_values
    env = tmp_path / ".env"
    env.write_text("A=1\nB=2\nA=3\n# A=9\nC=\n", encoding="utf-8")
    nuestro = leer_env(env)
    suyo = {k: (v or "") for k, v in dotenv_values(env).items()}
    assert nuestro == suyo, f"nosotros {nuestro}, dotenv {suyo}"


def test_el_entorno_real_siempre_le_gana_al_archivo(tmp_path, monkeypatch):
    """En el servidor las herramientas corren con `/etc/recetario.env` cargado: el `.env` del
    repositorio no puede tener voz ahí. Si esto se invirtiera, una herramienta podría apuntar a la
    base equivocada **en producción**."""
    env = tmp_path / ".env"
    env.write_text("PG_DSN=del-archivo\nSOLO_EN_ARCHIVO=si\n", encoding="utf-8")
    monkeypatch.setenv("PG_DSN", "del-entorno")
    cargar_env(env)
    import os  # noqa: PLC0415
    assert os.environ["PG_DSN"] == "del-entorno"
    assert os.environ["SOLO_EN_ARCHIVO"] == "si"


def test_ninguna_herramienta_se_escribe_su_propio_cargador():
    """La parte que sostiene lo anterior. Se **deriva de `tools/`**: una herramienta nueva con el
    bucle copiado cae acá el día que se agrega, sin que nadie se acuerde de esta prueba.

    *Cuatro copias no divergen porque alguien se equivoque: divergen porque son cuatro.*"""
    patron = re.compile(r"os\.environ\.setdefault\(\s*clave", re.M)
    culpables = [p.relative_to(RAIZ).as_posix() for p in HERRAMIENTAS
                 if patron.search(p.read_text(encoding="utf-8"))]
    assert culpables == [], (
        f"estas herramientas vuelven a leer el .env por su cuenta: {culpables}. "
        "Usá `from src.config.entorno import cargar_env` — el motivo está en ese módulo.")


def test_toda_herramienta_que_LEE_el_env_usa_un_cargador_sancionado():
    """La otra dirección: no alcanza con que no copien el bucle viejo, tienen que usar uno bueno.

    **Hay DOS sancionados, no uno**, y confundirlo fue un error de esta misma prueba: la primera
    versión exigía `src.config.entorno` y marcó dos herramientas que usan `load_dotenv(RAIZ/".env")`
    —que es el parser correcto, el mismo en el que `src.config.entorno` delega—. *Una prueba que
    marca lo que está bien es un falso positivo garantizado, y un control que marca lo bueno se
    desactiva a la semana* — la misma lección que el conjunto de referencia dejó el mismo día.

    Lo que se prohíbe es **parsear el archivo a mano**, no elegir cargador."""
    SANCIONADOS = ("from src.config.entorno import", "load_dotenv")
    sin_cargador = []
    for p in HERRAMIENTAS:
        t = p.read_text(encoding="utf-8")
        abre_el_archivo = re.search(r'["\']\.env["\']|/ "\.env"', t)
        if abre_el_archivo and not any(s in t for s in SANCIONADOS):
            sin_cargador.append(p.relative_to(RAIZ).as_posix())
    assert sin_cargador == [], (
        f"estas herramientas abren el .env sin un cargador sancionado: {sin_cargador}. "
        f"Usá uno de {SANCIONADOS} — el motivo está en src/config/entorno.py.")


def test_el_cargador_unico_no_parsea_el_env_el_mismo():
    """`src/config/entorno.py` existía para eliminar cuatro parsers y su primera versión escribió un
    **quinto**. El criterio «gana la última» lo decide `dotenv`, que es quien lo aplica para la
    aplicación; afirmarlo también acá deja dos lugares que pueden separarse."""
    fuente = (RAIZ / "src" / "config" / "entorno.py").read_text(encoding="utf-8")
    assert "dotenv" in fuente, "el cargador único tiene que delegar en dotenv"
    cuerpo = fuente.split("def claves_duplicadas")[0]   # ésa SÍ mira el archivo crudo, a propósito
    assert 'split("=", 1)' not in cuerpo, (
        "el cargador único volvió a parsear el .env por su cuenta: delegá en dotenv")


def test_claves_duplicadas_las_encuentra_para_poder_avisar(tmp_path):
    """Un duplicado invisible fue la mitad del defecto; la otra mitad fue resolverlo distinto. Esto
    permite que una herramienta que vaya a borrar avise antes."""
    env = tmp_path / ".env"
    env.write_text("A=1\nB=2\nA=3\nA=4\n# A=9\n", encoding="utf-8")
    assert claves_duplicadas(env) == {"A": 3}
    env.write_text("A=1\nB=2\n", encoding="utf-8")
    assert claves_duplicadas(env) == {}
