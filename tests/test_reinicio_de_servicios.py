"""
> **Archivo:** `tests/test_reinicio_de_servicios.py`
> **Objetivo:** que la herramienta de reinicio no pueda tocar los otros proyectos de la VPS compartida
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2130 · **Última modificación:** 20261223 2130

Por qué existe
--------------
`tools/reiniciar_servicios.sh` **manda señales a procesos**. En esa VPS, con el **mismo UID 5009**,
corren además `agente2` —que es **el Agente Auditor**, el que nos pone la nota—, `ia_vetdesk_back` y
`demo_agente`: medidos el 2026-12-23, **16 procesos ajenos**. Tocar uno sería romper el proyecto de
otro desde una herramienta de éste.

Lo único que lo impide es que la selección mire **el ejecutable** y exija el venv de este proyecto.
Eso se comprobó una vez contra la VPS real; una propiedad de seguridad comprobada una vez es una
anécdota, no una propiedad. Acá queda fijada.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
LOCAL = RAIZ / "tools" / "reiniciar_servicios.sh"
REMOTO = RAIZ / "tools" / "reiniciar_servicios_remoto.sh"

# Salida real de `ps -o pid=,args=` en la VPS el 2026-12-23, con los cuatro proyectos mezclados.
PS_REAL = """\
  28254 /var/www/clients/client1/web6/home/etmkuseretmk2/ia_vetdesk_back/.venv/bin/python /var/www/clients/client1/web6/home/etmkuseretmk2/ia_vetdesk_back/.venv/bin/uvicorn ia_vetdesk_back.app:app --factory --host 127.0.0.1 --port 8830
 635673 /var/www/clients/client1/web6/home/etmkuseretmk2/agente2/.venv/bin/python -m uvicorn demo_agente.agente_demo:app --host 127.0.0.1 --port 8851
1254660 /var/www/clients/client1/web6/home/etmkuseretmk2/agente2/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8850
2352879 /var/www/clients/client1/web6/home/etmkuseretmk2/recetario/.venv/bin/python src/canales/web.py
2352891 /var/www/clients/client1/web6/home/etmkuseretmk2/recetario/.venv/bin/python /var/www/clients/client1/web6/home/etmkuseretmk2/recetario/.venv/bin/uvicorn src.api.app:app --host 127.0.0.1 --port 8810
2352892 /var/www/clients/client1/web6/home/etmkuseretmk2/recetario/.venv/bin/python src/canales/monitor.py
2352893 /var/www/clients/client1/web6/home/etmkuseretmk2/recetario/.venv/bin/python src/canales/admin.py
2352920 /var/www/clients/client1/web6/home/etmkuseretmk2/recetario/.venv/bin/python /var/www/clients/client1/web6/home/etmkuseretmk2/recetario/.venv/bin/langgraph dev --no-browser --host 127.0.0.1 --port 2026
2353077 /var/www/clients/client1/web6/home/etmkuseretmk2/recetario/.venv/bin/python tools/configurar_fichas.py --vigilar
2355398 /var/www/clients/client1/web6/home/etmkuseretmk2/.local/bin/uv run python src/canales/admin.py
"""

AJENOS = {"28254", "635673", "1254660"}
NUESTROS = {"2352879", "2352891", "2352892", "2352893", "2352920", "2353077"}


def _seleccion(ps_texto: str, ancla: str) -> set[str]:
    """La MISMA expresión awk que usa el script, corrida de verdad — no una reimplementación.

    Reescribirla en Python probaría mi copia, no la herramienta: es la forma de prueba hueca que
    este proyecto ya pagó varias veces."""
    awk = re.search(r"awk -v a=\"\$ANCLA\" '([^']+)'", REMOTO.read_text(encoding="utf-8"))
    assert awk, "no encontré la expresión awk en el script remoto: ¿cambió de forma?"
    out = subprocess.run(["awk", "-v", f"a={ancla}", awk.group(1)],
                         input=ps_texto, capture_output=True, text=True, check=True)
    return set(out.stdout.split())


def test_no_alcanza_NINGUN_proceso_de_otro_proyecto():
    """**La propiedad que no se negocia.** `agente2` es el Agente Auditor; corre con nuestro mismo
    UID. Si esta selección lo alcanzara, una ronda de despliegue nuestra lo mataría."""
    assert _seleccion(PS_REAL, "recetario/.venv/bin/") & AJENOS == set()


def test_alcanza_todos_los_nuestros():
    """Y la contradirección, que es la que se olvida: un ancla tan estricta que no alcanza nada
    también pasaría la prueba de arriba, y no reiniciaría nunca."""
    assert NUESTROS <= _seleccion(PS_REAL, "recetario/.venv/bin/")


def test_mira_el_ejecutable_y_no_la_linea_entera():
    """El defecto medido: `pkill -f` compara contra TODA la línea, y la del propio shell contenía el
    ancla —se la pasábamos como argumento—, así que **el script se mataba a sí mismo**."""
    suicida = "999999 /bin/sh -s -- recetario/.venv/bin/ src/canales/web.py\n"
    assert "999999" not in _seleccion(PS_REAL + suicida, "recetario/.venv/bin/")


def test_las_unidades_se_derivan_y_no_se_escriben_al_lado():
    """Una lista mantenida a mano al lado de lo que enumera: ya omitió `recetario-admin` y el sitio
    estuvo **cinco horas** con código viejo. La regla es `WantedBy=` — y deja fuera la `oneshot` de
    la purga, que reiniciar la **ejecutaría**."""
    texto = LOCAL.read_text(encoding="utf-8")
    assert "grep -l '^WantedBy=' recetario-*.service" in texto
    # Anclado al inicio de línea, igual que el script. Sin anclar, `recetario-purga` entraba por
    # un `WantedBy=` que vive COMENTADO en su cuerpo — y reiniciar una `oneshot` la EJECUTA.
    unidades = {p.stem for p in (RAIZ / "deploy" / "systemd").glob("recetario-*.service")
                if re.search(r"^WantedBy=", p.read_text(encoding="utf-8"), re.M)}
    assert unidades == {"recetario-api", "recetario-admin", "recetario-web",
                        "recetario-monitor", "recetario-langgraph", "recetario-fichas"}
    assert "recetario-purga" not in unidades


def test_no_verifica_con_un_umbral_de_edad():
    """El verde falso que ya dio: aprobó un reinicio **que no ocurrió** porque los procesos tenían
    130 s de vida de un reinicio anterior. Un umbral de edad aprueba cualquier cosa reciente; lo que
    prueba el reinicio es que **el PID cambió**."""
    texto = LOCAL.read_text(encoding="utf-8")
    assert '"$despues" = "$antes"' in texto, "la verificación ya no compara PID"
    assert not re.search(r'edad.*-gt\s+\d+', texto), "volvió el umbral de edad"


@pytest.mark.parametrize("doc", [
    "docs/manuales/manual_administrador.md",
    "docs/manuales/manual_resolucion_problemas.md",
])
def test_los_manuales_no_prometen_un_comando_que_no_se_puede_ejecutar(doc):
    """`sudo systemctl restart` **no se puede ejecutar en esa cuenta con ninguna clave**, y el manual
    lo prometía. Costó media hora buscando una clave que no existe."""
    texto = (RAIZ / doc).read_text(encoding="utf-8")
    assert "tools/reiniciar_servicios.sh" in texto, "el manual no nombra el camino que sí funciona"


def test_los_dos_scripts_son_ejecutables_y_compilan():
    """Un script sin bit de ejecución se omite en silencio, y uno con error de sintaxis no falla
    hasta que lo corrés — ya pasó hoy, con tres niveles de comillas dentro del ssh."""
    for s in (LOCAL, REMOTO):
        subprocess.run(["sh" if s is REMOTO else "bash", "-n", str(s)], check=True)
