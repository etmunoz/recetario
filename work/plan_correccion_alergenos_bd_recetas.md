<!--encabezado-grupo-->
> **Archivo:** `work/plan_correccion_alergenos_bd_recetas.md`  
> **Objetivo:** Detalle técnico de los cambios para llevar la revisión de alérgenos a `src/agente_cocinachilena/bd_recetas.py` y su suite  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261130 1538 · **Última modificación:** 20261130 1538
<!--/encabezado-grupo-->

> [!NOTE]
> **YA APLICADO.** Esta propuesta se ejecutó entre el 2026-11-30 y el 2026-12-01: los 14 ingredientes
> nuevos, las correcciones de alérgenos y las recetas que los usan están en `main`. Queda acá como
> **registro de lo que se propuso y por qué**, no como trabajo pendiente — si lo tomás como pendiente,
> vas a rehacer algo que ya está. El estado actual del catálogo se obtiene regenerando
> `declaraciones_alergenos_para_revision.md` con `tools/exportar_declaraciones_alergenos.py`.

# Propuesta detallada: aplicar la revisión de alérgenos al código (`bd_recetas.py`)

Este documento detalla qué habría que tocar en el código, qué tests actuales explica o corrige, qué impacto tiene en el catálogo en producción y cómo se ejecutaría según el flujo de 3 ciclos de [`docs/reglas/reglas_desarrollo.md`](../docs/reglas/reglas_desarrollo.md) §8.1.

---

## 1. Hallazgo en el código al cruzar con `tests/test_bd_recetas.py`

Al revisar [`tests/test_bd_recetas.py`](../tests/test_bd_recetas.py#L420-L438), apareció **por qué `pancutras` tenía la contradicción `alergenos="gluten,huevo"` pero `apto_vegano=1`**:

```python
# tests/test_bd_recetas.py, líneas 436-438:
raros = [n for n, v in bd_recetas.CATALOGO.items() if v[3] not in NI_VEGANO and not v[5]
         and n != "miel"]  # la miel es el único caso legítimo: vegetariana, no vegana
assert not raros, f"no son de origen animal pero están marcados no veganos: {raros}"
```

La prueba verifica que el **grupo** (`cereal`, `lacteo`, `huevo`, etc.) sea coherente con `apto_vegano`, asumiendo que ningún `cereal` lleva ingredientes animales. Pero **`pancutras` es una masa compuesta (`harina` + `huevo`)** clasificada en el grupo `cereal`:
- Si tiene `apto_vegano = 1`, pasa ese test pero **miente sobre su aptitud vegana** contradiciendo su propio alérgeno (`huevo`) y su propio componente (`huevo` en `COMPONENTES`).
- Además, falta la invariante simétrica en la suite: **ningún ingrediente que declare `huevo`, `lactosa`, `pescado`, `crustaceos` o `moluscos` —o que tenga un componente no vegano en `COMPONENTES`— puede tener `apto_vegano = 1`**.

---

## 2. Cambios exactos en `src/agente_cocinachilena/bd_recetas.py`

### 2.1. Correcciones sobre los 88 ingredientes actuales en `CATALOGO`

| Ingrediente | Valor actual en `CATALOGO` | Valor corregido | Motivo |
|---|---|---|---|
| `pancutras` | `("g", 2.0, 2.8, "cereal", 1, 1, "gluten,huevo", True)` | `("g", 2.0, 2.8, "cereal", 1, 0, "gluten,huevo", True)` | Lleva `huevo` (declarado en alérgenos y en `COMPONENTES`) → `apto_vegano = 0` |
| `pan de completo` | `("unidad", 250.0, 180.0, "cereal", 1, 1, "gluten", True)` | `("unidad", 250.0, 180.0, "cereal", 1, 0, "gluten,soya,lactosa", True)` | Mejoradores panaderos (`soya`), suero/leche en polvo (`lactosa`) y materia grasa en panadería chilena (Regla 3) |
| `longaniza` | `("g", 7.0, 3.0, "carne", 0, 0, "", True)` | `("g", 7.0, 3.0, "carne", 0, 0, "gluten,soya,lactosa", True)` | Embutido industrial en Chile: proteína de soya, ligantes/almidones con gluten y derivados lácteos (Regla 3) |
| `vienesa` | `("unidad", 300.0, 150.0, "carne", 0, 0, "gluten,soya", True)` | `("unidad", 300.0, 150.0, "carne", 0, 0, "gluten,soya,lactosa", True)` | Cecinas comerciales en Chile suelen incluir caseinato/suero lácteo (`lactosa`) |
| `queso` | `("g", 9.0, 3.5, "lacteo", 1, 0, "lactosa", False)` | `("g", 9.0, 3.5, "lacteo", 1, 0, "lactosa", True)` | Producto elaborado (`ficha_proveedor = True`) |
| `queso parmesano` | `("g", 18.0, 4.3, "lacteo", 1, 0, "lactosa", False)` | `("g", 18.0, 4.3, "lacteo", 1, 0, "lactosa,huevo", True)` | Elaborado (`ficha_proveedor = True`) + lisozima de `huevo` (E1105) habitual en quesos duros y rallados en sobre |
| `mantequilla` | `("g", 8.0, 7.2, "lacteo", 1, 0, "lactosa", False)` | `("g", 8.0, 7.2, "lacteo", 1, 0, "lactosa", True)` | Producto elaborado (`ficha_proveedor = True`) |
| `crema` | `("ml", 5.0, 3.4, "lacteo", 1, 0, "lactosa", False)` | `("ml", 5.0, 3.4, "lacteo", 1, 0, "lactosa", True)` | Producto elaborado con espesantes/estabilizantes (`ficha_proveedor = True`) |
| `leche condensada` | `("g", 6.0, 3.2, "lacteo", 1, 0, "lactosa", False)` | `("g", 6.0, 3.2, "lacteo", 1, 0, "lactosa", True)` | Producto industrial elaborado (`ficha_proveedor = True`) |
| `mayonesa` | `("g", 5.0, 6.8, "huevo", 1, 0, "huevo,mostaza", True)` | `("g", 5.0, 6.8, "huevo", 1, 0, "huevo,mostaza,soya", True)` | En Chile la mayonesa comercial se elabora mayoritariamente con aceite de `soya` |
| `manteca` | `("g", 4.0, 9.0, "grasa_animal", 0, 0, "", False)` | `("g", 4.0, 9.0, "grasa_animal", 0, 0, "", True)` | Producto industrial refinado (`ficha_proveedor = True`) |
| `merkén` | `("g", 40.0, 3.0, "condimento", 1, 1, "", False)` | `("g", 40.0, 3.0, "condimento", 1, 1, "", True)` | Mezcla elaborada en molino (`ficha_proveedor = True`) |
| `vino tinto` | `("ml", 2.0, 0.85, "bebida", 1, 1, "sulfitos", False)` | `("ml", 2.0, 0.85, "bebida", 1, 1, "sulfitos", True)` | Elaborado; clarificación enológica puede usar albúmina, caseína o ictiocola (`ficha_proveedor = True`) |
| `vino blanco` | `("ml", 2.0, 0.82, "bebida", 1, 1, "sulfitos", False)` | `("ml", 2.0, 0.82, "bebida", 1, 1, "sulfitos", True)` | Ídem (`ficha_proveedor = True`) |

### 2.2. Corrección de sinónimo riesgoso en `SINONIMOS`

- En `SINONIMOS` hoy figura:
  ```python
  "caldo de pollo": "caldo de verduras",
  ```
  Como `caldo de verduras` es `apto_vegetariano = 1, apto_vegano = 1`, resolver `"caldo de pollo"` a `"caldo de verduras"` clasifica un caldo animal como vegano.
- **Solución:** agregar `"caldo de pollo"` al `CATALOGO` con `("g", 30.0, 2.5, "condimento", 0, 0, "gluten,apio,soya", True)` y quitarlo de `SINONIMOS` (o mapear `"caldo de ave": "caldo de pollo"`).

### 2.3. Adición en `COMPONENTES`

Agregar las relaciones de compuestos faltantes entre ingredientes ya existentes del catálogo:
```python
"merkén":  ("ají verde", "cilantro", "sal"),
"vinagre": ("vino tinto",),
```

### 2.4. (Opcional, decisión del PM) Incorporar los ingredientes faltantes de catering chileno

Si se decide ampliar la semilla además de corregir los 88 actuales, se pueden agregar al `CATALOGO` los nuevos ingredientes identificados en la revisión:
- `manjar` (separado de `leche condensada`, y usando `manjar` directamente en la receta de `Alfajores de hojarasca`)
- `caldo de pollo` (separado de `caldo de verduras`)
- `maicena`, `chuchoca`, `chancaca`, `mostaza`, `salsa de soya`, `coco rallado`, `piure`, `ostión`, `prieta`, `arrollado de huaso`, `marraqueta`, `hallulla`

---

## 3. Impacto en la clasificación de las 64 recetas actuales

Al declarar `gluten` en `longaniza` (bajo la Regla 3 de seguridad alimentaria para embutidos comerciales en Chile):
- **`Lentejas con longaniza`** (lleva `longaniza`) y **`Pulmay`** (lleva `longaniza`) pasan de `sin_gluten = "si"` a `sin_gluten = "no"`.
- El total de recetas **`sin gluten`** pasa de **44 a 42** (sigue muy por encima del mínimo de `30` que exige `test_hay_surtido_para_cada_tipo_de_comensal`).
- Las recetas vegetarianas (**33**) y veganas (**21**) **no cambian** su conteo, porque `Pantrucas` ya llevaba `posta de vacuno` y `huevo`, y `Completo italiano` / `Chupe de jaiba` ya llevaban `vienesa`/`mayonesa` o `jaiba`/`leche`/`queso`/`mantequilla`.

---

## 4. Cambios en `tests/test_bd_recetas.py`

1. **Actualizar `test_el_grupo_del_ingrediente_y_su_aptitud_no_se_contradicen`:**
   - Permitir que un ingrediente de grupo no animal sea `apto_vegano = 0` **cuando declara un alérgeno de origen animal (`huevo`, `lactosa`, `pescado`, `crustaceos`, `moluscos`) o tiene un componente no vegano** (como `pancutras` y `pan de completo`), además de `miel`.
2. **Agregar una prueba nueva de coherencia `test_ningun_ingrediente_con_alergeno_animal_es_vegano()`:**
   - Verifica que ningún ingrediente en `CATALOGO` que declare `lactosa`, `huevo`, `pescado`, `crustaceos` o `moluscos` (o que herede de un componente no vegano en `COMPONENTES`) tenga `apto_vegano = 1`. Esta es la prueba de regresión que habría atrapado `pancutras` y `pan de completo`.
3. **Agregar prueba `test_la_longaniza_declara_alergenos_de_embutido_elaborado()`:**
   - Verifica que `longaniza` y `vienesa` declaren `gluten`, `soya` y `lactosa` y tengan `ficha_proveedor = True`.

---

## 5. Impacto en la base de datos de producción (VPS)

Ojo con cómo funciona `asegurar_bd()` en [`src/agente_cocinachilena/bd_recetas.py`](../src/agente_cocinachilena/bd_recetas.py#L488-L560):
- En producción (`PG_DSN` activo), la tabla `ingredientes` **ya está sembrada** con las 88 filas.
- Cuando un servicio reinicia contra una base ya poblada, `asegurar_bd()` llama a `_rellenar_parametros(db)`, que **solo actualiza filas donde `grupo = 'otro' AND kcal = 0`**.
- **Consecuencia importante:** cambiar `CATALOGO` en `bd_recetas.py` actualiza toda base nueva y toda la suite (`asegurar_bd(forzar=True)`), pero **en la base PostgreSQL de producción ya poblada NO sobrescribe automáticamente las filas existentes** a menos que:
  1. Se actualicen esas filas desde el sitio administrador (`administradorrecetario.etmk.cl`), **o**
  2. Se agregue una migración idempotente / resincronización de semilla en `bd_recetas.py` (o se fuerce el resembrado si aún no hay ediciones manuales en producción que preservar).

---

## 6. Pasos para ejecutarlo (cuando el PM lo ordene)

Siguiendo el **Ciclo 1 — preparar** de [`docs/reglas/reglas_desarrollo.md`](../docs/reglas/reglas_desarrollo.md) §8.1:

1. **Rama nueva** desde `main` (p. ej. `fix/revision-alergenos-catalogo`).
2. **Editar** `src/agente_cocinachilena/bd_recetas.py` y `tests/test_bd_recetas.py`.
3. **Probar** con `.venv/bin/python -m pytest -q` y verificar que las comprobaciones de `.githooks/comprobaciones` den verde.
4. **Documentar** la bitácora correlativa (`prompts_ejecutados/0027-...`, `resultados/0027-...`, `evidencias/0027-.../`) y actualizar las cifras en `resultados` / `manual_riesgos.md` (R-11).
5. **Commit y push** de la rama (solo tras instrucción explícita del PM), seguido de apertura del PR (Ciclo 2) y despliegue + verificación en la VPS (Ciclo 3).
