> **Archivo:** `resultados/0035-comparar-conjuntos.md`
> **Objetivo:** Resultado — una alarma que iba a sonar en cada corrida sin que nada estuviera mal
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1624 · **Última modificación:** 20261130 1624

# 0035 · Resultado

## El falso positivo

```
  ⚠ 4 ingrediente(s) los declaró una persona y NO coinciden con la semilla.
      · longaniza         en la base: gluten,lactosa,soya    semilla: gluten,soya,lactosa
      · queso parmesano   en la base: huevo,lactosa          semilla: lactosa,huevo
```

**Los cuatro son el mismo conjunto en distinto orden.** No había nada que mirar.

## La causa

La comparación era por **cadena**:

```python
elif (fila["alergenos"] or "") != semilla:
```

La base los guarda **ordenados** —`guardar_ingrediente()` y `--unir-alergenos` ordenan al escribir— y
el `CATALOGO` los tiene **en el orden en que alguien los escribió**. El mismo conjunto tenía dos
formas, y una comparación de texto las veía distintas.

## Por qué importa más de lo que parece

No es un error de cálculo: **es una alarma que iba a sonar en cada corrida, para siempre**, sobre
cuatro ingredientes donde no había nada que revisar.

**Una alarma que siempre suena es una alarma que se aprende a ignorar.** Y esa sección del reporte es
precisamente la que dice *«esto no lo toco, que alguien lo mire»* — sobre un dato de seguridad
alimentaria. Cuatro falsos positivos permanentes ahí entrenan a saltarse la sección entera, y el día
que aparezca una diferencia real nadie la va a leer.

## El arreglo, por los dos lados

1. **En el origen:** `_alergenos_semilla()` devuelve el CSV **canónico** —ordenado y sin espacios—,
   igual que lo escribe `guardar_ingrediente()`. Así el dato tiene **una** forma.
2. **En la comparación:** se comparan **conjuntos**, no cadenas. Aunque el origen ya canonice, una
   fila escrita a mano desde el administrador puede venir en cualquier orden.

**Cada lado tiene su motivo propio y ninguno hace redundante al otro:** el primero evita que el mismo
dato tenga dos representaciones; el segundo evita que una comparación dependa de que el dato venga
bien formado.

## Cómo apareció

Leyendo la salida real contra lo esperado — **la tercera vez hoy**. El plan decía exactamente lo que
yo había predicho en las ocho líneas de arriba; lo que no cuadraba estaba abajo, en una sección que
era fácil dar por buena porque el encabezado decía «no se tocan».

## Verificación

| Cifra | Comando |
|---|---|
| **192 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| El falso positivo y el plan ya limpio | `evidencias/0035-comparar-conjuntos/el_falso_positivo.txt` |

Las dos pruebas nuevas **se verificaron contra el código viejo: las dos fallan**.

Simulando el estado real de la VPS, el plan queda **todo en 0 salvo `sinonimos_redirigidos: 1`**, que
es el único pendiente real.
