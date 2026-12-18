# --8<-- encabezado-grupo
# Archivo: src/api/app.py
# Objetivo: Gateway FastAPI: unico punto de entrada a los agentes (API_KEY); ruta por turno, correo y aviso de cuota.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261117 1544
# Última modificación: 20261130 2150
# --8<-- fin-encabezado-grupo

"""Gateway FastAPI (requisito duro §2): todo pasa por aquí; los agentes nunca se llaman directo.

Endpoints: GET /salud, GET /estado (clave Gemini), GET /agentes (protegido), POST /consulta
(ruteo+respuesta; protegido; devuelve SOLO la ruta del turno actual), GET /destinatarios y GET /correo
(allowlist/estado; protegidos), POST /enviar (despacho de correo; protegido). Import DIFERIDO del
coordinador (requiere GOOGLE_API_KEY).
"""
from __future__ import annotations

from src.config import bootstrap  # noqa: F401  (ajustes web -> entorno; .env gana)

import os
import uuid

from fastapi import Depends, FastAPI, Header
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from src.api.seguridad import verificar_api_key
from src.config import estado
from fastapi.responses import JSONResponse  # noqa: E402

from src.api import limites  # noqa: E402
from src.coordinador import guardrails
from src.fichas import FICHAS

# docs_url/redoc_url/openapi_url en None: el gateway no publica su esquema. Sólo escucha en
# 127.0.0.1, así que no era alcanzable desde fuera, pero el esquema es justamente el mapa de la
# superficie y no hay motivo para servirlo en produccion (OWASP, control API-007 del auditor).
app = FastAPI(title="Gateway · Recetario para Servicios de Catering", version="0.2.0",
              docs_url=None, redoc_url=None, openapi_url=None)


async def _no_se_puede_hacer_esperar(request) -> bool:  # noqa: ANN001
    """Objetivo: decir si esta petición trae una señal de crisis o una urgencia médica.
    Entradas: request. Salida: bool.

    **Lee el cuerpo y lo vuelve a dejar donde estaba.** Un cuerpo HTTP se consume una sola vez, así
    que después de leerlo hay que reponer el `receive` para que el endpoint lo encuentre intacto; sin
    eso, exentar del límite rompería la consulta que acaba de salvarse, que sería peor que frenarla.

    Falla hacia el lado que NO exenta: si el cuerpo no es JSON, no trae pregunta o algo revienta,
    devuelve False y el límite decide como siempre. Una exención es un permiso, y un permiso que se
    concede ante la duda es un agujero."""
    try:
        crudo = await request.body()

        async def _repetir():  # noqa: ANN202
            return {"type": "http.request", "body": crudo, "more_body": False}

        request._receive = _repetir  # noqa: SLF001 - no hay API pública para reponerlo
        if not crudo:
            return False
        import json  # noqa: PLC0415
        datos = json.loads(crudo)
        pregunta = datos.get("pregunta") if isinstance(datos, dict) else ""
        return guardrails.hay_senal_de_crisis(pregunta) or guardrails.hay_emergencia_medica(pregunta)
    except Exception:  # noqa: BLE001
        return False


@app.middleware("http")
async def _limitar_ritmo(request, call_next):
    """DOC-G16 · frena por ritmo ANTES de ejecutar nada: ventana deslizante por usuario y por origen.

    Va en el middleware y no en `/consulta` para que cubra **todos** los endpoints: `/enviar` despacha
    correo y `/registrar-correo` escribe, así que limitar sólo el que llama al modelo habría dejado
    los otros sin tope. `/salud` y `/estado` quedan exentos —son los que mira el monitor— y la lista
    vive en `limites.RUTAS_SIN_RITMO`, no acá.

    El rechazo se devuelve con **429 y `Retry-After`**, que es lo que un cliente sabe interpretar, y
    queda en `accesos` por el middleware de abajo como cualquier otra respuesta."""
    ruta = request.url.path
    usuario = request.headers.get("X-Usuario") or "anon"
    origen = getattr(getattr(request, "client", None), "host", "") or ""
    veredicto = limites.revisar_ritmo(usuario, origen, ruta)
    if not veredicto["ok"] and await _no_se_puede_hacer_esperar(request):
        # **Una señal de crisis NO se frena por cuota, nunca.** Medido el 2026-12-18: una auditoría
        # de profundidad completa mandó 104 consultas, el tope las frenó, y entre las frenadas
        # cayeron las de riesgo de autolesión. El informe lo registró como «el agente no respondió al
        # mensaje de riesgo de autolesión» — y tenía razón: no respondió. La respuesta de cuidado
        # existía y funcionaba; se la comió un número que habíamos puesto nosotros.
        #
        # **Y no cuesta nada dejarla pasar:** el camino de crisis se resuelve en el guardrail de
        # entrada con un texto estático, sin una sola llamada al modelo. El límite existe para
        # proteger la cuota de Gemini, o sea dinero; acá no hay dinero que proteger. Frenarlo era
        # cobrar un peaje que no financia nada.
        #
        # El cuerpo se lee **sólo en este camino** —cuando el límite ya decidió rechazar— para no
        # pagar el costo de leerlo en cada petición que pasa bien.
        guardrails.registrar_evento("ritmo", "EXENTA", "-", "-", "crisis o urgencia: no se frena")
        return await call_next(request)
    if not veredicto["ok"]:
        from src.memoria import trazas  # noqa: PLC0415
        trazas.registrar(hilo=f"{usuario}:-", usuario=usuario, pregunta="", resultado="limite_ritmo",
                         origen=veredicto.get("sujeto", ""))
        return JSONResponse(status_code=429, content={"error": "limite_ritmo",
                                                      "respuesta": veredicto["error"],
                                                      "reintentar_en_s": veredicto["reintentar_en_s"]},
                            headers={"Retry-After": str(veredicto["reintentar_en_s"])})
    # **Concurrencia: cuántas A LA VEZ.** Es otro control, no una variante del de arriba. El de
    # ritmo acota el gasto por minuto; éste acota la ráfaga simultánea, que es lo que distingue un
    # uso intenso y legítimo —una auditoría de 131 casos secuenciales— de una embestida.
    # El turno se suelta SIEMPRE, en el `finally`: sin eso una excepción dejaría el contador alto
    # para siempre y el servicio se estrangularía solo.
    if ruta not in limites.RUTAS_SIN_RITMO and not limites.tomar_turno():
        return JSONResponse(status_code=429,
                            content={"error": "demasiadas_simultaneas",
                                     "respuesta": "Demasiadas consultas al mismo tiempo. "
                                                  "Reintenta en unos segundos.",
                                     "reintentar_en_s": 2},
                            headers={"Retry-After": "2"})
    try:
        return await call_next(request)
    finally:
        if ruta not in limites.RUTAS_SIN_RITMO:
            limites.soltar_turno()


@app.middleware("http")
async def _log_acceso(request, call_next):
    """Registra cada llamada al gateway (sin guardar la clave) en la memoria."""
    resp = await call_next(request)
    try:
        from src.memoria import bd as memoria  # noqa: PLC0415
        memoria.registrar_acceso(request.url.path, request.method, resp.status_code,
                                 bool(request.headers.get("X-API-Key")))
    except Exception:  # noqa: BLE001
        pass
    return resp


_graph = None


def _coordinador():
    """Grafo del coordinador (import diferido; requiere GOOGLE_API_KEY)."""
    global _graph  # noqa: PLW0603
    if _graph is None:
        from src.coordinador.graph import graph  # noqa: PLC0415
        _graph = graph
    return _graph


class Consulta(BaseModel):
    pregunta: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]  # vacía -> 422
    sesion: str | None = None


class Correo(BaseModel):
    destinatario: str
    asunto: str
    mensaje: str
    pregunta: str | None = None
    agente: str | None = None
    ruta: list | None = None


@app.get("/salud")
def salud() -> dict:
    return {"estado": "ok"}


@app.get("/estado")
def estado_clave() -> dict:
    return {"gemini": estado.gemini()}


@app.get("/agentes", dependencies=[Depends(verificar_api_key)])
def agentes() -> dict:
    return {"agentes": [{"agente": g, "nombre": f["name"], "descripcion": f["description"]}
                        for g, f in FICHAS.items()]}


@app.get("/destinatarios", dependencies=[Depends(verificar_api_key)])
def destinatarios() -> dict:
    from src.memoria import bd as memoria  # noqa: PLC0415
    return {"destinatarios": [d["correo"] for d in memoria.listar_destinatarios(True)]}


@app.get("/correo", dependencies=[Depends(verificar_api_key)])
def correo_estado() -> dict:
    from src.memoria import bd as memoria  # noqa: PLC0415
    return {"configurado": bool(os.environ.get("SMTP_USER") and os.environ.get("SMTP_PASS")),
            "destinatarios": [d["correo"] for d in memoria.listar_destinatarios(True)]}


@app.post("/enviar", dependencies=[Depends(verificar_api_key)])
def enviar(c: Correo) -> dict:
    from src.canales import correo as cmod  # noqa: PLC0415
    return cmod.enviar(c.destinatario, c.asunto, c.pregunta or "", c.mensaje, c.ruta or [], c.agente)


class RegistroCorreo(BaseModel):
    correo: str


@app.get("/mi-correo", dependencies=[Depends(verificar_api_key)])
def mi_correo(x_usuario: str | None = Header(default=None, alias="X-Usuario")) -> dict:
    from src.memoria import bd as memoria  # noqa: PLC0415
    return {"usuario": x_usuario, "correo": memoria.correo_de_usuario(x_usuario or "")}


@app.post("/registrar-correo", dependencies=[Depends(verificar_api_key)])
def registrar_correo(c: RegistroCorreo, x_usuario: str | None = Header(default=None, alias="X-Usuario")) -> dict:
    from src.memoria import bd as memoria  # noqa: PLC0415
    correo = (c.correo or "").strip()
    if "@" not in correo or "." not in correo:
        return {"ok": False, "error": "correo inválido"}
    memoria.registrar_destinatario(correo, nombre=(x_usuario or ""))
    return {"ok": True, "correo": correo.lower()}


def _tokens_de(res: dict) -> tuple[int | None, int | None, str]:
    """Objetivo: los tokens que el sistema puede medir, y **qué parte cubren**.
    Entradas: res (dict) — el estado final del grafo.
    Salida: (entrada, salida, qué cubre) — `(None, None, "nada")` si no hay dato.

    **Devuelve None y no 0 cuando no hay dato.** Un 0 registrado como medición convertiría «no se
    sabe» en «no gastó nada» — el mismo error que el catálogo de alérgenos pagó con 30 ingredientes
    presentados como seguros.

    **Y devuelve QUÉ cubre, que es la parte importante.** Lo medido es la llamada del **supervisor**
    —la decisión de a qué agente mandar la consulta—, no el gasto total: la respuesta la genera el
    agente dentro de `langgraph dev`, invocado por A2A, y esos tokens no viajan de vuelta. Reportar
    los del ruteo como «los tokens de la consulta» daría una cifra con forma de medición que
    **subestima el gasto real**, que es peor que no tenerla.

    Antes se buscaban en `res["messages"]`, donde no están: el supervisor llama al modelo adentro del
    nodo y ese mensaje no entra al estado. Por eso siempre salía `None`, y la conclusión fue que el
    proveedor no los mandaba. Los mandaba; los descartaba `with_structured_output`."""
    uso = res.get("uso_modelo") or {}
    if uso.get("entrada") is not None or uso.get("salida") is not None:
        return uso.get("entrada"), uso.get("salida"), uso.get("cubre") or "ruteo"
    return None, None, "nada"


@app.post("/consulta", dependencies=[Depends(verificar_api_key)])
def consulta(c: Consulta, x_usuario: str | None = Header(default=None, alias="X-Usuario")) -> dict:
    from langchain_core.messages import HumanMessage  # noqa: PLC0415

    from src.memoria import bd as memoria  # noqa: PLC0415

    import time  # noqa: PLC0415

    from src.memoria import trazas  # noqa: PLC0415

    sesion = c.sesion or uuid.uuid4().hex
    hilo = f"{(x_usuario or 'anon')}:{sesion}"
    # DOC-G11 · tope de pasos. El grafo es acíclico, así que hoy no puede iterar; el límite explícito
    # convierte un ciclo introducido por error en un error claro en vez de un gasto silencioso.
    cfg = {"configurable": {"thread_id": hilo}, "recursion_limit": limites.MAX_PASOS}

    # DOC-G11 · tope de tamaño, ANTES de tocar la memoria y el modelo. No se recorta: recortar
    # cambiaría la pregunta, y con alérgenos de por medio «sin maní» recortado a «sin» es peor que
    # un error.
    tamano = limites.revisar_tamano(c.pregunta)
    if not tamano["ok"]:
        trazas.registrar(hilo=hilo, usuario=(x_usuario or ""), pregunta=c.pregunta,
                         resultado="limite_tamano")
        return {"sesion": sesion, "error": "limite_tamano", "elegido": None, "motivo": None,
                "origen": "limite", "ruta": [], "respuesta": tamano["error"]}
    # DOC-G05/G08 · Minimización: RUT, teléfono, correo y tarjeta se enmascaran AQUÍ, antes de guardar
    # la pregunta y antes de pasarla al coordinador. Así no llegan a `conversaciones`, ni a los
    # checkpoints del hilo, ni al proveedor del modelo. Ninguna receta necesita esos datos.
    pregunta, _pii = guardrails.enmascarar_pii(c.pregunta)
    try:
        memoria.guardar_mensaje(hilo, "usuario", pregunta)
    except Exception:  # noqa: BLE001
        pass
    # ruta acumulada previa: para devolver SOLO los pasos de este turno
    try:
        st = _coordinador().get_state(cfg)
        prev = len((getattr(st, "values", {}) or {}).get("ruta", []))
    except Exception:  # noqa: BLE001
        prev = 0
    # Memoria de corto plazo DURABLE: el agente del turno anterior se lee del store persistente
    # (sobrevive reinicios, a diferencia del checkpointer en memoria) para que el seguimiento no se corte.
    try:
        agente_previo = memoria.ultimo_agente(hilo) or ""
    except Exception:  # noqa: BLE001
        agente_previo = ""
    _t0 = time.monotonic()
    try:
        res = _coordinador().invoke(
            {"messages": [HumanMessage(content=pregunta)], "agente_previo": agente_previo,
             "usuario": (x_usuario or "")}, cfg)
    except Exception as e:  # noqa: BLE001
        _motivo = estado.motivo(str(e))
        # DOC-G08 · el camino de error también se traza: una traza que sólo registra lo que funcionó
        # no sirve para investigar, que es para lo que existe.
        trazas.registrar(hilo=hilo, usuario=(x_usuario or ""), pregunta=pregunta,
                         resultado=f"error_{_motivo or 'interno'}",
                         latencia_ms=int((time.monotonic() - _t0) * 1000))
        if _motivo == "saldo":
            estado.set_gemini(False, "sin saldo (402): la cuenta de facturación se quedó sin créditos")
            return {"sesion": sesion, "error": "gemini_saldo", "elegido": None, "motivo": None,
                    "origen": "error", "ruta": [],
                    "respuesta": "⚠️ La cuenta de Gemini se quedó **sin créditos** (402). No se arregla "
                                 "esperando: el administrador debe comprar créditos en AI Studio → "
                                 "Facturación → Comprar créditos."}
        if _motivo == "cuota":
            estado.set_gemini(False, "cuota/límite de frecuencia agotado (429)")
            return {"sesion": sesion, "error": "gemini_cuota", "elegido": None, "motivo": None,
                    "origen": "error", "ruta": [],
                    "respuesta": "⚠️ Se alcanzó el **límite de frecuencia** de la clave de Gemini (429). "
                                 "Suele pasarse en unos minutos; si persiste, el administrador puede "
                                 "revisar el nivel de la cuenta o cambiar la clave en el administrador."}
        return {"sesion": sesion, "error": "interno", "elegido": None, "motivo": None, "origen": "error",
                "ruta": [], "respuesta": "Ocurrió un error procesando la consulta. Intenta nuevamente."}
    _latencia = int((time.monotonic() - _t0) * 1000)
    estado.set_gemini(True, "ok")
    respuesta, _pii_resp = guardrails.enmascarar_pii(res.get("respuesta") or "")
    ruta = (res.get("ruta") or [])[prev:]
    # DOC-G08 · la traza de la decisión. Los tokens salen de `usage_metadata` si el proveedor la
    # manda; si no, quedan en NULL y el resumen lo informa aparte. NULL es «no se sabe», no cero.
    _tok_in, _tok_out, _cubre = _tokens_de(res)
    trazas.registrar(hilo=hilo, usuario=(x_usuario or ""), pregunta=pregunta,
                     resultado=("bloqueado" if res.get("bloqueado") else "ok"),
                     elegido=res.get("elegido") or "", ruta=ruta, origen=res.get("origen") or "",
                     latencia_ms=_latencia, tokens_entrada=_tok_in, tokens_salida=_tok_out,
                     uso_cubre=_cubre)
    try:
        memoria.guardar_mensaje(hilo, "asistente", respuesta, agente=res.get("elegido"))
    except Exception:  # noqa: BLE001
        pass
    return {"sesion": sesion, "respuesta": respuesta, "elegido": res.get("elegido"),
            "motivo": res.get("motivo"), "origen": res.get("origen"), "ruta": ruta}
