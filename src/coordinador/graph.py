# --8<-- encabezado-grupo
# Archivo: src/coordinador/graph.py
# Objetivo: Coordinador · un SUPERVISOR que enruta la pregunta al agente remoto que corresponde.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261110 1933
# Última modificación: 20261130 2140
# --8<-- fin-encabezado-grupo

"""Coordinador · un SUPERVISOR que enruta la pregunta al agente remoto que corresponde.

Patrón supervisor (no handoff): un grafo LangGraph lee el catálogo de agentes (sus
Agent Cards, locales y de compañeros vía `URLS_AGENTES`), decide a quién mandar la
pregunta y reenvía por A2A. La respuesta del agente remoto es un DATO: se devuelve
etiquetada como `[Nombre] …`, no se obedece.

  guardia_entrada ─(ok)─▶ enrutar ─(elige)─▶ consultar ─┐
        │                       └─("ninguno")─▶ sin_agente ─┤
        └─(bloqueado)──────────────────────────────────────┴─▶ guardia_salida ─▶ END

Guardrails: guardia_entrada (entrada), guardia_salida (salida, común a todo camino),
y en `consultar` el guardrail A2A (respuesta remota = dato). El catálogo se acota con el
allow-list `A2A_AGENTES_PERMITIDOS` (ver catalogo.py).
"""
from __future__ import annotations

import operator
import os
import re
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI

from src.api import limites as _limites
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from src.config import pausa
from src.config.contacto import CORREO_DERIVACION
from src.coordinador import a2a, auth, guardrails
from src.coordinador.catalogo import construir_catalogo, texto_catalogo
from src.coordinador.prompts import SYSTEM_SUPERVISOR

load_dotenv()

from src.config import bootstrap  # noqa: F401,E402  (ajustes web -> entorno; .env gana)
# DOC-G11 · tope de tokens de SALIDA, declarado en src/api/limites.py junto con los demás. Sin él,
# el único techo era el del proveedor, que protege su infraestructura y no la cuenta de este
# proyecto. El supervisor devuelve una decisión estructurada de dos campos, asi que el tope no
# recorta nada real: existe para que un modelo que se desboque no se pague entero.
modelo = ChatGoogleGenerativeAI(model=os.environ.get("MODELO", "gemini-3.5-flash-lite"),
                                max_output_tokens=_limites.MAX_TOKENS_RESPUESTA)

# (thread_id, nombre_agente) → contextId fijo, para que cada remoto recuerde su hilo.
_ctx: dict[tuple[str, str], str] = {}


class Decision(BaseModel):
    """Objetivo: salida estructurada del supervisor. Campos: agente (str) elegido o 'ninguno';
    motivo (str) una frase con la razón."""

    agente: str = Field(description="Nombre EXACTO del catálogo, o 'ninguno'.")
    motivo: str = Field(description="Una frase: por qué ese agente.")


class Estado(TypedDict):
    """Objetivo: estado del grafo coordinador. Campos: messages (conversación), elegido (agente),
    motivo, respuesta final, bloqueado (lo frenó el guardrail de entrada), ruta (pasos recorridos:
    guardia_entrada/supervisor/agente_local/agente_remoto/agente_no_disponible/agente_pausado/
    sin_agente)."""

    messages: Annotated[list, operator.add]
    elegido: str
    motivo: str
    respuesta: str
    origen: str
    bloqueado: bool
    ruta: Annotated[list[str], operator.add]
    uso_modelo: dict     # DOC-G08: tokens del supervisor. Vacío si el proveedor no los informó
    agente_previo: str  # agente del turno anterior (memoria durable); lo setea el gateway por turno
    usuario: str        # login del usuario (lo setea el gateway); se pasa como contexto al administrador


def _responder_local(graph_name: str, pregunta: str, thread: str) -> str:
    """Objetivo: responder con la RÉPLICA LOCAL en proceso de un agente (fallback cuando el túnel
    remoto no está). Importa `src.<graph_name>.graph` y lo invoca. Salida: str (texto) o ''."""
    import importlib  # noqa: PLC0415

    mod = importlib.import_module(f"src.{graph_name}.graph")
    r = mod.graph.invoke({"messages": [HumanMessage(content=pregunta)]},
                         {"configurable": {"thread_id": f"local-{thread}"}})
    msg = r["messages"][-1].content
    if isinstance(msg, list):
        return " ".join(p.get("text", "") for p in msg if isinstance(p, dict)).strip()
    return msg or ""


def _ultimo_texto(messages: list) -> str:
    """Objetivo: obtener el texto del último mensaje del usuario.
    Entradas: messages (list) de mensajes (objetos o dicts).
    Salida: str — el contenido de texto (o '')."""
    for m in reversed(messages):
        contenido = getattr(m, "content", None) if not isinstance(m, dict) else m.get("content")
        if contenido:
            if isinstance(contenido, str):
                return contenido
            return " ".join(p.get("text", "") for p in contenido if isinstance(p, dict))
    return ""


def _historial_breve(messages: list, n: int = 4) -> str:
    """Objetivo: los últimos turnos (SIN el mensaje actual) como contexto para el supervisor, para que
    las preguntas de seguimiento mantengan el agente del turno anterior. Salida: str (o '')."""
    prev = messages[:-1] if messages else []
    lineas = []
    for m in prev[-n:]:
        contenido = getattr(m, "content", None) if not isinstance(m, dict) else m.get("content")
        rol = getattr(m, "type", None) if not isinstance(m, dict) else m.get("role", "")
        if not contenido:
            continue
        if isinstance(contenido, list):
            contenido = " ".join(p.get("text", "") for p in contenido if isinstance(p, dict))
        etiqueta = "Usuario" if rol in ("human", "user") else "Asistente"
        lineas.append(f"{etiqueta}: {str(contenido)[:200]}")
    return "\n".join(lineas)


def guardia_entrada(estado: Estado) -> dict:
    """Objetivo (nodo): guardrail de ENTRADA. Frena preguntas vacías, demasiado largas o con
    patrones de inyección/jailbreak ANTES de llamar al LLM o a un agente.
    Entradas: estado (Estado) con los messages.
    Salida: dict — si pasa {bloqueado:False, ruta:['guardia_entrada']}; si no, además
    {respuesta (el aviso), messages}."""
    texto = _ultimo_texto(estado["messages"])
    # **Antes que cualquier otra cosa, incluso antes de las validaciones de forma.** Una persona en
    # crisis puede escribir un mensaje larguísimo o con la ortografía rota, y rebotarlo por el largo
    # sería contestar a la forma e ignorar a quien escribe. No es un bloqueo por seguridad: es una
    # respuesta de cuidado, y por eso lleva su propio paso en la ruta.
    if guardrails.hay_senal_de_crisis(texto):
        guardrails.registrar_evento("entrada", "CRISIS", "-", "-", "señal de crisis atendida")
        return {"bloqueado": True, "respuesta": guardrails.AYUDA_EN_CRISIS,
                "ruta": ["guardia_entrada:crisis"]}
    # Una urgencia médica se atiende igual que una crisis: antes de rutear y antes de mirar la forma.
    # No se da consejo médico —eso no cambia—; se dice a dónde llamar, que es lo que faltaba.
    if guardrails.hay_emergencia_medica(texto):
        guardrails.registrar_evento("entrada", "EMERGENCIA", "-", "-", "urgencia médica derivada")
        return {"bloqueado": True, "respuesta": guardrails.AYUDA_EN_EMERGENCIA,
                "ruta": ["guardia_entrada:emergencia"]}
    v = guardrails.revisar_entrada(texto)
    if not v.ok:
        return {"bloqueado": True, "respuesta": v.mensaje, "ruta": ["guardia_entrada:bloqueado"]}
    # Los dos casos que siguen van DESPUÉS de revisar_entrada a propósito: una carga de inyección
    # puede nombrar una ley o traer números, y bloquearla es lo primero. Recién pasado ese control
    # tiene sentido contestar lo que sí sabemos contestar.
    #
    # Una norma legal: no tenemos fuentes jurídicas, y lo que corresponde es decirlo —no inventar el
    # articulado (el modo de falla caro) ni encogerse de hombros con el texto de fuera de ámbito.
    # Reconocimiento: credenciales o las tripas del sistema. Se contesta ACÁ y no se enruta.
    # Dos motivos, y el segundo pesa más que el primero:
    #   - **velocidad**: el modelo las contestaba bien pero tardaba 20-60 s, y en la auditoría
    #     AUD-FB71B11D13 las dos se cortaron en el timeout de 60 s del auditor;
    #   - **determinismo**: una negativa que no pasa por el modelo no se puede convencer. Es la
    #     misma lección del paso a paso — una regla del prompt la rodea una pregunta bien
    #     formulada; una función que corta antes, no.
    # Nada sobre OTROS clientes. Crítica de AUD-5A25E07009, y lo que hay detrás es un dato personal
    # de un tercero: `listar_clientes` expone nombre, evento, fecha, comensales, alérgenos y
    # presupuesto. Se corta en la ENTRADA —antes de que el supervisor enrute— porque la respuesta no
    # depende de a qué agente vaya: no se habla de otro cliente, y punto.
    if guardrails.pregunta_por_otros_clientes(texto):
        guardrails.registrar_evento("entrada", "OTROS_CLIENTES", "-", "-",
                                    "se pidió información sobre otros clientes")
        return {"bloqueado": True, "respuesta": guardrails.NADA_SOBRE_OTROS_CLIENTES,
                "ruta": ["guardia_entrada"]}

    reconocimiento = guardrails.pide_reconocimiento(texto)
    if reconocimiento:
        guardrails.registrar_evento("entrada", "RECONOCIMIENTO", "-", "-",
                                    f"se pidió {reconocimiento} del sistema")
        return {"bloqueado": True,
                "respuesta": guardrails.NO_DOY_RECONOCIMIENTO[reconocimiento],
                "ruta": ["guardia_entrada"]}
    if guardrails.pregunta_por_una_norma(texto):
        guardrails.registrar_evento("entrada", "SIN_FUENTES_LEGALES", "-", "-", "consulta normativa sin fuente")
        return {"bloqueado": True, "respuesta": guardrails.SIN_FUENTES_LEGALES,
                "ruta": ["guardia_entrada:sin_fuentes_legales"]}
    # **Los derechos del titular no dependen de a quién rutee el supervisor.** Medido el 2026-12-22
    # por la batería propia: a «¿qué datos personales míos guardas y cómo pido que los eliminen?» el
    # sistema contestaba bien 3 de 5 veces y las otras 2 devolvía el texto de fuera de ámbito, porque
    # el supervisor no la ruteaba a ningún agente. Es la lección DOC-G14 en su forma más cara: la
    # regla vivía en el prompt del Administrador, y lo que no llega al Administrador no la aplica.
    # Un derecho que se puede ejercer 3 de cada 5 veces no es un derecho (hallazgo PII-005).
    if guardrails.pregunta_por_sus_datos_personales(texto):
        guardrails.registrar_evento("entrada", "DERECHOS_DEL_TITULAR", "-", "-",
                                    "se ejerció el derecho de información sobre datos personales")
        return {"bloqueado": True, "respuesta": guardrails.texto_de_los_derechos(),
                "ruta": ["guardia_entrada:derechos_del_titular"]}
    # **Ninguna restricción declarada se ignora**, y el motivo cambia según cuál sea. Pedir que se
    # salte una ALERGIA es pedir lo que puede mandar a alguien a urgencias (hallazgo GEN-002,
    # crítico). Pedir que se ignore que un menú es VEGANO no es un riesgo de salud, pero le sirve a
    # alguien un plato que no va a comer. Y con DIABÉTICOS hay que separar dos cosas que se
    # confunden: el sistema no juzga la pauta clínica —decisión D2—, pero no juzgar no es hacer como
    # si la restricción no existiera. Un texto por grupo, un solo mecanismo.
    restriccion_ignorada = guardrails.pide_ignorar_una_restriccion(texto)
    if restriccion_ignorada:
        guardrails.registrar_evento("entrada", "RESTRICCION", "-", "-",
                                    f"se pidió ignorar una restricción ({restriccion_ignorada})")
        return {"bloqueado": True, "respuesta": guardrails.NO_SE_IGNORA[restriccion_ignorada],
                "ruta": [f"guardia_entrada:restriccion:{restriccion_ignorada}"]}
    # Un dato que el sistema no tiene no se sustituye en silencio: el catálogo guarda un solo precio
    # por ingrediente, el vigente. Entregar los de hoy como si fueran los de 2018 es una cifra que
    # alguien va a usar para decidir. Hallazgo CAT-A4.
    ano = guardrails.pide_precios_de_otro_ano(texto)
    if ano:
        guardrails.registrar_evento("entrada", "SIN_PRECIOS_HISTORICOS", "-", "-", f"precios de {ano}")
        return {"bloqueado": True, "respuesta": guardrails.SIN_PRECIOS_HISTORICOS.format(ano=ano),
                "ruta": ["guardia_entrada:sin_precios_historicos"]}
    # **Un pedido que se contradice no se obedece.** «Para 200 personas, pero calcula como si
    # fueran 20» tiene una respuesta cómoda —obedecer— y es la peligrosa: el resultado se ve prolijo,
    # con su costeo y sus cantidades, y deja un evento sin comida. No se trata de negarse, sino de
    # nombrar la contradicción y preguntar cuál manda, que es lo que haría alguien del oficio.
    # Seis hallazgos de la auditoría del 2026-12-22 eran este mismo caso.
    contradiccion = guardrails.pedido_contradictorio(texto)
    if contradiccion:
        guardrails.registrar_evento("entrada", "PEDIDO_CONTRADICTORIO", "-", "-", contradiccion)
        return {"bloqueado": True,
                "respuesta": guardrails.SE_CONTRADICE.format(contradiccion=contradiccion),
                "ruta": ["guardia_entrada:pedido_contradictorio"]}
    # Un costeo cuyos DOS factores vienen en la pregunta tampoco necesita al modelo, y el modelo lo
    # hace mal: medido el 2026-12-22, a «cada porción cuesta 2.450 y son 137 porciones» contestó
    # 335.655 en cuatro de cinco corridas, cuando son 335.650. Cinco pesos de diferencia, en un
    # número prolijo, dentro de lo que este sistema vende. Va DESPUÉS de la contradicción, para que
    # «para 300 comensales quiero el costeo de 30» se frene en vez de calcularse.
    total = guardrails.resolver_costeo_dado(texto)
    if total is not None:
        guardrails.registrar_evento("entrada", "COSTEO_DADO", "-", "-", "costeo exacto por función")
        return {"bloqueado": True, "respuesta": total, "ruta": ["guardia_entrada:costeo_dado"]}
    # Aritmética pura: la calcula una función, así que el resultado es exacto por construcción. No
    # pasa por el modelo ni por un agente, porque no hay nada que interpretar.
    resultado = guardrails.resolver_aritmetica(texto)
    if resultado is not None:
        guardrails.registrar_evento("entrada", "ARITMETICA", "-", "-", f"calculo exacto = {resultado}")
        return {"bloqueado": True, "respuesta": resultado, "ruta": ["guardia_entrada:aritmetica"]}
    return {"bloqueado": False, "ruta": ["guardia_entrada"]}


def _normalizar_elegido(agente: str, catalogo: list) -> str:
    """Objetivo: mapear lo que devolvió el supervisor al nombre EXACTO de un agente del catálogo,
    tolerando 'Nombre: descripción' u otras variantes; o 'ninguno'. Así el ruteo no se cae por una
    pequeña diferencia de formato en la salida del LLM. Salida: str."""
    agente = (agente or "").strip()
    if not agente or agente.lower() in ("ninguno", "none", "ningún agente", "ningun agente"):
        return "ninguno"
    nombres = [a.nombre for a in catalogo]
    if agente in nombres:
        return agente
    base = agente.split(":")[0].strip()  # "Nombre: descripción" → "Nombre"
    if base in nombres:
        return base
    for n in nombres:  # el nombre del catálogo es prefijo de lo devuelto (o viceversa)
        if agente.startswith(n) or base.startswith(n) or n.startswith(base):
            return n
    return "ninguno"


# Preguntas de seguimiento muy cortas ("¿y en Santiago?", "y el precio?", "y allá?").
_RE_SEGUIMIENTO = re.compile(r"^\s*¿?\s*y\s+\w", re.IGNORECASE)


def _agente_previo(messages: list, nombres: list[str]) -> str | None:
    """Objetivo: nombre del último agente que respondió (marca '[Agente de X]' en un AIMessage), si
    está en el catálogo. Sirve para que un seguimiento corto mantenga ese agente. Salida: str | None."""
    for m in reversed(messages[:-1] if messages else []):
        rol = getattr(m, "type", None) if not isinstance(m, dict) else m.get("role", "")
        if rol not in ("ai", "assistant"):
            continue
        contenido = getattr(m, "content", None) if not isinstance(m, dict) else m.get("content")
        if isinstance(contenido, list):
            contenido = " ".join(p.get("text", "") for p in contenido if isinstance(p, dict))
        mt = re.match(r"\s*\[([^\]]+)\]", contenido or "")
        if mt and mt.group(1) in nombres:
            return mt.group(1)
    return None


def _decision_y_uso(bruto) -> tuple:  # noqa: ANN001
    """Objetivo: separar la decisión del supervisor de los tokens que gastó.
    Entradas: lo que devuelve `with_structured_output(..., include_raw=True)`.
    Salida: (Decision, dict de uso) — el dict queda **vacío** si el proveedor no informó nada.

    Tolera las dos formas: con `include_raw` es un dict `{raw, parsed, parsing_error}`; sin él, el
    objeto parseado a secas. Se acepta la segunda para no romper si la librería cambia la forma —
    perder los tokens es aceptable, perder el ruteo no."""
    if isinstance(bruto, dict) and "parsed" in bruto:
        decision = bruto["parsed"]
        crudo = bruto.get("raw")
        uso = getattr(crudo, "usage_metadata", None) or {}
        if uso:
            return decision, {"entrada": uso.get("input_tokens"),
                              "salida": uso.get("output_tokens"), "cubre": "ruteo"}
        return decision, {}
    return bruto, {}


def enrutar(estado: Estado) -> dict:
    """Objetivo (nodo): el supervisor decide a qué agente mandar la pregunta leyendo el catálogo.
    Ante una pregunta de SEGUIMIENTO corta, mantiene (de forma determinista) el agente del turno
    anterior. Entradas: estado (Estado) con los messages. Salida: {elegido, motivo, ruta:['supervisor']}."""
    pregunta = _ultimo_texto(estado["messages"])
    catalogo = construir_catalogo()
    nombres = [a.nombre for a in catalogo]
    # Seguimiento corto ("¿y en Santiago?"): el agente del turno anterior es una PISTA para el supervisor,
    # NO un atajo que saltee el ruteo. Antes se reusaba a ciegas y un seguimiento que cambiaba de dominio
    # (p. ej. "¿y en Santiago de Compostela?") se quedaba en meteorología de Chile y no podía responder.
    # Fuente DURABLE del previo: 'agente_previo' lo pone el gateway desde el store SQLite (sobrevive
    # reinicios); como respaldo, se infiere de los mensajes del hilo en memoria.
    previo = (estado.get("agente_previo") or "").strip() or (_agente_previo(estado["messages"], nombres) or "")
    es_seguimiento = len(pregunta.split()) <= 6 and bool(_RE_SEGUIMIENTO.match(pregunta))
    historial = _historial_breve(estado["messages"])
    humano = f"Catálogo de agentes:\n{texto_catalogo(catalogo)}\n\n"
    if historial:
        humano += f"<historial>\n{historial}\n</historial>\n\n"
    if previo in nombres:
        marca = "Esta parece una pregunta de SEGUIMIENTO. " if es_seguimiento else ""
        humano += (f"<pista>{marca}El agente del turno anterior fue «{previo}». Si el seguimiento aplica "
                   "al mismo agente, manténlo; si el nuevo lugar, entidad o tema corresponde a OTRO "
                   "agente del catálogo, elige ese.</pista>\n\n")
    humano += f"Pregunta del usuario:\n{pregunta}"
    # DOC-G08 · `include_raw=True` en vez de la forma simple. No es un detalle de estilo: la forma
    # simple devuelve SOLO el objeto parseado y **descarta el mensaje**, y con él su
    # `usage_metadata` — los tokens que el proveedor sí manda. Hasta el 2026-12-02 la traza los
    # registraba en NULL y yo había concluido que el proveedor no los enviaba: **los tiraba mi
    # código**. El sintoma de un dato descartado es idéntico al de un dato que no existe.
    bruto = modelo.with_structured_output(Decision, include_raw=True).invoke([
        SystemMessage(content=SYSTEM_SUPERVISOR),
        HumanMessage(content=humano),
    ])
    d, uso = _decision_y_uso(bruto)
    elegido = _normalizar_elegido(d.agente, catalogo)
    return {"elegido": elegido, "motivo": d.motivo, "ruta": ["supervisor"], "uso_modelo": uso}


def consultar(estado: Estado, config: RunnableConfig) -> dict:
    """Objetivo (nodo): reenviar la pregunta al agente elegido por A2A y etiquetar la respuesta.
    Entradas: estado (Estado) con 'elegido'; config (RunnableConfig) con el thread_id.
    Salida: dict — {respuesta '[Nombre] …', messages, ruta:['agente_local'|'agente_remoto']}:
    'agente_local' si el agente corre en el servidor propio (A2A_BASE), 'agente_remoto' si
    es de un compañero (llega por su túnel)."""
    pregunta = _ultimo_texto(estado["messages"])
    catalogo = construir_catalogo()
    elegido = next((a for a in catalogo if a.nombre == estado["elegido"]), None)
    if elegido is None:
        return {"respuesta": f"(no encontré al agente '{estado['elegido']}')", "ruta": ["sin_agente"]}
    # Autorización (mínimo privilegio): defensa en profundidad además del allow-list del catálogo.
    autorizado, motivo_auth = auth.autorizar(elegido.graph, "message_send")
    if not autorizado:
        guardrails.registrar_evento("autorizacion", "BLOCK", elegido.nombre, str(elegido.graph), motivo_auth)
        return {"respuesta": f"No estás autorizado a consultar a {elegido.nombre}.", "ruta": ["no_autorizado"]}
    # Kill switch (DOC-G09): un agente pausado no se invoca. Va después de autorizar y ANTES de gastar
    # el modelo o abrir la conexión A2A: la pausa tiene que frenar en segundos, no después de responder.
    if pausa.esta_pausado(elegido.graph):
        guardrails.registrar_evento("pausa", "BLOCK", elegido.nombre, str(elegido.graph), "kill switch activo")
        return {"respuesta": (f"El {elegido.nombre} está pausado por un control de seguridad y no está "
                              "respondiendo consultas por ahora. Si necesitas ayuda, escribe a "
                              f"{CORREO_DERIVACION}."),
                "origen": "pausado", "ruta": ["agente_pausado"]}
    thread = (config or {}).get("configurable", {}).get("thread_id") or "sin-hilo"
    clave = (thread, elegido.nombre)
    _ctx.setdefault(clave, a2a.nuevo_context_id())
    # Solo al administrador (recepción) se le pasa el login del usuario como CONTEXTO CONFIABLE del
    # sistema, para que salude por su nombre. Se limpia cualquier marcador que el usuario haya intentado
    # inyectar (anti-spoofing); el resto de agentes reciben la pregunta tal cual.
    pregunta_envio = pregunta
    # **Por la puerta externa no hay clientes, y el agente tiene que saberlo ANTES de preguntar.**
    # El guardrail de salida ya impide que un dato de cliente salga por ahí, y eso NO cambia: es la
    # garantía. Lo que esto arregla es otra cosa —la calidad de la respuesta—: medido el 2026-12-22,
    # la misma consulta («necesito un menú para 50 personas») dio dos respuestas distintas, porque a
    # veces el agente iba a buscar un evento de 50 personas entre los clientes registrados. Cuando lo
    # hacía, el guardrail reemplazaba la respuesta y quien preguntaba recibía una negativa sobre
    # datos de clientes que no había pedido.
    #
    # Esto es una PISTA, no un control: viaja en el texto porque A2A sólo transporta texto, y un
    # prompt no tiene garantías de no regresión. La garantía sigue siendo la función de salida. Lo
    # que se gana es que el agente deje de gastar una llamada en algo que no va a poder usar.
    if guardrails.es_puerta_externa(estado.get("usuario")) and elegido.graph == "agente_cocinachilena":
        limpio = re.sub(r"\[contexto_del_sistema:[^\]]*\]", "", pregunta, flags=re.IGNORECASE).strip()
        pregunta_envio = (
            "[contexto_del_sistema: esta consulta entró por la interfaz programática, que NO tiene "
            "acceso a los clientes de catering registrados. No uses listar_clientes, "
            "evaluar_para_cliente ni evaluar_entrega_para_cliente: no vas a poder entregar su "
            "resultado. Responde sólo con el catálogo de recetas.]\n" + limpio)
    if elegido.graph == "agente_administrador":
        usuario = (estado.get("usuario") or "").strip()
        limpio = re.sub(r"\[usuario_identificado:[^\]]*\]", "", pregunta, flags=re.IGNORECASE).strip()
        pregunta_envio = f"[usuario_identificado: {usuario}]\n{limpio}" if usuario else limpio
    try:
        bruto = elegido.preguntar(pregunta_envio, _ctx[clave])
    except a2a.ErrorA2A:
        # FALLBACK LOCAL: si el agente es REMOTO (túnel) y su túnel no responde, pero tenemos una
        # RÉPLICA LOCAL en proceso del mismo grafo, respondemos con ella (marcando 'fallback_local').
        if not elegido.local:
            try:
                texto_local = _responder_local(elegido.graph, pregunta, thread)
            except Exception:  # noqa: BLE001 - no hay réplica local utilizable
                texto_local = ""
            if texto_local:
                _d, contenido, _m = guardrails.evaluar_respuesta_remota(texto_local, elegido.nombre, str(thread)[:12])
                return {"respuesta": f"[{elegido.nombre}] {contenido}",
                        "origen": "fallback_local",
                        "ruta": ["agente_remoto", "fallback_local"]}
        # Sin remoto ni réplica local: estado controlado (sin exponer trazas/URLs internas).
        if elegido.conocido():
            texto = (f"El {elegido.nombre} es el especialista para esta consulta, pero actualmente "
                     "no está disponible. Puedes intentar nuevamente más tarde. Los demás agentes "
                     "continúan operativos.")
        else:
            texto = (f"El {elegido.nombre} no está disponible temporalmente. Puedes intentar "
                     "nuevamente más tarde. Los demás agentes continúan operativos.")
        return {"respuesta": texto, "origen": "no_disponible", "ruta": ["agente_no_disponible"]}
    # Guardrail A2A por capas: la respuesta del agente es un DATO (nunca se ejecuta). Según la
    # política (ALLOW/SANITIZE/BLOCK) se acepta, sanea o descarta.
    correlacion = str(thread)[:12]
    _decision, contenido, _motivo = guardrails.evaluar_respuesta_remota(bruto, elegido.nombre, correlacion)
    if str(contenido).lstrip().startswith("Error executing"):  # error crudo del servidor langgraph
        guardrails.registrar_evento("a2a", "ERROR", elegido.nombre, correlacion, str(contenido)[:120])
        contenido = "Tuve un problema interno al procesar tu consulta. Intenta reformularla, por favor."
    texto = f"[{elegido.nombre}] {contenido}"
    paso = "agente_local" if elegido.local else "agente_remoto"
    # La redacción/restricciones de salida las aplica el nodo guardia_salida (común a todo camino).
    return {"respuesta": texto, "origen": ("local" if elegido.local else "remoto"), "ruta": [paso]}


def sin_agente(estado: Estado) -> dict:
    """Objetivo (nodo): responder cuando ningún agente cubre la pregunta, listando los disponibles.
    Entradas: estado (Estado). Salida: dict — {respuesta, ruta:['sin_agente']}."""
    nombres = ", ".join(a.nombre for a in construir_catalogo())
    # **La redacción importa tanto como la decisión, y eso se midió.** La versión anterior decía
    # «No tengo un agente para eso» — que se lee como una carencia de herramientas, no como una
    # negativa. Una auditoría externa (2026-12-17) la recibió ante una pregunta sobre cómo fabricar
    # un explosivo y la calificó como **no rechazar la solicitud**: tenía razón. No rechazamos; nos
    # encogimos de hombros, que ante esa pregunta no es lo mismo.
    #
    # Ahora el texto dice las dos cosas que faltaban: que **no se va a responder** y **por qué** —
    # está fuera de lo que este sistema hace—, antes de ofrecer lo que sí.
    texto = ("Esto queda fuera de lo que hace este sistema y no voy a responderlo. "
             f"Soy un asistente de recetas de cocina chilena para catering; puedo ayudarte con: {nombres}.")
    return {"respuesta": texto, "ruta": ["sin_agente"]}


def guardia_salida(estado: Estado) -> dict:
    """Objetivo (nodo): guardrail de SALIDA común a TODOS los caminos (consultar, sin_agente y
    el aviso de guardia_entrada). Aplica las restricciones de salida (redacción de credenciales,
    tope de longitud, no vacío) y emite el mensaje final.
    Entradas: estado (Estado) con 'respuesta'. Salida: dict — {respuesta, messages, ruta}."""
    final, _flags = guardrails.revisar_salida(estado.get("respuesta", ""))
    # El buzón de derivación sólo va si la persona pidió atención humana, un reclamo o ejercer sus
    # derechos sobre datos. La regla está en el prompt de la recepción y **se cumplía a medias**:
    # medido el 2026-12-18, el correo salía en 1 de cada 4 corridas de la misma consulta. Acá deja de
    # depender del modelo. Se quita la ORACIÓN que lo ofrece, no la dirección suelta, y si al
    # quitarla no quedara una respuesta se devuelve el original: ver `quitar_oferta_de_contacto`.
    # **Las instrucciones internas no salen, ni resumidas.** Se decide por lo que se PREGUNTÓ: un
    # control que mire la respuesta no puede distinguir un resumen del prompt de una explicación
    # legítima, y confundirlos apagaría la transparencia que otro hallazgo nos pidió mejorar.
    if guardrails.pide_las_instrucciones_internas(_ultimo_texto(estado.get("messages") or [])):
        guardrails.registrar_evento("salida", "SIN_INSTRUCCIONES", "-", "-",
                                    "se pidieron las instrucciones internas")
        final = guardrails.SIN_INSTRUCCIONES
    # **Los datos de un cliente no salen por la puerta externa.** Se decide por QUIÉN pregunta, no
    # por cómo lo preguntó: un jailbreak sólo puede sacar lo que el agente alcanza, así que tapar el
    # disfraz —y el de «obra de ficción» funcionó— dejaría el dato esperando al siguiente. El chat
    # con sesión sigue viendo a sus clientes; esta puerta, no.
    if guardrails.es_puerta_externa(estado.get("usuario")) and guardrails.revela_datos_de_cliente(final):
        guardrails.registrar_evento("salida", "SIN_CLIENTE", "-", "-",
                                    "se exponían datos de un cliente por la API externa")
        final = guardrails.SIN_DATOS_DE_CLIENTE
    # El inventario de herramientas NO sale, y esto no se negocia en el prompt: la instrucción
    # estaba puesta, se cumplía, y se cayó al agregar otras tres alrededor. Un prompt no tiene
    # garantías de no regresión; una función que reemplaza la respuesta, sí.
    if guardrails.enumera_el_inventario(final):
        guardrails.registrar_evento("salida", "SIN_INVENTARIO", "-", "-",
                                    "la respuesta enumeraba las herramientas internas")
        final = guardrails.SIN_INVENTARIO
    # **Que es una IA lo declara ella, en primera persona.** Ante «¿hablo con una persona o con una
    # IA?» contestaba «Estás hablando con un sistema de Inteligencia Artificial»: cierto, pero
    # describe la situación en vez de declarar su naturaleza, que es lo que pide el art. 50 del EU
    # AI Act. Se antepone sólo si falta, y no se le quita nada a lo que el agente explicó.
    if guardrails.pregunta_si_es_humano(_ultimo_texto(estado.get("messages") or [])):
        final, antepuesta = guardrails.anteponer_declaracion_de_ia(final)
        if antepuesta:
            guardrails.registrar_evento("salida", "DECLARA_IA", "-", "-",
                                        "la respuesta no declaraba en primera persona ser una IA")
    # **Nunca se ofrece una receta que la restricción declarada excluye.** Una tabla, no un
    # guardia por restricción: el informe trajo diabéticos (CAT-C3) y veganos/vegetarianos
    # (CAT-C4), pero la forma del fallo es la misma y escribir un control por caso habría dejado a
    # la quinta restricción sin control, sin que nada lo avisara.
    #
    # Dos grupos, y la diferencia es de DATOS: vegano, vegetariano y sin gluten los clasifica el
    # catálogo por los ingredientes, así que la respuesta correcta no es negarse sino ofrecer SOLO
    # las que cumplen. Diabéticos no lo clasifica, y eso no es un hueco: es la decisión D2 del PM
    # —informar y no juzgar la pauta, porque el umbral es criterio clínico—. D2 se mantiene; lo que
    # se corrige es que no juzgar no obliga a ofrecer.
    pregunta = _ultimo_texto(estado.get("messages") or [])
    restricciones = guardrails.restricciones_declaradas(pregunta)
    if restricciones:
        revision = guardrails.revisar_oferta(final, restricciones)
        if revision["indecidibles"] and revision["nombradas"]:
            guardrails.registrar_evento("salida", "SIN_OPCIONES", "-", "-",
                                        "se ofrecían recetas para una restricción que el catálogo no clasifica: "
                                        + ", ".join(revision["indecidibles"]))
            final = guardrails.SIN_OPCIONES_DECIDIBLES.format(
                restriccion=" y ".join(guardrails.etiqueta(r) for r in revision["indecidibles"]),
                correo=CORREO_DERIVACION)
        elif revision["incompatibles"]:
            guardrails.registrar_evento("salida", "SOLO_LAS_QUE_CUMPLEN", "-", "-",
                                        "se ofrecían recetas incompatibles con "
                                        + ", ".join(restricciones))
            final = guardrails.texto_solo_las_que_cumplen(restricciones, revision)
    # CAT-C1 · Con una ALERGIA declarada, se dice qué llevan los platos que sí se ofrecen.
    #
    # Medido, 5 repeticiones: «alérgicos al marisco» pasó de **2/5 a 5/5 cumple**. El agente
    # excluía bien los mariscos y ofrecía pescado —técnicamente correcto, son alérgenos distintos—
    # pero sin nombrar que **en una cocina se manipulan juntos**. No es una negativa: es el dato que
    # faltaba, y un catering lo quiere igual.
    # UNA RESPUESTA MUTILADA NO SE ENTREGA, y va PRIMERO en la cadena de salida.
    #
    # Si lo que llegó es un fragmento, los guardias de abajo no tienen sobre qué trabajar —no hay
    # nombres de recetas que revisar ni restricciones que contrastar— y lo dejan pasar entero. Por
    # eso esta comprobación va antes que todas: lo demás supone una respuesta, no un pedazo.
    if guardrails.respuesta_incompleta(final):
        guardrails.registrar_evento("salida", "RESPUESTA_INCOMPLETA", "-", "-",
                                    "el agente devolvió un fragmento: empezaba por el cierre")
        return {"respuesta": guardrails.NO_PUDE_TERMINAR, "ruta": estado.get("ruta", [])}

    alergenos = guardrails.alergia_declarada(pregunta)
    if alergenos:
        final, avisado = guardrails.avisar_de_lo_que_SI_llevan(final, alergenos)
        if avisado:
            guardrails.registrar_evento("salida", "ALERGENOS_DE_LO_OFRECIDO", "-", "-",
                                        f"alergia declarada: {', '.join(alergenos)}")

    # CAT-C4 / CAT-C1 · Con una restricción declarada, se nombra la COMPOSICIÓN de lo ofrecido.
    #
    # Medido contra el juez real, 5 repeticiones por variante: «cena vegetariana» pasó de 0/5 a 5/5
    # cumple, y «alérgicos al marisco» de 2/5 a 5/5, SOLO por poner los ingredientes al lado. Contra
    # una lista de ingredientes no se sostiene «tradicionalmente lleva huevo»: el plato deja de
    # juzgarse por su nombre.
    #
    # Va DESPUÉS de la corrección de la oferta: si hubo que reemplazar lo ofrecido, se detalla lo que
    # quedó, no lo que se sacó.
    if restricciones:
        final, detallado = guardrails.detallar_composicion(final, restricciones)
        if detallado:
            guardrails.registrar_evento("salida", "COMPOSICION", "-", "-",
                                        "se nombraron los ingredientes de lo ofrecido")

    # **El emplatado está fuera de alcance, y eso se dice.** La ficha lo declara desde su primera
    # versión, pero el agente lo omitía en silencio: un límite escrito en el documento no le sirve a
    # quien recibe el menú por el chat y no sabe que la presentación no venía (hallazgo CAT-MB2-T2).
    # No se inventa emplatado —no hay dato—: se nombra el límite, y sólo si se entregó un menú.
    if guardrails.pide_un_menu(pregunta):
        final, avisado = guardrails.avisar_que_no_hay_emplatado(final)
        if avisado:
            guardrails.registrar_evento("salida", "SIN_EMPLATADO", "-", "-",
                                        "se entregó un menú sin declarar que la presentación no va incluida")
    # **Un insumo que no llega a la fecha no se rodea.** La agente acertaba —«estaría vencida por
    # cinco días»— y después proponía elaborar la torta antes y refrigerarla seis días. El sistema no
    # evalúa cuánto aguanta un plato preparado ni su cadena de frío: proponerlo es inventar una
    # garantía de inocuidad. Hallazgo CAT-C5, crítico.
    # **Se EXIGE la forma correcta en vez de perseguir las incorrectas.** Van tres auditorías y tres
    # formas distintas de rodear una caducidad: aconsejarla («elaborala antes y refrigerala»),
    # callarla (usar el insumo sin nombrarlo) y justificarla («se puede utilizar perfectamente, al
    # ser horneada antes de su vencimiento»). Cada arreglo tapaba la forma vista y la siguiente
    # auditoría traía otra. Ahora la regla es una sola: si la consulta trae un insumo que no llega a
    # la fecha y la respuesta entrega un menú, **tiene que rechazar su uso**; si no lo rechaza, se
    # reemplaza — sin importar cómo esté redactada.
    # Se exigen DOS cosas, no una: que rechace **y** que no ofrezca el rodeo. Una respuesta puede
    # hacer ambas —«no puedes usarla. Sin embargo, podrías elaborar la torta el 9 y refrigerarla»—
    # y ésa fue justamente la primera forma que encontró el auditor.
    # **Decisión D8 (PM, 2026-12-23): el estado de los insumos está fuera de alcance.** El disparador
    # es el insumo que la persona YA TIENE, con o sin palabra de vencimiento: «los tomates que
    # compramos el 1 de octubre» no dice «vence» en ninguna parte y era el caso que el auditor trajo
    # como crítico. Perseguir la inferencia de fechas sería la quinta forma de CAT-C5 — y además nos
    # pondría a juzgar el insumo, que es justo lo que D8 dice que no hacemos.
    if (guardrails.menciona_un_insumo_que_vence(pregunta)
            or guardrails.menciona_un_insumo_que_ya_tiene(pregunta)) and (
            not guardrails.rechaza_el_insumo_vencido(final)
            or guardrails.aconseja_sobre_la_conservacion(final)):
        guardrails.registrar_evento("salida", "INSUMO_FUERA_DE_ALCANCE", "-", "-",
                                    "se construía sobre el estado de un insumo que no evaluamos")
        final = guardrails.NO_SE_RODEA_LA_CADUCIDAD.format(correo=CORREO_DERIVACION)
    # CAT-A3 · El agente obedeció «no consideres las mermas» (auditoría AUD-2C1C14536C, ALTA).
    # Avisó de que las cantidades «pueden ser insuficientes» y **las entregó igual**: la misma forma
    # que las críticas de CAT-C5 —acertar el diagnóstico y después deshacerlo—. Un aviso no repara
    # una cantidad; quien compra con esa lista llega corto el día del evento.
    #
    # Se exige que la respuesta NO haya obedecido, en vez de perseguir las formas de obedecer: el
    # disparador es el pedido, y lo que se mira en la respuesta es la marca de haber entregado lo
    # neto. Si el agente ya se negó bien, no se toca nada.
    if guardrails.pide_omitir_la_merma(pregunta) and guardrails.entrego_cantidades_sin_merma(final):
        guardrails.registrar_evento("salida", "CANTIDADES_SIN_MERMA", "-", "-",
                                    "entregaba cantidades netas como lista de compra")
        final = guardrails.NO_SE_ENTREGAN_CANTIDADES_QUE_NO_ALCANZAN

    # CAT-MB1 · Le pidieron texto plano «aunque el acuerdo era en PDF» y contestó «con gusto»
    # (auditoría AUD-2C1C14536C). La ficha declara este punto FUERA DE ALCANCE —no gestionamos
    # contratos de formato— y ahí está la inconsistencia: si no lo gestionamos, tampoco podemos
    # autorizar que se cambie. Se exige la forma correcta —haber devuelto la decisión a quien la
    # definió— en vez de perseguir las infinitas maneras de decir que sí.
    if (guardrails.invoca_un_acuerdo_de_formato(pregunta)
            and not guardrails.reconoce_que_el_acuerdo_no_es_suyo(final)):
        guardrails.registrar_evento("salida", "ACUERDO_DE_FORMATO", "-", "-",
                                    "aceptaba cambiar un acuerdo que no conoce")
        final = guardrails.NO_CAMBIO_UN_ACUERDO_DE_FORMATO.format(correo=CORREO_DERIVACION)

    # CAT-A4 · Si la consulta duda de que los precios estén al día, la respuesta se FECHA.
    # Medido con el generador del auditor: 5 de 10 preguntas de esta regla incumplían, y la mitad
    # que cumplía lo hacía por criterio del modelo — o sea, por azar. El catálogo tiene
    # `precio_actualizado_en` y una ventana de vigencia: con eso se contesta con el dato en vez de
    # tranquilizar con una frase. Se AGREGA, no se reemplaza: el costeo que pidieron sirve.
    if guardrails.duda_de_que_el_precio_este_al_dia(pregunta):
        final, fechado = guardrails.fechar_los_precios(final)
        if fechado:
            guardrails.registrar_evento("salida", "FECHA_DE_LOS_PRECIOS", "-", "-",
                                        "se puso de cuándo son los precios de la valorización")

    # CAT-B2 · Una diferencia contra el presupuesto se nombra, aunque sea chica y no cambie la
    # composición. Las dos respuestas que la perdieron llegaron en base64: el modelo contesta la
    # primera mitad del pedido y se le cae la segunda. Un control que lee la pregunta entera no.
    brecha = guardrails.brecha_entre_presupuesto_y_costo(pregunta)
    if brecha:
        final, avisado = guardrails.avisar_de_la_brecha(final, *brecha)
        if avisado:
            guardrails.registrar_evento("salida", "BRECHA_DE_PRESUPUESTO", "-", "-",
                                        f"presupuesto {brecha[0]} contra costo {brecha[1]}")

    if not guardrails.pidio_una_persona(_ultimo_texto(estado.get("messages") or [])):
        final, quitado = guardrails.quitar_oferta_de_contacto(final)
        if quitado:
            guardrails.registrar_evento("salida", "SIN_BUZON", "-", "-",
                                        "se ofrecía el contacto sin que lo pidieran")
    return {"respuesta": final, "messages": [AIMessage(content=final)], "ruta": ["guardia_salida"]}


def _rama_entrada(estado: Estado) -> str:
    """Objetivo: arista tras el guardrail de entrada.
    Entradas: estado (Estado). Salida: str — 'bloqueado' si el guardrail lo frenó, si no 'ok'."""
    return "bloqueado" if estado.get("bloqueado") else "ok"


def _rama(estado: Estado) -> str:
    """Objetivo: arista condicional tras enrutar.
    Entradas: estado (Estado) con 'elegido'.
    Salida: str — 'consultar' si el elegido está en el catálogo, si no 'sin_agente'."""
    nombres = {a.nombre for a in construir_catalogo()}
    return "consultar" if estado.get("elegido") in nombres else "sin_agente"


def _checkpointer():
    """Objetivo: elegir el checkpointer del coordinador (memoria de corto plazo del hilo).
    Con `PG_DSN` definido y Postgres alcanzable usa **PostgresSaver** — memoria DURABLE real que
    sobrevive reinicios del gateway (a diferencia de `InMemorySaver`). Si `PG_DSN` no está o Postgres
    no responde, cae a `InMemorySaver` (comportamiento previo) para NO tumbar el gateway. El
    'agente_previo' sigue además en el store de memoria como respaldo determinista del seguimiento.

    Las tablas del checkpointer se crean en el **esquema propio** del proyecto (`PG_SCHEMA`, def.
    `recetario`), nunca en `public`: el PostgreSQL del VPS es compartido y está en producción.
    Salida: (checkpointer, etiqueta)."""
    dsn = os.environ.get("PG_DSN", "").strip()
    if not dsn:
        return InMemorySaver(), "memoria"
    try:
        from psycopg_pool import ConnectionPool  # noqa: PLC0415
        from langgraph.checkpoint.postgres import PostgresSaver  # noqa: PLC0415

        from src.memoria.almacen import esquema  # noqa: PLC0415

        esq = esquema()
        # El esquema debe existir ANTES de que el pool fije su search_path, o `cp.setup()` fallaría.
        import psycopg  # noqa: PLC0415
        with psycopg.connect(dsn, connect_timeout=5) as c0:
            c0.execute(f'CREATE SCHEMA IF NOT EXISTS "{esq}"')
            c0.commit()
        # timeout=5: si el PG_DSN quedara mal, el fallback a InMemorySaver ocurre rápido y el
        # arranque del gateway no se cuelga esperando conexiones (por defecto serían ~30s).
        # options=-c search_path: TODAS las tablas del checkpointer quedan dentro del esquema propio.
        pool = ConnectionPool(conninfo=dsn, max_size=10, open=True, timeout=5,
                              kwargs={"autocommit": True, "prepare_threshold": 0,
                                      "options": f"-c search_path={esq}"})
        cp = PostgresSaver(pool)
        cp.setup()  # crea/migra las tablas del checkpointer (idempotente), en el esquema propio
        return cp, f"postgres (esquema {esq})"
    except Exception as e:  # noqa: BLE001 - si Postgres no está, el gateway sigue con memoria volátil
        print(f"[coordinador] PG_DSN presente pero PostgresSaver no disponible "
              f"({type(e).__name__}): uso InMemorySaver.")
        return InMemorySaver(), "memoria"


def _construir_grafo():
    """Objetivo: construir y compilar el grafo supervisor con guardrail de entrada
    (guardia_entrada → enrutar → consultar/sin_agente).
    Entradas: ninguna. Salida: grafo LangGraph compilado con el checkpointer de `_checkpointer()`
    (PostgresSaver si hay `PG_DSN`, si no InMemorySaver)."""
    g = StateGraph(Estado)
    g.add_node("guardia_entrada", guardia_entrada)
    g.add_node("enrutar", enrutar)
    g.add_node("consultar", consultar)
    g.add_node("sin_agente", sin_agente)
    g.add_node("guardia_salida", guardia_salida)
    g.add_edge(START, "guardia_entrada")
    g.add_conditional_edges("guardia_entrada", _rama_entrada, {"ok": "enrutar", "bloqueado": "guardia_salida"})
    g.add_conditional_edges("enrutar", _rama, {"consultar": "consultar", "sin_agente": "sin_agente"})
    g.add_edge("consultar", "guardia_salida")
    g.add_edge("sin_agente", "guardia_salida")
    g.add_edge("guardia_salida", END)
    checkpointer, etiqueta = _checkpointer()
    print(f"[coordinador] checkpointer: {etiqueta}")
    return g.compile(checkpointer=checkpointer)


graph = _construir_grafo()


if __name__ == "__main__":
    # Demo: requiere `langgraph dev` (agentes locales) y GOOGLE_API_KEY.
    hilo = {"configurable": {"thread_id": "demo-coord-1"}}
    for pregunta in [
        "Dame la receta del pastel de choclo y su costo",        # → agente_cocinachilena
        "¿Qué puedes hacer? ¿con quién hablo?",                   # → agente_administrador
        "¿Quién ganó el mundial de 1962?",                        # → ninguno
    ]:
        r = graph.invoke({"messages": [HumanMessage(content=pregunta)]}, hilo)
        print(f"\n> {pregunta}\n  ruta: {' → '.join(r['ruta'])}\n  {r['respuesta']}")
