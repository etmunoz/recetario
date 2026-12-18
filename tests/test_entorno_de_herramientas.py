# --8<-- encabezado-grupo
# Archivo: tests/test_entorno_de_herramientas.py
# Objetivo: Que el .env lo lea UN solo cargador, y que resuelva igual que la aplicación.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1950
# Última modificación: 20261202 2055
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

from src.config.entorno import (CLAVES_QUE_DECIDEN_DONDE_SE_BORRA, avisar_de_duplicadas,
                                cargar_env, claves_duplicadas, leer_env)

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
    permite que una herramienta que vaya a borrar avise antes. Devuelve las LÍNEAS, que es lo que
    ubica el problema; la cuenta es `len()`."""
    env = tmp_path / ".env"
    env.write_text("A=1\nB=2\nA=3\nA=4\n# A=9\n", encoding="utf-8")
    assert claves_duplicadas(env) == {"A": [1, 3, 4]}
    env.write_text("A=1\nB=2\n", encoding="utf-8")
    assert claves_duplicadas(env) == {}


def test_el_aviso_NO_imprime_valores_porque_PG_DSN_lleva_la_clave(tmp_path, capsys):
    """Regla 3 de AGENTS.md: los secretos no pasan por el chat ni por la pantalla. `PG_DSN` lleva la
    contraseña de la base, y esto lo consume una herramienta que imprime avisos. Un número de línea
    ubica el problema sin filtrar nada."""
    env = tmp_path / ".env"
    # permitido-secreto: son SEÑUELOS inventados, escritos a un .env de tmp_path que se borra con el
    # test. Existen para comprobar que el aviso NO los imprime; sin un valor con forma de credencial
    # la prueba no mediría nada. El hook de secretos los frenó —bien— y por eso se declara acá.
    env.write_text(
        "PG_DSN=postgres://u:SUPERSECRETO@h/db\nX=1\n"      # permitido-secreto: señuelo inventado
        "PG_DSN=postgres://u:OTROSECRETO@h/db2\n",           # permitido-secreto: señuelo inventado
        encoding="utf-8")
    avisar_de_duplicadas("Esta prueba", env)
    salida = capsys.readouterr().out
    assert "SUPERSECRETO" not in salida and "OTROSECRETO" not in salida, salida
    assert "líneas 1, 3" in salida, salida


def test_avisar_distingue_una_duplicada_PELIGROSA_de_una_inocua(tmp_path, capsys):
    """La diferencia que decide si una herramienta destructiva se detiene. `MODELO` duplicada es un
    detalle; `PG_DSN` duplicada significa que podría estar borrando en otra base."""
    env = tmp_path / ".env"
    env.write_text("MODELO=a\nMODELO=b\n", encoding="utf-8")
    assert avisar_de_duplicadas("X", env) is False
    assert "ninguna decide dónde se borra" in capsys.readouterr().out

    env.write_text("PG_SCHEMA=uno\nPG_SCHEMA=otro\n", encoding="utf-8")
    assert avisar_de_duplicadas("X", env) is True
    assert "DECIDE DÓNDE SE BORRA" in capsys.readouterr().out


def test_una_duplicada_INOCUA_ocupa_UNA_linea_y_no_un_bloque(tmp_path, capsys):
    """Un `.env` puede tener un duplicado legítimo y **permanente**: en esta máquina, un bloque
    «sólo local» que pisa el puerto del servidor con `A2A_BASE`. Con el formato anterior, el bloque
    completo salía en CADA corrida destructiva, para siempre, diciendo algo que no cambia y que no
    decide nada.

    *Un aviso que siempre aparece por un motivo legítimo enseña a ignorar el aviso* — y el que
    importa, el de la clave que decide dónde se borra, viaja por el mismo canal. Es la misma lección
    que «una lista mitad ruido enseña a ignorarla»."""
    env = tmp_path / ".env"
    env.write_text("A2A_BASE=uno\nMODELO=x\nA2A_BASE=dos\n", encoding="utf-8")
    avisar_de_duplicadas("X", env)
    salida = capsys.readouterr().out.strip()
    assert len(salida.splitlines()) == 1, f"ocupó {len(salida.splitlines())} líneas:\n{salida}"
    assert "A2A_BASE" in salida, "no nombró la clave: un aviso que no se puede accionar es ruido igual"


def test_la_inocua_NO_se_esconde_cuando_ademas_hay_una_peligrosa(tmp_path, capsys):
    """Abreviar no es ocultar: cuando hay una peligrosa, la inocua sigue nombrada — en una línea, sin
    ocupar el espacio de la que importa."""
    env = tmp_path / ".env"
    env.write_text("A2A_BASE=uno\nPG_DSN=a\nA2A_BASE=dos\nPG_DSN=b\n", encoding="utf-8")
    assert avisar_de_duplicadas("X", env) is True
    salida = capsys.readouterr().out
    assert "PG_DSN" in salida and "DECIDE DÓNDE SE BORRA" in salida
    assert "A2A_BASE" in salida, "escondió la inocua en vez de abreviarla"
    assert "1 que no decide" in salida, f"concordancia en singular: {salida}"


def test_sin_env_no_hay_aviso_y_por_eso_el_servidor_nunca_se_frena(tmp_path, capsys):
    """La purga de las 04:30 corre por timer, **sin nadie mirando**. Que se negara ahí cambiaría un
    problema por otro: un control de retención (DOC-G05) que deja de correr en silencio.

    No puede pasar, y el motivo es estructural, no una excepción escrita: **el despliegue excluye el
    `.env`**, así que en el servidor no hay archivo que pueda tener duplicados. Esta prueba fija ese
    supuesto: si algún día se desplegara un `.env`, acá habría que volver a pensar."""
    assert avisar_de_duplicadas("X", tmp_path / "no-existe.env") is False
    assert capsys.readouterr().out == ""
    excluidos = (RAIZ / "deploy" / "deploy_local_a_vps.sh").read_text(encoding="utf-8")
    assert '".env"' in excluidos, "el despliegue ya no excluye el .env: revisá el aviso de duplicadas"


def test_las_claves_peligrosas_son_las_que_la_persistencia_USA():
    """`CLAVES_QUE_DECIDEN_DONDE_SE_BORRA` es una lista escrita a mano, y este repositorio ya pagó
    varias veces por listas así. Esto la ata a la capa que de verdad decide dónde se escribe: si
    alguien renombra la variable de entorno, la lista deja de proteger y **nada lo avisaría**."""
    almacen = (RAIZ / "src" / "memoria" / "almacen.py").read_text(encoding="utf-8")
    for clave in CLAVES_QUE_DECIDEN_DONDE_SE_BORRA:
        assert clave in almacen, (
            f"«{clave}» ya no aparece en src/memoria/almacen.py: o se renombró, o la lista sobra")


@pytest.mark.parametrize("herramienta", ["reset_evaluador.py", "purgar_datos_antiguos.py"])
def test_las_herramientas_que_BORRAN_consultan_el_aviso(herramienta):
    """Derivado: las dos que borran tienen que llamar al aviso Y poder detenerse. Comprobar sólo que
    importan la función dejaría pasar una que la llama y sigue igual."""
    t = (RAIZ / "tools" / herramienta).read_text(encoding="utf-8")
    assert "avisar_de_duplicadas(" in t, f"{herramienta} no consulta las claves duplicadas"
    assert "--con-claves-duplicadas" in t, f"{herramienta} no ofrece forma de forzarlo a sabiendas"
    assert "2" in t.split("avisar_de_duplicadas(")[1][:400], (
        f"{herramienta} avisa pero no se detiene: el aviso sin freno es decoración")


# ── la suite es hermética también respecto del modelo (2026-12-18) ──────────────────────────────

def test_la_suite_corre_con_una_clave_de_juguete_y_no_con_la_real():
    """**Verde en local, rojo en CI** — el peor estado posible, porque el rojo deja de mirarse.

    `src/coordinador/graph.py` construye el cliente de Gemini al importarse, y esa construcción
    exige una clave. En una máquina de desarrollo la suite pasaba porque `dotenv` lee el `.env`;
    en CI, que no tiene `.env`, fallaban cuatro pruebas. **Se fusionaron cuatro PR sin que nadie
    mirara el resultado de CI**, que es exactamente lo que le pasa a un control que falla siempre.

    Esta prueba fija las dos mitades de la decisión: que haya clave (para que el import no reviente)
    y que **no sea la de verdad** (para que ninguna prueba pueda hacer una llamada cobrada aunque
    alguien la escriba por error)."""
    import os  # noqa: PLC0415

    from tests.conftest import CLAVE_DE_JUGUETE  # noqa: PLC0415

    for variable in ("GOOGLE_API_KEY", "GEMINI_API_KEY"):
        valor = os.environ.get(variable, "")
        assert valor, (
            f"{variable} está vacía durante la suite: el import de `src/coordinador/graph.py` "
            "va a reventar con ValidationError, y eso sólo se ve en CI.")
        assert valor == CLAVE_DE_JUGUETE, (
            f"{variable} NO es la clave de juguete del conftest. Si es la real, la suite puede "
            "gastar dinero y además corre distinto en local que en CI.")
