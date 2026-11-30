<!--encabezado-grupo-->
> **Archivo:** `docs/manuales/manual_administrador.md`  
> **Objetivo:** Manual de administración — operar el Recetario día a día  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261129 2345 · **Última modificación:** 20261129 2345
<!--/encabezado-grupo-->

# Manual de administración — Recetario para Servicios de Catering

**Proyecto:** `etmunoz/recetario`
**Autor:** Fabio Durán · Gustavo Reyes · Ezequiel Muñoz
**Audiencia:** quien **opera** el sistema ya instalado — actualizar el código, reiniciar servicios, dar de alta usuarios, cambiar claves, cargar el catálogo y mirar que todo esté sano.
**Contesta:** ¿cómo configuro, opero y rescato el Recetario día a día?
**Fecha de creación:** 2026-11-29
**Última actualización:** 2026-11-29 — nace al partir el manual de despliegue, que contestaba dos preguntas.

---

## Antes de leer

Esto es para cuando el sistema **ya está instalado y corriendo**. Acá está cómo actualizarlo, cómo
reiniciarlo, cómo administrar personas y claves, cómo editar el catálogo de recetas y dónde mirar
para saber si está sano.

**Lo que NO está en este manual:**

- Instalarlo por primera vez en un servidor nuevo → [`manual_despliegue.md`](manual_despliegue.md)
- Algo falló y hay que diagnosticarlo → [`manual_resolucion_problemas.md`](manual_resolucion_problemas.md)
- Cómo usar el chat, la voz y el correo → [`manual_usuario.md`](manual_usuario.md)
- Por qué está armado así → [`manual_tecnico.md`](manual_tecnico.md)

---

## 1. Actualizar el código en producción

El flujo completo —con sus diez pasos y el motivo de cada uno— es la
[regla §8.1](../reglas/reglas_desarrollo.md). En corto, desde el repo local:

```bash
bash deploy/deploy_local_a_vps.sh
```

**El script se niega** si hay cambios sin commitear entre los archivos que subiría, si el commit no
está en `origin`, o si este clon no tiene los hooks instalados. No es un obstáculo: es lo que impide
que la VPS corra código que no existe en ningún commit. Si de verdad hace falta forzarlo hay
`--permitir-sucio`, que avisa en pantalla qué sube sin commitear.

Después, **en la VPS y con sudo**, reiniciar solo lo que el cambio tocó:

```bash
sudo systemctl restart recetario-web recetario-api recetario-monitor recetario-langgraph recetario-fichas
```

> **Si el cambio fue solo documentación, no reinicies.** El arranque de `recetario-langgraph` es
> lento y reiniciar sin necesidad cuesta disponibilidad sin comprar nada. Para saber si cambió código:
> `git diff --stat <commit-que-corre>..HEAD -- src/ langgraph.json pyproject.toml`.

### Qué commit está corriendo

```bash
ssh etmkuseretmk2@etmk.cl 'cat recetario/.desplegado'
```

Devuelve `<sha> <fecha> <rama>`. Lo escribe el propio script en cada despliegue, para no tener que
adivinar qué hay arriba.

### Archivos que quedan de más

`rsync` **no borra**: un archivo renombrado o eliminado en el repo sigue en la VPS para siempre. Al
terminar, el script **avisa** cuáles están en la VPS y ya no en el repo. No los borra a propósito:
`--delete` lo haría solo, pero si una exclusión está mal escrita borra datos del servidor. Se borran a
mano, y conviene comparar el `md5` antes, para confirmar que nadie los editó en el servidor.

---

## 2. Detener y arrancar

El orden importa: `recetario-fichas` y `recetario-api` esperan a que `:2026` responda.

```bash
# arrancar, en este orden
sudo systemctl start recetario-langgraph recetario-fichas recetario-api recetario-web recetario-monitor recetario-admin

# detener, en el ORDEN INVERSO
sudo systemctl stop recetario-admin recetario-monitor recetario-web recetario-api recetario-fichas recetario-langgraph

# ver cómo están
systemctl is-active recetario-langgraph recetario-fichas recetario-api recetario-web recetario-monitor recetario-admin
```

---

## 3. El sitio de administración (`administradorrecetario.etmk.cl`)

Es el panel del **catálogo paramétrico** y de las **claves**. Entra con el mismo usuario y clave del
chat, y **requiere rol `admin`**: el control está en la ruta, no en esconder la pestaña — un usuario
sin rol que pida `/config` o `/usuarios/...` recibe **403**, aunque arme el pedido a mano.

| Pestaña | Qué administra |
|---|---|
| **Panel** | resumen del catálogo |
| **Ingredientes** | alta, edición y baja; precio, kcal, grupo, alérgenos, apto vegetariano/vegano |
| **Recetas** | alta, edición y baja de recetas y de las cantidades de cada ingrediente |
| **Usuarios** | crear, cambiar rol, resetear clave, borrar |
| **Claves** (`/config`) | `GOOGLE_API_KEY`, `API_KEY`, `SMTP_PASS` y las de RAG/MCP, **sin tocar `/etc`** |

**Lo que se edita acá rige de inmediato**: el agente de cocina lee las mismas tablas.

**Un ingrediente no se puede borrar si alguna receta lo usa** — el sistema se niega en vez de dejar
una receta apuntando al vacío.

Cada cambio queda registrado en la tabla `eventos`, con quién lo hizo. Se ve en el monitor.

### Las claves por web, y quién gana

El `.env` / `/etc/recetario.env` **tiene prioridad** sobre lo que se cargue por `/config`: el almacén
de config es una vía **alternativa** para no necesitar `sudo`, no un reemplazo. Si una clave está en
los dos lados, manda la del entorno.

---

## 4. Usuarios y claves

- Los usuarios se siembran desde `WEB_USUARIOS`, con `WEB_ADMIN` marcando quién es admin y
  `CLAVE_INICIAL` como clave única de primer ingreso. **Cada uno la cambia obligatoriamente** al
  entrar la primera vez.
- Las claves se guardan con **PBKDF2 + salt**; nunca en claro, ni en la base ni en los logs.
- Hay anti-fuerza-bruta: 6 intentos fallidos en 5 minutos bloquean temporalmente.
- Desde la línea de comandos: `tools/resetear_clave.py`, **que hoy necesita `sudo`** — hacía
  `. /etc/recetario.env` y ese archivo pasó a `root:root 600` al cerrar R-01. **El camino del sitio
  administrador es preferible de todos modos**, porque queda registrado en el monitor.

> **El login es la única excepción al fallback.** Si PostgreSQL se cae, el login sigue validando
> contra una **caché de solo lectura**, pero **rechaza** altas, cambios de rol y resets de clave. Es a
> propósito: si aceptara escrituras en memoria, una caída reinstauraría la `CLAVE_INICIAL` para todos.
> Ver [`ADR-0002`](../decisiones/ADR-0002-persistencia-unica-postgresql.md).

---

## 5. El monitor (`monitorrecetario.etmk.cl`)

**Solo observa**, no administra nada. Entra con el mismo usuario del chat. Muestra:

- **Accesos** al gateway (200 y 401): sirve para ver si alguien golpea sin `API_KEY`.
- **Despachos** de correo y la **allowlist** de destinatarios.
- **Eventos** de usuario: ingresos, salidas, cambios de clave y cada cambio del catálogo.
- **Cuota de Gemini**: el estado de la clave. Distingue **402** (sin crédito en la cuenta) de **429**
  (límite de ritmo), que es la diferencia entre *hay que comprar crédito* y *hay que esperar*.

---

## 6. Dónde están los secretos

| Secreto | Dónde vive |
|---|---|
| Todos los del servicio | `/etc/recetario.env`, **`root:root`, modo `600`** — lo lee `systemd` como root, **nadie más** |
| Alternativa sin `sudo` | el almacén de config, por `/config` del sitio administrador |
| **Nunca** | el repositorio, el chat, ni un mensaje. `credenciales/` está gitignorada y excluida del despliegue |

Los secretos **se generan en el servidor** y se leen enmascarados.

---

## 7. Dejar el sistema limpio para una demostración

```bash
.venv/bin/python tools/reset_evaluador.py --dry-run      # muestra qué borraría
.venv/bin/python tools/reset_evaluador.py                # borra el rastro del usuario 'evaluador'
```

Borra el historial de conversación, el perfil recordado, los eventos, el correo en la allowlist y los
checkpoints del coordinador de ese usuario. **No** toca la cuenta de login ni el código.

> Lo que un script del servidor **no** puede borrar es el lado del navegador: la cookie de sesión y el
> historial en `sessionStorage`. Para una demostración de verdad limpia, ventana de incógnito.

---

## Dónde sigue esto

| Si ahora necesitás… | Andá a |
|---|---|
| Instalarlo en un servidor nuevo | [`manual_despliegue.md`](manual_despliegue.md) |
| Diagnosticar una falla | [`manual_resolucion_problemas.md`](manual_resolucion_problemas.md) |
| Saber qué puede disparar el modelo | [`manual_agentes.md`](manual_agentes.md) |
| Entender cómo está construido | [`manual_tecnico.md`](manual_tecnico.md) |
