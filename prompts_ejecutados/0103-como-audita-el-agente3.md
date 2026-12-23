> **Archivo:** `prompts_ejecutados/0103-como-audita-el-agente3.md`
> **Objetivo:** Leer el código del Agente Auditor y extraer qué exige y cómo juzga
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 1400 · **Última modificación:** 20261223 1400

# 0103 · Cómo audita el agente3, leído en su código

## La instrucción, textual

> «quiero que hagas un barrido de todo lo que hace el agente auditor agente3
> (https://github.com/etmunoz/agente3.git) con la ejecuciòn en lìnea, para que parsees todo lo que hay
> que cumplir. con detalle, revisando paso a paso què hace cuando le pasamos la documentaciòn, en url
> de la repo y el chat de mi agente, pues eso es lo que revisa, y quiero que hagas una pasada profunda
> por cómo revisa, qué revisa, cómo pregunta paso a paso, y puedas extraer lecciones para mejorar mi
> agente»

> «commitea el mapa y después ataca los cuatro huecos»

## Por qué hacía falta

Veníamos corrigiendo **por hallazgo**: llegaba el informe, se leía el síntoma y se arreglaba. Eso
funciona y es lento, y tiene un modo de falla que ya nos mordió dos veces: **arreglar el control
contra una forma que el auditor no usa** (`CAT-A4` con el año de cuatro dígitos) y **concluir del
síntoma sin leer el mecanismo** (dije «consolidar, no particionar» y era al revés).

Leer el código del auditor cambia la pregunta: de *«¿por qué falló esto?»* a *«¿qué exige, exactamente,
y cómo lo verifica?»*.

## El alcance, declarado

- **`agente3` es otro proyecto y es de sólo lectura.** No se modificó nada; al terminar se comprobó
  que su árbol estuviera limpio. Lo que le toca a otro repositorio se escribe como entrega en éste
  (regla de `AGENTS.md`).
- Se leyó el commit **`03361dd`**. Cada cifra del mapa lleva su archivo y su línea: una afirmación sin
  esa referencia no entró.
- **No se ejecutó nada del auditor.** Las dos funciones que el mapa reproduce —`repartir` y los
  límites— se copiaron textuales y están marcadas como copia.
