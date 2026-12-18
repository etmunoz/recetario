# --8<-- encabezado-grupo
# Archivo: src/config/contacto.py
# Objetivo: El canal de derivación a una persona (DOC-G14), leído del entorno en un solo lugar.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261130 2140
# Última modificación: 20261202 1830
# --8<-- fin-encabezado-grupo

"""El canal de derivación a una persona (DOC-G14 · auditoría AUD-2E9A9EA757).

Cuando el sistema no puede responder, o la persona pide hablar con alguien, se le ofrece escribir a
este buzón. Vive acá porque varias copias del mismo valor terminan diciendo cosas distintas.

Lo usan **cuatro** lugares: el prompt del agente de cocina, **el prompt del Administrador**, el saludo
del chat y el aviso de agente pausado.

> **El prompt del Administrador entró el 2026-12-02, y su ausencia de esta lista era el defecto.**
> La instrucción de escalamiento estaba sólo en el agente de cocina, y la pregunta «quiero hablar con
> una persona del equipo» la enruta el supervisor —bien— al Administrador: el agente que no la tenía
> contestaba que esto es un sistema automatizado y dejaba a la persona sin salida. Lo encontró la
> primera corrida del conjunto de referencia (bitácora 0065), y esta lista escrita a mano lo decía
> sin que nadie la leyera. **Lo que lo sostiene ahora no es esta lista**, que puede volver a
> envejecer, sino la prueba `test_TODO_agente_que_atiende_a_una_persona_ofrece_el_canal_de_derivacion`
> (`tests/test_pii_y_transparencia.py`), que recorre los agentes declarados en `src/fichas.py`.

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

# ── el Delegado de Protección de Datos ──────────────────────────────────────────────────────────
# **Es un rol con nombre, no un buzón más.** La Ley 21.719 y el RGPD piden una persona identificable
# a quien dirigir el ejercicio de derechos —acceso, rectificación, supresión, oposición,
# portabilidad— y ésta es la vía formal. Va separada de `CORREO_DERIVACION`, que es la recepción
# general: mezclarlas haría que un reclamo de datos personales entrara por el mismo lugar que una
# duda sobre una receta, y la ley distingue.
#
# **Tiene que estar en los correos exentos del enmascarado** (`guardrails._correos_propios`). Si no,
# el guardrail lo convierte en `[CORREO]` y la persona se queda sin poder ejercer su derecho — que
# es exactamente lo que estuvo a punto de pasar con el buzón de derivación.
DELEGADO_PROTECCION_DATOS = os.environ.get("DELEGADO_PROTECCION_DATOS", "Ezequiel Muñoz")
CORREO_PROTECCION_DATOS = (os.environ.get("CORREO_PROTECCION_DATOS") or "ezequiel@etmk.cl")
