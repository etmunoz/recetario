> **Archivo:** `prompts_ejecutados/0059-tokens-verificados.md`
> **Objetivo:** Cerrar la verificación de los tokens y corregir lo que un manual afirmaba
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 2230 · **Última modificación:** 20261202 2230

# 0059 · Los tokens llegan, y el manual decía lo contrario

## Instrucción del PM

Reinició los seis servicios y corrió la verificación:

```
{'modelo': 'gemini-3.5-flash-lite', 'version': 'e529e48',
 'elegido': 'Agente de Cocina Chilena', 'latencia_ms': 4388,
 'tokens_entrada': 648, 'tokens_salida': 56, 'uso_cubre': 'ruteo', 'resultado': 'ok'}
```

## Qué obliga eso

A corregir un documento **vivo**. El manual del administrador decía que los tokens salen en blanco
«porque el proveedor no los informó», y acabamos de medir que **los informa**. Una afirmación que
dejó de ser verdad en un manual que alguien va a leer para interpretar una pantalla.
