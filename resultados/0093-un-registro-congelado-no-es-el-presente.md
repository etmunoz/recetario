> **Archivo:** `resultados/0093-un-registro-congelado-no-es-el-presente.md`
> **Objetivo:** Los tres hallazgos cerrados, y por qué no se tocó ningún archivo congelado
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 1600 · **Última modificación:** 20261222 1600

# 0093 · Un registro congelado no es el presente

## 1 · `DOC-G10` — la trampa era nuestra, otra vez

El juez citó como evidencia **`[PENDIENTE] DOC-G10 Golden set contra el modelo real`**. Ese texto
sale de `evidencias/0060-ficha-v020/cumplimiento_ejecutado.txt`, **congelado el 2026-12-02**, y entró
en el puesto 8 del presupuesto de lectura. El golden set existe desde entonces, corre contra el
modelo real y **bloquea la publicación**. El auditor no se equivocó: leyó lo que la carpeta le puso
delante **sin decirle de cuándo era**.

Es exactamente la lección que el README ya documentaba —*«leyó `analisis.md` y `docs/revisiones/`,
que enumeran lo que falta, y los tomó por el estado actual»*—, repitiéndose con otra carpeta.

Tres cosas:

- **`evidencias/README.md` lo dice ahora, arriba de todo y en un bloque de aviso**: lo que hay en esa
  carpeta es un **registro congelado de un momento** y **no describe el estado presente**. Un archivo
  puede decir `[PENDIENTE]` de algo resuelto semanas después, y eso no es un error del archivo. Se
  nombra dónde está el estado de hoy. Es el lugar correcto para decirlo: el README de la carpeta **no
  es un documento congelado**.
- **La ficha nombra el *golden set* como tal**, con su cifra real —**19** consultas, y la ficha decía
  «doce»— y con el archivo que las contiene. Esa cifra estaba mal y el verificador no la cazaba
  porque no declaraba su comando al lado.
- **Se declara la frecuencia de re-auditoría**, que era la palabra que faltaba: en cada cambio de
  prompt, reglas, herramientas o modelo, y además periódicamente aunque no haya cambios, porque el
  modelo del proveedor se actualiza sin avisarnos.

## 2 · `DOC-G15` — faltaba la re-certificación, y una afirmación había dejado de ser cierta

El juez fue preciso: *«Falta definir la re-certificación o versión registrada tras un cambio»*. Se
agregó, y dice lo que no estaba: **un cambio publicado NO queda certificado** hasta que la ficha suba
de versión, el conjunto de referencia se vuelva a correr contra el modelo real y la auditoría externa
lo evalúe de nuevo. Hasta entonces está **publicado pero no re-certificado**, y la diferencia se
declara en vez de darse por salvada.

Y al revisar esa sección apareció algo que **hay que corregir pase lo que pase con la auditoría**: la
ficha afirmaba *«No hay integración continua»*. Dejó de ser cierto el 2026-12-21. Ahora dice lo que
es: la rama principal está protegida en el servidor, no se fusiona con los controles en rojo
**tampoco con privilegios de administrador**, y las comprobaciones corren en una máquina limpia.

## 3 · `CAT-MB2-T2` — el emplatado estaba declarado y se omitía en silencio

El emplatado está fuera de alcance **desde la v0.1.0 de la ficha**. El hallazgo igual era correcto, y
en algo que el documento no arreglaba: **el agente lo omitía en silencio**. Un límite escrito en la
ficha no le sirve a quien recibe el menú por el chat y no sabe que la presentación no venía.

No se agregó emplatado —no hay dato y inventarlo sería peor—: **al entregar un menú, la respuesta
declara que la presentación no va incluida**. Y sólo entonces: un aviso pegado a toda respuesta es
ruido y se aprende a saltearlo. Hay prueba en las dos direcciones, incluida la de que no se repite si
el agente ya lo mencionó.

## 4 · La pregunta del PM: ¿hay que editar los archivos congelados?

**No, y hay evidencia.** Se agregó `--carpetas` al arnés para simular los tres escenarios con que se
puede pedir una auditoría, y un chequeo nuevo que detecta **verdes falsos**: un control que parece
cubierto porque su mejor pasaje candidato sale de una carpeta congelada.

| Escenario | Cobertura | **Verdes falsos** | Archivos leídos |
|---|---|---|---|
| **A** · todo el repositorio, nada nombrado | 33 de 33 | **16** | 39 de 633 |
| **B** · nombrando el documento de diseño | 33 de 33 | **0** | 9 de 633 |
| **C** · diseño + carpetas vivas (`work,docs,src`) | 33 de 33 | **0** | 6 de 124 |

**Basta con nombrar la ficha.** Al entrar primera y entera, los registros congelados dejan de ser el
mejor pasaje candidato de cualquier control, y el problema desaparece **sin tocar el registro
histórico**.

### El hallazgo que esto destapó, y que importa más que los tres

El 33 de 33 del escenario A **era un verde falso**: 16 de esos controles estaban «cubiertos» por
`evidencias/0092-…/con_ficha_nombrada.txt`, que es **la salida de este mismo arnés**. El arnés se
estaba midiendo a sí mismo. Sin el chequeo nuevo, esta bitácora habría informado cobertura completa
en los tres escenarios y habría sido verdad en la letra y falsa en el fondo.

> *Cero hallazgos puede ser un resultado honesto o un chequeo que no miró nada, y se ven idénticos.*
> Esta vez el riesgo era el simétrico: cobertura completa lograda mirando el espejo.

## Verificación

- Suite: **749 pruebas en verde** (antes 739).
- Mutación: al desconectar el guardia del emplatado falla
  `test_al_entregar_un_menu_se_declara_que_no_va_el_emplatado`.
- Una prueba propia se **re-ató al hecho**: `test_lo_que_cumple_la_restriccion_pasa_intacto` comparaba
  la cadena completa y se rompió al agregar el aviso del emplatado —que es correcto—. Comparar la
  cadena entera la ataba a *todo* el pipeline en vez de al control que le toca.
