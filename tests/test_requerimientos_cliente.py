# --8<-- encabezado-grupo
# Archivo: tests/test_requerimientos_cliente.py
# Objetivo: Que un requerimiento de cliente a medias no entre al sistema.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 1140
# Última modificación: 20261201 1140
# --8<-- fin-encabezado-grupo

"""Pruebas de `src/requerimientos/clientes.py` — fase 1 del plan de remediación.

Un requerimiento dice **qué puede comer la gente de ese cliente**. Lo que estas pruebas cuidan no es
que el YAML se lea: es que **uno a medias no entre**, porque el sistema decidiría qué se le sirve a
alguien con un dato que nadie revisó.
"""
from __future__ import annotations

import datetime
import pathlib
import sys

import pytest
import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from src.requerimientos import clientes  # noqa: E402

BASE = {
    "cliente": "Catering de Prueba",
    "evento": "Evento de prueba",
    "fecha_evento": "2026-12-12",
    "comensales": {"total": 40, "con_restriccion": {"sin gluten": 2}},
}


def _escribir(tmp_path: pathlib.Path, datos: dict, nombre: str = "caso.yaml") -> pathlib.Path:
    p = tmp_path / nombre
    p.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")
    return p


# ── el ejemplo versionado ────────────────────────────────────────────────────────────────────────

def test_el_ejemplo_versionado_carga_y_es_coherente():
    """Si el ejemplo de la carpeta no carga, el contrato que documenta no vale nada."""
    reqs = clientes.cargar_todos()
    assert reqs, f"no hay requerimientos en {clientes.CARPETA}"
    for r in reqs:
        assert r.comensales.total > 0
        assert sum(r.comensales.con_restriccion.values()) <= r.comensales.total
        assert r.linea_separada_sin_gluten in (clientes.SI, clientes.NO, clientes.NO_SE)


# ── lo que NO puede entrar ───────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("campo", ["cliente", "evento", "fecha_evento", "comensales"])
def test_falta_un_campo_obligatorio(tmp_path: pathlib.Path, campo: str):
    datos = {k: v for k, v in BASE.items() if k != campo}
    with pytest.raises(clientes.RequerimientoInvalido, match=campo):
        clientes.cargar(_escribir(tmp_path, datos))


def test_mas_comensales_con_restriccion_que_comensales(tmp_path: pathlib.Path):
    """La contradicción interna que un humano no nota leyendo: 50 de 40."""
    datos = {**BASE, "comensales": {"total": 40, "con_restriccion": {"vegetariano": 50}}}
    with pytest.raises(clientes.RequerimientoInvalido, match="más comensales con restricción"):
        clientes.cargar(_escribir(tmp_path, datos))


def test_una_restriccion_que_el_sistema_no_sabe_evaluar(tmp_path: pathlib.Path):
    """Aceptarla sería un filtro que no filtra: el cliente creería que está cubierta."""
    datos = {**BASE, "comensales": {"total": 10, "con_restriccion": {"kosher": 3}}}
    with pytest.raises(clientes.RequerimientoInvalido, match="restricción desconocida"):
        clientes.cargar(_escribir(tmp_path, datos))


def test_una_fecha_ambigua_no_pasa(tmp_path: pathlib.Path):
    """En catering la fecha es la diferencia entre un insumo vigente y uno vencido."""
    datos = {**BASE, "fecha_evento": "el viernes"}
    with pytest.raises(clientes.RequerimientoInvalido, match="fecha_evento"):
        clientes.cargar(_escribir(tmp_path, datos))


@pytest.mark.parametrize("valor", [0, -500, "cuatro mil"])
def test_un_presupuesto_que_no_es_un_entero_positivo(tmp_path: pathlib.Path, valor):
    datos = {**BASE, "presupuesto_clp_por_persona": valor}
    with pytest.raises(clientes.RequerimientoInvalido, match="presupuesto"):
        clientes.cargar(_escribir(tmp_path, datos))


def test_un_tercer_valor_inventado_para_la_linea_separada(tmp_path: pathlib.Path):
    datos = {**BASE, "linea_separada_sin_gluten": "quizás"}
    with pytest.raises(clientes.RequerimientoInvalido, match="linea_separada_sin_gluten"):
        clientes.cargar(_escribir(tmp_path, datos))


def test_un_yaml_roto_no_se_lee_a_medias(tmp_path: pathlib.Path):
    p = tmp_path / "roto.yaml"
    p.write_text("cliente: [sin cerrar\n", encoding="utf-8")
    with pytest.raises(clientes.RequerimientoInvalido, match="ilegible"):
        clientes.cargar(p)


def test_si_uno_falla_falla_todo(tmp_path: pathlib.Path):
    """No se devuelven «los que se pudieron leer»: un requerimiento que no carga es un cliente que
    quedaría sin sus restricciones, y eso no puede pasar en silencio."""
    _escribir(tmp_path, BASE, "bueno.yaml")
    _escribir(tmp_path, {k: v for k, v in BASE.items() if k != "cliente"}, "malo.yaml")
    with pytest.raises(clientes.RequerimientoInvalido, match="malo.yaml"):
        clientes.cargar_todos(tmp_path)


# ── los tres valores, y el que NO se afirma ──────────────────────────────────────────────────────

def test_omitir_la_linea_separada_no_la_afirma_ni_la_niega(tmp_path: pathlib.Path):
    """El valor por omisión es `no_se`. Omitir el campo **no puede** convertirse en una afirmación —
    es la misma regla que `alergenos_estado` en el catálogo: el silencio no es un «no tiene»."""
    r = clientes.cargar(_escribir(tmp_path, BASE))
    assert r.linea_separada_sin_gluten == clientes.NO_SE


@pytest.mark.parametrize("valor,esperado", [("si", "si"), ("No", "no"), (" NO_SE ", "no_se")])
def test_los_tres_valores_se_normalizan(tmp_path: pathlib.Path, valor: str, esperado: str):
    r = clientes.cargar(_escribir(tmp_path, {**BASE, "linea_separada_sin_gluten": valor}))
    assert r.linea_separada_sin_gluten == esperado


# ── lo que se usa para decidir ───────────────────────────────────────────────────────────────────

def test_los_dias_hasta_el_evento_se_cuentan_contra_una_fecha_dada():
    """Se mide contra una fecha que se pasa, no contra `hoy`: una prueba que dependa del reloj
    empieza a fallar sola el día del evento, y el error parecería del código."""
    r = clientes.cargar_todos()[0]
    assert r.dias_hasta_el_evento(datetime.date(2026, 12, 1)) == 11
    assert r.dias_hasta_el_evento(datetime.date(2026, 12, 13)) == -1, "un evento pasado da negativo"


def test_los_alergenos_declarados_quedan_normalizados(tmp_path: pathlib.Path):
    """Sin espacios, en minúsculas y sin repetidos: el mismo CSV canónico del catálogo, para que
    compararlos no dependa de cómo los escribió quien llenó el YAML."""
    datos = {**BASE, "alergenos_declarados": [" MANI ", "mani", "Frutos_Secos", ""]}
    r = clientes.cargar(_escribir(tmp_path, datos))
    assert r.alergenos_declarados == ("frutos_secos", "mani")
