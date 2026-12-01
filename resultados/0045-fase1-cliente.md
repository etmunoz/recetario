> **Archivo:** `resultados/0045-fase1-cliente.md`
> **Objetivo:** Resultado — la entidad que faltaba, y la dependencia que nadie declaraba
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1158 · **Última modificación:** 20261201 1158

# 0045 · Resultado · Fase 1

## La pieza que faltaba

`src/requerimientos/clientes.py` + `docs/requerimientos/clientes/*.yaml`.

Hasta hoy el sistema contestaba *«¿qué recetas sin gluten hay?»* sobre un catálogo. Las reglas del
caso preguntan *«¿esta entrega cumple lo que **este** cliente pidió?»* — y esa pregunta **no se podía
formular**, porque no había a quién preguntarle.

Un requerimiento trae: **cliente, evento, fecha**, comensales (total y por restricción), **alérgenos
declarados**, **presupuesto por persona**, **menú solicitado** y si la cocina del cliente tiene
**línea separada sin gluten**.

## Las tres decisiones de diseño que importan

### 1 · Los tres valores, otra vez

`linea_separada_sin_gluten` admite `si`, `no` y **`no_se`** — y `no_se` es **el valor por omisión**.

Es la misma regla que `alergenos_estado` en el catálogo: *«no sabemos si la cocina tiene línea
separada»* **no es** *«no la tiene»* ni *«la tiene»*. **Omitir el campo no puede convertirse en una
afirmación**, y el caso más común es justamente que nadie se lo preguntó al cliente.

### 2 · Valida al cargar, no al usar

Un requerimiento a medias es **peor que ninguno**: el sistema decidiría qué se le sirve a alguien con
un dato que nadie revisó. Ocho formas de mentir quedan bloqueadas en la carga, cada una con su prueba:

| | |
|---|---|
| falta un campo obligatorio | los cuatro, uno por prueba |
| **más comensales con restricción que comensales** | la contradicción que nadie nota leyendo: 50 de 40 |
| una restricción que el sistema no sabe evaluar | aceptarla sería **un filtro que no filtra**: el cliente creería que está cubierta |
| una fecha ambigua | en catering es la diferencia entre un insumo vigente y uno vencido |
| un presupuesto que no es entero positivo | |
| un tercer valor inventado para la línea separada | |
| un YAML roto | no se lee a medias |

### 3 · Si uno falla, falla todo

`cargar_todos()` **no devuelve «los que se pudieron leer»**. Un requerimiento que no carga es un
cliente que quedaría sin sus restricciones, y eso no puede pasar en silencio.

## La dependencia que nadie declaraba

`pyyaml` estaba **instalado como transitiva** y no lo declaraba ni `requirements.txt` ni
`pyproject.toml`. **Un clon limpio lo tenía o no según el azar.** Declarado en los dos, con su motivo.

Lo encontró aplicar la regla del propio proyecto —*«una dependencia nueva se justifica en el plan que
la introduce»*— en vez de dar por hecho que estaba porque el import funcionaba acá.

### Tres falsos positivos de mi propia comprobación, descartados al mirarlos

| Reportado | Qué era |
|---|---|
| `langchain_core`, `langchain_redis`, … | **guion contra guion bajo**: comparé sin normalizar |
| `markdown`, `xhtml2pdf`, `PIL` | scripts **PEP 723**, que declaran sus dependencias en línea |
| `aplicar_encabezados` | módulo local de `tools/` |

> El único real era `pyyaml`. Vale anotar que la primera corrida reportó **diez** y había **uno** —
> una lista mitad ruido es la que enseña a ignorar la comprobación entera.

## Lo que esta fase NO hace

**No cierra ningún ticket.** La entidad existe, se valida y se prueba; **nada la consume todavía**.
Eso es la fase 2, y es deliberado: cuatro reglas distintas necesitan esta misma pieza, y resolverlas
antes de tenerla da cuatro soluciones parciales que no componen.

Tampoco hay **pantalla** para editarla: por **D1** se edita en el repositorio, por PR. El costo
asumido —cambiar un presupuesto exige un PR y un despliegue— está escrito en el contrato de la
carpeta.

## Verificación

| Cifra | Comando |
|---|---|
| **262 pruebas en verde, 10 saltadas** (20 nuevas) | `.venv/bin/python -m pytest -q` |
| El ejemplo versionado carga y es coherente | `evidencias/0045-fase1-cliente/verificacion.txt` |
| `pyyaml` declarado en los dos archivos | `grep -i pyyaml requirements.txt pyproject.toml` |

## Lo que sigue

**Fase 2**, que consume esta pieza y cierra cuatro tickets: cruzar los alérgenos declarados contra la
receta, comparar el costo contra el presupuesto, verificar el menú solicitado, y volver concreto el
aviso de contaminación cruzada según lo que declare la cocina del cliente.
