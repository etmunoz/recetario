> **Archivo:** `prompts_ejecutados/0031-sesion-expirada.md`
> **Objetivo:** Instrucción recibida — con «no autenticado» hay que cerrar sesión y llevar al login
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1522 · **Última modificación:** 20261130 1522

# 0031 · La sesión caída lleva al login

## Instrucción del PM

Al verificar en producción la corrección del agente, tras un reinicio que borró las sesiones:

> «Sólo un comentario, si dice no autenticado, entonces debe cerrar la sesión y enviar en unos
> segundos a la pantalla de login»

## En la misma captura: las dos verificaciones pendientes, cumplidas

- **«el mote con huesillo es sin gluten?»** → *«No, el mote con huesillo **no es sin gluten**. El
  ingrediente principal del mote es el **mote de trigo**…»*, y además surfaceó por su cuenta la nota
  de `ficha_proveedor` del huesillo. El arreglo del prompt (bitácora 0030) **funcionó**.
- El panel de ruteo ya dice **Agente de Cocina Chilena** con `agente_local` abajo (bitácora 0029).

## Alcance

Que un 401 del canal web deje de pintarse como si fuera una respuesta del agente.
