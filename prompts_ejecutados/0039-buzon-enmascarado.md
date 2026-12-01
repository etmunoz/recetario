> **Archivo:** `prompts_ejecutados/0039-buzon-enmascarado.md`
> **Objetivo:** Instrucción recibida — ejercer el kill switch; apareció que el enmascarado borra el canal de derivación
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 2159 · **Última modificación:** 20261201 2159

# 0039 · El sistema se borraba su propio buzón

## Instrucción del PM

> «como pauso cocinachilena»

Era la tercera y última verificación de comportamiento que dejó pendiente la bitácora 0036: **DOC-G09,
el kill switch**, que nunca se había ejercido contra la base real.

## Lo que mostró

El kill switch **funciona**: con `cocinachilena` pausado desde `/pausas`, el coordinador no lo invoca,
la traza registra el paso `agente_pausado` y el origen queda en `pausado`.

Pero la respuesta decía:

> *«Si necesitas ayuda, escribe a **[CORREO]**.»*

**El enmascarado se comió la dirección de derivación.**

## Alcance

Eximir del enmascarado el buzón del propio proyecto, sin aflojar nada para los correos de terceros.
