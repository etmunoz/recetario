<!--encabezado-grupo-->
> **Archivo:** `docs/manuales/manual_resolucion_problemas.md`  
> **Objetivo:** Manual de resolución de problemas — síntoma, causa y arreglo  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261129 2355 · **Última modificación:** 20261129 2355
<!--/encabezado-grupo-->

# Manual de resolución de problemas — Recetario para Servicios de Catering

**Proyecto:** `etmunoz/recetario`
**Autor:** Fabio Durán · Gustavo Reyes · Ezequiel Muñoz
**Audiencia:** quien tiene algo que **no funciona** y necesita saber qué mirar primero.
**Contesta:** algo falló, ¿qué hago?
**Fecha de creación:** 2026-11-29
**Última actualización:** 2026-12-02 — cuánto tarda una consulta, medido: 3,2 s en marcha, 6,9 s tras un reinicio, y el caso del despliegue con cambio de esquema. Antes: primera versión, sembrada con las fallas que ya ocurrieron de verdad.

---

## Antes de leer

Está ordenado por **síntoma**, que es lo único que se tiene cuando algo falla. Cada entrada dice el
síntoma, la causa real y el arreglo.

Todas las entradas salen de una falla que **ya pasó**. No hay casos hipotéticos.

**Lo que NO está en este manual:**

- Las trampas a conocer **antes** de empezar a programar → [`../APRENDIZAJES.md`](../APRENDIZAJES.md)
- Las reglas y sus mecanismos → [`../reglas/reglas_desarrollo.md`](../reglas/reglas_desarrollo.md)
- Cómo instalar u operar → [`manual_despliegue.md`](manual_despliegue.md) · [`manual_administrador.md`](manual_administrador.md)

---

## Lo primero, siempre: los cuatro comandos

```bash
# 1) ¿están arriba los servicios?
systemctl is-active recetario-langgraph recetario-fichas recetario-api recetario-web recetario-monitor recetario-admin

# 2) ¿responde el gateway?
curl -s http://127.0.0.1:8810/salud                                      # {"estado":"ok"}

# 3) ¿protege el gateway?
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8810/agentes   # 401 (correcto sin API_KEY)

# 4) ¿qué commit está corriendo?
cat recetario/.desplegado
```

Si los cuatro están bien, el problema está arriba: en el proxy, en el navegador, o en el modelo.

---

## 1. El agente no responde nada

### El modelo devuelve 402

**Causa:** la cuenta de Gemini **no tiene crédito**. No es un límite de ritmo: es saldo.

**Arreglo:** comprar crédito en la cuenta de la API. El sistema lo informa en vez de fallar en
silencio, y el **monitor** lo muestra en el estado de la cuota.

> **402 y 429 no son lo mismo**, y confundirlos cuesta tiempo: **402** es *no hay plata*, **429** es
> *vas muy rápido, esperá*. El primero no se arregla esperando y el segundo no se arregla pagando.

### El modelo devuelve 429

**Causa:** límite de ritmo de la API.

**Arreglo:** esperar. Si es sostenido, bajar la frecuencia de consultas.

### No hay `GOOGLE_API_KEY`

**Síntoma:** el sistema levanta, el chat abre, y los agentes no contestan.

**Arreglo:** ponerla en `/etc/recetario.env`, **o** por el sitio de administración en `/config`, que
no necesita `sudo`. Recordá que **el entorno gana** sobre el almacén de config.

---

## 2. El gateway responde 401

**Causa esperada:** falta el header `X-API-Key`. **Esto es correcto**, no una falla: es la prueba de
que el gateway está protegido.

**Cuándo sí es un problema:** si el **chat web** recibe 401. Entonces la `API_KEY` que tiene el BFF no
coincide con la del gateway, porque uno de los dos se reinició con un entorno distinto.

**Arreglo:** reiniciar los dos juntos con `bash tools/reiniciar_servicios.sh` (reinicia las seis y verifica). Si tienes sudo en el servidor, `sudo systemctl restart recetario-api recetario-web` hace lo mismo para esas dos; **la cuenta de SSH del proyecto no lo tiene** — ver la nota al final.

---

## 3. Los datos no se guardan

**Síntoma:** el historial, los usuarios o el catálogo se pierden al reiniciar.

**Causa:** no hay `PG_DSN`, o PostgreSQL no es alcanzable. Cada almacén **degrada a memoria volátil**
para que el sistema siga operando — a propósito —, pero **no persiste nada**.

**Cómo confirmarlo:** el log del gateway, en la primera `/consulta`, dice `[coordinador] checkpointer:
postgres` cuando sí está durable.

**Arreglo:** revisar `PG_DSN` en `/etc/recetario.env` y que PostgreSQL esté arriba. Después,
`bash tools/reiniciar_servicios.sh`.

### Y un caso que parece el mismo y no lo es: el login

Si PostgreSQL cae, el login **sigue funcionando** contra una caché de solo lectura, pero **rechaza**
altas, cambios de rol y resets de clave. Es deliberado: si aceptara escrituras en memoria, una caída
reinstauraría la `CLAVE_INICIAL` para todos. Ver
[`ADR-0002`](../decisiones/ADR-0002-persistencia-unica-postgresql.md).

---

## 4. Error de PostgreSQL: «no schema has been selected to create in»

**Causa:** se ejecutó `SET search_path` **antes** de que el esquema existiera. El orden importa:
primero `CREATE SCHEMA IF NOT EXISTS`, después `SET search_path`.

**Arreglo:** ya está resuelto en `src/memoria/almacen.py`, en ese orden. Si aparece, es que algún
código nuevo abrió una conexión sin pasar por ese motor — **pasala por `Almacen`**.

> **Y lo más importante de esta sección:** las tablas de este proyecto van en la base `recetario` **y
> en el esquema `recetario`** (`PG_SCHEMA`). **Nunca en `public`.** La instancia del servidor es
> compartida y está en producción: una corrida de pruebas con un `.env` heredado ya escribió cuatro
> tablas en el `public` de otro proyecto. De ahí viene el esquema propio y el
> [`tests/conftest.py`](../../tests/conftest.py) que vacía `PG_DSN` para toda la suite.

---

## 5. `recetario-langgraph` tarda o no arranca

**Causa esperada:** el primer arranque es lento. `recetario-fichas` y `recetario-api` **esperan** a
que `:2026/ok` responda, por su orden de dependencias.

**Arreglo:** esperar y volver a mirar con `systemctl is-active`. Si no levanta nunca,
`journalctl -u recetario-langgraph -n 50`.

### Un agente no aparece en el catálogo del coordinador

**Causa:** `A2A_GRAFOS_LOCALES` no lo incluye. Tiene que listar **todos** los agentes.

**Arreglo:** agregarlo en `/etc/recetario.env` y reiniciar `recetario-api`.

---

## 6. El dictado por voz no funciona

**Causa:** la Web Speech API funciona principalmente en **Chrome y Edge**.

**Arreglo:** usar uno de esos, dar permiso de micrófono, o escribir con el teclado — que siempre está
disponible.

---

## 7. El correo no llega

**Causa más frecuente:** el destinatario **no está en la allowlist**. El sistema lo rechaza a
propósito y registra el intento como `rechazado_allowlist`.

**Arreglo:** registrar el destinatario primero. Se ve y se administra desde el **monitor**.

**Si está en la allowlist y no llega:** falta `SMTP_PASS`. El despacho queda registrado como
`no_configurado`, que es distinto de un rechazo.

---

## 8. El despliegue se niega a correr

Las tres negativas son **controles, no fallas**. Cada mensaje dice qué hacer:

| Mensaje | Qué pasa | Arreglo |
|---|---|---|
| *hay cambios SIN COMMITEAR que este deploy subiría* | la VPS correría código que no está en ningún commit | commitear, o descartar |
| *el commit todavía no está en `origin/<rama>`* | lo que corre no se podría reconstruir desde la repo | pushear |
| *este clon no tiene los hooks activos* | sin hooks no corrió el revisor de secretos ni la suite | `bash tools/instalar_hooks.sh` |

> **No uses `--no-verify` ni `--permitir-sucio` para pasar de largo.** La regla §8 lo prohíbe, y
> `--no-verify` apaga **también** el control de secretos.

---

## 9. El commit o el push se frenan solos

| Mensaje | Causa | Arreglo |
|---|---|---|
| `COMMIT FRENADO -- estás en «main», que es rama protegida` | la regla §8: todo entra por PR | `git switch -c <rama>` y commitear ahí |
| `PUSH FRENADO -- apunta a una rama protegida` | igual, del lado del push | publicar la rama y abrir el PR |
| `COMMIT FRENADO -- posible secreto` | el revisor encontró algo con forma de clave | si es un valor real, **no lo commitees**: va al entorno. Si es un marcador legítimo, anotá la línea con el comentario `permitido-secreto` |
| `gitleaks no miró nada` | Docker no está corriendo | no bloquea: el revisor local sí corrió. El aviso dice sobre qué motores es el verde |

### Las comprobaciones devuelven «NO SÉ»

**Causa:** falta `ingenieria.python` apuntando a un Python ≥3.10, o el revisor de secretos no está
declarado.

**Arreglo:** `bash tools/instalar_hooks.sh`, que configura las dos cosas.

> **«NO SÉ» no es un verde.** Significa que la comprobación **no miró nada**. Un hook que no protege
> no se distingue de uno que sí, salvo porque lo dice.

---

## 10. Las pruebas pasan en una máquina y no en otra

**Causa:** la suite es hermética por construcción —`tests/conftest.py` vacía `PG_DSN`—, así que una
diferencia suele ser de versión de Python o de dependencias.

**Arreglo:** `uv sync` y correr con `uv run pytest -q`. **No hay CI**: la suite corre en la máquina de
quien empuja, con un solo Python. Eso es una limitación declarada, no un detalle.

---

## 11. Un script falla con un error raro de `dotenv`

**Síntoma:** `AssertionError` dentro de `find_dotenv`.

**Causa:** el script se está ejecutando **por `stdin`** (por ejemplo, un *heredoc*), y `find_dotenv`
camina la pila de llamadas y se topa con algo que no es un archivo.

**Arreglo:** `load_dotenv(".env")` con la ruta explícita, en vez de `load_dotenv()`.

---

## 12. Una cookie de sesión no se guarda

**Síntoma:** el login no persiste en una prueba automatizada.

**Causa:** la cookie es `Secure`, y el navegador **no la guarda sobre `http://` plano**.

**Arreglo:** probar por HTTPS, o manejar las cookies a mano en la prueba.

---

## 13. «Una consulta tardó muchísimo» — cuánto es normal, medido

| Cuándo | Cuánto tarda | Medido |
|---|---|---|
| **En marcha normal** | ~**3,2 s** | 2026-12-02, dos consultas seguidas en producción |
| **La primera tras un reinicio** | ~**6,9 s** | ídem. `_coordinador()` construye el grafo en la primera consulta: import diferido, pool de PostgreSQL, checkpointer |
| **La primera tras un despliegue que CAMBIA EL ESQUEMA** | **puede ser muchísimo más**: se midió **82 s** una vez | 2026-12-02, el despliegue que creó la tabla de trazas y corrió los `ALTER` contra el PostgreSQL **compartido** |

**Qué hacer:** si una consulta tardó mucho y fue **la primera después de un despliegue**, repetirla. Si
la segunda vuelve a tardar, ahí sí hay algo que mirar.

**Dónde verlo sin adivinar:** el monitor (`:8812`) muestra la latencia de las últimas decisiones, con
las que **no** la tienen contadas aparte. Y por línea de comandos, con el entorno del servicio:

```bash
.venv/bin/python -c "from src.memoria import trazas; print(trazas.resumen())"
```

**Lo que NO se sabe:** los 82 s se midieron **una sola vez** y era la primera consulta de ese
despliegue. La causa es hipótesis —el trabajo de esquema sobre una instancia compartida— y **no está
confirmada**. Lo que sí está medido es que en marcha normal son 3 segundos. *Antes del 2026-12-02
nadie tenía ninguno de estos números: no había regresión, no había instrumentación.*

## Dónde sigue esto

| Si ahora necesitás… | Andá a |
|---|---|
| Las trampas a conocer antes de empezar | [`../APRENDIZAJES.md`](../APRENDIZAJES.md) |
| Reiniciar, actualizar, usuarios y claves | [`manual_administrador.md`](manual_administrador.md) |
| Instalar desde cero | [`manual_despliegue.md`](manual_despliegue.md) |
| Qué puede y qué no puede hacer el modelo | [`manual_agentes.md`](manual_agentes.md) |

## Reiniciar los servicios, sin `sudo`

> **Si no tienes `sudo` en esta máquina, no es un error tuyo:** la cuenta de SSH comparte el UID con `web6`, el usuario de sitio de ISPConfig, que no está en sudoers ni va a estarlo. Para reiniciar usa `bash tools/reiniciar_servicios.sh`, que intenta `systemctl` y, si no hay sudo, manda la señal a los procesos propios —son del mismo UID— y **verifica por cambio de PID** que cada unidad volvió.
