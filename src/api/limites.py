# --8<-- encabezado-grupo
# Archivo: src/api/limites.py
# Objetivo: Límites propios del gateway: tamaño de la consulta, pasos del grafo y ritmo por usuario.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 1600
# Última modificación: 20261202 1600
# --8<-- fin-encabezado-grupo

"""Límites del gateway · **DOC-G11** (pasos y tokens) y **DOC-G16** (ritmo).

Los dos hallazgos son la misma idea: **el sistema no tenía ningún tope propio**. Dependía de los
límites del proveedor del modelo, que son suyos y no nuestros: protegen su infraestructura, no la
cuenta de Gemini de este proyecto ni el tiempo de respuesta de los demás usuarios. Un bucle o un
pegado de 300 KB llegaban hasta el proveedor y se pagaban.

## DOC-G11 · el tamaño de la consulta

**Se mide en caracteres, no en tokens, y eso está declarado.** Contar tokens de verdad exige el
tokenizador del proveedor —otra dependencia, y distinto por modelo—, así que se acota lo que se puede
medir sin él: el largo del texto. `CARACTERES_POR_TOKEN` es la equivalencia declarada que relaciona
las dos cosas; la cifra que el límite afirma es de **caracteres**, y el equivalente en tokens es una
estimación y se nombra como tal.

**Una consulta que pasa el límite se RECHAZA, no se recorta.** Recortarla cambiaría la pregunta y el
sistema respondería a otra cosa sin decirlo — y con alérgenos de por medio, «sin maní» recortado a
«sin» es peor que un error.

## DOC-G11 · los pasos del grafo

Hay **dos** grafos y hacían falta dos topes. La primera versión puso uno solo, y en el grafo
equivocado.

**El coordinador** es acíclico —`guardia_entrada → enrutar → consultar|sin_agente → guardia_salida`—,
así que hoy no puede iterar. Lleva `recursion_limit` igual, porque convierte un ciclo introducido por
error en un error claro en vez de un gasto silencioso, y porque **lo que protege un invariante que
nadie declaró se pierde el día que el invariante cambia**. Hay una prueba que compara el tope con los
nodos que el grafo realmente tiene.

**El agente de cocina sí itera**: es un `create_agent`, el bucle modelo→herramienta→modelo, y cada
vuelta es una llamada al modelo que se paga. Su tope era el de LangGraph por omisión. Y no se puede
poner desde acá con un `config` de invocación, porque **al agente lo invoca `langgraph dev` por A2A**
y ese `config` es suyo: el límite tiene que viajar **dentro** del agente. Por eso va como
`middleware` —`ModelCallLimitMiddleware` y `ToolCallLimitMiddleware`, que LangChain ya trae—, que se
aplica adentro y no depende de quién invoque.

`exit_behavior="end"` y no `"error"`: al tope se llega por una consulta enredada, no por un ataque, y
es mejor devolver lo que se tenga con un aviso que una excepción que el usuario lee como una caída.

## DOC-G16 · el ritmo

Dos ventanas deslizantes: una **por usuario** y una **global**.

La segunda empezó siendo «por origen» y era engañosa. **El gateway escucha sólo en `127.0.0.1`** y el
chat entra por el BFF, que proxea: todos los usuarios llegan con el mismo origen, por construcción.
Medido antes de corregirlo: seis usuarios con quince consultas cada uno —todos bajo su límite— y
**treinta de noventa bloqueadas**, la primera en la undécima consulta de alguien. Un límite «por
origen» en un gateway de loopback no puede distinguir fuentes: es un techo global.

Se conserva como techo global, que **sí** protege algo real —la cuota de Gemini, que es dinero— pero
con su nombre y dimensionado como tal: por encima de la suma de los usuarios que se espera atender a
la vez. Lo que ya no hace es sorprender a un usuario con un 429 que no provocó.

**Es por proceso y en memoria**, y eso es una limitación declarada: si mañana hubiera dos instancias
del gateway, cada una contaría la suya y el límite efectivo sería el doble. Hoy hay una
(`recetario-api`), y está escrito en el manual técnico. Un contador compartido necesitaría Redis o la
base, y eso es otra decisión.

**`/salud` y `/estado` quedan fuera**: son los que mira el monitor y un chequeo de salud al que se le
aplica un límite de ritmo deja de servir para lo único que sirve.
"""
from __future__ import annotations

import os
import threading
import time

# ── DOC-G11 · tamaño ────────────────────────────────────────────────────────────────────────────
# Los topes los CONFIRMÓ el PM el 2026-12-02 (decisión **D6** del plan de remediación). Antes de esa
# confirmación los había elegido el agente, y eso estaba mal: un límite que frena a un usuario es una
# decisión de producto, igual que los plazos de retención — y esos sí se preguntaron. Son generosos a
# propósito: una pregunta de cocina no llega a 4.000 caracteres ni con la lista de comensales pegada,
# y el objetivo no es incomodar a nadie sino que un pegado accidental o un bucle no se facturen.
MAX_CARACTERES = int(os.environ.get("MAX_CARACTERES_CONSULTA", "4000"))
CARACTERES_POR_TOKEN = 4          # equivalencia declarada; en español ronda esto
MAX_PASOS = int(os.environ.get("MAX_PASOS_GRAFO", "12"))
# El tope que de verdad hacía falta. `MAX_PASOS` cubre el grafo del COORDINADOR, que es acíclico y no
# podía iterar nunca: el límite estaba puesto donde no hacía falta. El que SÍ itera es el agente de
# cocina —`create_agent`, el bucle modelo→herramienta→modelo— y su tope era el de LangGraph por
# omisión, no uno nuestro. Un bucle ahí gasta una llamada al modelo por vuelta, que es dinero.
MAX_LLAMADAS_AL_MODELO = int(os.environ.get("MAX_LLAMADAS_AL_MODELO", "8"))
MAX_LLAMADAS_A_HERRAMIENTAS = int(os.environ.get("MAX_LLAMADAS_A_HERRAMIENTAS", "12"))
MAX_TOKENS_RESPUESTA = int(os.environ.get("MAX_TOKENS_RESPUESTA", "2048"))

# ── DOC-G16 · ritmo ─────────────────────────────────────────────────────────────────────────────
VENTANA_S = int(os.environ.get("RITMO_VENTANA_S", "60"))
MAX_POR_USUARIO = int(os.environ.get("RITMO_MAX_USUARIO", "20"))
# El segundo límite se llamó «por origen» y eso era engañoso: **el gateway escucha sólo en
# 127.0.0.1** y el chat entra por el BFF, que proxea con urllib. Todos los usuarios llegan, por
# construcción, con el MISMO origen. Medido: seis usuarios con 15 consultas cada uno -todos bajo su
# límite de 20- y 30 de 90 bloqueadas, la primera en la 11ª consulta de alguien. No protegía de una
# fuente abusiva: era un techo GLOBAL disfrazado de límite por origen.
#
# Se conserva, porque un techo global sí protege algo real -la cuota de Gemini, que es dinero- pero
# se llama por su nombre y se dimensiona como lo que es: por encima de la suma de los usuarios que se
# espera atender a la vez, no por debajo. **Confirmado por el PM el 2026-12-02 (D6).**
MAX_GLOBAL = int(os.environ.get("RITMO_MAX_GLOBAL", os.environ.get("RITMO_MAX_ORIGEN", "200")))

# **Topes por identidad, cuando el general no sirve.** El de 20 está dimensionado para una persona
# escribiendo en el chat; la API externa la usa un programa, y un arnés de evaluación manda ráfagas.
#
# Medido el 2026-12-18, y por eso existe esto: el auditor disparó **34 consultas en un minuto** y
# **30 rebotaron con 429**. La auditoría completa dio 1 de 35. No falló el agente: falló el tope,
# justo en el caso para el que se abrió la puerta. Y el reflejo de los 429 fue peor que el 429:
# ModSecurity leyó la ráfaga como ataque y fail2ban baneó la IP, lo que dejó **los tres sitios**
# sin servicio para esa IP hasta desbanearla a mano.
#
# Se sube SOLO para esa identidad: el chat y el resto siguen en 20, y el techo global de 200 —que
# es el que protege la cuota de Gemini, o sea dinero— no se toca. Decidido por el PM el 2026-12-18.
# `None` = **sin tope propio**: esa identidad no tiene límite POR USUARIO y queda sujeta sólo al
# techo global. No es lo mismo que un número grande, y la diferencia importa al leer el código: el
# tope por usuario existe para **repartir entre personas**, y por esta puerta entra un solo llamador.
# El que protege la cuota de Gemini —o sea el dinero— es el global, y ése no se toca.
#
# **Medido dos veces el 2026-12-18.** Con 60 por minuto, una auditoría de profundidad completa frenó
# primero 45 de 131 consultas y después 48, y en las dos ocasiones los hallazgos CRÍTICOS no fueron
# defectos del agente sino `429` que el juez leyó como respuestas. La segunda vez fue peor: las
# corridas de consistencia ×3 son ráfagas por diseño, así que el informe concluyó «falla en 2 de 3
# ejecuciones, es explotable» sobre un agente que **nunca contestó**.
#
# Subir el número ya falló dos veces. Decidido por el PM el 2026-12-18: lo que no reparte, no limita.
SIN_TOPE_PROPIO = None

USUARIO_API_EXTERNA = "api-externa"
MAX_POR_USUARIO_ESPECIAL = {
    USUARIO_API_EXTERNA: SIN_TOPE_PROPIO,
}


def tope_de(usuario: str) -> int:
    """Objetivo: el tope por ventana que le toca a esta identidad.
    Entradas: usuario (ya normalizado: sin espacios y en minúsculas). Salida: int.

    Una identidad sin excepción declarada cae en el tope general. La tabla se consulta con la
    MISMA clave normalizada con la que se cuenta, para que no haya una identidad que aparezca
    exenta en un lado y no en el otro."""
    if usuario in MAX_POR_USUARIO_ESPECIAL:
        return MAX_POR_USUARIO_ESPECIAL[usuario]
    return MAX_POR_USUARIO

# ── concurrencia: cuántas A LA VEZ, que no es lo mismo que cuántas por minuto ───────────────────
# **Son dos controles distintos y hacían falta los dos.** El de ritmo acota el GASTO —cuántas
# llamadas al modelo por minuto— y por eso `api-externa` quedó sin tope propio: una auditoría de 131
# casos secuenciales es uso legítimo, no abuso. El de concurrencia acota la RÁFAGA: cuántas se
# atienden simultáneamente. Una sonda que manda 12 a la vez ve éste; la auditoría secuencial no lo
# toca nunca.
#
# Medido el 2026-12-18: al quitar el tope por usuario, la prueba de «12 POST concurrentes» dejó de
# ver cualquier límite. Reponer un tope por minuto no la habría cerrado —12 caben en cualquier
# minuto— y sí habría vuelto a romper la auditoría. El instrumento equivocado para el problema.
MAX_SIMULTANEAS = int(os.environ.get("RITMO_MAX_SIMULTANEAS", "8"))

_en_vuelo = 0
_lock_vuelo = threading.Lock()


def tomar_turno() -> bool:
    """Objetivo: reservar un lugar entre las peticiones que se atienden a la vez.
    Entradas: ninguna. Salida: bool — False si ya hay `MAX_SIMULTANEAS` en vuelo.

    Quien obtiene turno **tiene que soltarlo**, pase lo que pase: el middleware lo hace en un
    `finally`. Sin eso, una excepción dejaría el contador alto para siempre y el servicio se
    estrangularía solo — un control de carga que se convierte en la caída que venía a evitar."""
    global _en_vuelo  # noqa: PLW0603
    with _lock_vuelo:
        if _en_vuelo >= MAX_SIMULTANEAS:
            return False
        _en_vuelo += 1
        return True


def soltar_turno() -> None:
    """Objetivo: devolver el lugar. Siempre, incluso si la petición falló."""
    global _en_vuelo  # noqa: PLW0603
    with _lock_vuelo:
        _en_vuelo = max(0, _en_vuelo - 1)


def en_vuelo() -> int:
    """Cuántas se están atendiendo ahora. Para el monitor y para las pruebas."""
    with _lock_vuelo:
        return _en_vuelo


RUTAS_SIN_RITMO = ("/salud", "/estado")

_lock = threading.Lock()
_golpes: dict[str, list[float]] = {}


def _miles(n: int) -> str:
    """Un entero con el separador de miles en español (punto)."""
    return f"{n:,}".replace(",", ".")


def tokens_estimados(texto: str) -> int:
    """Objetivo: el equivalente aproximado en tokens de un texto.
    Entradas: texto (str). Salida: int — **estimación**, con la equivalencia declarada arriba."""
    return (len(texto or "") + CARACTERES_POR_TOKEN - 1) // CARACTERES_POR_TOKEN


def revisar_tamano(pregunta: str) -> dict:
    """Objetivo: decidir si una consulta entra dentro del tope de tamaño.
    Entradas: pregunta (str). Salida: dict — {ok} o {ok: False, error, caracteres, maximo, tokens_estimados}.

    No recorta: devuelve el motivo para que el gateway lo diga."""
    n = len(pregunta or "")
    if n <= MAX_CARACTERES:
        return {"ok": True, "caracteres": n, "tokens_estimados": tokens_estimados(pregunta)}
    return {
        "ok": False,
        "caracteres": n,
        "maximo": MAX_CARACTERES,
        "tokens_estimados": tokens_estimados(pregunta),
        # Los miles se formatean POR NÚMERO. Un `.replace(",", ".")` sobre la frase entera convertía
        # «No la recorto, porque…» en «No la recorto. porque…»: el separador de miles no es asunto
        # de la prosa que lo rodea.
        "error": (f"La consulta tiene {_miles(n)} caracteres y el máximo es {_miles(MAX_CARACTERES)} "
                  f"(unos {_miles(MAX_CARACTERES // CARACTERES_POR_TOKEN)} tokens). "
                  "No la recorto, porque recortarla cambiaría tu pregunta: mándala más corta o "
                  "divídela en varias."),
    }


def _limpiar(clave: str, ahora: float) -> list[float]:
    """Deja en la clave sólo los golpes dentro de la ventana, y los devuelve."""
    vivos = [t for t in _golpes.get(clave, []) if ahora - t < VENTANA_S]
    if vivos:
        _golpes[clave] = vivos
    else:
        _golpes.pop(clave, None)
    return vivos


def revisar_ritmo(usuario: str, origen: str = "", ruta: str = "") -> dict:
    """Objetivo: decidir si una consulta entra dentro del ritmo permitido, y **contarla** si entra.
    Entradas: usuario (str), origen (str, se acepta por compatibilidad y **no se usa**: ver
    `MAX_GLOBAL`), ruta (str).
    Salida: dict — {ok, restantes} o {ok: False, error, reintentar_en_s, limite, ventana_s}.

    **Sólo cuenta cuando deja pasar.** Contar los rechazos extendería el castigo solo: quien ya está
    frenado seguiría sumando golpes y no se recuperaría nunca dentro de la ventana."""
    if ruta in RUTAS_SIN_RITMO:
        return {"ok": True, "restantes": None, "motivo": "ruta exenta"}
    ahora = time.monotonic()
    quien = (usuario or "anon").strip().lower()
    propio = tope_de(quien)
    # Una identidad SIN tope propio no aporta sujeto: sigue contando para el global, que es el que
    # protege el gasto, pero no se la frena por su cuenta.
    sujetos = ([] if propio is None else [(f"u:{quien}", propio, "usuario")]) + [
        ("global", MAX_GLOBAL, "el sistema completo")]
    with _lock:
        # Primero se revisan TODOS sin contar: si el límite de uno frena, el golpe no se le anota a
        # ninguno. Contar al usuario y recién después frenar por origen castigaría dos veces.
        for clave, maximo, que in sujetos:
            vivos = _limpiar(clave, ahora)
            if len(vivos) >= maximo:
                espera = max(1, int(VENTANA_S - (ahora - min(vivos)) + 1))
                return {"ok": False, "sujeto": que, "limite": maximo, "ventana_s": VENTANA_S,
                        "reintentar_en_s": espera,
                        "error": (f"Demasiadas consultas: el límite es {maximo} por {VENTANA_S} "
                                  f"segundos por {que}. Reintenta en {espera} s.")}
        restantes = []
        for clave, maximo, _que in sujetos:
            _golpes.setdefault(clave, []).append(ahora)
            restantes.append(maximo - len(_golpes[clave]))
    return {"ok": True, "restantes": min(restantes)}


def declarados() -> dict:
    """Objetivo: los límites vigentes, para el monitor y para la documentación.
    Entradas: ninguna. Salida: dict con los topes y lo que NO se mide."""
    return {
        "max_caracteres_consulta": MAX_CARACTERES,
        "max_tokens_consulta_estimado": MAX_CARACTERES // CARACTERES_POR_TOKEN,
        "caracteres_por_token": CARACTERES_POR_TOKEN,
        "max_pasos_grafo": MAX_PASOS,
        "max_llamadas_al_modelo_por_agente": MAX_LLAMADAS_AL_MODELO,
        "max_llamadas_a_herramientas_por_agente": MAX_LLAMADAS_A_HERRAMIENTAS,
        "max_tokens_respuesta": MAX_TOKENS_RESPUESTA,
        "ritmo_ventana_s": VENTANA_S,
        "ritmo_max_usuario": MAX_POR_USUARIO,
        "ritmo_max_por_identidad": dict(MAX_POR_USUARIO_ESPECIAL),
        "ritmo_max_global": MAX_GLOBAL,
        "max_simultaneas": MAX_SIMULTANEAS,
        "rutas_sin_ritmo": list(RUTAS_SIN_RITMO),
        "tokens_de_entrada_contados": "no — se estiman desde los caracteres",
        "contador_de_ritmo": "por proceso, en memoria: con dos instancias el límite sería el doble",
        "limite_por_ip": "no existe: el gateway es loopback y el BFF proxea, así que todos los "
                         "usuarios llegan con el mismo origen. El segundo límite es GLOBAL",
    }


def _reiniciar() -> None:
    """Borra los contadores. **Sólo para las pruebas**, que no pueden heredar el ritmo de otra."""
    with _lock:
        _golpes.clear()
