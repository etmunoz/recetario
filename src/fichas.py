# --8<-- encabezado-grupo
# Archivo: src/fichas.py
# Objetivo: Fichas (Agent Card) de los agentes locales: nombre y descripcion (identidad funcional).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261110 1952
# Última modificación: 20261117 1508
# --8<-- fin-encabezado-grupo

"""Fichas (Agent Card) de los agentes locales: nombre y descripción.

Con A2A nativo de `langgraph dev`, la tarjeta la publica el servidor a partir del `name` y la
`description` del assistant. Aquí se definen esos textos y `tools/configurar_fichas.py` los aplica con
`PATCH /assistants/<id>`. Tarea 2: agentes LOCALES con identidad funcional (nombre = funcionalidad); el
`agente_administrador` conoce al resto a partir de estas fichas.
"""
from __future__ import annotations

FICHAS: dict[str, dict[str, str]] = {
    "agente_cocinachilena": {
        "name": "Agente de Cocina Chilena",
        "description": (
            "Cocina chilena: conoce recetas clásicas, muestra ingredientes, calcula cuánto cuesta "
            "producir una receta (por ingrediente, total y por persona, en CLP), recomienda recetas por "
            "restricción (vegetariano, vegano, sin gluten, económica) y da una estimación nutricional "
            "aproximada (kcal). No responde fuera de la cocina."
        ),
    },
    "agente_administrador": {
        "name": "Agente Administrador",
        "description": (
            "Recepción y orientación del sistema de agentes (se llama «tarea2curso2»): da la bienvenida "
            "saludando según la hora de Santiago, recuerda el nombre del usuario (y lo pregunta si no lo "
            "sabe), conoce las habilidades de todos los demás y dice qué agentes hay y a quién conviene "
            "preguntarle. También atiende saludos, cortesías y despedidas. No resuelve la consulta "
            "especializada él mismo: orienta y deriva."
        ),
    },
}
