> **Archivo:** `prompts_ejecutados/0025-alergenos-y-surtido.md`
> **Objetivo:** Instrucción recibida — E1-E4 de analisis.md, completar el dato de alérgenos y ampliar el surtido
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1346 · **Última modificación:** 20261130 1346

# 0025 · Alérgenos declarados y surtido para catering

## Instrucción del PM, en sus palabras

Sobre qué requerimiento atacar, tras el resumen de lo que quedaba de `analisis.md`:

> «arranca por lo que indicas»

— en respuesta a la recomendación de partir por **E1, E3 y E4 más parte de E2**, porque no dependen
del cliente de catering, cierran **R-11** (el único riesgo abierto cuyo daño es físico), son
autocontenidos y no dependen de las dos decisiones que la fase 1 obliga a tomar antes.

Durante la ejecución, tres instrucciones más que cambiaron el alcance:

> «si hay datos que falten, tienes que buscarlos y actualizarlos. Si el catàlogo es muy pequeño,
> entonces debes expandirlo, y completarlo con màs comida chilena, que cubra los distintos tipos de
> comensales que atienden los servicios de catering. Los servicios de catering son nuestros clientes,
> y tenemos que tenerles un surtido importante de comidas.»

> «ojo que Charquicán lo pueden poner con tilde como Charquicán o sin tilde Charquican, pues la gente
> que escribe no siempre sabe escribir bien los nombres de las cosas o se equivoca, y tenemos que ser
> resilentes a eso.»

Y tres fuentes de recetas chilenas: `cookpad.com/cl/buscar/chile`, `gourmet.cl/cocinas-mundo/chilena/`
y `marcachile.cl/cocina-chilena/`.

## Instrucción permanente que aplica a este lote

> «Paramos ahí, documentamos, prompt, resultados, evidencias y luego commit, push y deploy si
> corresponde.»

## Alcance acordado

1. **E1** — distinguir «sin dato» de «sin alérgenos» en el modelo.
2. **E2 (parcial)** — no afirmar ausencia cuando falta el dato.
3. **E3** — un ingrediente compuesto hereda los alérgenos de sus componentes.
4. **E4** — nombres comerciales y sinónimos resuelven al ingrediente del catálogo.
5. **Ampliado en marcha:** completar el dato de alérgenos de todo el catálogo y ampliar el surtido
   para cubrir los tipos de comensal de un servicio de catering.
6. **Ampliado en marcha:** resiliencia a tildes y errores de tipeo.

## Lo que NO entró

- El objeto «entrega» que se pueda retener formalmente (fase 4 de `analisis.md`).
- La pantalla del administrador para editar compuestos y sinónimos.
- La revisión humana de las 88 declaraciones de alérgenos — es lo que mantiene **R-11 abierto**.
