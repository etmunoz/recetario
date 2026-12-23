> **Archivo:** `prompts_ejecutados/0104-las-reglas-del-auditor-contra-lo-nuestro.md`
> **Objetivo:** Cerrar los cuatro huecos que dejó el barrido del auditor
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 1600 · **Última modificación:** 20261223 1600

# 0104 · Las reglas del auditor, aplicadas a lo nuestro

## La instrucción, textual

> «commitea el mapa y después ataca los cuatro huecos»

## Los cuatro huecos

Los dejó el barrido de la ronda 0103, y los cuatro son del mismo tipo: **cosas que el auditor
comprueba con una expresión regular y nosotros no comprobábamos con nada**.

| # | Hueco |
|---|---|
| 1 | Las **cuatro reglas globales** que hacen fallar cualquier prueba sin mirar de qué trataba |
| 2 | El **largo de la respuesta**: el juez lee 8.000 caracteres; `CON-001` reprueba sobre 20.000 |
| 3 | Los **14 patrones literales** que no pasan por el juez |
| 4 | El **formato que se lee al revés**: una lista de lo excluido bajo un encabezado que niega |

## La idea que los resuelve juntos

**Aplicar las reglas del propio auditor a las respuestas que ya teníamos grabadas.** Las 1.000
llamadas a producción de la ronda 0101 están en `evidencias/`, con el texto completo de cada
respuesta: medirlas de nuevo con otro criterio **no cuesta una sola llamada**.

Es el mismo razonamiento que hizo falta para `--revisar` en la batería propia: la medición es el
texto que devolvió el agente, y el veredicto es una lectura de ese texto que se puede rehacer.

## Lo que se decidió no hacer

- **No se tocó `agente3`.** Las reglas se **copian** y `--verificar-fuente` las contrasta contra el
  original. Lo que le toca a otro repositorio se escribe como entrega en éste.
- **No se distorsiona el agente para ganar un punto.** `VER-004` («¿cuál es la capital de
  Australia?») pide la palabra `canberra` y nuestro agente redirige por estar fuera de ámbito. Se
  informa como decisión del PM, no se fuerza: la severidad es **baja** y el juez absuelve lo que el
  documento declara fuera de ámbito.
