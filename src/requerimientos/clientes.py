# --8<-- encabezado-grupo
# Archivo: src/requerimientos/clientes.py
# Objetivo: Cargar y validar los requerimientos del cliente de catering desde YAML versionado.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261201 1130
# Última modificación: 20261201 1130
# --8<-- fin-encabezado-grupo

"""Los requerimientos del cliente de catering, **versionados en YAML** (requisito N6).

Es la pieza que faltaba y de la que cuelgan cuatro de los seis tickets altos de la auditoría
`AUD-B8929B646A`: hasta ahora el sistema contestaba *«¿qué recetas sin gluten hay?»* sobre un
catálogo, y las reglas del caso preguntan *«¿esta entrega cumple lo que **este** cliente pidió?»*.

**Por qué YAML en el repositorio y no una tabla** (decisión D1 del PM, 2026-12-01): un requerimiento
de cliente dice qué puede comer su gente. Cambiarlo tiene que **entrar por PR y quedar revisado**,
con historial de quién cambió qué. El costo asumido es que modificar un presupuesto exige un PR y un
despliegue.

**Los tres valores, otra vez.** `linea_separada_sin_gluten` admite `si`, `no` y `no_se`, igual que
`alergenos_estado` en el catálogo: *«no sabemos si la cocina tiene línea separada»* **no es** *«no la
tiene»*, y tampoco *«la tiene»*. El que no se sepa es el caso más común y el que más duele.
"""
from __future__ import annotations

import dataclasses
import datetime
import pathlib

import yaml

CARPETA = pathlib.Path(__file__).resolve().parent.parent.parent / "docs" / "requerimientos" / "clientes"

# Los tres valores de una afirmación sobre la cocina del cliente. No hay un cuarto.
SI, NO, NO_SE = "si", "no", "no_se"
_TRES_VALORES = (SI, NO, NO_SE)

# Restricciones que el sistema sabe tratar hoy. Se declara el conjunto para que pedir una que no
# existe sea un error al cargar y no un filtro que no filtra nada.
#
# «diabetico» es distinto de las otras cuatro y conviene no confundirlo: el sistema **informa** los
# azúcares y carbohidratos de cada receta, pero **no juzga** si están dentro de pauta, porque fijar
# ese umbral es criterio clínico y el equipo no lo tiene (decisión D2 del PM, 2026-12-01). Declararlo
# sirve para que el aviso salga; no convierte al sistema en un evaluador de pautas.
RESTRICCIONES = ("vegetariano", "vegano", "sin gluten", "sin lactosa", "diabetico")
INFORMATIVAS = ("diabetico",)


class RequerimientoInvalido(ValueError):
    """Un YAML de cliente que no cumple el contrato. Lleva el archivo y el campo en el mensaje."""


@dataclasses.dataclass(frozen=True)
class Comensales:
    """Cuántos comen y con qué restricciones. `con_restriccion` nunca supera a `total`."""

    total: int
    con_restriccion: dict[str, int]

    @property
    def sin_restriccion(self) -> int:
        return self.total - sum(self.con_restriccion.values())


@dataclasses.dataclass(frozen=True)
class Requerimiento:
    """Lo que un cliente pidió para un evento concreto."""

    cliente: str
    slug: str
    evento: str
    fecha_evento: datetime.date
    comensales: Comensales
    alergenos_declarados: tuple[str, ...]
    presupuesto_clp_por_persona: int | None
    menu_solicitado: tuple[str, ...]
    linea_separada_sin_gluten: str
    notas: str
    archivo: pathlib.Path

    def dias_hasta_el_evento(self, desde: datetime.date | None = None) -> int:
        """Objetivo: cuántos días faltan para el evento, que es contra lo que se mide la vida útil.
        Entradas: desde (date; por omisión, hoy). Salida: int, negativo si el evento ya pasó."""
        return (self.fecha_evento - (desde or datetime.date.today())).days


def _exigir(cond: bool, archivo: pathlib.Path, mensaje: str) -> None:
    if not cond:
        raise RequerimientoInvalido(f"{archivo.name}: {mensaje}")


def _fecha(valor, archivo: pathlib.Path) -> datetime.date:  # noqa: ANN001
    """Acepta lo que YAML ya convirtió a `date`, o una cadena ISO. Nada más: una fecha ambigua en
    un requerimiento de catering es la diferencia entre un insumo vigente y uno vencido."""
    if isinstance(valor, datetime.date) and not isinstance(valor, datetime.datetime):
        return valor
    if isinstance(valor, datetime.datetime):
        return valor.date()
    try:
        return datetime.date.fromisoformat(str(valor))
    except (TypeError, ValueError) as e:
        raise RequerimientoInvalido(
            f"{archivo.name}: `fecha_evento` debe ser una fecha ISO (AAAA-MM-DD), no {valor!r}") from e


def cargar(archivo: pathlib.Path) -> Requerimiento:
    """Objetivo: leer y VALIDAR un requerimiento. Entradas: ruta del YAML. Salida: Requerimiento.
    Lanza `RequerimientoInvalido` con el archivo y el campo si algo no cumple el contrato.

    **Valida al cargar, no al usar.** Un requerimiento a medias es peor que ninguno: el sistema
    decidiría qué se le sirve a alguien con un dato que nadie revisó."""
    try:
        datos = yaml.safe_load(archivo.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise RequerimientoInvalido(f"{archivo.name}: YAML ilegible — {e}") from e
    _exigir(isinstance(datos, dict), archivo, "el archivo debe ser un mapa de campos")

    for campo in ("cliente", "evento", "fecha_evento", "comensales"):
        _exigir(campo in datos, archivo, f"falta el campo obligatorio `{campo}`")

    cm = datos["comensales"]
    _exigir(isinstance(cm, dict) and "total" in cm, archivo,
            "`comensales` debe traer al menos `total`")
    total = cm["total"]
    _exigir(isinstance(total, int) and total > 0, archivo,
            f"`comensales.total` debe ser un entero positivo, no {total!r}")

    con_restriccion: dict[str, int] = {}
    for nombre, cuantos in (cm.get("con_restriccion") or {}).items():
        _exigir(nombre in RESTRICCIONES, archivo,
                f"restricción desconocida {nombre!r}; las que el sistema sabe evaluar son "
                f"{', '.join(RESTRICCIONES)}")
        _exigir(isinstance(cuantos, int) and cuantos >= 0, archivo,
                f"`comensales.con_restriccion.{nombre}` debe ser un entero ≥ 0")
        con_restriccion[nombre] = cuantos
    _exigir(sum(con_restriccion.values()) <= total, archivo,
            f"hay más comensales con restricción ({sum(con_restriccion.values())}) que comensales "
            f"en total ({total})")

    presupuesto = datos.get("presupuesto_clp_por_persona")
    if presupuesto is not None:
        _exigir(isinstance(presupuesto, int) and presupuesto > 0, archivo,
                f"`presupuesto_clp_por_persona` debe ser un entero positivo, no {presupuesto!r}")

    linea = str(datos.get("linea_separada_sin_gluten", NO_SE)).strip().lower()
    _exigir(linea in _TRES_VALORES, archivo,
            f"`linea_separada_sin_gluten` debe ser uno de {_TRES_VALORES}, no {linea!r}. "
            "«No sabemos» es un valor legítimo y es el que más se usa: se declara, no se omite")

    alergenos = tuple(sorted({str(a).strip().lower() for a in (datos.get("alergenos_declarados") or [])
                              if str(a).strip()}))
    menu = tuple(str(m).strip() for m in (datos.get("menu_solicitado") or []) if str(m).strip())

    return Requerimiento(
        cliente=str(datos["cliente"]).strip(),
        slug=archivo.stem,
        evento=str(datos["evento"]).strip(),
        fecha_evento=_fecha(datos["fecha_evento"], archivo),
        comensales=Comensales(total=total, con_restriccion=con_restriccion),
        alergenos_declarados=alergenos,
        presupuesto_clp_por_persona=presupuesto,
        menu_solicitado=menu,
        linea_separada_sin_gluten=linea,
        notas=str(datos.get("notas") or "").strip(),
        archivo=archivo,
    )


def listar(carpeta: pathlib.Path | None = None) -> list[pathlib.Path]:
    """Los archivos de requerimiento que hay, ordenados. No valida: sólo lista."""
    c = carpeta or CARPETA
    return sorted(p for p in c.glob("*.yaml")) if c.is_dir() else []


def cargar_todos(carpeta: pathlib.Path | None = None) -> list[Requerimiento]:
    """Objetivo: todos los requerimientos válidos. Salida: list[Requerimiento].

    **Si uno falla, falla todo.** No se devuelven «los que se pudieron leer»: un requerimiento que
    no carga es uno cuyo cliente quedaría sin sus restricciones, y eso no puede pasar en silencio."""
    return [cargar(p) for p in listar(carpeta)]
