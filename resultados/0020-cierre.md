<!--encabezado-grupo-->
> **Archivo:** `resultados/0020-cierre.md`  
> **Objetivo:** Resultado 0020 — adopcion cerrada: 13 areas y 9 hallazgos clasificados, 0 perdidos  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1200 · **Última modificación:** 20261130 1200
<!--/encabezado-grupo-->

# Resultado 0020 — la adopcion cerrada

El cierre completo esta en [`docs/adopcion_ingenieria.md`](../docs/adopcion_ingenieria.md), que desde
hoy queda **congelado**.

## 1. La verificacion cruzada: nada se perdio

Releido **desde el paso 0**. De las **13 areas** de la brecha medida: **11 resueltas** con su
evidencia y **2 abiertas** —CI y el linter—, cada una con el lugar donde vive ahora. De los **9
hallazgos numerados**: **7 resueltos** y **2 abiertos**.

**Ninguno quedo sin una de las tres respuestas.** Eso era el punto del paso.

## 2. Lo que se comprobo EJECUTANDO

| Qué | Resultado |
|---|---|
| El hook de secretos, con los **tres señuelos** del manual | **los tres FRENADOS**: nombre sensible · prefijo de proveedor con nombre neutro en codigo · clave **suelta en un documento** |
| El control de codificacion | **FRENADO** con un archivo en Latin-1 |
| El hook de rama protegida | **FRENADO**, con un commit real en `main` |
| Los comandos del README | `uv run pytest -q` → **152 / 10**; las 6 rutas que promete existen |
| Enlaces | **0 rotos** en los documentos vivos; 5 hallazgos nuevos y 24 declarados |
| Cifras del README | **5 de 5 verificadas** |
| `auditoria_manuales` · mapa del sistema | dentro de la linea base · verifica en **las dos direcciones** |

## 3. Un error propio, y es el cuarto de la misma forma

El primer intento del **señuelo 3** —clave suelta en un documento— **paso**, y lo reporte como
hallazgo real: *«el hook frena un caso, no los secretos»*. **Era falso.** Mi clave de juguete tenia
**34** caracteres despues del prefijo y el patron exige **35**. No medi el hook: medi mi señuelo, que
es exactamente la trampa que el paso 2 advierte por escrito.

Con el largo correcto, los tres frenan.

> **Es el cuarto error de medicion de la adopcion, y los cuatro tienen la misma forma:** un filtro de
> puertos que no incluia el puerto que importaba, dos comillas dobles en SQL donde iban cadenas, un
> patron `^[A-Z_]+=` que no admite digitos, y un señuelo un caracter corto. En los cuatro afirme
> sobre una medicion que habia hecho mal, y en los cuatro lo destapo lo mismo: **probar el instrumento
> contra un control** —el puerto 65001, el patron con digitos, el conteo mecanico, el señuelo del
> largo correcto— en vez de confiar en su salida. **No fue leer con mas cuidado.**

## 4. Donde vive cada pendiente desde hoy

Salieron del informe de cierre, porque un pendiente que vive en un documento cerrado queda abierto
para siempre.

| Pendiente | Vive en |
|---|---|
| 9 riesgos abiertos | `manual_riesgos.md` |
| **R-18**, nuevo: `aplicar_encabezados.py` daña archivos y no tiene guarda | `manual_riesgos.md` |
| 5 hallazgos de codigo sin decidir | el reporte de auditoria, y `referencias_cruzadas` los sigue reportando |
| CI | **R-06** |
| Linter, tipos, analisis de seguridad | `docs/roadmap.md` |
| Los 39 requerimientos del punto 6 | `analisis.md` — **decision de alcance pendiente del PM** |

**R-18 se creo en el cierre**: el hallazgo 8 del paso 0 seguia abierto y sin dueño. El script sigue
ahi, 313 lineas, **sin una advertencia dentro del archivo**. Lo unico que impide que alguien lo corra
es acordarse — la misma propiedad que convirtio R-16 en incidente. El arreglo propuesto es el patron
que este proyecto ya usa en `migrar_sqlite_a_postgres.py`: dry-run por omision y `--aplicar` para
escribir. **No se arreglo en el cierre a proposito:** el paso 9 clasifica y enruta, no repara.

## 5. Las propuestas al central, entregadas

Las cinco ya viajaron, en
[`etmunoz/ingenieria` PR #12](https://github.com/etmunoz/ingenieria/pull/12). La grave es **P-01**:
el campo que el arnes de pentest borra se llama `root`, y la propuesta no es advertir mejor sino que
la herramienta **se niegue** a borrar una ruta que contenga `.git`.

## 6. De donde a donde

De **0 hooks, 0 manuales, sin reglas, sin modelo de amenaza y sin registro de riesgos**, a 5 hooks
probados, 8 manuales, un documento de reglas con el flujo que el PM fijo, 18 riesgos registrados con
su evidencia, y un arnes de pentest ejecutado con **0 hallazgos de severidad Alta**.

Y tres defectos que la adopcion encontro **en el sistema**, no en la documentacion: el coordinador le
hablaba al langgraph de otro proyecto, la busqueda de recetas habia dejado de ignorar mayusculas al
migrar a PostgreSQL, y los secretos del proyecto los puede leer el servidor web de los otros 15
sitios del host. Los dos primeros ya estan arreglados y verificados en produccion. **El tercero sigue
abierto y es el unico que se puede cerrar hoy.**
