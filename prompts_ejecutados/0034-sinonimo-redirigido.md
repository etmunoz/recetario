> **Archivo:** `prompts_ejecutados/0034-sinonimo-redirigido.md`
> **Objetivo:** Instrucción recibida — aplicar la migración en producción; la salida destapó un tercer hueco
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1616 · **Última modificación:** 20261130 1616

# 0034 · El sinónimo que cambia de destino

## Contexto

El PM corrió `tools/actualizar_catalogo.py` contra producción para aplicar la revisión externa y los
14 ingredientes nuevos. **La migración funcionó**: 103 ingredientes (0 sin dato), 76 recetas, 46 sin
gluten, 21 veganas, 35 vegetarianas — exactamente las cifras medidas en local.

Pero revisar la salida contra lo esperado mostró **algo que no aparecía y debía**, y **un defecto
cosmético** en la salida misma.

## Alcance

1. El tercer hueco de la herramienta: un sinónimo que **cambió de destino**.
2. El encabezado roto que se ve con `--unir-alergenos`.
