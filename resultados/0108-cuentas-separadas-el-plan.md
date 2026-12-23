> **Archivo:** `resultados/0108-cuentas-separadas-el-plan.md`
> **Objetivo:** El riesgo registrado y el plan escrito; la operación no era la que parecía
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2200 · **Última modificación:** 20261223 2200

# 0108 · El plan de las cuentas separadas

## 1 · El diagnóstico cambió al verificarlo

Medido en la VPS:

```
/var/www/clients/client1/web6/home/etmkuseretmk2/{recetario, agente2, ia_vetdesk_back, demo_agente}
```

Las cuatro aplicaciones en el home del **mismo sitio**, con el **mismo UID 5009**. Y en esa máquina
ISPConfig **ya tiene ~20 sitios, cada uno con su cuenta**; `agente2.etmk.cl` tiene la suya.

| Lo que parecía | Lo que es |
|---|---|
| cambiarle el UID a cada aplicación | **moverla al home de su propio sitio**, donde ya tiene cuenta |

**Cambiar el UID a mano sería peor:** ISPConfig administra esas cuentas desde su base de datos y
reescribe la configuración del servidor web cada vez que se toca el panel. Un cambio por fuera queda
inconsistente, y la inconsistencia aparece más tarde, cuando nadie la relaciona con esto.

## 2 · Qué se entregó

- **`R-22`** en `manual_riesgos.md`, estado **ABIERTO**. El recuento pasó a 22 y el verificador lo
  confirma. Lo que dice: la separación hoy **la sostienen las rutas y nuestra disciplina, no el
  sistema operativo**, y una convención protege hasta el primer script que se escriba sin acordarse
  de ella.
- **El plan**, `docs/planes/plan_cuentas_separadas_por_aplicacion_20261223_2200.md`, con el orden
  —`demo_agente` primero como ensayo, **`recetario` antes que `agente2`** para que un defecto del
  procedimiento lo pague el evaluado y no el evaluador—, qué se verifica en cada paso y cómo se
  vuelve atrás.

## 3 · Por qué NO se ejecuta todavía

El PM preguntó si hacía falta para seguir con las pruebas. **No:** la suite es hermética, la
auditoría entra por la puerta externa, y lo único nuestro que toca procesos ya está acotado y medido
—8 propios, 0 ajenos—.

Y hay un motivo para no hacerlo ahora: **`agente2` es el Agente Auditor**. El plan recrea entornos
virtuales y reescribe unidades de systemd, así que tiene **por diseño** una ventana en la que algo no
levanta. Hacerlo antes del 4 de enero sería arriesgar al evaluador para ganar una separación que hoy
ya está acotada.

## 4 · Dos cosas que el plan deja clavadas

- **El venv no se mueve: se recrea.** Los ejecutables llevan la ruta absoluta en el `#!`
  —verificado—, así que un venv movido **parece estar** y falla al ejecutarse.
- **El árbol viejo no se borra hasta un día después de verificar.** Es la regla que hace el plan
  reversible; sin ella la ventana deja de tener fondo.

## 5 · Lo que esta ronda NO hizo

No ejecutó nada en la VPS, y **tres de las cuatro aplicaciones no son de este proyecto**: el plan es
una **entrega**, no una autorización. Ejecutarlo es decisión del PM en cada proyecto.
