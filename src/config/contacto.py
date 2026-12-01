# --8<-- encabezado-grupo
# Archivo: src/config/contacto.py
# Objetivo: El canal de derivación a una persona (DOC-G14), leído del entorno en un solo lugar.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 2140
# Última modificación: 20261130 2140
# --8<-- fin-encabezado-grupo

"""El canal de derivación a una persona (DOC-G14 · auditoría AUD-2E9A9EA757).

Cuando el sistema no puede responder, o la persona pide hablar con alguien, se le ofrece escribir a
este buzón. Lo usan tres lugares —el prompt del agente de cocina, el saludo del chat y el aviso de
agente pausado— y por eso vive acá: tres copias del mismo valor terminan diciendo cosas distintas.

Sale del entorno (regla 5 de AGENTS.md): `CORREO_DERIVACION`; si no está, `MAIL_FROM`, que es el
buzón propio del proyecto; y como último recurso el mismo valor por omisión que usa
`src/canales/correo.py`.
"""
from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

CORREO_DERIVACION = (os.environ.get("CORREO_DERIVACION") or os.environ.get("MAIL_FROM")
                     or "recetario@etmk.cl")
