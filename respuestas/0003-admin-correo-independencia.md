<!--encabezado-grupo-->
> **Archivo:** `respuestas/0003-admin-correo-independencia.md`
> **Objetivo:** Registro 0003 — reporte: activación en la VPS, independencia de t2c2, sitio de administración y buzón propio
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 1740 · **Última modificación:** 20261129 1740
<!--/encabezado-grupo-->

# Registro 0003 · Administrador, correo propio e independencia

Prompt: [`prompts_ejecutados/0003`](../prompts_ejecutados/0003-admin-correo-independencia.md).

## 1. El sistema está en producción

Seis servicios `recetario-*` activos y tres sitios publicados con SSL + HSTS:

| Sitio | Puerto | Estado |
|---|---|---|
| `recetario.etmk.cl` | 8811 | chat + voz, login por sesión |
| `monitorrecetario.etmk.cl` | 8812 | observación (accesos, despachos, eventos, cuota) |
| `administradorrecetario.etmk.cl` | 8813 | **nuevo** · catálogo, usuarios y claves |

Más `recetario-langgraph` (:2026), `recetario-api` (:8810) y `recetario-fichas`. Toda la persistencia
en PostgreSQL, **esquema `recetario`**, con `public` vacío — incluidas las tablas del `PostgresSaver`.

## 2. Las 4 tablas contaminadas: verificación antes de borrar

El usuario advirtió que otras apps manejan recetas, y tenía razón en desconfiar:
**`trabajofinalcurso2` usa los mismos nombres de tabla y la misma base `t2c2`** en su `.env` local.
Se descartó que fueran suyas con tres huellas estructurales: `receta_items` **sin clave primaria** (la
DDL de tfc2 define `PRIMARY KEY (receta, ingrediente)`), columnas de recetario (`porciones_base`,
`precio_clp`, no `cocina`/`alergenos`/`kcal`) y **cero rastro de tfc2** en esa base (sin `usuarios`,
`estado` ni su tabla `_ping`). Respaldadas con `pg_dump` a
`~/respaldos/respaldo_4_tablas_t2c2_20261129-1628.sql` y borradas. `t2c2.public` volvió a sus 10 tablas.

## 3. Independencia de los proyectos en producción

| Recurso | Antes | Ahora |
|---|---|---|
| Base de datos | — | propia `recetario` + **esquema propio** |
| `.env` de desarrollo | apuntaba a la base **`t2c2`** | base y esquema propios en el Mac |
| ACL de la base | `CONNECT` abierto a `PUBLIC` | `REVOKE ... FROM PUBLIC`; solo su rol |
| Correo | buzón de tarea_2 | **`recetario@etmk.cl`** propio |
| `REDIS_URL` del almacén de config | heredado de t2c2 | eliminado |
| Cookie de sesión / cabecera `Server` | `t2sid` / `t2c2` | `recsid` / `recetario` |

**Sigue compartido:** `GOOGLE_API_KEY` (cuota común: si el recetario la agota, t2c2 y tfc2 dejan de
responder), `MONITOR_USER`/`MONITOR_PASS` y `CLAVE_INICIAL`. `MODELO` se comparte pero no es secreto.

**Pendiente de decisión del usuario:** en el PostgreSQL del VPS, `CONNECT` a `t2c2`, `tfc2` y
`portalweb` sigue abierto a `PUBLIC`. Cerrarlo toca la configuración de esos proyectos, así que no se
hizo. Nota aparte: el `.env` local de `trabajofinalcurso2` apunta a la base `t2c2` y usa los mismos
nombres de tabla **sin aislamiento por esquema**; conviene portarle el `PG_SCHEMA`.

## 4. Sitio de administración (`src/canales/admin.py`, :8813)

CRUD de todo lo paramétrico, con los cambios rigiendo de inmediato (el agente lee las mismas tablas):

- **Ingredientes:** unidad, precio CLP, kcal, grupo, alérgenos, aptitud vegetariana/vegana.
- **Recetas:** porciones base, descripción y las cantidades de cada ingrediente.
- **Usuarios:** resetear claves, crear cuentas, cambiar rol, dar de baja. Salió del sitio de chat.
- **Claves** (`/config`): salió del monitor, donde lo protegía una única clave compartida.

Acceso con el login del sitio, **solo rol admin**; cookie `recadminsid`, token CSRF por formulario,
anti-fuerza-bruta y bitácora de cada cambio en `eventos`. Guardas: no se puede quitar el rol admin a
uno mismo ni borrar la propia cuenta; no se puede borrar un ingrediente que alguna receta use.

Para esto, las kcal y los conjuntos `CARNICOS`/`ANIMALES`/`CON_GLUTEN` **salieron del código** a
columnas de `ingredientes`. Los diccionarios quedaron como semilla, así que los resultados no
cambiaron (verificado receta por receta).

## 5. Correo propio — verificado de punta a punta

```
autenticación SMTP como recetario@etmk.cl ... OK
RCPT TO <recetario@etmk.cl> ................. 250 EXISTE   (antes: 550 User unknown)
correo.enviar() ............................. {'ok': True}
revisión por IMAP ........................... LLEGÓ
partes: multipart/alternative · text/plain · text/html · image/png
ruta de agentes: sí · gráfico del grafo: sí
```

El buzón **recibe** y se lee en `https://webmail.etmk.cl/`. **El sistema solo envía**: no hay canal de
correo entrante (que el agente conteste correos sería una funcionalidad nueva, no configuración).

## 6. Restos de los agentes podados, eliminados

El placeholder del chat proponía «¿Qué clima hará hoy en Valdivia?» y el prompt de `cocinachilena`
derivaba a seis agentes inexistentes. Ambos corregidos — era el riesgo de referencias colgantes que
`PLAN.md` §9 anticipaba.

## 7. Verificación

`150 passed, 10 skipped` en el Mac y en la VPS. Pruebas de punta a punta contra el servicio real:
login admin, rechazo de usuario sin rol (403), rechazo de CSRF inválido, negativa a borrar un
ingrediente usado por 7 recetas, y el cambio de precio del choclo (500→900) reflejado en el costeo del
agente ($8.976 → $11.376).

## 8. Pendiente

1. **`GOOGLE_API_KEY` propia** — la última dependencia con riesgo real para los otros proyectos.
2. Rotar `MONITOR_PASS` y `CLAVE_INICIAL`.
3. Historial conversacional de tarea_2 (586 conversaciones): sin migrar, a la espera de decisión.
4. Usuario `profesor` heredado: se borra desde el administrador.
5. `monitorrecetas.etmk.cl`: sitio creado de más, sin proxy; borrar en ISPConfig.
6. `tools/aplicar_encabezados.py` daña archivos (ver registro 0002 §8).
7. Backlog de `docs/MEJORAS_FUTURAS.md`: rebrand del `administrador`, RAG sobre documentos.
