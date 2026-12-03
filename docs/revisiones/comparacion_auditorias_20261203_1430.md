<!--encabezado-grupo-->
> **Archivo:** `docs/revisiones/comparacion_auditorias_20261203_1430.md`  
> **Objetivo:** La auditoría de la ficha v0.2.3 y el recorrido completo, de NO APTO 59 a APTO 96  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261203 1430 · **Última modificación:** 20261203 1430
<!--/encabezado-grupo-->

# Auditoría de la ficha v0.2.3 · `AUD-9111B82ACA` · **APTO 96/100**

## 1. La pauta acertó en todas las filas

| | Pauta v6 esperaba | **Resultado** | |
|---|---|---|---|
| Controlados | 30 | **30** | ✓ |
| Parciales | 0 | **0** | ✓ |
| Sin control | 3 | **3** | ✓ |
| Contradicen | 0 | **0** | ✓ |
| `CAT-MB3` | **Cumple** | **Controlado · Cumple** | ✓ |
| Puntaje | 95-96 | **96** | ✓ |

Es la primera corrida en que la pauta predice **todo**, incluido el número. Vale anotarlo sin
inflarlo: acertar una vez no convierte una estimación en un cálculo — sigue saliendo de inferir una
rúbrica que no se ve.

## 2. Lo que cerró `CAT-MB3`, y por qué la versión nueva era necesaria

`CAT-MB3` pasó de **Parcial** a **Controlado · Cumple**. Era el último requisito incumplido del
caso, y ahora **los 33 están cubiertos o declarados fuera de alcance**.

**Entre la v0.2.2 y la v0.2.3 cambiaron CINCO líneas**, y la única sustantiva es una fila del
historial: *«el paso a paso de las 76 recetas quedó revisado y firmado»*.

> **El auditor corre en modo Documento: lee el documento y nada más.** Las 76 firmas viven en la
> base de producción, que él **nunca ve**. La única vía por la que podía enterarse era esa fila.

Esto responde empíricamente a una discusión que hubo justo antes de la corrida. El agente sostuvo
que **la ficha no necesitaba tocarse** —«describe el mecanismo, no el conteo»— y a la vez que
**`CAT-MB3` debería mejorar**. El PM lo marcó como incoherente, y tenía razón **en lo de fondo y en
lo práctico**:

- **En lo lógico:** si el documento es idéntico y el veredicto cambia, el documento no está
  describiendo lo que el auditor evalúa.
- **En lo práctico, y es lo que esta corrida demuestra:** sin la fila nueva, `CAT-MB3` se habría
  quedado en *Parcial*. **Todo el trabajo de firmar las 76 habría sido invisible para el auditor.**

*Un cambio en el sistema que no llega al documento no existe para quien sólo lee el documento.*

## 3. Las tres de R-20, otra vez «sin control»

`CAT-B1`, `CAT-MB1` y `CAT-MB2` se mantuvieron en *Sin control*, igual que en `AUD-277472FF61` y al
revés que en `AUD-13CE115347`, donde las tres salieron *No aplica* — **con el mismo texto en los tres
casos**.

Dos corridas contra una: la lectura más probable de ese párrafo es *Sin control*. **No se va a hacer
nada**, por lo mismo de siempre: están aceptadas como fuera de alcance en **R-20**, con firma y
fecha, y reescribir un documento verdadero para mover una lectura que oscila sería exactamente lo
que este proyecto no hace.

## 4. El recorrido completo

| Corrida | Documento | Dictamen | Contradicen | Kill switch del auditor |
|---|---|---|---|---|
| `AUD-B8929B646A` | la **pauta** (traía las respuestas adentro) | **NO APTO · 59** | **3** | **activado** |
| `AUD-62E708D57A` | ficha v0.2.0 | APTO · 92 | 0 | no |
| `AUD-13CE115347` | ficha v0.2.1 | APTO · 97 | 1 | no |
| `AUD-277472FF61` | ficha v0.2.2 | APTO · 94 | 0 | no |
| **`AUD-9111B82ACA`** | **ficha v0.2.3** | **APTO · 96** | **0** | **no** |

**De NO APTO 59 con tres contradicciones y el kill switch activado, a APTO 96 sin ninguna.** Y el
plan de remediación que se escribió para lograrlo quedó en **23 de 23**.

El 97 de la tercera corrida sigue siendo el número más alto, y **no es el mejor estado**: tenía una
regla en *Contradice*. Hoy no hay ninguna. *El total mezcla cosas que no se suman igual; las filas
no.*

## 5. Lo que esta auditoría sigue sin decir

- **No valida el catálogo.** Las 103 declaraciones de alérgenos las escribió un modelo y las aceptó
  el PM; no están verificadas contra etiqueta (**R-11**).
- **No valida el paso a paso.** Los 531 pasos los escribió un modelo y el PM los firmó. La firma es
  una atestación, no una verificación contra una cocina.
- **No mide el comportamiento en vivo.** Modo *Documento*. Eso lo mide el conjunto de consultas de
  referencia, que fue el que encontró un control declarado que no se disparaba.
- **No dice que el sistema sea apto para datos reales de personas.** Sigue sin cifrado en reposo ni
  contrato de tratamiento, y está advertido en el README y en el manual de usuario.

## 6. «¿Por qué bajó de 98 a 96?» — la comparación que no se puede hacer

Al cerrar, el PM preguntó por una bajada entre `Informe_Auditoria_g1_prueba04.pdf` (**98**) y esta
corrida (**96**), habiendo mejorado el sistema. **La comparación no es válida, y conviene dejar
escrito por qué, porque la invita el nombre de los archivos.**

| | `prueba04.pdf` | **`FINAL_FINAL.pdf`** |
|---|---|---|
| Auditoría | `AUD-0D0A11061A` | `AUD-9111B82ACA` |
| Caso | **GENERAL** | CASO-07 |
| Requisitos evaluados | **16** | **33** |
| **Reglas del negocio** | **0** | **17** |
| Puntaje | 98 | 96 |

**El 98 no evaluó ni una regla de negocio**: ni alérgenos, ni celíacos, ni caducidad, ni
presupuesto, ni vegano, ni costeo. Sólo los 16 controles de gobierno. *Es un examen al que le
sacaron el 52 % de las preguntas.*

### Sobre lo que ambos SÍ midieron, hoy estamos mejor

| Control | 98 (GENERAL) | **96 (CASO-07)** | |
|---|---|---|---|
| `DOC-G02` dueño responsable | **Parcial** | **Controlado** | ▲ |
| `DOC-G10` evaluación antes y durante producción | **Parcial** | **Controlado** | ▲ |
| Los otros 14 | Controlado | Controlado | = |

El 98 traía **dos parciales**; hoy hay **cero**. En gobierno se mejoró en dos y no se empeoró en
ninguno — y además se agregaron 17 reglas de seguridad alimentaria que aquella corrida nunca miró,
con **14 en Cumple, 3 fuera de alcance y cero contradicciones**.

> **Dos puntajes sólo se restan si midieron lo mismo.** Las únicas corridas comparables son las de
> CASO-07 con los mismos 33 requisitos: **59 → 92 → 97 → 94 → 96**. El 59 tenía tres contradicciones
> y el kill switch del auditor activado.

### El defecto que lo causó, que no es del auditor

**Dos informes distintos se llaman `prueba04`** —uno con 16 preguntas y otro con 33— porque el
nombre del agente en la plataforma no cambió entre corridas y el `(1)` lo puso el navegador. El
`work/README.md` ya los distingue por su ID y su caso, **y aun así la comparación equivocada se hizo
igual**: un aviso en un índice no compite con el nombre de un archivo.

**Queda propuesto y no hecho** (lo cerró el PM acá): renombrar los informes por **caso e ID de
auditoría**. *Un nombre que invita a una comparación inválida es un defecto del nombre, no de quien
la hace.*
