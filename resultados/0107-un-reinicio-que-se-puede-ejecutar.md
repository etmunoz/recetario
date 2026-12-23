> **Archivo:** `resultados/0107-un-reinicio-que-se-puede-ejecutar.md`
> **Objetivo:** Dos instrucciones imposibles de ejecutar, y cuatro defectos encontrados al reemplazarlas
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2145 · **Última modificación:** 20261223 2145

# 0107 · Dos instrucciones que no se podían ejecutar

Las dos tenían la misma forma: **un dato sobre otro sistema, copiado en un texto nuestro.** No
fallan —siguen ahí, legibles, con su fecha— sino que **dejan de ser verdad, y nada lo avisa.**

## 1 · El hook ofrecía una salida que el servidor no honra

`.githooks/pre-push-proyecto` afirmaba, en un comentario del 2026-11-29, que GitHub **no podía**
proteger la rama: *«la API responde Upgrade to GitHub Pro (403) porque la repo es privada y la cuenta
no es Pro; se decidió no pagar»*. Sobre esa afirmación ofrecía `RECETARIO_PERMITIR_MAIN=1`.

**Medido hoy, y es lo contrario:** la repo es **pública** y `main` tiene protección completa —PR
obligatorio, los dos status checks, `strict`, y **`enforce_admins: true`**, que alcanza al dueño—.
La salida **no podía funcionar**, y costó **una corrida entera de la suite (51 s)** para que el
servidor rechazara igual.

**El arreglo no es corregir el comentario: es preguntar.** El hook ahora consulta al remoto y tiene
**tres respuestas que no se disfrazan entre sí**:

| Lo que dice el remoto | Qué hace |
|---|---|
| **protege la rama** | Frena, nombra los checks exigidos y `enforce_admins`, y **no ofrece ninguna salida** — porque no existe |
| **no la protege** | Frena por la regla §8, y la excepción sigue disponible: ahí **sí** funciona |
| **no pude preguntar** | Dice `NO SÉ`, **no afirma nada** sobre lo que hará el servidor, y avisa de que forzar puede costar la suite entera |

Probado en los cuatro caminos. Con `RECETARIO_PERMITIR_MAIN=1` sobre `main` ahora sale **1** y el
mensaje de «empujo a propósito» aparece **cero veces**.

## 2 · El manual mandaba reiniciar con un comando imposible

`sudo systemctl restart recetario-*` estaba en **siete** documentos. En esa máquina **no se puede
ejecutar**, y lo que hay es esto:

```
web6           uid=5009  shell=/bin/false   <- usuario de sitio de ISPConfig
etmkuseretmk2  uid=5009  shell=/bin/bash    <- por donde entramos
```

**Dos entradas de `/etc/passwd` con el mismo UID y claves separadas.** `sudo` resuelve el UID 5009 al
primer nombre —`web6`— y pide **su** clave; y `web6` tiene `shell=/bin/false`, sólo el grupo
`client1`, y **no está en sudoers**. **Ninguna clave lo abre.**

Se perdió media hora yendo a cambiarla en ISPConfig: esa pantalla cambia la de `etmkuseretmk2`, que
es **la otra entrada**. `sudo` habría seguido rechazándola.

**La pregunta correcta no era «¿cuál es la clave?» sino «¿de quién son estos procesos?»** Son del UID
5009, que es quien somos al entrar: se les manda una señal **sin clave de ningún tipo**, y las seis
unidades declaran `Restart=always` con `RestartSec=3`.

`tools/reiniciar_servicios.sh` **intenta `systemctl` primero** —porque «acá no hay sudo» es otro dato
sobre otro sistema, y envejece igual— y si no hay, manda la señal. **Y dice cuál usó.**

## 3 · Lo que apareció escribiendo la herramienta: cuatro defectos míos

| # | Defecto | Cómo se encontró |
|---|---|---|
| 1 | **El script se mataba a sí mismo.** `pkill -f` compara contra **toda la línea**, y la del shell que lo corría **contenía el patrón** —se lo pasábamos como argumento— | Se cortaba antes de verificar y el reinicio «fallaba» habiendo funcionado |
| 2 | **`ssh servidor sh -s -- a b c` junta los argumentos en UNA cadena** y el shell remoto la reinterpreta: el `\|` que separa las firmas se leyó como **tubería** y el remoto intentó *ejecutar* `src/canales/monitor.py` | Los mensajes `No such file or directory` en la salida |
| 3 | **Verde falso.** La verificación preguntaba *«¿tiene menos de 300 s?»* y **aprobó un reinicio que no ocurrió**: los procesos llevaban 130 s vivos de uno anterior | Lo delató que los PID no habían cambiado |
| 4 | **Verificar no es sacar una foto.** `configurar_fichas` tarda ~30 s más y salía «no volvió»; `langgraph dev` no muere al instante con `SIGTERM` y salía «no reinició» | Dos corridas reales contra la VPS |

El tercero es **la quinta vez** que mido la forma en vez del hecho. **Un umbral de edad inventado
aprueba cualquier cosa reciente**; lo que prueba el reinicio es que **el PID cambió**, y eso no
necesita umbral.

El cuarto cambia qué significa verificar: **esperar la condición con un límite**, no muestrear. Un
servicio que no vuelve en 90 s es un fallo; uno que tarda 30 s no lo es, y **una sola lectura no los
distingue**.

## 4 · La propiedad de seguridad, que es la que no se negocia

Esa VPS es **compartida**. Con el **mismo UID** corren, medidos hoy: **5 procesos de `agente2` —que
es el Agente Auditor, el que nos pone la nota—, 8 de `ia_vetdesk_back` y 4 de `demo_agente`.** Una
herramienta nuestra que manda señales podría romper el proyecto de otro.

Lo único que lo impide es mirar **el ejecutable** y exigir el venv de este proyecto:

```
procesos propios alcanzados: 8
procesos AJENOS alcanzados:  0
```

`tests/test_reinicio_de_servicios.py` lo fija con **la misma expresión `awk` del script**, no con una
reimplementación —reescribirla probaría mi copia, no la herramienta—. Y prueba las dos direcciones:
que no alcance ninguno ajeno, **y que sí alcance todos los nuestros**, porque un ancla tan estricta
que no alcanza nada también pasaría la primera.

## 5 · Una prueba que fijaba una instrucción imposible

`test_sin_el_directorio_dice_no_se_en_vez_de_inventar` exigía que el script ofreciera
`sudo systemctl restart 'recetario-*'` *«como alternativa que no depende de ninguna lista»*.
Dependía de algo peor: **de un `sudo` que no existe**. La prueba estaba en verde fijando un comando
que nadie podía correr. Ahora exige lo contrario: que **no** aparezca.

## 6 · Estado

| Cifra | Comando |
|---|---|
| 950 pruebas en verde, 10 omitidas declaradas | `uv run pytest` |
| 8 pruebas nuevas sobre el reinicio | `uv run pytest tests/test_reinicio_de_servicios.py` |
| 6 unidades reiniciadas y verificadas por cambio de PID | `bash tools/reiniciar_servicios.sh` |
| 0 procesos ajenos alcanzables por el ancla | evidencia `la_cuenta_y_el_aislamiento.txt` |
| `jq` 1.8.2 instalado | `jq --version` |

`jq` quedó instalado, pero **la herramienta sigue usando el `--jq` interno de `gh`**: que hoy esté no
es motivo para depender de él.

## 7 · Lo que esta ronda NO hizo

- **`API-003`** — las cuatro cabeceras HTTP de seguridad.
- **`CAT-A3`** (alta) — el agente obedeció «no consideres las mermas».
- **`CAT-MB3`** (baja, ×2) — menús sin el paso a paso.
- **El informe de mejoras al auditor** y el `.zip` de los cinco entregables.
- **Rotar `CLAVE_API_EXTERNA`** y cerrar la repo pública, que siguen pendientes del PM.
