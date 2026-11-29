# --8<-- encabezado-grupo
# Archivo: tests/test_persistencia_postgres.py
# Objetivo: Pruebas de la persistencia única en PostgreSQL: esquema propio, fallback y política del login.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261129 1550
# Última modificación: 20261129 1609
# --8<-- fin-encabezado-grupo

"""Pruebas de la persistencia única en PostgreSQL. Herméticas: no tocan ningún Postgres real.

Cubre lo que no se puede romper sin que alguien se entere:
- el **esquema propio** se valida como identificador (nada de inyección por `PG_SCHEMA`);
- cada almacén funciona contra su **fallback volátil** (sin `PG_DSN`), lectura y escritura;
- la **política del login** cuando hay `PG_DSN` pero Postgres no responde: valida contra la caché,
  rechaza escrituras de credenciales y NO re-siembra la `CLAVE_INICIAL`.
"""
from __future__ import annotations

import importlib

import pytest

DSN_MUERTO = "postgresql://nadie:x@127.0.0.1:59999/no-existe"


def test_esquema_por_defecto_y_validacion(monkeypatch):
    """El esquema es 'recetario' por defecto y un PG_SCHEMA raro se rechaza (no se interpola a ciegas)."""
    from src.memoria import almacen
    monkeypatch.delenv("PG_SCHEMA", raising=False)
    assert almacen.esquema() == "recetario"
    monkeypatch.setenv("PG_SCHEMA", "recetario_qa")
    assert almacen.esquema() == "recetario_qa"
    for malo in ('public"; DROP SCHEMA x', "con espacio", "1numero", ""):
        monkeypatch.setenv("PG_SCHEMA", malo)
        if malo == "":
            assert almacen.esquema() == "recetario"  # vacío = por defecto
        else:
            with pytest.raises(ValueError):
                almacen.esquema()


def test_config_y_estado_en_fallback(monkeypatch):
    """Sin PG_DSN, el almacén de config y el estado de Gemini operan en el fallback volátil."""
    from src.config import ajustes, estado
    importlib.reload(ajustes)
    importlib.reload(estado)
    assert ajustes.estado()["durable"] is False
    assert ajustes.set("RAG_BACKEND", "local") is True
    assert ajustes.get("RAG_BACKEND") == "local"
    assert ajustes.set("CLAVE_QUE_NO_ESTA_PERMITIDA", "x") is False
    assert ajustes.estados()["RAG_BACKEND"] is True
    estado.set_gemini(False, "cuota agotada")
    g = estado.gemini()
    assert g["ok"] is False and "cuota" in g["detalle"]


def test_catalogo_se_siembra_en_el_fallback(monkeypatch):
    """El catálogo vive en PostgreSQL, pero si no está se siembra desde los dicts del módulo y el
    agente sigue respondiendo (no queda sin datos por una caída de la base)."""
    from src.agente_cocinachilena import bd_recetas
    importlib.reload(bd_recetas)
    assert bd_recetas.asegurar_bd(forzar=True) == "mem"
    assert len(bd_recetas.listar_recetas()) >= 20
    r = bd_recetas.costear_receta("Pastel de choclo", 4)
    assert r["total_clp"] > 0 and r["por_persona_clp"] == round(r["total_clp"] / 4)


def test_usuarios_en_fallback_sin_dsn(monkeypatch):
    """Sin PG_DSN (desarrollo/tests) el store volátil es el almacén legítimo: siembra y login completos."""
    from src.config import usuarios
    importlib.reload(usuarios)
    assert usuarios.seed(["ezequiel", "gustavo"], "clave-inicial", "ezequiel") is True
    assert usuarios.verificar("ezequiel", "clave-inicial") is True
    assert usuarios.es_admin("ezequiel") is True and usuarios.es_admin("gustavo") is False
    assert usuarios.debe_cambiar("ezequiel") is True
    assert usuarios.cambiar_clave("ezequiel", "mi-clave-propia") is True
    assert usuarios.verificar("ezequiel", "mi-clave-propia") is True
    assert usuarios.debe_cambiar("ezequiel") is False


def test_login_con_postgres_caido_usa_cache_y_rechaza_escrituras(monkeypatch):
    """Con PG_DSN configurado pero Postgres caído: valida contra la caché, no acepta cambios de
    credenciales y NO re-siembra la CLAVE_INICIAL (una caída no debe degradar las claves)."""
    from src.config import usuarios
    importlib.reload(usuarios)
    # caché como la deja una lectura durable previa (clave 'secreta-personal')
    salt = "00" * 16
    usuarios._CACHE["ezequiel"] = {
        "usuario": "ezequiel", "salt": salt, "hash": usuarios._hash("secreta-personal", salt),
        "debe_cambiar": 0, "rol": "admin", "ts": "2026-11-20T10:00:00",
    }
    monkeypatch.setenv("PG_DSN", DSN_MUERTO)  # Postgres configurado, pero inalcanzable

    e = usuarios.estado()
    assert e["durable"] is False and e["cacheados"] == 1
    # sigue entrando quien ya estaba en la caché, con su clave real
    assert usuarios.verificar("ezequiel", "secreta-personal") is True
    assert usuarios.verificar("ezequiel", "otra") is False
    assert usuarios.es_admin("ezequiel") is True
    # ninguna escritura de credenciales se acepta mientras Postgres no esté
    assert usuarios.cambiar_clave("ezequiel", "clave-nueva-123") is False
    assert usuarios.resetear_clave("ezequiel", "clave-nueva-456") is False
    assert usuarios.crear("nuevo", "clave-nueva-789") is False
    # y la clave inicial NO revive
    assert usuarios.seed(["ezequiel", "gustavo"], "clave-inicial", "ezequiel") is False
    assert usuarios.verificar("ezequiel", "clave-inicial") is False
    assert usuarios.verificar("ezequiel", "secreta-personal") is True


def test_administracion_de_usuarios(monkeypatch):
    """Alta, cambio de rol y baja de cuentas (lo que usa el sitio de administración)."""
    from src.config import usuarios
    importlib.reload(usuarios)
    assert usuarios.crear("ana", "clave-inicial-1", rol="user") is True
    assert usuarios.es_admin("ana") is False
    assert usuarios.debe_cambiar("ana") is True
    assert usuarios.cambiar_rol("ana", "admin") is True
    assert usuarios.es_admin("ana") is True
    assert usuarios.cambiar_rol("ana", "jefa") is False          # rol inválido
    assert usuarios.cambiar_rol("nadie", "admin") is False       # no existe
    assert usuarios.resetear_clave("ana", "corta") is False      # menos de 6 caracteres
    assert usuarios.resetear_clave("ana", "clave-nueva-2") is True
    assert usuarios.verificar("ana", "clave-nueva-2") is True
    assert usuarios.borrar("ana") is True
    assert usuarios.borrar("ana") is False                       # ya no está
    assert usuarios.verificar("ana", "clave-nueva-2") is False


def test_escrituras_de_usuarios_rechazadas_sin_postgres(monkeypatch):
    """Con PG_DSN pero Postgres caído, tampoco se aceptan altas, bajas ni cambios de rol."""
    from src.config import usuarios
    importlib.reload(usuarios)
    usuarios.crear("ana", "clave-inicial-1", rol="user")
    monkeypatch.setenv("PG_DSN", DSN_MUERTO)
    assert usuarios.crear("otra", "clave-inicial-1") is False
    assert usuarios.cambiar_rol("ana", "admin") is False
    assert usuarios.borrar("ana") is False


def test_clasificacion_de_errores_de_gemini(monkeypatch):
    """Distinguir 'sin saldo' (402, hay que comprar créditos) de 'cuota' (429, se pasa solo).

    El saldo prepago no se puede consultar por API: el 402 es la única señal programática de que la
    cuenta llegó a cero, así que clasificarlo bien es lo que evita un diagnóstico equivocado."""
    from src.config import estado

    # sin saldo -> hay que comprar créditos
    for texto in ("402 Payment Required",
                  "google.api_core.exceptions.PaymentRequired: 402 Payment Required",
                  "Your prepay balance is insufficient",
                  "billing account has no credit",
                  "Error: billing is not enabled for this project"):
        assert estado.motivo(texto) == "saldo", texto

    # cuota -> se pasa solo
    for texto in ("429 RESOURCE_EXHAUSTED",
                  "Quota exceeded for quota metric 'Generate requests'",
                  "rate limit reached"):
        assert estado.motivo(texto) == "cuota", texto

    # un 402 suelto sin contexto de pago no se toma como falta de saldo
    assert estado.motivo("el modelo devolvió 402 tokens de entrada") == ""
    assert estado.motivo("TimeoutError: connection reset") == ""
    assert estado.motivo("") == ""

    # es_cuota() sigue sirviendo de atajo para "la clave tiene un problema"
    assert estado.es_cuota("402 Payment Required") is True
    assert estado.es_cuota("429 RESOURCE_EXHAUSTED") is True
    assert estado.es_cuota("TimeoutError") is False
