# --8<-- encabezado-grupo
# Archivo: src/rag/__init__.py
# Objetivo: Paquete RAG reutilizable (infraestructura, sin agente asociado).
# Proyecto: Recetario para Servicios de Catering
# Creación: 20261127
# --8<-- fin-encabezado-grupo
"""RAG reutilizable. Uso: `from src.rag import cargar, buscar, disponible`."""
from .rag import buscar, cargar, disponible

__all__ = ["buscar", "cargar", "disponible"]
