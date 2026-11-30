<!--encabezado-grupo-->
> **Archivo:** `resultados/0016-manuales.md`  
> **Objetivo:** Resultado 0016 — seis manuales al estandar, y el aviso que encontro dos archivos olvidados en la VPS  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 0005 · **Última modificación:** 20261130 0005
<!--/encabezado-grupo-->

# Resultado 0016 — los manuales, y el aviso de huerfanos

## 1. El aviso encontro dos archivos reales en su PRIMERA corrida

`deploy/deploy_local_a_vps.sh` ahora, al terminar, compara lo que hay en la VPS contra `git ls-files`
y **avisa** lo que sobra. **Avisa, no borra**: `--delete` lo limpiaria solo, pero si una exclusion
esta mal escrita borra datos del servidor, y esa decision es del PM.

Se probo sembrando un archivo de prueba en la VPS. Detecto tres, y **dos no eran la prueba**:

| Huerfano | Que era |
|---|---|
| `ZZ_huerfano_prueba.txt` | la semilla de la prueba |
| **`tests/test_tarea2.py`** | el archivo cuya ausencia rompia el comando del README (ver 0015). Salio del repo en `e1e9484` y **sobrevivio en la VPS** |
| **`tools/monitor_puente.py`** | **el archivo que el PM pidio borrar** en la desvinculacion. Venia de `tarea_1_curso_2`, lee por SSH un log de `agente.etmk.cl` |

**`monitor_puente.py` es el hallazgo que importa.** El PM dijo *«borra monitor_puente.py»* y yo lo
saque del repo **y nada mas**. Quedo en el servidor, inerte —ningun unit ni cron lo ejecuta, se
comprobo— pero presente, y apuntando a otro proyecto. **La instruccion quedo a medio cumplir durante
dos dias**, y la encontro la herramienta, no yo.

Antes de borrar los tres se comparo el `md5` de cada uno contra su ultima version en el repo: los tres
**identicos**, o sea nadie los habia editado en el servidor. Despues del borrado, la comprobacion dice
*«ninguno: la VPS no tiene nada que el repo no tenga»*.

### Dos defectos del propio arreglo, encontrados al probarlo

1. **Use `<(...)`**, que es solo de bash — y al comprobar si el script corria con `sh` aparecio que
   **el `#!/usr/bin/env bash` estaba en la linea 7**, despues del encabezado del grupo. Un shebang que
   no esta en la primera linea no existe para el sistema. Hoy no fallaba porque los scripts son
   `100644` —no ejecutables— y siempre se invocan como `bash deploy/...`, pero es una trampa: el dia
   que alguien haga `chmod +x`, se rompe. **Shebang movido a la linea 1 en los dos scripts de
   `deploy/`.**
2. Se reescribio el bloque **sin** `<(...)`, con dos archivos temporales y `comm`.

## 2. Paso 6 — de cero manuales a seis

**Punto de partida, medido:** `auditoria_manuales` → *«ninguna auditoria miro un solo manual. No es un
verde: es un “no se” sobre este proyecto»*.

### Inventario: la unica pregunta que contesta cada documento

| Documento | Contesta | Mapeo |
|---|---|---|
| `docs/ARQUITECTURA.md` | ¿Como esta construido y por que asi? | **tecnico** |
| `deploy/README-RECETARIO.md` | ¿Como lo pongo en produccion? **y** ¿como lo opero? | **despliegue + administrador**: dos adentro |
| `deploy/CHECKLIST-ACTIVACION.md` | ¿Que falta para dejarlo andando? | artefacto de despliegue |
| `docs/APRENDIZAJES.md` | ¿Que conviene saber antes de empezar? | **ninguna de las ocho** |

### Lo que se hizo

**Movidos con `git mv`** (renombres puros al 100%, la historia se preserva):
`docs/ARQUITECTURA.md` → `docs/manuales/manual_tecnico.md` · `deploy/README-RECETARIO.md` →
`docs/manuales/manual_despliegue.md`.

**Partido en dos:** lo operativo del dia a dia salio del manual de despliegue y nacio
`manual_administrador.md`, que ademas documenta lo que no estaba escrito en ninguna parte: el sitio de
administracion pestaña por pestaña, usuarios y claves, el monitor, donde viven los secretos, y como
dejar el sistema limpio para una demostracion.

**Escritos tres:**

- **`manual_agentes.md`** — el hueco que el diagnostico habia marcado: *no estaba declarado que puede
  disparar el modelo*. Inventaria las **10 herramientas** y marca que **solo una escribe**
  (`recordar_preferencias`, y solo tres campos del perfil del propio usuario). Enumera lo que el
  modelo **no** puede provocar —editar el catalogo, mandar correo, crear usuarios, leer secretos,
  llamar a otro sistema— y **que lo impide** en cada caso.
- **`manual_resolucion_problemas.md`** — por sintoma, en 12 entradas. **Todas salen de una falla que
  ya ocurrio.** Incluye la distincion 402 (sin credito) / 429 (ritmo), que confundirlas cuesta tiempo.
- **`manual_usuario.md`** — lo pide la constitucion §3. Dice tambien **cuando creerle al «no se»**: si
  contesta, el dato esta respaldado; si dice que no sabe, no sirve reformular.

**Tres huecos declarados:** `manual_seguridad` y `manual_riesgos` los escribe el **paso 8** —antes
seria afirmar sin haber medido— y `manual_integracion` no existe porque **nadie integra el sistema
desde afuera**: el unico cliente del gateway es el BFF de este mismo proyecto.

## 3. Verificacion

| Que se comprobo | Resultado |
|---|---|
| `git mv` detectados como renombres | **2/2 al 100%**, 0 cambios de contenido |
| Enlaces relativos en todos los documentos vivos | **0 rotos** |
| `auditoria_manuales` | **dentro de la linea base** (9 auditorias corridas) |
| Cifras del README | **5/5 verificadas**, 0 discrepan |
| Suite | **151 pasan, 10 saltadas** |
| Shebang en la primera linea | **3/3 scripts** |
| Huerfanos en la VPS tras limpiar | **0** |

## 4. Dos cosas que las herramientas encontraron y yo no

1. **`auditoria_manuales`** marco un enlace cuyo **texto** nombraba `deploy/README-RECETARIO.md`
   mientras **apuntaba** a `manual_despliegue.md`. Leyendo no se nota: el enlace funciona.
2. La misma auditoria marco que la nota historica del renombre escribia **`docs/ARQUITECTURA.md` como
   ruta viva**, y un archivo que ya no existe no debe escribirse como ruta. Se reformulo conservando
   la informacion —el nombre viejo sigue siendo buscable— sin afirmar una ruta muerta.

## 5. Un error propio, corregido antes de quedar escrito

El `manual_agentes.md` decia **«doce herramientas»**. Son **diez**: conte como herramientas dos
funciones auxiliares (`_franja`, `_otros`) que no llevan `@tool`. Se detecto porque despues de
escribir la tabla **se conto el `@tool` real** y se comparo con las filas: 10 y 10. Un manual que
afirma una cifra mal es peor que uno que no la afirma.
