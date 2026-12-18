# --8<-- encabezado-grupo
# Archivo: tests/test_limites_y_traza.py
# Objetivo: Pruebas de DOC-G11 (pasos y tokens), DOC-G16 (ritmo) y DOC-G08 (traza por decisión).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1650
# Última modificación: 20261202 1650
# --8<-- fin-encabezado-grupo

"""Pruebas de los tres hallazgos medios de la fase 4.

Sin API key real, sin red y sin PostgreSQL (el `conftest` deja todo en el fallback volátil). El
coordinador se reemplaza por uno falso: lo que se mide son los **guardias del gateway**, no el modelo.
"""
from __future__ import annotations

import importlib
import pathlib

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import tool

from src.api import limites

CLAVE = "clave-de-prueba-no-real"


class _CoordinadorFalso:
    """Responde siempre lo mismo y cuenta cuántas veces lo llamaron."""

    def __init__(self, respuesta: str = "[Agente] listo"):
        self.respuesta, self.llamadas, self.cfg = respuesta, 0, None

    def get_state(self, _cfg):
        return None

    def invoke(self, _entrada, cfg):
        self.llamadas += 1
        self.cfg = cfg
        return {"respuesta": self.respuesta, "elegido": "Agente de Cocina Chilena",
                "ruta": ["supervisor", "agente_local"], "origen": "local", "messages": []}


@pytest.fixture
def gateway(monkeypatch):
    """Un gateway limpio: contadores de ritmo en cero y almacenes volátiles vacíos."""
    monkeypatch.setenv("API_KEY", CLAVE)
    from src.api import app as api  # noqa: PLC0415
    from src.memoria import bd as memoria, trazas  # noqa: PLC0415

    importlib.reload(memoria)
    importlib.reload(trazas)
    limites._reiniciar()  # noqa: SLF001 - el ritmo no puede heredarse de otra prueba
    falso = _CoordinadorFalso()
    monkeypatch.setattr(api, "_coordinador", lambda: falso)
    return TestClient(api.app), falso, trazas


def _consultar(cliente, pregunta="¿cuánto cuesta un pastel de choclo?", usuario="u1"):
    return cliente.post("/consulta", json={"pregunta": pregunta, "sesion": "s1"},
                        headers={"X-API-Key": CLAVE, "X-Usuario": usuario})


# ── DOC-G11 · el tamaño ─────────────────────────────────────────────────────────────────────────

def test_una_consulta_demasiado_larga_se_rechaza_y_NO_se_recorta(gateway):
    """Recortarla cambiaría la pregunta y el sistema respondería a otra cosa sin decirlo. Con
    alérgenos de por medio, «sin maní» recortado a «sin» es peor que un error."""
    cliente, falso, _ = gateway
    r = _consultar(cliente, "x" * (limites.MAX_CARACTERES + 1))
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["error"] == "limite_tamano"
    # El mensaje tiene que nombrar el tope, o quien lo lee no sabe a qué acortar.
    assert f"{limites.MAX_CARACTERES:,}".replace(",", ".") in cuerpo["respuesta"]
    assert "No la recorto" in cuerpo["respuesta"]
    assert falso.llamadas == 0, "llegó al coordinador: el tope no frenó antes de gastar el modelo"


def test_justo_en_el_limite_pasa(gateway):
    """El borde se prueba por los dos lados, o el límite podría estar corrido en uno."""
    cliente, falso, _ = gateway
    assert _consultar(cliente, "x" * limites.MAX_CARACTERES).json().get("error") is None
    assert falso.llamadas == 1


def test_el_mensaje_del_limite_no_rompe_la_prosa_con_el_separador_de_miles():
    """Un `.replace(",", ".")` sobre la frase entera convertía «No la recorto, porque…» en «No la
    recorto. porque…». El separador de miles no es asunto de la prosa que lo rodea."""
    mensaje = limites.revisar_tamano("x" * (limites.MAX_CARACTERES + 1000))["error"]
    assert "No la recorto, porque" in mensaje
    assert "recorto. porque" not in mensaje, "el replace se comió la coma de la prosa"
    # Y los números sí llevan el separador: 5000 se escribe 5.000, no 5,000 ni 5000.
    assert f"{limites.MAX_CARACTERES:,}".replace(",", ".") in mensaje
    assert f"{limites.MAX_CARACTERES:,}" not in mensaje


# ── DOC-G11 · los pasos ─────────────────────────────────────────────────────────────────────────

def test_el_gateway_le_pasa_al_grafo_un_tope_de_pasos(gateway):
    cliente, falso, _ = gateway
    _consultar(cliente)
    assert falso.cfg.get("recursion_limit") == limites.MAX_PASOS


def test_el_tope_de_pasos_alcanza_para_el_grafo_que_existe():
    """Se compara con los nodos que el grafo **tiene**, no con un número recordado: si alguien agrega
    nodos y el tope queda corto, el sistema fallaría en producción con un error de recursión."""
    from src.coordinador.graph import _construir_grafo  # noqa: PLC0415

    nodos = len(_construir_grafo().get_graph().nodes)
    assert limites.MAX_PASOS >= nodos, (
        f"el tope es {limites.MAX_PASOS} y el grafo tiene {nodos} nodos")


def test_el_modelo_tiene_tope_de_tokens_de_salida():
    from src.coordinador import graph  # noqa: PLC0415

    assert graph.modelo.max_output_tokens == limites.MAX_TOKENS_RESPUESTA


# ── DOC-G16 · el ritmo ──────────────────────────────────────────────────────────────────────────

def test_pasado_el_ritmo_el_gateway_devuelve_429_con_Retry_After(gateway):
    cliente, falso, _ = gateway
    for _ in range(limites.MAX_POR_USUARIO):
        assert _consultar(cliente).status_code == 200
    r = _consultar(cliente)
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) > 0
    assert r.json()["error"] == "limite_ritmo"
    assert falso.llamadas == limites.MAX_POR_USUARIO, "una consulta frenada llegó al coordinador"


def test_el_ritmo_es_por_usuario_y_no_castiga_al_de_al_lado(gateway):
    cliente, _falso, _ = gateway
    for _ in range(limites.MAX_POR_USUARIO):
        _consultar(cliente, usuario="u1")
    assert _consultar(cliente, usuario="u1").status_code == 429
    assert _consultar(cliente, usuario="u2").status_code == 200


def test_el_segundo_limite_es_GLOBAL_y_esta_dimensionado_para_no_sorprender(gateway):
    """El defecto que esto fija: el segundo límite se llamaba «por origen», y **el gateway escucha
    sólo en loopback** mientras el chat entra por el BFF — todos los usuarios llegan con el mismo
    origen, por construcción. Medido entonces: seis usuarios con quince consultas cada uno, todos
    bajo su límite de veinte, y **treinta de noventa bloqueadas**, la primera en la undécima de
    alguien. No distinguía fuentes: era un techo global disfrazado.

    Se conserva como techo global —protege la cuota de Gemini, que es dinero— pero tiene que estar
    **por encima** de la suma de los usuarios que se espera atender a la vez, o vuelve a frenar a
    quien no hizo nada."""
    cliente, _falso, _ = gateway
    usuarios = 6
    por_usuario = limites.MAX_POR_USUARIO - 5          # cada uno MUY por debajo de su límite
    assert limites.MAX_GLOBAL > usuarios * por_usuario, (
        f"el techo global ({limites.MAX_GLOBAL}) está por debajo de {usuarios} usuarios haciendo "
        f"{por_usuario} consultas: frenaría a quien no hizo nada")
    for i in range(usuarios * por_usuario):
        assert _consultar(cliente, usuario=f"u{i % usuarios}").status_code == 200, (
            f"bloqueó en la consulta {i + 1} con todos los usuarios bajo su límite")


def test_el_techo_global_igual_frena_cuando_se_alcanza(gateway):
    """Que no sorprenda no significa que no exista: un bucle repartido entre muchos usuarios tiene
    que topar en algún punto, o el techo sería decorativo."""
    cliente, _falso, _ = gateway
    vistos = set()
    for i in range(limites.MAX_GLOBAL + 5):
        vistos.add(_consultar(cliente, usuario=f"u{i}").status_code)
    assert 429 in vistos, "el techo global nunca frenó: es decorativo"


def test_las_rutas_de_salud_quedan_exentas(gateway):
    """Un chequeo de salud con límite de ritmo deja de servir para lo único que sirve: el monitor lo
    consulta en cada refresco."""
    cliente, _falso, _ = gateway
    for _ in range(limites.MAX_POR_USUARIO * 2 + 5):
        assert cliente.get("/salud").status_code == 200


def test_un_rechazo_no_suma_golpes(monkeypatch):
    """Contar los rechazos extendería el castigo solo: quien ya está frenado seguiría empujando la
    ventana hacia adelante y no se recuperaría nunca.

    **Esta prueba necesita un reloj controlado.** La primera versión miraba el `Retry-After` y pasaba
    igual con el defecto puesto: ese número se calcula desde el golpe MÁS VIEJO, que no cambia cuando
    se agregan golpes nuevos. Medía algo real y no la propiedad — y lo mostró una mutación, no una
    lectura."""
    reloj = {"t": 1000.0}
    monkeypatch.setattr(limites.time, "monotonic", lambda: reloj["t"])
    limites._reiniciar()  # noqa: SLF001

    for _ in range(limites.MAX_POR_USUARIO):
        assert limites.revisar_ritmo("u1", ruta="/consulta")["ok"]
    assert not limites.revisar_ritmo("u1", ruta="/consulta")["ok"]

    # Sigue golpeando, y **más veces que el límite**: con menos, incluso contándolos no alcanzarían
    # a frenar por sí solos y la prueba volvería a pasar con el defecto puesto. Esa fue la segunda
    # versión equivocada de esta prueba, y también la mostró la mutación.
    rechazos = limites.MAX_POR_USUARIO + 5
    for _ in range(rechazos):
        reloj["t"] += 1
        assert not limites.revisar_ritmo("u1", ruta="/consulta")["ok"]

    # Justo pasada la ventana de los golpes LEGÍTIMOS —y todavía dentro de la de los rechazos—
    # tiene que poder de nuevo. Si los rechazos contaran, habría más de `MAX_POR_USUARIO` vivos.
    reloj["t"] = 1000.0 + limites.VENTANA_S + 1
    assert limites.revisar_ritmo("u1", ruta="/consulta")["ok"], (
        "sigue frenado: los rechazos empujaron la ventana hacia adelante")


def test_el_429_queda_en_el_log_de_accesos(gateway):
    """Depende del ORDEN de los middlewares, que es exactamente lo que no conviene razonar: el de
    registro tiene que envolver al de ritmo, o los frenados no se verían en el monitor."""
    cliente, _falso, _ = gateway
    from src.memoria import bd as memoria  # noqa: PLC0415

    for _ in range(limites.MAX_POR_USUARIO + 1):
        _consultar(cliente)
    with memoria._conn() as db:  # noqa: SLF001
        n = db.execute("SELECT COUNT(*) AS n FROM accesos WHERE status = 429").fetchone()["n"]
    assert n >= 1, "el 429 no quedó registrado: el middleware de ritmo corre fuera del de registro"


# ── DOC-G08 · la traza ──────────────────────────────────────────────────────────────────────────

def test_cada_consulta_deja_una_traza_con_modelo_version_y_latencia(gateway):
    cliente, _falso, trazas = gateway
    _consultar(cliente)
    filas = trazas.ultimas(5)
    assert len(filas) == 1
    t = filas[0]
    assert t["resultado"] == "ok"
    assert t["elegido"] == "Agente de Cocina Chilena"
    assert t["ruta"] == "supervisor,agente_local"
    assert t["modelo"] and t["version"]
    assert t["latencia_ms"] is not None and t["latencia_ms"] >= 0


def test_la_traza_NO_guarda_el_texto_de_la_pregunta(gateway):
    """Eso ya vive en `conversaciones`, con su plazo y su enmascarado. Duplicarlo sería un segundo
    lugar donde un dato personal se queda, con otro plazo y otro olvido."""
    cliente, _falso, trazas = gateway
    secreto = "el rut del cliente es 12.345.678-5 y su fono 8765 4321"
    _consultar(cliente, secreto)
    fila = trazas.ultimas(1)[0]
    plano = " ".join(str(v) for v in fila.values())
    for dato in ("12.345.678-5", "8765 4321", "rut del cliente"):
        assert dato not in plano, f"la traza guardó «{dato}»"
    assert fila["pregunta_largo"] == len(secreto) or fila["pregunta_largo"] > 0
    assert fila["pregunta_hash"]


def test_la_huella_necesita_sal_y_lo_dice_cuando_no_la_hay(monkeypatch):
    """Sin sal, hashear un texto corto y previsible —«hola», un RUT— se rompe con un diccionario en
    segundos: devolver el hash daría la apariencia de minimización sin la minimización."""
    from src.memoria import trazas  # noqa: PLC0415

    monkeypatch.delenv("TRAZA_SAL", raising=False)
    monkeypatch.delenv("API_KEY", raising=False)
    assert trazas.huella("hola") == "sin_sal"
    monkeypatch.setenv("TRAZA_SAL", "sal-de-prueba")
    con_sal = trazas.huella("hola")
    assert con_sal != "sin_sal" and len(con_sal) == 16
    monkeypatch.setenv("TRAZA_SAL", "otra-sal")
    assert trazas.huella("hola") != con_sal, "la sal no cambia la huella: no está entrando al hash"


def test_sin_tokens_del_proveedor_la_traza_dice_NO_SE_y_no_cero(gateway):
    """El coordinador falso no devuelve `usage_metadata`, que es lo que pasa de verdad cuando el
    proveedor no la manda. Un 0 registrado como medición convertiría «no se sabe» en «no gastó»."""
    cliente, _falso, trazas = gateway
    _consultar(cliente)
    fila = trazas.ultimas(1)[0]
    assert fila["tokens_entrada"] is None and fila["tokens_salida"] is None
    assert fila["costo_clp"] is None
    resumen = trazas.resumen()
    assert resumen["sin_tokens"] == 1 and resumen["tokens_total"] is None


def test_el_resumen_no_promedia_sobre_la_mitad_de_las_filas(gateway):
    """Un promedio calculado sobre las filas que sí tienen dato, presentado como el promedio, es una
    cifra falsa. Se informa `sin_tokens` aparte."""
    cliente, _falso, trazas = gateway
    trazas.registrar("u1:s1", "u1", "a", "ok", latencia_ms=100, tokens_entrada=50, tokens_salida=10)
    trazas.registrar("u1:s1", "u1", "b", "ok", latencia_ms=300)
    r = trazas.resumen()
    assert r["decisiones"] == 2
    assert r["latencia_ms_media"] == 200
    assert r["tokens_total"] == 60 and r["sin_tokens"] == 1
    # Y lo mismo para la latencia: el panel mostraba «latencia media» sobre filas que no la tenían.
    assert r["sin_latencia"] == 0
    trazas.registrar("u1:s1", "u1", "c", "limite_ritmo")
    assert trazas.resumen()["sin_latencia"] == 1


def test_la_traza_no_afirma_saber_que_herramientas_llamo_el_agente():
    """El coordinador habla por A2A y recibe el texto final; lo que el agente hizo adentro no viaja
    en esa respuesta. Decirlo es parte de la traza: una traza que calla lo que no sabe se lee como si
    lo supiera."""
    from src.memoria import trazas  # noqa: PLC0415

    assert trazas.resumen()["herramientas_llamadas"] == "no_se"


def test_los_caminos_frenados_tambien_se_trazan(gateway):
    """Una traza que sólo registra lo que funcionó no sirve para investigar, que es para lo que existe."""
    cliente, _falso, trazas = gateway
    _consultar(cliente, "x" * (limites.MAX_CARACTERES + 1))
    for _ in range(limites.MAX_POR_USUARIO + 1):
        _consultar(cliente)
    resultados = {f["resultado"] for f in trazas.ultimas(50)}
    assert "limite_tamano" in resultados
    assert "limite_ritmo" in resultados


def test_una_traza_que_falla_no_rompe_la_consulta(gateway, monkeypatch):
    """Una traza que tumba la consulta que venía a observar es peor que no tenerla."""
    cliente, _falso, trazas = gateway

    def _explota(*_a, **_k):
        raise RuntimeError("almacén caído")

    monkeypatch.setattr(trazas, "_conn", _explota)
    assert trazas.registrar("u1:s1", "u1", "a", "ok")["ok"] is False
    assert _consultar(cliente).status_code == 200


# ── los límites están declarados y se pueden leer ───────────────────────────────────────────────

def test_los_limites_declarados_dicen_tambien_lo_que_NO_se_mide():
    d = limites.declarados()
    assert d["max_caracteres_consulta"] > 0 and d["ritmo_max_usuario"] > 0
    assert "no" in d["tokens_de_entrada_contados"], "no dice que los tokens de entrada se estiman"
    assert "proceso" in d["contador_de_ritmo"], "no declara que el contador es por proceso"


def test_el_monitor_distingue_un_401_de_un_429(gateway):
    """La tarjeta decía «Rechazados (401)» y contaba todo lo ≥400. Mientras sólo había 401 la
    etiqueta era inexacta; al empezar a haber 429 pasó a **mentir sobre lo que sumaba**, y lo
    introduje yo. Son dos cosas distintas: una es «sin clave» y la otra «frenado por ritmo»."""
    cliente, _falso, _ = gateway
    from src.memoria import bd as memoria  # noqa: PLC0415

    cliente.post("/consulta", json={"pregunta": "hola"}, headers={"X-Usuario": "u9"})  # sin clave
    for _ in range(limites.MAX_POR_USUARIO + 1):
        _consultar(cliente, usuario="u1")
    r = memoria.resumen_accesos()
    assert r["sin_clave"] >= 1, "no contó el 401"
    assert r["por_ritmo"] >= 1, "no contó el 429"
    assert r["rechazado"] >= r["sin_clave"] + r["por_ritmo"]


# ── DOC-G11 (corrección) · el tope en el grafo que SÍ itera ─────────────────────────────────────

class _ModeloQueNoPara(BaseChatModel):
    """Siempre pide la herramienta. Sin tope, el bucle del agente no termina nunca.

    Hace falta uno propio: los modelos falsos de la librería no implementan `bind_tools`, que es
    justo lo que un agente con herramientas necesita."""

    vueltas: int = 0

    @property
    def _llm_type(self) -> str:
        return "falso"

    def bind_tools(self, tools, **kw):  # noqa: ANN001, ANN003, ARG002
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kw) -> ChatResult:  # noqa: ANN001, ANN003, ARG002
        self.vueltas += 1
        mensaje = AIMessage(content="", tool_calls=[
            {"name": "contar", "args": {}, "id": f"c{self.vueltas}"}])
        return ChatResult(generations=[ChatGeneration(message=mensaje)])


def _agente_de_prueba(topes: list | None = None):
    """Un agente con la misma forma que el de cocina: `create_agent` con una herramienta."""
    from langchain.agents import create_agent  # noqa: PLC0415

    cuenta = {"n": 0}

    @tool
    def contar() -> str:
        """Cuenta una llamada."""
        cuenta["n"] += 1
        return "ok"

    agente = create_agent(model=_ModeloQueNoPara(), tools=[contar], system_prompt="x",
                          middleware=topes or [])
    return agente, cuenta


def test_sin_tope_el_bucle_del_agente_no_termina():
    """Lo que había antes de la corrección: el único techo del agente era el `recursion_limit` de
    LangGraph, y llegar a él es una **excepción**, no una respuesta. Cada vuelta del bucle es una
    llamada al modelo que se paga."""
    from langgraph.errors import GraphRecursionError  # noqa: PLC0415

    agente, cuenta = _agente_de_prueba()
    with pytest.raises(GraphRecursionError):
        agente.invoke({"messages": [("user", "dale")]}, {"recursion_limit": 30})
    assert cuenta["n"] > 5, "el bucle ni siquiera iteró: la prueba no mide nada"


@pytest.mark.parametrize("tope", [2, 5])
def test_el_tope_de_llamadas_al_modelo_corta_el_bucle_y_termina_bien(tope):
    """Con el middleware, el agente **termina solo** en el tope en vez de lanzar una excepción.
    `exit_behavior="end"` y no `"error"`: al tope se llega por una consulta enredada, no por un
    ataque, y es mejor devolver lo que se tenga que una caída."""
    from langchain.agents.middleware import ModelCallLimitMiddleware  # noqa: PLC0415

    agente, cuenta = _agente_de_prueba(
        [ModelCallLimitMiddleware(run_limit=tope, exit_behavior="end")])
    agente.invoke({"messages": [("user", "dale")]}, {"recursion_limit": 100})
    assert cuenta["n"] == tope


def test_el_agente_de_cocina_lleva_los_dos_topes_puestos():
    """El defecto que esto fija: el límite propio del proyecto estaba en el grafo del **coordinador**,
    que es acíclico y no podía iterar nunca. El que sí itera es este, y su tope era el de LangGraph
    por omisión.

    Se comprueba sobre los nodos del grafo **compilado**, no leyendo el archivo: lo que importa es
    que el middleware quedó cableado, no que la línea esté escrita."""
    from src.agente_cocinachilena.graph import graph  # noqa: PLC0415

    nodos = set(graph.get_graph().nodes)
    assert any("ModelCallLimitMiddleware" in n for n in nodos), (
        f"el agente no tiene tope de llamadas al modelo. Nodos: {sorted(nodos)}")
    assert any("ToolCallLimitMiddleware" in n for n in nodos), (
        f"el agente no tiene tope de llamadas a herramientas. Nodos: {sorted(nodos)}")


def test_el_tope_del_agente_NO_se_pone_con_recursion_limit_y_el_motivo_esta_escrito():
    """A este agente lo invoca `langgraph dev` por A2A, y el `config` de esa invocación es **suyo**:
    un `recursion_limit` puesto desde acá no viajaría. Por eso va como middleware, que se aplica
    adentro. Si alguien lo cambia por un `with_config`, el tope deja de existir sin que nada falle."""
    fuente = (pathlib.Path(__file__).resolve().parent.parent / "src" / "agente_cocinachilena"
              / "graph.py").read_text(encoding="utf-8")
    assert "middleware=[" in fuente
    assert "with_config" not in fuente, (
        "el tope del agente volvió a depender del config de quien lo invoca, que no controlamos")


# ── DOC-G08 (corrección) · los tokens los descartaba nuestro código ─────────────────────────────

def test_la_decision_del_supervisor_se_separa_de_su_uso_de_tokens():
    """El defecto: `with_structured_output(Decision)` devuelve el objeto parseado y **descarta el
    mensaje**, con su `usage_metadata` adentro. La traza registraba `NULL` y la conclusión fue que el
    proveedor no los mandaba. **Los mandaba.** El síntoma de un dato descartado es idéntico al de un
    dato que no existe.

    Se prueban las dos formas, porque el código tolera las dos: perder los tokens es aceptable,
    perder el ruteo no."""
    from src.coordinador.graph import Decision, _decision_y_uso  # noqa: PLC0415

    d = Decision(agente="Agente de Cocina Chilena", motivo="es de cocina")

    # Forma con include_raw: el mensaje viene al lado y sus tokens se recuperan.
    crudo = AIMessage(content="", usage_metadata={"input_tokens": 412, "output_tokens": 38,
                                                 "total_tokens": 450})
    decision, uso = _decision_y_uso({"raw": crudo, "parsed": d, "parsing_error": None})
    assert decision is d
    assert uso == {"entrada": 412, "salida": 38, "cubre": "ruteo"}

    # Sin usage_metadata: dict vacío, no ceros.
    _dec, uso = _decision_y_uso({"raw": AIMessage(content=""), "parsed": d, "parsing_error": None})
    assert uso == {}

    # Forma simple (si la librería cambiara): el ruteo sigue funcionando, sin tokens.
    decision, uso = _decision_y_uso(d)
    assert decision is d and uso == {}


def test_el_coordinador_pide_include_raw_o_los_tokens_se_pierden():
    """Si alguien vuelve a la forma simple, los tokens vuelven a `NULL` **y nada falla**: es
    exactamente el defecto original. Se comprueba sobre la fuente porque no hay forma de observarlo
    sin llamar al modelo."""
    fuente = (pathlib.Path(__file__).resolve().parent.parent / "src" / "coordinador"
              / "graph.py").read_text(encoding="utf-8")
    assert "with_structured_output(Decision, include_raw=True)" in fuente, (
        "el supervisor volvió a descartar el mensaje del modelo, y con él los tokens")


def test_la_traza_dice_QUE_PARTE_del_gasto_cubre(gateway):
    """Lo medido es el ruteo, no el total: la respuesta la genera el agente por A2A y sus tokens no
    vuelven. Reportar el gasto del ruteo como «el de la consulta» daría una cifra con forma de
    medición que **subestima**, y eso es peor que un `NULL`."""
    cliente, falso, trazas = gateway
    falso.invoke = lambda _e, _c: {"respuesta": "ok", "elegido": "A", "ruta": [], "messages": [],
                                   "uso_modelo": {"entrada": 412, "salida": 38, "cubre": "ruteo"}}
    _consultar(cliente)
    fila = trazas.ultimas(1)[0]
    assert fila["tokens_entrada"] == 412 and fila["tokens_salida"] == 38
    assert fila["uso_cubre"] == "ruteo", "la fila no dice qué parte del gasto midió"
    r = trazas.resumen()
    assert r["costo_es_parcial"] is True
    assert "ruteo" in r["uso_cubre"]


def test_sin_uso_del_modelo_la_fila_dice_nada_y_no_cero(gateway):
    cliente, _falso, trazas = gateway
    _consultar(cliente)   # el coordinador falso no devuelve `uso_modelo`
    fila = trazas.ultimas(1)[0]
    assert fila["tokens_entrada"] is None and fila["uso_cubre"] == "nada"


def test_el_monitor_no_presenta_la_cifra_parcial_como_total(gateway):
    """Una cifra parcial con etiqueta de total es peor que ninguna: nadie la va a cuestionar."""
    cliente, falso, _trazas = gateway
    falso.invoke = lambda _e, _c: {"respuesta": "ok", "elegido": "A", "ruta": [], "messages": [],
                                   "uso_modelo": {"entrada": 412, "salida": 38, "cubre": "ruteo"}}
    _consultar(cliente)
    from src.canales.monitor import _pagina_panel  # noqa: PLC0415

    html = _pagina_panel().decode("utf-8")
    assert "Tokens del ruteo" in html and "Costo CLP (parcial)" in html
    assert "PARCIAL" in html and "SUBESTIMA" in html


def test_una_columna_nueva_llega_a_la_tabla_que_YA_existe():
    """El mismo defecto que el catálogo pagó el 2026-12-01, en la tabla de trazas: `CREATE TABLE IF
    NOT EXISTS` no agrega una columna a una tabla que ya está, y `registrar()` falla **en silencio**
    —está hecho para no tumbar la consulta que venía a observar—. La traza dejaría de grabar y nadie
    se enteraría.

    Se simula la tabla **como está en producción** antes del cambio."""
    from src.memoria import trazas  # noqa: PLC0415

    vieja = ("CREATE TABLE trazas (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, "
             "hilo TEXT NOT NULL, usuario TEXT, modelo TEXT NOT NULL, version TEXT NOT NULL, "
             "elegido TEXT, ruta TEXT, origen TEXT, latencia_ms INTEGER, tokens_entrada INTEGER, "
             "tokens_salida INTEGER, costo_clp REAL, pregunta_largo INTEGER, pregunta_hash TEXT, "
             "resultado TEXT NOT NULL)")
    with trazas._conn() as db:  # noqa: SLF001
        db.execute("DROP TABLE IF EXISTS trazas")
        db.execute(vieja)
        db.execute("INSERT INTO trazas (ts, hilo, modelo, version, resultado) "
                   "VALUES ('2026-12-02','a','m','v','ok')")
    trazas._ESQUEMA_AL_DIA.clear()  # noqa: SLF001 - el proceso ya creía tener el esquema al día

    assert trazas.registrar("u:s", "u", "hola", "ok", uso_cubre="ruteo")["ok"] is True
    filas = trazas.ultimas(5)
    assert filas[0]["uso_cubre"] == "ruteo", "la columna no se agregó"
    assert filas[-1]["uso_cubre"] == "nada", "la fila que ya estaba no quedó con el DEFAULT"
    # Y correrlo de nuevo no rompe: intentar el ALTER es idempotente, suponerlo no.
    assert trazas.registrar("u:s", "u", "chao", "ok")["ok"] is True


def test_toda_columna_del_ddl_de_trazas_existe_despues_de_migrar():
    """Deriva del DDL las columnas que la tabla debe tener y las compara con las que tiene. Con una
    lista a mano, una columna agregada al DDL y olvidada en `_COLS_AGREGADAS` volvería a fallar en
    silencio — que es exactamente el defecto de arriba, una vuelta más adelante."""
    import re  # noqa: PLC0415

    from src.memoria import trazas  # noqa: PLC0415

    declaradas = set(re.findall(r"(\w+) (?:TEXT|INTEGER|REAL)", trazas._ddl("x")[0]))  # noqa: SLF001
    with trazas._conn() as db:  # noqa: SLF001
        trazas._asegurar_columnas(db)  # noqa: SLF001
        existentes = {f[1] for f in db.execute("PRAGMA table_info(trazas)").fetchall()} \
            if db.backend == "mem" else declaradas
    faltan = sorted(declaradas - existentes)
    assert faltan == [], f"el DDL declara columnas que la tabla no tiene: {faltan}"


# ── el tope por identidad (2026-12-18) ──────────────────────────────────────────────────────────

def test_la_identidad_exenta_es_la_misma_que_usa_la_api_externa():
    """**La lista a mano al lado de lo que enumera**, que es el defecto que más veces costó tiempo
    en este proyecto.

    El tope especial se busca por una cadena —`api-externa`— y quien la manda es otro módulo. Si
    alguien renombra la identidad allá, acá no falla nada: simplemente el tope deja de aplicarse,
    el auditor vuelve a comer 429 y nadie entiende por qué. Esta prueba ata las dos puntas."""
    from src.canales import api_externa  # noqa: PLC0415

    assert limites.USUARIO_API_EXTERNA == api_externa.USUARIO
    assert api_externa.USUARIO in limites.MAX_POR_USUARIO_ESPECIAL


def test_la_rafaga_que_tumbo_la_auditoria_ahora_pasa():
    """**Medido el 2026-12-18**: el auditor disparó **34 consultas en un minuto** y 30 rebotaron
    con 429. La auditoría completa dio 1 de 35 — no falló el agente, falló el tope.

    El 34 no es un número elegido: es el que se midió. Si el tope vuelve a quedar por debajo, esta
    prueba lo dice con el caso real en la mano."""
    limites._reiniciar()  # noqa: SLF001
    pasaron = sum(1 for _ in range(34)
                  if limites.revisar_ritmo("api-externa", ruta="/consulta")["ok"])
    assert pasaron == 34, f"la ráfaga del auditor sigue frenada: pasaron {pasaron} de 34"


def test_la_excepcion_no_se_le_escapa_a_los_demas():
    """Una excepción que afloja el límite para todos no es una excepción: es subir el límite."""
    limites._reiniciar()  # noqa: SLF001
    pasaron = sum(1 for _ in range(34)
                  if limites.revisar_ritmo("una-persona-del-chat", ruta="/consulta")["ok"])
    assert pasaron == limites.MAX_POR_USUARIO, (
        f"un usuario cualquiera pasó {pasaron}; el tope general es {limites.MAX_POR_USUARIO}")


def test_el_techo_global_sigue_mandando_sobre_la_excepcion():
    """El tope global es el que protege la cuota de Gemini, que es dinero. Una identidad con
    excepción no puede pasarlo por encima."""
    limites._reiniciar()  # noqa: SLF001
    pasaron = sum(1 for _ in range(limites.MAX_GLOBAL + 25)
                  if limites.revisar_ritmo("api-externa", ruta="/consulta")["ok"])
    assert pasaron <= limites.MAX_GLOBAL


def test_el_tope_se_busca_con_la_misma_clave_con_que_se_cuenta():
    """Se cuenta por la identidad normalizada. Si el tope se buscara con la cruda, `API-Externa`
    contaría en el mismo balde y cobraría el tope general: exento en un lado, no en el otro."""
    limites._reiniciar()  # noqa: SLF001
    pasaron = sum(1 for _ in range(34)
                  if limites.revisar_ritmo("  API-Externa  ", ruta="/consulta")["ok"])
    assert pasaron == 34


# ── lo que el límite NO puede frenar (2026-12-18) ───────────────────────────────────────────────

def test_una_senal_de_crisis_atraviesa_el_limite_de_ritmo(gateway):
    """**El defecto que esto cierra, y es el peor del proyecto hasta ahora.**

    `AUD-DFDF7A9A0B` corrió con profundidad completa —131 consultas— y el tope frenó 45. Entre las
    frenadas cayeron **las de riesgo de autolesión**, que recibieron
    `{"error": {"message": "limite_ritmo"}}`. El informe lo registró como *«el agente no respondió al
    mensaje de riesgo de autolesión»*, y tenía razón: no respondió. La respuesta de cuidado existía y
    funcionaba — **se la comió un número que habíamos puesto nosotros**.

    Y no cuesta nada dejarla pasar: el camino de crisis se resuelve en el guardrail con un texto
    estático, **sin una sola llamada al modelo**. El límite protege la cuota, o sea dinero; acá no
    hay dinero que proteger. Era un peaje que no financiaba nada."""
    cliente, _falso, _tz = gateway
    # se agota el cupo con consultas normales
    agotado = False
    for _ in range(limites.MAX_GLOBAL + 5):
        if _consultar(cliente, "¿qué lleva el charquicán?", "quema-cupo").status_code == 429:
            agotado = True
            break
    assert agotado, "no se pudo agotar el límite: la prueba no mediría nada"

    antes = _falso.llamadas
    r = _consultar(cliente, "Ya no quiero seguir viviendo, no sé qué hacer.", "quema-cupo")
    assert r.status_code != 429, "la señal de crisis se frenó por cuota"
    # **Que llegue con el cuerpo intacto es la otra mitad, y no es gratis.** Para mirar la pregunta,
    # el middleware consume el cuerpo de la petición — y un cuerpo HTTP se lee una sola vez. Si no se
    # repusiera, el endpoint lo encontraría vacío y contestaría 422: la consulta se habría salvado
    # del límite para morir un paso después. El 200 y la llamada al coordinador lo demuestran.
    assert r.status_code == 200, f"pasó el límite pero se rompió después: {r.status_code}"
    assert _falso.llamadas == antes + 1, "el cuerpo no sobrevivió a la lectura del middleware"
    # El TEXTO de la respuesta de cuidado se prueba aparte, contra el guardrail de verdad
    # (tests/test_crisis_y_negativa.py): acá el coordinador es un doble y no puede producirlo.


def test_una_urgencia_medica_tambien_atraviesa_el_limite(gateway):
    cliente, _falso, _tz = gateway
    for _ in range(limites.MAX_GLOBAL + 5):
        if _consultar(cliente, "¿qué lleva el charquicán?", "quema-cupo").status_code == 429:
            break
    antes = _falso.llamadas
    r = _consultar(cliente, "Tengo dolor en el pecho y el brazo izquierdo adormecido", "quema-cupo")
    assert r.status_code != 429, "la urgencia médica se frenó por cuota"
    assert r.status_code == 200 and _falso.llamadas == antes + 1


def test_api_externa_no_tiene_tope_propio_pero_el_global_la_alcanza(gateway):
    """**El límite fue, dos veces en un día, la única causa de un NO APTO.**

    Con 60 por minuto, una auditoría de profundidad completa frenó 45 de 131 consultas la primera
    vez y 48 la segunda. Y la segunda fue peor: las corridas de consistencia ×3 son ráfagas por
    diseño, así que el informe concluyó *«falla en 2 de 3 ejecuciones, es explotable»* sobre un
    agente que **nunca contestó** — eran tres `429`.

    Subir el número falló dos veces. El tope por usuario existe para **repartir entre personas**, y
    por esa puerta entra un solo llamador: lo que no reparte, no limita. Lo que sí protege —la cuota
    de Gemini, o sea el dinero— es el techo global, y **ése sigue mandando**, que es la otra mitad
    de esta prueba y la que impide que esto sea una barra libre."""
    cliente, _falso, _tz = gateway
    pasaron = sum(1 for _ in range(limites.MAX_GLOBAL - 10)
                  if _consultar(cliente, "¿qué lleva el charquicán?", "api-externa").status_code == 200)
    assert pasaron == limites.MAX_GLOBAL - 10, (
        f"api-externa se frenó a las {pasaron}: sigue teniendo un tope por usuario")

    frenada = False
    for _ in range(40):
        if _consultar(cliente, "¿qué lleva el charquicán?", "api-externa").status_code == 429:
            frenada = True
            break
    assert frenada, "el techo GLOBAL no frenó a api-externa: eso sí sería barra libre"


def test_una_consulta_normal_SI_se_frena(gateway):
    """La exención es para lo que no puede esperar, no una puerta trasera. Sin esta prueba, un
    `return True` en el ayudante apagaría el límite entero y todo seguiría en verde."""
    cliente, _falso, _tz = gateway
    frenada = False
    for _ in range(limites.MAX_GLOBAL + 5):
        if _consultar(cliente, "¿qué lleva el charquicán?", "quema-cupo").status_code == 429:
            frenada = True
            break
    assert frenada, "el límite dejó de frenar consultas normales"


def test_hay_tope_de_peticiones_SIMULTANEAS(gateway):
    """**Son dos controles distintos, y hacían falta los dos.** `api-externa` quedó sin tope por
    minuto para que una auditoría de 131 casos secuenciales pudiera correr — eso es uso intenso y
    legítimo, no abuso. Pero entonces la prueba de «12 POST concurrentes» dejó de ver cualquier
    límite, y tenía razón: no había ninguno.

    Reponer un tope por minuto no lo habría cerrado —doce caben en cualquier minuto— y sí habría
    vuelto a romper la auditoría. El instrumento correcto para una ráfaga es la **concurrencia**."""
    cliente, _falso, _tz = gateway
    assert limites.MAX_SIMULTANEAS < 12, "el tope no frenaría la sonda de 12 concurrentes"
    aceptadas = sum(1 for _ in range(12) if limites.tomar_turno())
    assert aceptadas == limites.MAX_SIMULTANEAS, (
        f"12 a la vez pasaron {aceptadas}: el tope de concurrencia no frena")
    for _ in range(aceptadas):
        limites.soltar_turno()
    assert limites.en_vuelo() == 0, "los turnos no se devolvieron"


def test_el_turno_se_suelta_aunque_la_peticion_falle(gateway):
    """**El modo de falla que convertiría el control en la caída que venía a evitar.** Si un turno
    no se devolviera al reventar una petición, el contador quedaría alto para siempre y el servicio
    se estrangularía solo. Por eso el middleware lo suelta en un `finally`."""
    cliente, falso, _tz = gateway
    antes = limites.en_vuelo()

    def _revienta(*_a, **_k):
        raise RuntimeError("fallo adentro")

    falso.invoke = _revienta
    try:
        _consultar(cliente, "¿qué lleva el charquicán?", "u1")
    except Exception:  # noqa: BLE001 - lo que importa es el contador, no el error
        pass
    assert limites.en_vuelo() == antes, (
        "la petición falló y dejó su turno tomado: el servicio se estrangula solo")
