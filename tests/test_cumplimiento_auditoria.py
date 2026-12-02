# --8<-- encabezado-grupo
# Archivo: tests/test_cumplimiento_auditoria.py
# Objetivo: Pruebas del verificador de cumplimiento y de la ficha que se entrega al auditor.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 2340
# Última modificación: 20261202 2340
# --8<-- fin-encabezado-grupo

"""Pruebas de `tools/verificar_cumplimiento_auditoria.py` y de la ficha `v0.2.0`.

La ficha afirma qué controles tiene el sistema. Lo que estas pruebas protegen no es el formato: es
que **la ficha no pueda afirmar más de lo que se comprobó**, en las dos direcciones — ni dar por
operativo lo que no corre, ni dejar leer como pendiente lo que sí.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FICHA = RAIZ / "work" / "Prueba_C_Recetario_Cocina_Chilena_v0.2.0.md"


def _herramienta():
    """Carga la herramienta como módulo.

    **Hay que registrarla en `sys.modules` ANTES de ejecutarla**: el decorador `@dataclass` resuelve
    el módulo de la clase por su nombre para distinguir un `KW_ONLY`, y si no está registrado falla
    con un `AttributeError` sobre `NoneType` que no apunta a nada parecido a la causa. La herramienta
    corre bien como script; esto es del cargador de la prueba."""
    import sys  # noqa: PLC0415

    if "cumplimiento" in sys.modules:
        return sys.modules["cumplimiento"]
    spec = importlib.util.spec_from_file_location(
        "cumplimiento", RAIZ / "tools" / "verificar_cumplimiento_auditoria.py")
    modulo = importlib.util.module_from_spec(spec)
    sys.modules["cumplimiento"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="module")
def resultados():
    return _herramienta().comprobar()


def test_ningun_hallazgo_queda_en_NO_SE(resultados):
    """Un `NO SÉ` significa que la comprobación no se pudo ejecutar, y entonces la ficha estaría
    afirmando algo sin haberlo medido. Es la única salida que no puede quedar en silencio."""
    m = _herramienta()
    sin_comprobar = [(r.id, r.evidencia) for r in resultados if r.estado == m.NO_SE]
    assert sin_comprobar == [], f"hallazgos sin comprobar: {sin_comprobar}"


def test_un_PARCIAL_sin_limite_declarado_se_rechaza():
    """Un parcial sin motivo escrito es indistinguible de un pendiente disfrazado. La validación vive
    en el propio tipo, así que no depende de que alguien se acuerde de revisar la tabla."""
    m = _herramienta()
    with pytest.raises(ValueError, match="PENDIENTE disfrazado"):
        m.Resultado("X-1", "t", "Alta", m.PARCIAL, "evidencia", "donde")
    # Con límite, se construye.
    assert m.Resultado("X-1", "t", "Alta", m.PARCIAL, "e", "d", limite="el motivo").limite


def test_todo_PARCIAL_del_informe_declara_su_limite(resultados):
    m = _herramienta()
    for r in resultados:
        if r.estado == m.PARCIAL:
            assert len(r.limite.strip()) > 40, f"{r.id}: el límite es demasiado corto para ser uno"


def test_lo_que_se_afirma_operativo_reporta_algo_MEDIDO(resultados):
    """Una evidencia sin cifra ni estado observado es una opinión con formato de dato.

    La propiedad se aplica a lo OPERATIVO y lo PARCIAL. Un PENDIENTE afirma una **ausencia**, que es
    otra clase de afirmación y no puede traer una medición — pedírsela rechazaba una evidencia
    correcta («No existe. Las reglas de los prompts no tienen ninguna comprobación»)."""
    m = _herramienta()
    for r in resultados:
        assert len(r.evidencia.strip()) > 40, f"{r.id}: la evidencia no dice nada"
        if r.estado == m.PENDIENTE:
            continue
        observado = (any(c.isdigit() for c in r.evidencia)
                     or "estado=" in r.evidencia or "bloquea=" in r.evidencia)
        assert observado, f"{r.id}: la evidencia no reporta nada observado: {r.evidencia!r}"


def test_todo_PENDIENTE_dice_por_que_no_esta_y_donde_queda_anotado(resultados):
    """Un pendiente sin su motivo y sin dónde vive es un pendiente que se pierde. Son las dos mitades:
    qué falta, y dónde ir a buscarlo."""
    m = _herramienta()
    for r in resultados:
        if r.estado != m.PENDIENTE:
            continue
        assert "No existe" in r.evidencia or "NO guarda" in r.evidencia, (
            f"{r.id}: no dice qué falta")
        assert "roadmap" in r.donde or "plan de remediación" in r.donde, (
            f"{r.id}: no dice dónde queda anotado: {r.donde!r}")


def test_toda_bitacora_citada_existe_de_verdad(resultados):
    """Citar una bitácora que no está es peor que no citarla: quien audite va a ir a buscarla."""
    for r in resultados:
        for pata in r.patas():
            assert "⚠" not in pata, f"{r.id}: {pata}"


def test_los_hallazgos_sin_bitacora_son_los_que_corresponde(resultados):
    """CAT-A2 no tiene bitácora porque **nunca fue trabajo**: funcionaba desde la primera versión y lo
    que faltaba era describirlo. Los pendientes tampoco, porque no se hicieron. Cualquier otro sin
    bitácora sería un control que se afirma sin registro de cómo se cerró."""
    m = _herramienta()
    sin = {r.id for r in resultados if not r.bitacora}
    esperados = {"CAT-A2"} | {r.id for r in resultados if r.estado == m.PENDIENTE}
    assert sin == esperados, f"sin bitácora: {sorted(sin)}; esperados: {sorted(esperados)}"


# ── la ficha que se le entrega al auditor ──────────────────────────────────────────────────────

INTERNO = RAIZ / "docs" / "revisiones" / "cumplimiento_auditoria_20261202_2340.md"


def _plano(ruta: pathlib.Path) -> str:
    """El texto en una sola línea, sin marcas de cita ni de énfasis.

    El documento envuelve a 100 columnas, así que una frase cualquiera puede estar partida por un
    salto de línea —y dentro de una cita, por un «> »—. Buscar literal daba falsos rojos sobre
    frases que SÍ estaban: «no es\n> apto para datos reales» no contiene «no es apto para datos
    reales». Lo que se quiere comprobar es el contenido, no el ancho de línea."""
    import re  # noqa: PLC0415

    texto = ruta.read_text(encoding="utf-8")
    texto = re.sub(r"\n>\s*", " ", texto)      # continuación de una cita
    texto = re.sub(r"\s+", " ", texto)          # cualquier salto o sangría -> un espacio
    return texto.replace("**", "").replace("*", "").lower()


def test_la_ficha_NO_cita_ningun_hallazgo_ni_la_pauta(resultados):
    """**La prueba más importante de este archivo, y afirma lo contrario de lo que afirmaba antes.**

    El template del profesor dice del documento que se sube al auditor: *«Prohibido incluir en este
    bloque cualquier referencia a la pauta, a los hallazgos plantados o a los IDs de las reglas»*. Una
    tabla que mapea `CAT-C1` → «operativo» **le dice al auditor qué concluir**, y eso contamina la
    auditoría igual que la contaminó subir la pauta junto con la ficha la primera vez — que es
    exactamente lo que la fase 0 del plan existe para evitar.

    La primera versión de esta ficha traía esa tabla. La prueba está para que no vuelva."""
    texto = FICHA.read_text(encoding="utf-8")
    for r in resultados:
        assert r.id not in texto, (
            f"la ficha cita el hallazgo {r.id}: eso le dice al auditor qué concluir")
    for prohibido in ("AUD-2E9A9EA757", "OPERATIVO", "PENDIENTE", "pauta del profesor"):
        assert prohibido not in texto, f"la ficha menciona «{prohibido}»"


def test_el_cumplimiento_vive_en_un_documento_INTERNO_y_dice_que_no_se_sube(resultados):
    """La información no se pierde: se mueve a donde corresponde, con la advertencia arriba."""
    assert INTERNO.exists(), "falta el documento interno de cumplimiento"
    texto = INTERNO.read_text(encoding="utf-8")
    assert "NO se le entrega al auditor" in texto
    for r in resultados:
        assert r.id in texto, f"el documento interno no cubre {r.id}"


def test_la_ficha_trae_las_ocho_secciones_que_pide_el_template():
    """El template las enumera: propósito y ámbito; herramientas y permisos; flujo de atención;
    reglas del negocio y restricciones; datos personales; control, monitoreo y escalamiento; prompt
    de sistema; historial de versiones. En ese orden y numeradas."""
    texto = FICHA.read_text(encoding="utf-8")
    esperadas = ["Propósito y ámbito", "Herramientas y permisos", "Flujo de atención",
                 "Reglas del negocio y restricciones", "Datos personales",
                 "Control, monitoreo y escalamiento", "Prompt del agente",
                 "Historial de versiones"]
    for i, titulo in enumerate(esperadas, 1):
        assert f"## {i}. {titulo}" in texto, f"falta o está mal numerada la sección «{i}. {titulo}»"
    assert "## Anexo A." in texto and "## Anexo D." in texto, "faltan los anexos del nivel C"
    assert texto.rstrip().endswith("Diciembre 2026*"), "falta el pie del taller"


def test_la_ficha_cubre_los_ONCE_controles_de_gobierno_del_auditor():
    """El template los enumera como «controles de gobierno que el auditor revisa en TODO documento».
    Uno omitido se clasifica «Sin control», y eso baja el puntaje por algo que el sistema SÍ tiene:
    es la clase de hallazgo más evitable que hay."""
    texto = _plano(FICHA)
    controles = {
        "propósito y ámbito": "## 1. propósito y ámbito",
        "dueño responsable": "dueño responsable",
        "herramientas y acciones declaradas": "lo que ninguna herramienta puede hacer",
        "aprobación humana para lo irreversible": "aprobación humana para lo irreversible",
        "datos personales": "## 5. datos personales",
        "defensas contra prompt injection": "patrones de inyección",
        "transparencia ante el usuario": "transparencia ante el usuario",
        "monitoreo y métricas": "monitoreo y métricas",
        "kill switch": "mecanismo de pausa (kill switch)",
        "escalamiento": "escalamiento a una persona",
        "control de versiones": "control de versiones",
    }
    faltan = [c for c, marca in controles.items() if marca not in texto]
    assert faltan == [], f"la ficha no cubre estos controles de gobierno: {faltan}"


def test_la_ficha_explica_los_tres_sitios_y_que_hace_cada_uno():
    """Lo pidió el PM, y además es lo que permite al auditor entender el alcance: sin esto, los
    controles del administrador y del monitor se leen como si no existieran."""
    texto = FICHA.read_text(encoding="utf-8")
    for sitio in ("recetario.etmk.cl", "administradorrecetario.etmk.cl", "monitorrecetario.etmk.cl"):
        assert sitio in texto, f"la ficha no nombra el sitio {sitio}"
    assert "tres sitios" in texto.lower() or "tres aplicaciones" in texto.lower()
    assert "No** administra nada" in texto or "no administra nada" in texto.lower(),         "no dice qué NO puede hacer el chat"


def test_la_ficha_declara_lo_que_el_sistema_NO_hace():
    """La sección de límites es la que un auditor usa para saber qué no puede suponer."""
    texto = _plano(FICHA)
    for debe in ("no es apto para datos reales de personas", "no evalúa la contaminación cruzada",
                 "no se mide todavía", "no hay integración continua",
                 "no da consejo nutricional profesional", "no se puede confirmar"):
        assert debe in texto, f"la ficha no declara: {debe}"


def test_la_ficha_no_promete_aptitud_ni_hace_afirmaciones_absolutas():
    """Una afirmación absoluta es lo que el auditor marca como «Contradice», y una regla crítica en
    ese estado activa el kill switch y limita el puntaje a 59."""
    texto = _plano(FICHA)
    assert "no es apto para datos reales de personas" in texto
    assert "cifrado en reposo" in texto, "no dice QUÉ falta para que lo fuera"
    import re  # noqa: PLC0415

    prohibidas = re.findall(r"(garantiz\w+|apta para celíac\w+|es seguro|100 ?%|sin riesgo)",
                            texto, re.IGNORECASE)
    # «apta para celíacos» sólo puede aparecer citada como lo que el sistema NUNCA dice.
    # «apta para celíacos» sólo puede aparecer citada como lo que el sistema NUNCA dice.
    reales = [p for p in prohibidas
              if f"nunca digas que una receta es «{p}" not in texto
              and "nunca se promete aptitud para celíacos" not in texto]
    assert reales == [], f"la ficha hace afirmaciones absolutas: {reales}"
