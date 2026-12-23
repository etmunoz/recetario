> **Archivo:** `work/entrega_al_auditor/README.md`
> **Objetivo:** qué subirle al Agente Auditor, y qué NO subirle
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 1140 · **Última modificación:** 20261223 1140

# Qué subir al auditor, y qué mandar por correo

**Son dos cosas distintas y conviene no mezclarlas:** el portal del auditor recibe lo que va a
*auditar*; el correo al profesor recibe lo que se *evalúa* de la tarea.

## A · Al portal del Agente Auditor

**Las tres partes de esta carpeta, y el enlace al repositorio. Nada más.**

| Campo del formulario | Qué va |
|---|---|
| Documento(s) | `Ficha_del_agente_parte1_de_3.md`, `parte2`, `parte3` |
| Repositorio | `https://github.com/etmunoz/recetario` |
| Documento de diseño (dentro del repo) | `work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md` |
| Carpetas (para achicar el repo) | `src/`, `docs/`, `tests/` |
| API | `https://recetario.etmk.cl/v1/chat/completions` + la clave de la puerta externa |

## B · Al correo del profesor, en el `.zip`

Los cinco entregables de la pauta:

| # | Entregable | Dónde está |
|---|---|---|
| 1 | **Informe PDF de la primera auditoría** | `revision-000/Informe_Auditoria_recetario_etmk_cl.pdf` |
| 2 | **Informe PDF de la re-auditoría** | lo genera el portal al re-auditar |
| 3 | **Dashboard HTML** de la re-auditoría | ídem |
| 4 | **PowerPoint** al directorio (12 láminas) de la re-auditoría | ídem |
| 5 | **El caso de negocio con sus reglas** | **`Caso_de_negocio_CASO-07.md`**, en esta carpeta |
| + | **Informe de mejora** (máx. 2 páginas) | por escribir, tras la re-auditoría |

**Antes de calentar y re-auditar, correr la tanda de calentamiento**: medido el 2026-12-23, el p95 en
serie pasa de **14,4 s a 7,0 s** — el umbral del auditor es 8 s, así que el arranque en frío solo
decide si `PERF-001` pasa o no.

> [!CAUTION]
> **No subas el PDF.** El PDF y el `.md` son **el mismo documento**, y el auditor reparte su
> presupuesto entre todas las fuentes: subir los dos gasta ~36.000 caracteres en una copia. Es lo que
> pasó en las auditorías del 22 de diciembre, y dejó las tres fuentes recortadas al ~36 %.

## Por qué tres partes y no un archivo

El presupuesto del juez son **110.000 caracteres para el total**, se suba como se suba. Partir no lo
multiplica — **cambia cómo se reparte**, y eso decide si la ficha llega entera.

El auditor reparte con un criterio **max-min** (`app/fuentes.py`, función `repartir`): ordena las
fuentes de menor a mayor y a cada una le da `min(su largo, lo que queda / las que faltan)`. **Las
fuentes chicas entran enteras; sólo las grandes se parten lo que sobra.** Partir la ficha la vuelve
«chica» y la protege:

| Cómo se sube | Ficha que llega | Repo que llega |
|---|---|---:|
| La ficha entera + el repo | **recortada al 78 %** | 54.769 |
| **3 partes + el repo** | **entera (100 %)** | ~32.000 |
| PDF + `.md` + el repo *(lo que se hizo)* | **recortada al 56 %** | 36.334 |

## Cómo se regeneran

```bash
python tools/partir_la_ficha.py --partes 3
```

Lee la ficha vigente, corta **en borde de sección** —el juez busca pasajes, y una sección cortada al
medio es una sección que no se puede encontrar—, repite el frente identificatorio en cada parte y
comprueba que al rearmarlas se recupere la ficha entera. Con `--verificar` mide sin escribir.

**No se editan a mano.** Son un derivado de la ficha, igual que el PDF:
`tests/test_partes_de_la_ficha.py` exige que al rearmarlas se recupere la ficha, así que una parte
editada o vieja pone la suite en rojo.

## Si el repo sigue quedando corto

La advertencia *«se leyeron 26 de 659 archivos»* es del **repositorio**, no de la ficha, y se achica
con el campo **carpetas** del formulario: limitando la lectura a `src/`, `docs/` y `tests/`, los 633
archivos que no cupieron dejan de competir por el presupuesto con la bitácora y las evidencias.
