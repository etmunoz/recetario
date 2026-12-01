> **Archivo:** `resultados/0037-aviso-de-reinicio.md`
> **Objetivo:** Resultado — cinco horas de código viejo en el administrador, y la lista que las causó
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 2141 · **Última modificación:** 20261201 2141

# 0037 · Resultado

## El descuido

```
recetario-web          Mon 2026-11-30 19:29:06 UTC
recetario-api          Mon 2026-11-30 19:29:06 UTC
recetario-monitor      Mon 2026-11-30 19:29:06 UTC
recetario-langgraph    Mon 2026-11-30 19:29:06 UTC
recetario-fichas       Mon 2026-11-30 19:29:14 UTC
recetario-admin        Mon 2026-11-30 14:15:39 UTC     <<< cinco horas atrás
```

**El sitio de administración nunca tomó el código de los PR 14 a 24.** Ni la casilla
`ficha_proveedor`, ni la columna nueva de la tabla, ni nada de lo que tocó `admin.py` en todo el día.

## La causa

`deploy/deploy_local_a_vps.sh`, línea 191:

```bash
echo "  sudo systemctl restart recetario-web recetario-api recetario-monitor recetario-langgraph recetario-fichas"
```

**Cinco nombres escritos a mano.** El repositorio trae **seis** unidades en `deploy/systemd/`, y cada
reinicio del día se hizo copiando esa línea.

Es **la misma forma** que los cinco diccionarios paralelos del catálogo que consolidé esta mañana:
*una lista mantenida a mano al lado de lo que enumera*. La reconocí en los datos y no en el script.

## Por qué no se notó, que es lo que hay que entender

Tres controles distintos dieron verde sobre un servicio que servía código viejo:

1. **El puerto respondía.** `:8813 → 200` toda la tarde. Un servicio con código viejo **está vivo**;
   responder no dice nada sobre qué versión corre.
2. **El hash del archivo coincidía.** El `rsync` sí copió `admin.py`; lo viejo estaba **en memoria**.
   Comparar el archivo del disco mide el despliegue, no el proceso.
3. **Verifiqué el administrador importando `_ingredientes()`**, en local y en la VPS. Las dos lecturas
   leen el **archivo**, que estaba al día. **Nunca le pedí la página al servicio corriendo.**

Los tres medían algo cierto y ninguno medía lo que yo creía. Es otra vez la familia de siempre:
**afirmar sobre una medición que no mide lo que uno cree.**

## El arreglo

La lista **se deriva** de `deploy/systemd/recetario-*.service`:

```bash
SERVICIOS=$(cd "$RAIZ/deploy/systemd" && ls -1 recetario-*.service | sed 's/\.service$//' | tr '\n' ' ')
```

Y si el directorio no está, **dice que no sabe** y ofrece el patrón:

```
NO SE que servicios reiniciar: no encontre deploy/systemd/recetario-*.service.
  Reinicia con el patron, que no depende de ninguna lista:
    sudo systemctl restart 'recetario-*'
```

**Una lista incompleta es peor que ninguna**, porque se copia sin mirar — que es exactamente lo que
pasó hoy.

## Cuatro pruebas, y dos que importan

- que el repositorio traiga las unidades (si no, el resto no mide nada);
- que el aviso **no** lleve la lista escrita a mano;
- que el comando que se imprime **nombre todas** las unidades del repositorio — **ejecutando la
  derivación**, no leyéndola con una expresión regular: eso diría que el código está ahí, no que
  produzca el resultado correcto;
- que exista la rama que admite **no saber**.

Contra el script viejo: **2 fallan, 2 pasan**. Las dos que fallan son las dos que importan.

## El despliegue del PR 25, verificado

Seis servicios activos desde las 00:38, **0 reinicios**, puertos correctos. Y el código nuevo
cargado: los módulos `pausa` y `contacto` importan, la columna `merma` está en el DDL, la tabla
`pausas` declarada, el buzón de derivación resuelto a `recetario@etmk.cl`, y el administrador
renderiza las tres columnas (104 = 103 ingredientes + el formulario).

## Verificación

| Cifra | Comando |
|---|---|
| **221 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| Los timestamps que prueban las cinco horas | `evidencias/0037-aviso-de-reinicio/el_descuido.txt` |
| El despliegue verificado en la VPS | `evidencias/0037-aviso-de-reinicio/despliegue_verificado.txt` |

## Lo que queda abierto, del PR 25

Lo dice su propia bitácora 0036 y sigue vigente: **verificar con consultas reales** una pregunta sin
gluten, una con un RUT de prueba (que `conversaciones` lo guarde como `[RUT]`) y una pausa y
reactivación desde `/pausas`. Eso necesita la sesión del PM.
