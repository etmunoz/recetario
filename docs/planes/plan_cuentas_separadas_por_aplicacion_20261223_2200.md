> **Archivo:** `docs/planes/plan_cuentas_separadas_por_aplicacion_20261223_2200.md`
> **Objetivo:** Dar a cada aplicación de la VPS su propia cuenta de sistema, una por vez y sin ventana ciega
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2200 · **Última modificación:** 20261223 2200

# Plan · Una cuenta de sistema por aplicación

**Riesgo que cierra:** [`R-22`](../manuales/manual_riesgos.md) — cuatro aplicaciones con el mismo UID 5009.
**Pedido por:** el PM, el 2026-12-23: *«ENTONCES A agente2, ia_vetdesk_back y demo_agente HAY QUE
CAMBIARLOS A OTROS UID CADA UNO POR SEPARADO.»*

> [!CAUTION]
> **Este plan NO se ejecuta antes del 4 de enero de 2027.** Una de las aplicaciones a mover es
> **`agente2`, el Agente Auditor**: el que evalúa este proyecto para la nota del taller final. El plan
> recrea entornos virtuales y reescribe unidades de systemd, así que tiene **por diseño** una ventana en
> la que algo no levanta. Hacerlo antes sería arriesgar al evaluador para ganar una separación que hoy
> ya está acotada y verificada. Ver R-22, «lo que lo acota hoy».

> [!IMPORTANT]
> **Tres de las cuatro aplicaciones no son de este proyecto.** Este documento es **una entrega**, no una
> autorización: lo escribe el Recetario porque le afecta y porque sus herramientas operan en esa máquina.
> Ejecutarlo en `agente2`, `ia_vetdesk_back` y `demo_agente` **es decisión del PM en cada proyecto**
> (regla de [`AGENTS.md`](../../AGENTS.md): lo que le toca a otro proyecto se escribe como entrega en éste).

## 1 · El diagnóstico, y por qué «cambiar el UID» NO es la operación

Lo medido el 2026-12-23:

```
web6           uid=5009  shell=/bin/false   <- usuario de sitio de ISPConfig
etmkuseretmk2  uid=5009  shell=/bin/bash    <- la cuenta de SSH

/var/www/clients/client1/web6/home/etmkuseretmk2/recetario
/var/www/clients/client1/web6/home/etmkuseretmk2/agente2
/var/www/clients/client1/web6/home/etmkuseretmk2/ia_vetdesk_back
/var/www/clients/client1/web6/home/etmkuseretmk2/demo_agente
```

**ISPConfig ya creó ~20 sitios, cada uno con su cuenta propia.** `agente2.etmk.cl` existe como sitio con
su usuario. Las cuatro aplicaciones comparten el UID **porque se instalaron en el home de `web6`**, no
porque el panel lo imponga.

Entonces:

| Lo que parecía | Lo que es |
|---|---|
| «cambiarle el UID a cada aplicación» | **mover cada aplicación al home de su propio sitio**, donde ya tiene cuenta |

Y **cambiar el UID a mano sería peor**: ISPConfig administra esas cuentas desde su base de datos y
reescribe la configuración del servidor web cada vez que se toca algo en el panel. Un cambio por fuera
queda inconsistente, y la inconsistencia aparece más tarde, cuando nadie la relaciona con esto.

## 2 · Lo que hace falta antes de empezar

- [ ] **Root en el servidor.** La cuenta de SSH no tiene `sudo` y **no puede tenerlo**: comparte UID con
      `web6`, el usuario de sitio, que no está en sudoers (APRENDIZAJES §16). Sin root no se mueve nada.
- [ ] **La auditoría del taller final, entregada y cerrada.**
- [ ] **Respaldo de los cuatro `/etc/<proyecto>.env`**, fuera de la máquina. Son los secretos; si algo
      sale mal en el `chown` no se regeneran solos.
- [ ] **Saber qué puerto usa cada aplicación.** Si dos quedaran en el mismo puerto al reescribir las
      unidades, la segunda no levanta y el síntoma aparece lejos de la causa.

## 3 · El orden, y por qué este y no otro

**Una aplicación por vez, verificando entre medio.** Mover las cuatro juntas hace que un fallo no se
pueda atribuir, que es como una ventana de diez minutos se vuelve una tarde.

| # | Aplicación | Por qué en ese lugar |
|---|---|---|
| 1 | **`demo_agente`** | Es la de menos consecuencia si queda abajo. Es el ensayo real del procedimiento: lo que salga mal acá se corrige antes de tocar algo que importe |
| 2 | **`ia_vetdesk_back`** | Independiente del resto; no la consulta ningún otro proyecto |
| 3 | **`recetario`** | Este proyecto. Se mueve antes que el auditor para que, si el procedimiento tiene un defecto, lo pague el evaluado y no el evaluador |
| 4 | **`agente2`** | **El auditor, al final y sólo con los tres anteriores en verde.** Si algo quedó mal en el procedimiento, ya apareció |

## 4 · Los pasos, por aplicación

Para cada una, con `<app>` y `<sitio>` (el `webN` de su sitio en ISPConfig):

1. **Crear el usuario de shell del sitio** en ISPConfig → *Sitios → Línea de comandos → Usuarios del
   SSH/SFTP*, sobre el sitio de esa aplicación. Sin esto no hay por dónde desplegar después.
2. **Parar la aplicación**: `systemctl stop <app>-*`.
3. **Mover el árbol** a `/var/www/clients/client1/<sitio>/home/<usuario>/<app>`, con `chown -R` al
   usuario del sitio.
4. **Recrear el entorno virtual. No se mueve.** Los ejecutables del venv llevan la ruta **absoluta** en
   el `#!`:
   ```
   #!/var/www/clients/client1/web6/home/etmkuseretmk2/recetario/.venv/bin/python
   ```
   Un venv movido **parece estar** y falla al ejecutarse. Se borra y se rehace desde el
   `requirements.txt` / `pyproject.toml` del proyecto.
5. **Reescribir la unidad de systemd**: `User=`, `Group=`, `WorkingDirectory=` y **todas las rutas de
   `ExecStart`** —incluida la de `uv`, que también vive en el home—. `daemon-reload` y arrancar.
6. **Mover `/etc/<app>.env`** al dueño nuevo: `chown <usuario>:<grupo>`, `chmod 600`. **Comprobar que el
   proceso lo lee**, no que el archivo esté: es el paso que más se da por hecho.
7. **Actualizar el `DEST` del script de despliegue** de ese proyecto, y en el nuestro también
   `tools/reiniciar_servicios.sh`, que deriva el destino de ahí.
8. **Verificar** (ver §5) **antes de pasar a la siguiente**.

## 5 · Qué se verifica, y que no sea una foto

Por cada aplicación, y **las cuatro cosas**, no sólo que el proceso esté:

- [ ] `ps -o uid,args` muestra la aplicación corriendo **con el UID nuevo** —no con el 5009—.
- [ ] Su puerto escucha, y **responde**: un 200 o un 401, **no un 502**. Un puerto abierto no es un
      servicio sano; lo aprendimos midiendo.
- [ ] El proceso **lee su `.env`**: el síntoma de que no lo lee es tardío y silencioso (fallback en RAM,
      login que no persiste).
- [ ] **Ningún proceso del UID viejo quedó vivo**. Si queda uno, la separación no ocurrió: quedó una
      copia corriendo del lado de antes.

Y una advertencia que ya nos costó: **verificar no es sacar una foto.** Algunos servicios tardan ~30 s en
volver y otros no mueren al instante con `SIGTERM`; una sola lectura no distingue «falló» de «está
arrancando». Se espera la condición con un límite (APRENDIZAJES §16).

## 6 · Cómo se vuelve atrás

Por aplicación, mientras no se haya verificado el paso 8:

1. `systemctl stop <app>-*`.
2. Restaurar la unidad anterior (**guardar una copia antes de reescribirla**) y `daemon-reload`.
3. El árbol viejo **no se borra hasta que la aplicación nueva esté verificada y haya pasado un día**.
   Mover es barato; recuperar lo borrado, no.
4. Restaurar `/etc/<app>.env` a su dueño anterior.

**El punto 3 es la regla que hace que este plan sea reversible.** Si el árbol viejo se borra en el mismo
paso en que se mueve, no hay vuelta atrás y la ventana deja de tener fondo.

## 7 · Lo que este plan NO hace, y por qué

- **No cambia ningún UID existente.** ISPConfig administra esas cuentas; se usan las que ya creó.
- **No toca la configuración del servidor web.** Si cada aplicación conserva su puerto, el proxy inverso
  del sitio sigue igual. Si hubiera que cambiar un puerto, eso es **otro plan**.
- **No unifica los despliegues.** Cada proyecto mantiene el suyo; lo único que cambia es el destino.
- **No lo ejecuta el agente.** Necesita root, y tres de las cuatro aplicaciones son de otros proyectos.

## 8 · Qué queda cerrado cuando esto termine

`R-22` pasa de **ABIERTO** a **MITIGADO**, con la evidencia: cada aplicación con su UID propio, y el
`ps -o uid` de las cuatro como prueba. Y la separación deja de depender de que cada script se acuerde de
anclar su patrón: **pasa a sostenerla el sistema operativo**, que es el único que no se olvida.
