<!--encabezado-grupo-->
> **Archivo:** `README.md`
> **Objetivo:** Recetario para Servicios de Catering — índice del repositorio (etapa de planificación)
> **Autor:** Ezequiel Muñoz
> **Origen:** derivado de `etmunoz/tarea_2_curso_2`
<!--/encabezado-grupo-->

# Recetario para Servicios de Catering

Sistema **multi-agente A2A** para un recetario de catering, derivado de `tarea_2_curso_2`. Conserva toda
la infraestructura (gateway FastAPI, coordinador/supervisor, canal web + voz, correo, monitor, seguridad,
despliegue systemd+HTTPS, y las capacidades de **Redis/MCP/Postgres**), con **un solo agente funcional
hoy — cocina —** y arquitectura **extensible** para sumar agentes después. Se despliega aislado como
`https://recetario.etmk.cl`.

> 🚧 **Etapa actual: PLANIFICACIÓN.** El repositorio contiene por ahora el **plan** y la **guía de
> aprendizajes**. El scaffold de la app se construye **tras aprobar el plan**.

## Empieza por aquí
- 📄 **[`PLAN.md`](PLAN.md)** — plan detallado del scaffold: decisiones, inventario (qué se copia/poda/
  conserva), pasos de construcción, despliegue en la VPS, verificación, backlog y riesgos. **Léelo y
  confírmalo antes de construir.**
- 🧭 **[`docs/APRENDIZAJES.md`](docs/APRENDIZAJES.md)** — guía práctica (gotchas, atajos y reglas) de las
  construcciones ya hechas, pensada para que una **sesión nueva** trabaje eficiente. Dev **local** en el
  Mac, deploy en la **VPS**.

## Estado
- Repo privado creado. Infraestructura y agentes: **pendientes** (ver PLAN.md).
