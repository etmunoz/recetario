# --8<-- encabezado-grupo
# Archivo: src/requerimientos/__init__.py
# Objetivo: Los requerimientos del cliente de catering, versionados en YAML.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 1130
# Última modificación: 20261201 1130
# --8<-- fin-encabezado-grupo
"""Los requerimientos del cliente de catering (requisito N6)."""
from src.requerimientos.clientes import (  # noqa: F401
    CARPETA,
    RequerimientoInvalido,
    cargar,
    cargar_todos,
    listar,
)
