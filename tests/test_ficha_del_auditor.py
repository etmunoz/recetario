# --8<-- encabezado-grupo
# Archivo: tests/test_ficha_del_auditor.py
# Objetivo: Que la ficha que se le entrega al auditor cumpla el template del profesor.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261202 2240
# Última modificación: 20261202 2240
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
