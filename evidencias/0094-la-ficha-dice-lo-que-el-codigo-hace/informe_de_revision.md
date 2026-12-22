> **Archivo:** `docs/revisiones/revision_documental_20261222_1700.md`
> **Objetivo:** Revisión documental de la ficha del agente, el documento que el auditor externo lee primero y entero
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1700 · **Última modificación:** 20261222 1700

# Revisión documental · la ficha del agente

**Motivo.** Desde que el auditor externo permite **nombrar el documento de diseño**, la ficha pasó a
ser lo primero que lee y lo único que entra entero (62.203 de los 102.000 caracteres del
presupuesto). Antes competía con el README y casi nunca entraba. Eso cambia el riesgo: **cada
afirmación de la ficha ahora se evalúa**, y una afirmación vieja pesa más que un hueco.

**Esta revisión no editó ningún documento.** Tampoco corrió scripts del proyecto: sólo el
verificador de cifras del manual central y comprobaciones de lectura. El árbol quedó limpio.

## 1 · El conjunto revisado

| Documento | Tamaño | Estado |
|---|---|---|
| `work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md` | 62.203 caracteres | **5 hallazgos** |

**Fuera del conjunto, y por qué:** las fichas `v0.1.1` … `v0.2.3` son **registros congelados** de lo
que se entregó cada vez; actualizarlas borraría el dato.

## 2 · Lo mecánico, primero

```
verificar_cifras.py work/Prueba_C_Recetario_Cocina_Chilena_v0.2.7.md
  7 cifras en 1 documentos: 7 verificadas, 0 discrepan, 0 mal formadas, 0 no verificables.
```

**Y ese verde es el dato más importante de esta revisión, por lo que NO cubre.** Sólo mira las 7
cifras que **declaran su comando al lado**, todas en el Anexo D. La ficha afirma **decenas de cifras
en prosa** que ninguna herramienta toca — y **dos de los cinco hallazgos de abajo son exactamente
eso**. El verde mecánico no dice nada sobre ellas.

Enlaces: 1 enlace relativo, resuelve. (La ficha es casi autocontenida, que es lo correcto para un
documento que se lee desde fuera.)

## 3 · Hallazgos

### H1 · Una celda que se contradice a sí misma — tope de la interfaz programática

**Dónde:** §3, tabla del flujo, fila «Límite de ritmo» (L199).

> «La interfaz programática **no tiene tope por usuario** … pero **sí queda sujeta al techo global de
> 200** … La interfaz programática tiene su propio tope declarado —**60**—, porque la usa un programa
> y no una persona.»

Las dos frases están **en la misma celda** y dicen lo contrario. Contra el código
(`src/api/limites.py`): `MAX_POR_USUARIO_ESPECIAL = {USUARIO_API_EXTERNA: SIN_TOPE_PROPIO}`, con
`SIN_TOPE_PROPIO = None`. **La primera es cierta; la del 60 es un resto** de cuando sí tenía tope
propio, y sobrevivió a la edición.

**Qué verificar:** `tope_de("api-externa")` devuelve `None`.

### H2 · «Once tablas no se purgan» · el código declara doce

**Dónde:** §5, retención (L372).

`src/memoria/retencion.py::SIN_PLAZO` tiene **12** entradas: `config`, `destinatarios`, `estado`,
`ingrediente_componentes`, `ingrediente_sinonimos`, `ingredientes`, `pausas`, `perfiles`,
`receta_items`, `receta_pasos`, `recetas`, `usuarios`. Se agregó una tabla y la cifra quedó atrás.

**Es la misma forma que el verificador no ve**: la cifra no declara su comando al lado.

### H3 · La cabecera dice una versión de hace tres

**Dónde:** tabla de resumen, primeras 20 líneas — **lo primero que lee el auditor**.

> `| **Versión y fecha** | 0.2.4 · 17 de diciembre de 2026 |`

El título dice **v0.2.7** y el historial de la §8 llega al **22 de diciembre**. La fila no se
actualizó en las versiones 0.2.5, 0.2.6 ni 0.2.7. Es el mismo dato con dos valores, en el lugar de
mayor visibilidad del documento.

### H4 · La fila «Canales» omite la superficie por la que entra el auditor

**Dónde:** tabla de resumen (L17).

> `| **Canales** | Chat web con voz (recetario.etmk.cl) · envío por correo a pedido explícito |`

Falta la **interfaz programática** (`POST /v1/chat/completions` y sus alias), que la v0.2.4 agregó y
que la §3 documenta en detalle. **Es la puerta por la que el auditor externo consulta al agente**: un
resumen de canales que no la nombra describe un sistema anterior. La fila «Estado» sí menciona «tres
sitios publicados», así que la omisión es sólo de esta celda.

### H5 · Dos filas de tabla ilegibles en el entregable

**Dónde:** L199 (982 caracteres) y L643 (2.104 caracteres).

La ficha se entrega como **PDF**, y una celda de dos mil caracteres se comprime hasta no poder
leerse. La de L643 es la entrada de historial de la v0.2.7 **y la escribí en esta misma sesión**:
acumular tres remediaciones en una fila la volvió inservible como tabla.

**Nota:** H5 es de forma, no de verdad. Se informa porque el documento **es** un entregable, no sólo
un fuente.

## 4 · Lo que se verificó contra el código y está bien

Esta sección existe para que la próxima revisión no repita el trabajo.

| Afirmación de la ficha | Contra qué se verificó | Resultado |
|---|---|---|
| 76 recetas · 103 ingredientes · 7 categorías | `bd_recetas.RECETAS`, `CATALOGO`, `CATEGORIA_RECETA` | ok |
| 82 sinónimos · 15 relaciones de composición | `SINONIMOS`, `COMPONENTES` | ok |
| 30 días de vigencia de precios | `DIAS_PRECIO_VIGENTE` | ok |
| 20 por usuario · 200 global · 8 simultáneas · ventana de 60 s | `limites.py` | ok |
| Rechaza entradas de más de 4.000 caracteres | `MAX_CARACTERES` | ok |
| Recorta respuestas de más de 8.000 | `guardrails.LIMITE_SALIDA` | ok |
| 8 llamadas al modelo y 12 a herramientas por consulta | `MAX_LLAMADAS_AL_MODELO`, `MAX_LLAMADAS_A_HERRAMIENTAS` | ok |
| Retención 90 / 180 / 365 días | `retencion.PLAZOS` | ok |
| 10 comprobaciones bloqueantes | `.githooks/comprobaciones` | ok |
| 13 herramientas, 2 agentes | `@tool` en los dos paquetes | ok |
| 19 consultas de referencia | `evaluacion/golden.py::CASOS` | ok |
| «6 unidades para 4 porciones da 18 netas para 12» | aritmética del escalamiento | ok |

**Corregidas antes de esta revisión, en la misma sesión:** «doce preguntas» de referencia cuando son
**19**, y «**No hay integración continua**», que dejó de ser cierto el 2026-12-21.

## 5 · Las doce preguntas del rubro

| # | Pregunta | Respuesta |
|---|---|---|
| **8** | **¿Se verificó contra el código lo que afirma, o se copia una afirmación vieja?** | **hallazgo** — H1, H2, H3 y H4 son los cuatro casos. Es, otra vez, la pregunta que encontró todo |
| 1 | ¿Qué capacidades lo declaran como su documento, y están todas tratadas? | ok — propósito, herramientas, flujo, reglas, datos personales, control, prompt e historial |
| 2 | ¿Qué superficies de su ámbito faltan? | **hallazgo** — H4: la interfaz programática falta en el resumen de canales |
| 3 | ¿Hay contenido que describe algo que ya no existe? | **hallazgo** — H1 (el tope de 60) |
| 4 | ¿Declara audiencia y alcance en las primeras 20 líneas? | ok — dueño, comité, DPO, estado, modelo y catálogo, en una tabla |
| 5 | ¿Sus procedimientos son ejecutables? | **NO SÉ** — el Anexo C da comandos de verificación y **no se ejecutaron**: la skill prohíbe correr scripts del proyecto durante una revisión |
| 6 | ¿Explica el *porqué* de sus decisiones contraintuitivas? | ok, y es su mejor rasgo — «sin dato no es sin alérgenos», «informa y no juzga», «vida útil 0 es sin dato» llevan el motivo y el precedente |
| 7 | ¿Preserva las distinciones que el sistema hace? | ok — distingue controlado / informa y no juzga / fuera de alcance, que es justo lo que un resumen colapsaría |
| 9 | ¿Cómo se ve el entregable? | **hallazgo** — H5 |
| 10 | ¿Tablas demasiado anchas o filas que se comprimen? | **hallazgo** — H5, dos filas |
| 11 | ¿Encabezado canónico del proyecto? | ok |
| 12 | ¿Dónde faltaría una imagen? | En la §3: el flujo son hoy **doce pasos numerados en prosa** (guardias de entrada, ruteo, pausa, agente, cinco guardias de salida). Un diagrama ahorraría tres párrafos. *No es un hallazgo: es una propuesta* |

## 6 · Lo que esta revisión NO hizo

- **No verificó «4 cuentas» de login**: la suite es hermética y sin base de datos no hay a quién
  contar. Queda como `NO SÉ`.
- **No verificó las afirmaciones sobre procesos humanos** —el comité que aprueba, el acta para
  reactivar un agente pausado, la firma del paso a paso—: no hay código contra el cual contrastarlas.
  Son afirmaciones sobre la organización, y sólo el PM puede confirmarlas.
- **No ejecutó los comandos del Anexo C.**
- **No revisó los demás documentos vivos** (README, AGENTS, los nueve manuales): el alcance pedido
  era la ficha.

## 7 · Cierre

**1 documento: 1 revisado, 1 con hallazgos (5), 0 que no se pudieron revisar.**

Tres de los cinco hallazgos (H1, H2, H3) son **cifras o afirmaciones que el sistema ya no sostiene**,
y los tres comparten causa: **están en prosa y no declaran el comando que las produce**, así que el
verificador —que dio 7 de 7— no las mira. El Anexo D cubre siete cifras; la ficha afirma muchas más.

> La recomendación que sale de esto, y excede a la ficha: **mover a la tabla de cifras del Anexo D
> toda cifra que un comando pueda reproducir** — las tablas, los plazos, los topes. Lo que queda en
> prosa es lo que nadie va a volver a comprobar.
