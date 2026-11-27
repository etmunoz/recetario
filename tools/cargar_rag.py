# --8<-- encabezado-grupo
# Archivo: tools/cargar_rag.py
# Objetivo: Carga documentos de recetas (`data/rag/`) al RAG (backend local o Redis).
# Proyecto: Recetario para Servicios de Catering (RAG reusable, src/rag/).
# Creación: 20261127
# --8<-- fin-encabezado-grupo

"""Carga documentos (`.md`/`.txt`/`.pdf`) de `data/rag/` al RAG (infra en `src/rag/`).

Capacidad conservada para MÁS ADELANTE: hoy ningún agente consulta el RAG; este cargador deja la
infraestructura lista para cuando se incorpore un agente de recetas sobre documentos.

Backends (variable `RAG_BACKEND`): 'local' (InMemoryVectorStore, sin servidor; por defecto) o 'redis'
(RediSearch vía `REDIS_URL`). Requiere `GOOGLE_API_KEY` para calcular los embeddings.

Uso:
    uv run python tools/cargar_rag.py
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))  # permite `python tools/…` con imports `src.*`

from src.rag import rag  # noqa: E402


def main() -> int:
    """Objetivo: cargar los documentos de `data/rag` al RAG. Salida: int — 0 si indexó, 1 si falló."""
    if rag.BACKEND == "redis" and not rag.disponible():
        print(f"✗ Redis no responde en {rag.REDIS_URL}. Revisa REDIS_URL o usa RAG_BACKEND=local.")
        return 1
    destino = f"índice '{rag.REDIS_INDEX}' en {rag.REDIS_URL}" if rag.BACKEND == "redis" else f"archivo {rag.LOCAL_FILE}"
    print(f"Cargando {rag.CARPETA_DOCS} → {destino} (backend {rag.BACKEND}) …")
    try:
        n = rag.cargar()
    except Exception as exc:  # noqa: BLE001
        print(f"✗ {exc}")
        return 1
    print(f"✓ {n} fragmentos indexados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
