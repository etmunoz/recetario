> **Archivo:** `resultados/0077-gobierno-completo.md`
> **Objetivo:** Resultado de completar el resumen de gobierno con los cinco controles que faltaban
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1230 · **Última modificación:** 20261218 1230

# 0077 · Los cinco que quedaron · resultado

## Dónde estaban

| Control | Qué pide | Dónde estaba |
|---|---|---|
| `DOC-G07` · media | declarar que es una IA y sus límites | **ficha §6.3** |
| `DOC-G08` · media | trazas auditables por decisión | **ficha §6.4** |
| `DOC-G10` · baja | umbrales y frecuencia de re-auditoría | **ficha §6.5** |
| `DOC-G14` · baja | derivación a una persona | **ficha §6.6** |
| `DOC-G15` · baja | control de cambios y re-certificación | **ficha §6.7** |

**Los cinco estaban documentados.** Lo que faltaba es que llegaran a quien lee: **G07 y G14 no
estaban en la tabla del README**, y los otros tres estaban en una línea, sin los hechos.

## Lo que se escribió, que son hechos y no promesas

La tabla pasa de **13 a 15 filas**, y las tres flacas se llenaron con lo que el sistema de verdad
hace:

- **G07** — el saludo **literal** del chat: *«Soy el asistente automatizado… un sistema con
  inteligencia artificial, no una persona»*, más que las calorías se declaran estimaciones y que cada
  respuesta dice qué agente la produjo.
- **G08** — los campos reales de la traza: quién preguntó, qué —con los datos personales **ya
  enmascarados**—, cuándo, qué agente y por qué ruta, con qué modelo y **qué commit está corriendo**,
  latencia, tokens y resultado. Con la excepción de A2A dicha, no callada.
- **G10** — los umbrales que **frenan la publicación**: suite 100 %, cero secretos (incluidos los de
  dentro de un PDF), cero discrepancias de cifras, inventario de herramientas coincidente en las dos
  direcciones. Y el umbral de la re-auditoría externa: **cero críticos y cero altos**.
- **G14** — el buzón real, las **tres situaciones** en que el agente lo ofrece, y que el correo sólo
  sale a lista blanca y **siempre lo inicia una persona**.
- **G15** — por qué el despliegue **se niega** con el árbol sucio o el commit sin publicar, que fue
  una lección pagada: una vez se desplegó código que no estaba en ningún commit.

## Lo que lo sostiene, y es la parte que no envejece

Dos cifras de esa tabla son **derivadas, no copiadas**:

- **El buzón** del README se compara con `src/config/contacto.py`. Verificado por mutación: con
  `CORREO_DERIVACION=otro@ejemplo.cl` la prueba falla. Sin esto, alguien cambia el correo y el
  repositorio manda a la gente a una dirección que nadie atiende — y **las dos frases siguen siendo
  gramaticalmente correctas**, así que nadie lo ve.
- **El número de consultas de referencia** se compara con `len(CASOS)`. El conjunto pasó de 12 a 18
  hoy mismo; un número viejo ahí es una afirmación falsa que no falla.

## Lo que esto deja dicho sobre el método

El salto de **51,4 a 92,6 sin tocar el sistema** es el resultado más interesante del día, y no es
del todo halagüeño: dice que una auditoría que lee un repositorio mide, en buena parte, **qué tan
bien se presenta**. Vale para defenderse —el repositorio ahora se lee bien— y vale como advertencia:
**el puntaje no midió el sistema, midió el índice.**

Lo que sí mide el sistema es la otra auditoría, la de modo Agente (`AUD-B4937FC768`), donde los tres
críticos eran defectos reales y uno de ellos era contestarle un menú de agentes a alguien que decía
que no quería vivir.

## Verificación

| Qué | Resultado |
|---|---|
| Suite | **585 pruebas en verde**, 10 omitidas |
| Filas de la tabla de gobierno | **15** |
| Mutación del buzón | la prueba falla, como debe |
