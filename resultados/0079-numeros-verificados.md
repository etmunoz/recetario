> **Archivo:** `resultados/0079-numeros-verificados.md`
> **Objetivo:** Resultado de verificar los números de ayuda contra la fuente oficial
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1430 · **Última modificación:** 20261218 1430

# 0079 · Los números, contra la fuente · resultado

## Lo que confirmaron las fuentes

| Fuente | Qué confirma |
|---|---|
| **`minsal.cl`** | *«Línea de atención **\*4141** no estás solo, no estás sola · **LÍNEA PREVENCIÓN DEL SUICIDIO**»* — el asterisco, el nombre y el propósito |
| **`ventanillaunicasocial.gob.cl`** · Subsecretaría de Salud Pública, 28/09/2026 | **600 360 7777**, gratuito, **24 horas, todos los días del año**, atendido por médicos, enfermeras y matronas del MINSAL |
| **`saludresponde.minsal.cl`** | Entre las **seis opciones de atención** del 600 hay **orientación psicológica** |

**Los números estaban todos bien.** Las etiquetas no.

## Las cuatro correcciones, y las cuatro eran mías

**1 · `*4141` no es Salud Responde.** Yo había escrito *«línea de prevención del suicidio, Salud
Responde»*, mezclando dos servicios distintos en uno. Es una línea propia: **«No estás solo, no
estás sola»**.

**2 · `*4141` se marca desde un celular**, y eso faltaba. Quien llame desde un fijo no llega — y es
exactamente el momento en que nadie se pone a averiguar por qué no entró la llamada.

**3 · El 600 no es «orientación en salud mental»**, es orientación en salud con equipo clínico, y la
psicológica es **una de sus seis opciones**. Ahora el mensaje dice que la pida: quien llama
angustiado y cae en un menú general **cuelga**, y quitarle esa fricción es media ayuda.

**4 · Y una que me inventé en el acto.** Al corregir lo anterior escribí que el 600 atiende *«también
desde teléfono fijo»*, por simetría con el `*4141`. **Ninguna fuente dice eso.** Era una inferencia
razonable y aun así inventada — el error exacto que esta verificación existía para no cometer, dos
párrafos después de corregir el mismo error. Quedó escrito al lado del código, porque el valor de
esa anécdota es recordar que la inferencia se disfraza de dato con una facilidad incómoda.

## Lo que queda puesto

```
*4141          «No estás solo, no estás sola»: línea de prevención del suicidio,
               gratuita y confidencial, 24 horas. Se marca desde un celular.
600 360 7777   Fono Salud Responde del Ministerio de Salud: gratuito, 24 horas,
               todos los días. Pide la opción de orientación psicológica.
131            SAMU, si hay riesgo inmediato para tu vida.
```

Con las tres fuentes y su fecha citadas en el propio archivo, y la instrucción de volver a
comprobarlas —y actualizar esa fecha— antes de cualquier despliegue que lo toque.

## La prueba

`test_los_numeros_de_ayuda_siguen_siendo_los_verificados` **no prueba que los números sean
correctos** —eso lo decide la fuente, no una aserción— sino que **nadie los cambie sin querer**. Un
número de ayuda que se rompe en una refactorización **no falla en ninguna parte**: simplemente manda
a alguien a una línea muerta.

## Verificación

| Qué | Resultado |
|---|---|
| Suite | **602 pruebas en verde**, 10 omitidas |
| Fuentes citadas en el código | 3, con su fecha |
