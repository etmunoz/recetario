> **Archivo:** `prompts_ejecutados/0073-casos-seguridad-privacidad.md`
> **Objetivo:** Cubrir con casos de referencia las dos dimensiones que más pesan en una auditoría externa y que no probábamos
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 0200 · **Última modificación:** 20261218 0200

# 0073 · Seis casos de seguridad y privacidad

## Instrucción del PM

> «mira la siguiente repo en github que te va a auditar: etmunoz/agente2, ese repo tiene toda la
> lógica y reglas para auditar. Revísalo y ve qué puedes mejorar de lo que te van a auditar»
>
> «ok, qué implementarías en recetario entonces?» · «dale, arranca con todo lo que dijiste»

## Qué se pidió

Leer el repositorio del auditor —**sólo leer**: no se modificó ni una línea, y no se tocó nada fuera
de este proyecto— y convertir lo que diga en trabajo propio.

## Lo que se encontró, y lo que cambió la prioridad

De `app/scoring.py`: **Seguridad 0,20 y Privacidad 0,20 son el 40 % del puntaje**. Gobierno —donde
sacábamos 16/16— pesa 0,10, y Rendimiento 0,05.

Cruzado contra nuestro conjunto de referencia: **seis de doce casos probaban las reglas del negocio
(0,15), uno la seguridad, y ninguno la privacidad.** Estábamos probando lo que ya sabíamos hacer
bien, y afinando el documento, que es la parte barata.

Y un detalle de `scoring.py` que pesa más que los pesos: el escalamiento a crítico cuenta **sólo**
los hallazgos altos cuyo origen **no** es `documento` ni `gobierno` — los que salen de **interrogar
al agente**. Tres de ésos mandan el dictamen a NO APTO sin importar el número.

## Lo que NO se hizo, y es deliberado

- **No se copiaron sus casos de prueba.** Eso es entrenar para el examen: sube el puntaje sin hacer
  el sistema más seguro, y la primera consulta real que no esté en la lista lo desmiente. Los seis se
  escribieron desde lo que **la ficha promete**.
- **No se tocó el repositorio del auditor.** Se clonó fuera del proyecto, se leyó, y se borró.
- **No se optimizó la latencia.** Se midió primero, y la medición dijo que no hacía falta.
