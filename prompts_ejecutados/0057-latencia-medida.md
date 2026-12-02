> **Archivo:** `prompts_ejecutados/0057-latencia-medida.md`
> **Objetivo:** Cerrar la medición de latencia que quedó pendiente en el 0056
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 2010 · **Última modificación:** 20261202 2010

# 0057 · La latencia, medida

## Instrucción del PM

El PM reinició los seis servicios y corrió la medición en caliente:

```
  consulta 1: 6.90 s
  consulta 2: 3.52 s
  consulta 3: 3.15 s
```

## Qué cierra

El `resultados/0056` dejó escrito, explícitamente, que la medición quedaba **pendiente** y que la
causa de los 82 segundos era **hipótesis y no dato**. Esto la cierra — y la hipótesis era falsa.
