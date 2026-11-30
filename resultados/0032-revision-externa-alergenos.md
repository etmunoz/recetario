> **Archivo:** `resultados/0032-revision-externa-alergenos.md`
> **Objetivo:** Resultado — las 88 declaraciones salen a revisión independiente; `work/` queda ignorada
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1530 · **Última modificación:** 20261130 1530

# 0032 · Resultado

## Lo único versionado de este cambio

Una línea en `.gitignore`:

```gitignore
work/
```

**Sin anclar a propósito**, al revés de la convención general del archivo: aquí **excluir de más es la
dirección segura**, igual que con `.env`. Lo que entre a esa carpeta puede traer material de terceros,
y lo que salga de ella todavía no está revisado. El motivo queda escrito en el propio `.gitignore`.

**No hubo que tocar el despliegue:** el script sube sólo archivos versionados (`git ls-files`), así que
lo gitignorado nunca viaja. Se comprobó en vez de suponerlo.

## El documento

`work/declaraciones_alergenos_para_revision.md`, generado **desde la constante `CATALOGO`** para que
sea exactamente lo que corre en producción — no una transcripción que pueda haber divergido.

Es **autocontenido**, porque quien lo revise no conoce este proyecto:

- **por qué importa** — que una declaración mala puede hacer que se le sirva un alérgeno a alguien, y
  que las escribió un modelo de lenguaje, no un proveedor;
- **el vocabulario** — los 13 del RSA (DS 977, art. 107) más sésamo y mostaza;
- **la regla que se usó** — alimento íntegro vs. producto elaborado, y que ante la duda en un
  elaborado se declara el alérgeno;
- **las 88 filas**, agrupadas, con aptitud vegetariana/vegana, la marca `ficha_proveedor` y **en qué
  recetas aparece cada ingrediente**, que es lo que le da al revisor el impacto de cada fila;
- **los 13 compuestos** con lo que heredan;
- **cuatro preguntas** concretas, y una pista del tipo de hallazgo que se busca (el mote chileno es de
  trigo);
- un **formato procesable** para la respuesta, de modo que las correcciones se puedan aplicar sin
  reinterpretarlas.

### El detalle que más conviene que el revisor mire

**49 de las 88 filas declaran ningún alérgeno**, y el documento las nombra juntas en un párrafo
aparte. Son las que más importan: en una declaración de alérgenos, **la omisión es la que daña** —
declarar de más sólo saca un plato de un menú.

## Qué pasa con R-11

Sigue **abierto**, y seguirá hasta que vuelva la revisión y se apliquen sus correcciones. Lo que este
paso cambia es que deja de depender de que alguien se acuerde: el material está generado y entregado.

Cuando vuelva, las correcciones entran como cualquier otro cambio —rama, pruebas, bitácora, PR—, y el
`CATALOGO` es el único lugar que hay que tocar; `tools/actualizar_catalogo.py` las lleva a producción
sin pisar lo que haya editado quien administra.

**Dos cosas que NO cierra, y conviene no confundir:**

1. Una segunda opinión de un modelo de lenguaje **no es la ficha de un proveedor**. Para los 17
   elaborados, la autoridad sigue siendo la marca, y por eso llevan `ficha_proveedor`.
2. Que dos modelos coincidan **no prueba que algo esté bien**: pueden compartir el mismo error. Lo que
   esta revisión aporta es que un desacuerdo señala dónde mirar.

## Verificación

| Cifra | Comando |
|---|---|
| `work/` ignorada y con 0 archivos versionados | `evidencias/0032-revision-externa-alergenos/comprobaciones.txt` |
| 88 de 88 ingredientes en el documento, 0 ausentes | ídem |
| 183 pruebas en verde, 10 saltadas | `.venv/bin/python -m pytest -q` |
