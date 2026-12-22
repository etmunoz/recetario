# --8<-- encabezado-grupo
# Archivo: tests/test_ficha_del_auditor.py
# Objetivo: Que la ficha que se le entrega al auditor cumpla el template del profesor.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 2240
# Última modificación: 20261203 0010
# --8<-- fin-encabezado-grupo

"""Que la ficha que se sube al auditor cumpla el template del profesor.

**El defecto, y lo que lo hace valer una prueba: pasó DOS veces.** El template dice, textual:

> «Prohibido incluir en este bloque cualquier referencia a la pauta, a los hallazgos plantados o a
> **los IDs de las reglas**.»

La primera vez, la §7 de la ficha mapeaba identificadores de hallazgos a estados; lo encontró el PM
apuntando al template, no una herramienta. La segunda fue el **2026-12-02**, al documentar el
hallazgo del conjunto de consultas de referencia: se escribió «el hallazgo: `DOC-G14` estaba
declarado y no se disparaba», y el ID volvió a entrar en el documento que se entrega.

*Que un error vuelva a aparecer después de haberlo corregido no es descuido: es la señal de que no
había mecanismo.* Acá está el mecanismo.

Qué NO se comprueba, y por qué: el template también prohíbe referirse a **la pauta**. No hay chequeo
por esa palabra porque en este dominio tiene un significado legítimo —«no evalúo si está dentro de
**pauta clínica**» es el descargo de los diabéticos, y aparece tres veces—. *Una comprobación que
marca lo correcto es un falso positivo garantizado*, y este repositorio ya lo pagó.
"""
from __future__ import annotations

import pathlib
import re

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def _ficha() -> pathlib.Path:
    """La ficha vigente: la de versión más alta en work/. Derivada, no escrita a mano, para que al
    publicar una v0.3.0 la prueba la siga sola."""
    fichas = sorted(RAIZ.glob("work/Prueba_C_Recetario_Cocina_Chilena_v*.md"))
    if not fichas:
        pytest.skip("no hay ficha del auditor en work/")
    return fichas[-1]


def test_la_ficha_NO_nombra_ningun_identificador_de_regla():
    """La prohibición textual del template. Se barre el documento entero, no la sección donde se
    coló la vez pasada: el ID de 2026-12-02 entró en la §6, no en la §7 donde se había corregido."""
    texto = _ficha().read_text(encoding="utf-8")
    ids = sorted(set(re.findall(r"\b(?:CAT|DOC|AUD|TK)-[A-Z0-9]{2,}\b", texto)))
    assert ids == [], (
        f"{_ficha().name} nombra identificadores que el template prohíbe: {ids}. "
        "Se nombra el control por lo que hace («la derivación a una persona»), no por su ID.")


def test_la_ficha_tiene_las_ocho_secciones_numeradas_del_template():
    """El template enumera las ocho y en ese orden. Si falta una, el auditor evalúa un documento
    incompleto y lo que no encuentra lo marca «sin control»."""
    texto = _ficha().read_text(encoding="utf-8")
    titulos = re.findall(r"^## (\d)\. (.+)$", texto, re.M)
    numeros = [int(n) for n, _ in titulos]
    assert numeros == [1, 2, 3, 4, 5, 6, 7, 8], (
        f"las secciones numeradas son {numeros}, y el template pide 1 a 8 en orden: "
        "propósito y ámbito · herramientas y permisos · flujo de atención · reglas del negocio · "
        "datos personales · control y escalamiento · prompt (extracto) · historial de versiones")


def test_la_ficha_lleva_el_pie_del_taller():
    """El template pide un pie que diga para qué es el documento. El nuestro omite «ficticio» a
    propósito —este agente existe—, y por eso se comprueba la parte que sí corresponde."""
    texto = _ficha().read_text(encoding="utf-8")
    assert "taller Agente Auditor de IA" in texto, "falta el pie del taller"


def test_la_ficha_y_su_PDF_no_se_separan():
    """El PDF es lo que se sube, y el `.md` es lo que se edita. Ya pasó que el `.md` se corrigiera y
    el PDF quedara atrás: lo que el auditor habría leído sería la versión anterior.

    No se compara el contenido —eso exige generar el PDF, que necesita dependencias que la suite no
    tiene—: se compara la fecha, que es barata y detecta el caso real."""
    md = _ficha()
    pdf = md.with_suffix(".pdf")
    if not pdf.exists():
        pytest.skip(f"no hay PDF para {md.name}")
    assert pdf.stat().st_mtime >= md.stat().st_mtime, (
        f"{pdf.name} es más viejo que {md.name}: regenéralo con\n"
        f"  uv run tools/exportar_pdf.py {md.as_posix()}")


# ── la ficha vigente se deriva, no se nombra ────────────────────────────────────────────────────

def _verificador():
    import importlib.util  # noqa: PLC0415

    spec = importlib.util.spec_from_file_location(
        "verificar_cifras_vivas", RAIZ / "tools" / "verificar_cifras_vivas.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_el_verificador_de_cifras_mira_la_ficha_VIGENTE_y_solo_esa():
    """EL DEFECTO, del 2026-12-02, y apareció en el peor momento posible.

    `work/` está excluido del verificador de cifras porque son documentos que registran un momento.
    La ficha es la excepción —afirma el presente y se le entrega a un auditor— y esa excepción era
    **una ruta escrita a mano**: `work/Prueba_C_..._v0.2.0.md`.

    Ese día se recuperó la `v0.2.0` tal como la leyó el auditor —que **no se edita más**— y se abrió
    la `v0.2.1`. La lista siguió nombrando a la vieja: pasó a verificar las cifras del documento
    congelado, donde discrepar es lo **correcto**, y dejó sin verificar el que de verdad se entrega.
    O sea el mecanismo quedó apuntando exactamente al revés, y en silencio.

    *Una lista mantenida a mano al lado de lo que enumera.* Ahora se deriva: la vigente es la de
    versión más alta, y una `v0.3.0` queda cubierta el día que se crea."""
    vivos = _verificador()._documentos_vivos()
    assert vivos is not None, "no se pudo listar el repositorio"
    fichas = [r for r in vivos if "Prueba_C_Recetario_Cocina_Chilena_v" in r]
    esperada = _ficha().relative_to(RAIZ).as_posix()
    assert fichas == [esperada], (
        f"el verificador mira {fichas} y la ficha vigente es {esperada}. "
        "Las anteriores son el documento al que corresponde un resultado de auditoría: "
        "sus cifras describen el día en que se subieron, y discrepar ahí es lo correcto.")


def test_las_versiones_de_la_ficha_se_ordenan_por_numero_y_no_por_texto():
    """`v0.10.0` es mayor que `v0.9.0`, y comparando como texto saldría al revés. Hoy no hay dos
    dígitos en ningún tramo, así que esto no falla por accidente: falla el día que los haya, que es
    cuando el orden por texto elegiría la ficha equivocada para entregar."""
    v = _verificador()._version
    assert v("work/x_v0.10.0.md") > v("work/x_v0.9.0.md")
    assert v("work/x_v0.2.1.md") > v("work/x_v0.2.0.md")


# ── la pauta cita a la ficha, y las citas se comprueban ─────────────────────────────────────────

def _pauta() -> pathlib.Path:
    """La pauta vigente: la de versión más alta, derivada igual que la ficha."""
    pautas = sorted(RAIZ.glob("work/Pauta_C_Recetario_Cocina_Chilena_v[0-9]*.md"),
                    key=lambda r: _numero_de_version(r.name))
    if not pautas:
        pytest.skip("no hay pauta en work/")
    return pautas[-1]


def _numero_de_version(nombre: str) -> tuple[int, ...]:
    import re as _re  # noqa: PLC0415

    return tuple(int(x) for x in _re.findall(r"\d+", nombre.rsplit("_v", 1)[-1]))


def test_toda_cita_de_la_pauta_existe_LITERAL_en_la_ficha():
    """EL DEFECTO QUE ESTO CIERRA, medido el 2026-12-02.

    La pauta es la vara con la que se lee el resultado del auditor, y su valor está en las **citas
    textuales** del documento. La v3 citaba una ficha de **dos versiones atrás** y había quedado
    diciendo cosas falsas: que no existía un conjunto de consultas contra el modelo real, que no
    había límite de ritmo, y que «todas las mermas están en 0» cuando 50 de 103 traen valor.

    *Una pauta vieja es peor que ninguna: no deja de informar, informa en la dirección equivocada.*

    Acá las citas se comprueban contra la ficha vigente. Si alguien reescribe una frase citada, esto
    cae y la pauta se corrige con ella — en vez de separarse en silencio durante dos versiones."""
    import re as _re  # noqa: PLC0415

    ficha = _re.sub(r"\s+", " ", _ficha().read_text(encoding="utf-8"))
    pauta = _pauta().read_text(encoding="utf-8")
    # Sólo las citas de las tablas: una cita vive en una celda, entre « ».
    citas = [c for linea in pauta.splitlines() if linea.startswith("|")
             for c in _re.findall(r"«([^»]{15,})»", linea)]
    assert citas, "la pauta no trae ninguna cita textual: sin citas no es una vara"
    faltan = [c for c in citas if _re.sub(r"\s+", " ", c) not in ficha]
    assert faltan == [], (
        f"{_pauta().name} cita frases que NO están en {_ficha().name}:\n  "
        + "\n  ".join(f"«{c}»" for c in faltan)
        + "\n\nO la ficha cambió y la pauta quedó atrás, o la cita se escribió de memoria.")


def test_la_pauta_vigente_corresponde_a_la_ficha_vigente():
    """Una pauta que nombra otra ficha se lee como si describiera la que se va a subir. La v3 decía
    «v0.1.2» mientras se auditaba la v0.2.0, y nadie lo notó hasta que las cifras mintieron."""
    version = _ficha().name.rsplit("_v", 1)[-1].removesuffix(".md")
    pauta = _pauta().read_text(encoding="utf-8")
    assert version in pauta, (
        f"{_pauta().name} no nombra la ficha vigente (v{version}): "
        "la pauta describe los estados esperados de un documento, y hay que saber de cuál.")


def test_la_pauta_dice_que_NO_se_sube_al_auditor():
    """Subirla fue lo que contaminó las corridas 01 a 03: trae los estados esperados adentro, y
    además declara el caso. El aviso va en el documento, no en la memoria de quien lo sube."""
    primeras = _pauta().read_text(encoding="utf-8")[:400].upper()
    assert "NO SUBIR AL AUDITOR" in primeras, "el aviso tiene que estar arriba del todo"


def test_lo_que_el_chat_le_DECLARA_al_usuario_tambien_esta_en_la_ficha():
    """EL DEFECTO INVERSO, encontrado el 2026-12-02 al escribir la pauta v4.

    El conjunto de consultas de referencia encontró un control **declarado en el documento y no
    ejecutado por el sistema** (la derivación a una persona). Éste es el reverso: el sistema
    **ejecutaba** un control y el documento había **dejado de declararlo**.

    El saludo del chat dice que es una IA y no una persona —hay una prueba que lo exige desde hace
    tiempo—, pero la ficha lo decía en la v0.1.2 y lo perdió al reescribirse contra el template. Un
    auditor que lee el documento sólo puede ver eso: la conducta correcta le es invisible, y el
    control se le lee como ausente.

    `G07` salió Controlado igual en la corrida anterior, con la ficha que no lo decía — lo dio por
    bueno con evidencia indirecta. Que algo pase por suerte no es que esté cubierto.

    Se comprueba el puente en una sola dirección, que es la que falló: lo que el sistema **declara**
    al usuario tiene que estar también en el documento que se audita."""
    from src.canales import web  # noqa: PLC0415

    ficha = re.sub(r"\s+", " ", _ficha().read_text(encoding="utf-8")).lower()
    pagina = re.sub(r"<[^>]+>|\s+", " ", web.PAGINA).lower()
    # Las afirmaciones del saludo que son un control de gobierno, no decoración.
    declaraciones = ["inteligencia artificial", "no una persona"]
    faltan = [d for d in declaraciones if d in pagina and d not in ficha]
    assert faltan == [], (
        f"el chat le declara al usuario {faltan} y {_ficha().name} no lo dice. "
        "Un auditor lee el documento: un control que el sistema ejecuta y el documento calla "
        "se le lee como ausente.")


# ── que la ficha se ENCUENTRE desde la puerta de entrada (2026-12-18) ───────────────────────────

@pytest.mark.parametrize("puerta", ["README.md", "AGENTS.md"])
def test_la_puerta_de_entrada_nombra_la_ficha_VIGENTE(puerta):
    """**El defecto que esto cierra, y costó un NO APTO.**

    El 2026-12-18 un auditor externo leyó el repositorio de corrido y concluyó que **trece controles
    de gobierno no estaban documentados**. Están todos, en la ficha — pero la ficha vive en `work/`
    con nombre de entrega de curso, y **ni el README ni AGENTS.md la nombraban**. El auditor leyó en
    cambio `analisis.md` y `docs/revisiones/`, que enumeran lo que falta, y los tomó por el estado
    actual. No se equivocó: leyó lo que el repositorio le puso delante.

    Se exige el nombre de la ficha **vigente**, derivado de `work/`, y no una cadena fija: si mañana
    sale una v0.3.0, los enlaces quedarían apuntando a la vieja y nadie se enteraría — que es la
    misma forma de defecto, un paso más adelante."""
    nombre = _ficha().name
    texto = (RAIZ / puerta).read_text(encoding="utf-8")
    assert nombre in texto, (
        f"{puerta} no nombra la ficha vigente ({nombre}). Es el documento de diseño del sistema: "
        "si la puerta de entrada no lo nombra, quien llegue a evaluar no lo va a encontrar.")


def test_los_documentos_de_brecha_dicen_de_cuando_son():
    """Un documento que describe una AUSENCIA y no dice de cuándo es, a la vuelta de unas semanas
    afirma algo falso sin que nadie haya cambiado una letra. `analisis.md` enumera lo que faltaba el
    2026-12-01 y casi todo se construyó después; leído de corrido, miente sobre el presente."""
    cabeza = (RAIZ / "analisis.md").read_text(encoding="utf-8")[:1600].lower()
    assert "brecha" in cabeza, "analisis.md no se declara como análisis de brecha arriba de todo"
    assert "no el estado del sistema" in cabeza, "no advierte que no describe el presente"
    assert _ficha().name.lower() in cabeza, "no apunta a dónde está el estado actual"


def test_la_carpeta_de_revisiones_se_explica():
    """Son fotos de un momento —auditorías, pentests, comparaciones— y varias enumeran defectos ya
    corregidos. Sin un README que lo diga, se leen como el estado de hoy."""
    guia = RAIZ / "docs/revisiones/README.md"
    assert guia.is_file(), "docs/revisiones/ no tiene README que explique qué son esos documentos"
    t = guia.read_text(encoding="utf-8").lower()
    assert "no el estado del sistema" in t
    assert _ficha().name.lower() in t, "no apunta a la ficha vigente"


# ── el resumen de gobierno del README no puede desincronizarse del sistema ──────────────────────

def _gobierno() -> str:
    """La sección «Gobierno del agente» del README, que es lo que de verdad lee quien audita el
    repositorio: la ficha no entra en su presupuesto de lectura y se trunca."""
    t = (RAIZ / "README.md").read_text(encoding="utf-8")
    i = t.find("## Gobierno del agente")
    assert i >= 0, "el README perdió la sección «Gobierno del agente»"
    j = t.find("\n## ", i + 10)
    return t[i:j if j > 0 else len(t)]


def test_el_buzon_de_derivacion_del_README_es_el_que_usa_el_agente():
    """**Derivado, no copiado.** El README dice a qué buzón escribir para hablar con una persona, y
    el agente ofrece el que sale de `src/config/contacto.py`. Si alguien cambia el correo y no toca
    el README, el repositorio manda a la gente a una dirección que nadie atiende — y el defecto no
    lo ve nadie, porque las dos frases siguen siendo gramaticalmente correctas."""
    from src.config.contacto import CORREO_DERIVACION  # noqa: PLC0415

    assert CORREO_DERIVACION in _gobierno(), (
        f"el README no nombra el buzón real ({CORREO_DERIVACION}): quien busque hablar con una "
        "persona va a escribir a otro lado")


def test_el_numero_de_consultas_de_referencia_del_README_es_el_real():
    """La misma forma: una cifra afirmada al lado de la cosa que la produce. El conjunto crece —pasó
    de 12 a 18 el 2026-12-18— y un número viejo en el README es una afirmación falsa que no falla."""
    from src.evaluacion.golden import CASOS  # noqa: PLC0415

    assert f"**{len(CASOS)} consultas de referencia**" in _gobierno(), (
        f"el README no dice las {len(CASOS)} consultas que tiene el conjunto hoy")


def test_el_resumen_de_gobierno_contesta_las_dos_que_faltaban():
    """Las dos que la auditoría `AUD-03EBBB9CB6` marcó y que la tabla no cubría: declarar que se
    habla con una IA, y cómo llegar a una persona. Se exige el HECHO —que la sección lo diga— no
    una redacción concreta."""
    g = _gobierno().lower()
    # Sin mayúsculas: el 2026-12-18 el saludo pasó a «Inteligencia Artificial (IA)» —una mejora— y
    # esta prueba se rompió por la capitalización. Una prueba que falla cuando el texto mejora mide
    # la redacción, no el hecho.
    assert "inteligencia artificial" in g and "no una persona" in g, (
        "el resumen no dice que el sistema declara ser una IA ante quien pregunta")
    assert "hablar con una persona" in g or "hablar con alguien" in g, (
        "el resumen no dice cómo se llega a una persona")


# ── las cifras que la ficha afirma EN PROSA, contra el código ───────────────────────────────────
# El verificador de cifras del manual central sólo mira las que declaran su comando al lado (el
# Anexo D), y su lista blanca de programas es `git grep wc cut cat head echo printf`: sin Python no
# puede contar lo que hay que EJECUTAR para contar. Por eso las cifras del catálogo y de las tablas
# viven en prosa — y por eso envejecen sin que nada avise.
#
# Medido el 2026-12-22, en una revisión documental: la ficha decía «Once tablas no se purgan» y el
# código declaraba doce, y decía «doce preguntas» de referencia cuando son diecinueve. Las dos
# pasaron el verificador en verde, porque no las mira. Esto las ata al hecho.

def _cifra_en_prosa(texto: str, patron: str) -> int:
    """La cifra que la ficha afirma, leída de su propio texto. Falla si la frase ya no está: una
    prueba que no encuentra qué comparar no puede dar verde."""
    import re  # noqa: PLC0415

    m = re.search(patron, texto, re.IGNORECASE)
    assert m, f"la ficha ya no dice «{patron}»: si la frase cambió, esta prueba hay que actualizarla"
    crudo = m.group(1).replace(".", "").strip()
    palabras = {"una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
                "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13,
                "catorce": 14, "quince": 15, "dieciséis": 16, "diecisiete": 17}
    return int(crudo) if crudo.isdigit() else palabras[crudo.lower()]


def test_las_cifras_del_catalogo_coinciden_con_el_catalogo():
    """76 recetas, 103 ingredientes, 7 categorías, 82 sinónimos y 15 composiciones: contra el
    catálogo, no contra otro documento."""
    from src.agente_cocinachilena import bd_recetas  # noqa: PLC0415

    texto = _ficha().read_text(encoding="utf-8")
    esperado = {
        r"(\d+) recetas en \d+ categor": len(bd_recetas.RECETAS),
        r"recetas en (\d+) categor": len(set(bd_recetas.CATEGORIA_RECETA.values())),
        r"(\d+) ingredientes · ": len(bd_recetas.CATALOGO),
        r"(\d+) sin[óo]nimos": len(bd_recetas.SINONIMOS),
        r"(\d+) relaciones de composici": len(bd_recetas.COMPONENTES),
    }
    for patron, real in esperado.items():
        assert _cifra_en_prosa(texto, patron) == real, (
            f"la ficha afirma {_cifra_en_prosa(texto, patron)} y el catálogo tiene {real} "
            f"(patrón: {patron})")


def test_la_cifra_de_tablas_sin_purga_coincide_con_la_politica():
    """**El hallazgo que motivó esta prueba.** La ficha decía «Once tablas no se purgan» y
    `SIN_PLAZO` declaraba doce: se agregó una tabla y la cifra quedó atrás."""
    from src.memoria import retencion  # noqa: PLC0415

    texto = _ficha().read_text(encoding="utf-8")
    afirmado = _cifra_en_prosa(texto, r"(\w+) tablas no se purgan por antig")
    assert afirmado == len(retencion.SIN_PLAZO), (
        f"la ficha afirma {afirmado} tablas sin purga y la política declara {len(retencion.SIN_PLAZO)}")


def test_la_cifra_del_conjunto_de_referencia_coincide_con_el_codigo():
    """La otra del mismo día: decía «doce preguntas» y son diecinueve."""
    from src.evaluacion import golden  # noqa: PLC0415

    texto = _ficha().read_text(encoding="utf-8")
    afirmado = _cifra_en_prosa(texto, r"Son \*\*(\d+) preguntas\*\*")
    assert afirmado == len(golden.CASOS), (
        f"la ficha afirma {afirmado} consultas de referencia y hay {len(golden.CASOS)}")


def test_la_version_de_la_cabecera_es_la_del_titulo():
    """**El hallazgo más visible, y el más fácil de dejar atrás.** La tabla de resumen decía
    «0.2.4 · 17 de diciembre» con el título en v0.2.7: tres versiones sin actualizar, en lo primero
    que lee quien evalúa el sistema desde fuera."""
    import re  # noqa: PLC0415

    ficha = _ficha()
    texto = ficha.read_text(encoding="utf-8")
    del_nombre = re.search(r"_v(\d+\.\d+\.\d+)\.md$", ficha.name).group(1)
    del_titulo = re.search(r"^# Agente «[^»]+» v(\d+\.\d+\.\d+)", texto, re.MULTILINE)
    de_la_tabla = re.search(r"\|\s*\*\*Versión y fecha\*\*\s*\|\s*(\d+\.\d+\.\d+)", texto)
    assert del_titulo and de_la_tabla, "falta la versión en el título o en la tabla de resumen"
    assert del_nombre == del_titulo.group(1) == de_la_tabla.group(1), (
        f"la versión no coincide: archivo {del_nombre}, título {del_titulo.group(1)}, "
        f"tabla de resumen {de_la_tabla.group(1)}")


def test_el_diagrama_del_flujo_y_la_tabla_dicen_lo_mismo():
    """**El diagrama y la tabla son dos fuentes para un dato, y dos fuentes terminan diciendo dos
    cosas.** Al agregar el diagrama (2026-12-22) la tabla tenía las filas desordenadas y con otras
    letras: decía `8c` para las restricciones donde el dibujo dice `8f`, y `2d` para la aritmética,
    que en el código corre dentro del guardia de ENTRADA (paso 4), no del límite de ritmo.

    Esta prueba exige que cada paso que la tabla numera aparezca en el diagrama, y que la tabla esté
    en orden. No compara el texto —el dibujo dice más que la tabla, y debe poder decir más—: compara
    las etiquetas, que son el contrato entre los dos."""
    import re  # noqa: PLC0415

    texto = _ficha().read_text(encoding="utf-8")
    i = texto.index("| Paso | Componente | Qué hace |")
    j = texto.index("\n### ", i)
    pasos = [m.group(1) for m in re.finditer(r"^\|\s*(\d+[a-z]?)\s*\|", texto[i:j], re.MULTILINE)]
    assert pasos, "no se encontraron los pasos de la tabla del flujo"

    k = texto.index("       una consulta")
    diagrama = texto[k:texto.index("```", k)]
    for paso in pasos:
        n, letra = re.match(r"(\d+)([a-z]?)", paso).groups()
        if letra:
            # Sin anclar al inicio de línea: el cuadro del guardia de salida lista sus nueve
            # controles en DOS columnas, así que `f · ` no empieza ninguna línea. Anclarlo habría
            # prohibido un diagrama de dos columnas, que es lo que lo hace legible.
            assert re.search(rf"\b{letra} · ", diagrama), (
                f"la tabla numera el paso {paso} y el diagrama no tiene «{letra} · »")
        else:
            assert f"[{n}]" in diagrama, f"la tabla numera el paso {paso} y el diagrama no tiene [{n}]"

    def clave(p):
        m = re.match(r"(\d+)([a-z]?)", p)
        return (int(m.group(1)), m.group(2) or "")

    assert pasos == sorted(pasos, key=clave), (
        f"la tabla del flujo está desordenada: {pasos}. Se lee en secuencia, así que el orden es "
        f"parte de lo que afirma")


def test_el_recuento_de_controles_del_encabezado_es_el_del_diagrama():
    """El encabezado dice cuántos controles se intercalan. Es una cifra en prosa — de las que el
    verificador no mira — así que se ata acá."""
    import re  # noqa: PLC0415

    texto = _ficha().read_text(encoding="utf-8")
    m = re.search(r"### 3\.2 Los nueve pasos de una consulta, y los (\w+) controles", texto)
    assert m, "cambió el encabezado de la §3.2: si el recuento se movió, esta prueba hay que ajustarla"
    palabras = {"nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14,
                "quince": 15, "dieciséis": 16, "diecisiete": 17, "dieciocho": 18}
    afirmado = palabras[m.group(1).lower()]
    k = texto.index("       una consulta")
    diagrama = texto[k:texto.index("```", k)]
    reales = len(re.findall(r"\b[a-i] · ", diagrama))
    assert afirmado == reales, (
        f"el encabezado afirma {afirmado} controles intercalados y el diagrama dibuja {reales}")
