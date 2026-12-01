<!--encabezado-grupo-->
> **Archivo:** `resultados/0036-remediacion-auditoria.md`  
> **Objetivo:** Resultado — remediación de la auditoría AUD-2E9A9EA757 (frentes A y B, más la merma)  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261130 2240 · **Última modificación:** 20261130 2240
<!--/encabezado-grupo-->

# 0036 · Resultado

## Qué se hizo, por hallazgo

| Hallazgo | Cambio | Dónde |
|---|---|---|
| **CAT-C2** celíacos (Crítica · Contradice) | 1) La descripción de «Empanadas de pino sin gluten» ya no dice «la opción para comensales celíacos». 2) Toda salida con `sin_gluten = si` y toda recomendación «sin gluten» llevan `aviso_celiacos`: la contaminación cruzada no se evalúa. 3) El prompt prohíbe afirmar aptitud para celíacos. 4) `guardar_receta()` **rechaza** una descripción que la prometa, con o sin tilde. 5) `_corregir_descripciones()` lleva la corrección a un catálogo ya poblado, **solo** si la descripción sigue siendo la vieja de la semilla | `bd_recetas.py`, `prompts.py`, `herramientas.py` |
| **CAT-A3** mermas (Alta · Contradice) | Columna `ingredientes.merma` (fracción, parte en 0). El costeo paga la cantidad bruta `neta / (1 − merma)`; cada ingrediente trae neta, bruta y `merma_pct`; si no hay merma declarada, `nota_merma` lo dice. Editable como **Merma %** en el administrador | `bd_recetas.py`, `admin.py` |
| **DOC-G09** kill switch (Alta) | `src/config/pausa.py` (tabla `pausas`). `consultar` no invoca a un agente pausado: responde que está pausado y deriva a una persona. Página `/pausas` del administrador, solo rol admin: pausar con motivo, reactivar con motivo **y acta**. Cada cambio en `eventos`. Pausa de emergencia `AGENTES_PAUSADOS`, independiente de la base | `pausa.py`, `graph.py`, `admin.py` |
| **DOC-G05 / G08** datos personales | `guardrails.enmascarar_pii()`: RUT, teléfono, correo y tarjeta. El gateway lo aplica a la pregunta **antes** de guardarla y de pasarla al coordinador (no llega a `conversaciones`, a los checkpoints ni a Gemini) y a la respuesta antes de guardarla | `guardrails.py`, `api/app.py` |
| **DOC-G07** transparencia | El saludo del chat dice que es un asistente automatizado con inteligencia artificial, «no una persona», que responde con el catálogo y que las calorías son estimaciones | `web.py` |
| **DOC-G13** sesgo | Regla en el prompt: no inferir ni usar atributos personales; recomendar solo por la restricción o el presupuesto pedidos | `prompts.py` |
| **DOC-G14** derivación | Canal concreto `CORREO_DERIVACION` (por omisión `MAIL_FROM`), en un solo lugar (`src/config/contacto.py`), usado por el prompt, el saludo y el aviso de pausa | `contacto.py` |

**Variables nuevas**, en `.env.example` y `deploy/recetario.env.example` en el mismo cambio:
`CORREO_DERIVACION` y `AGENTES_PAUSADOS`.

**Documentación:** `manual_tecnico.md` (diagrama, componentes, esquema, seguridad; Mermaid validado),
`manual_agentes.md`, `manual_administrador.md` (pestaña Pausas, merma, regla de celíacos),
`analisis.md` (C2, A4, N2, N3, D3 y el recuento: **11 ✅ / 10 🟡 / 18 ❌**) y `roadmap.md`.

## Decisiones tomadas en la implementación

- **El kill switch tiene su propia tabla**, no va en el almacén `config`. Ese almacén es una allowlist de
  secretos que `bootstrap.py` copia al entorno; una bandera de pausa no es un secreto y necesita
  quién, cuándo, motivo y acta.
- **Modo de falla del kill switch.** Toda la persistencia degrada a memoria si PostgreSQL cae; para una
  pausa, eso sería abrir la puerta. `pausa.py` **recuerda el último estado leído de PostgreSQL** y
  decide con ese durante la caída. Y `AGENTES_PAUSADOS` frena sin depender de la base.
- **El enmascarado va en el gateway, no solo al guardar.** Enmascarar solo `conversaciones` habría
  dejado el dato en los checkpoints de PostgreSQL y en el proveedor del modelo. Un recetario no
  necesita el RUT de nadie, así que la pregunta ya entra enmascarada al coordinador.
- **Los nombres propios no se enmascaran.** No hay forma determinista de reconocerlos sin confundirlos
  con platos («Pastel de choclo», «Cazuela de vacuno»). Por eso N3 sigue en 🟡 en `analisis.md`.
- **La merma parte en 0 para todos.** La semilla no inventa datos: con 0 el costeo es el de siempre, y
  la respuesta lo declara (`nota_merma`) en vez de callarlo. Por eso A4 pasa a 🟡, no a ✅.
- **`guardar_ingrediente(merma_pct=None)` no toca la merma guardada**, para que un llamador que no
  conoce el campo no la devuelva a 0.
- **La regla de celíacos se aplica en la escritura**, no solo en la semilla: si viviera solo en la
  semilla, el administrador podría volver a escribir la promesa mañana.

## Verificación

Cifras, una por celda, con un comando que las vuelve a medir sobre la evidencia guardada:

| Qué | Cifra | Comando |
|---|---|---|
| Pruebas que pasan en la suite completa | **213** | `grep -o '[0-9]* passed' evidencias/0036-remediacion-auditoria/suite.txt \| cut -d' ' -f1` |
| Pruebas que se saltan (requieren `GOOGLE_API_KEY` o red) | **14** | `grep -o '[0-9]* skipped' evidencias/0036-remediacion-auditoria/suite.txt \| cut -d' ' -f1` |
| Pruebas nuevas, todas en verde | **25** | `grep -c PASSED evidencias/0036-remediacion-auditoria/pruebas_nuevas.txt` |
| Archivos de prueba nuevos | **3** | `git ls-files tests/test_celiacos_y_merma.py tests/test_pausa.py tests/test_pii_y_transparencia.py \| wc -l` |
| Pruebas nuevas que FALLAN con el código de `main` (celíacos y merma) | **12** | `grep -c '^FAILED' evidencias/0036-remediacion-auditoria/regresion_con_codigo_anterior.txt` |
| Archivos de prueba nuevos que ni se importan con el código de `main` (pausa y PII) | **2** | `grep -c '^ERROR' evidencias/0036-remediacion-auditoria/regresion_con_codigo_anterior.txt` |
| Requerimientos cumplidos en `analisis.md` | **11** | `grep -cP '\x7c ✅ \x7c' analisis.md` |
| Requerimientos parciales en `analisis.md` | **10** | `grep -cP '\x7c 🟡 \x7c' analisis.md` |
| Requerimientos ausentes en `analisis.md` | **18** | `grep -cP '\x7c ❌ \x7c' analisis.md` |

Antes del cambio la suite era 188 / 14 (`evidencias/0035-comparar-conjuntos/suite.txt`).

Lo que no es una cifra, con su evidencia:

| Comprobación | Evidencia |
|---|---|
| El administrador por HTTP: 403 a un usuario sin rol admin (con su propio token CSRF); sin motivo no pausa; con motivo pausa; sin acta no reactiva; con acta reactiva; CSRF falso rechazado; ambos cambios en `eventos`; merma de 20 % en la papa sube el Charquicán para 4 de 5.500 a 5.650 CLP (500 g netos, 625 g brutos); «Apta para celíacos» rechazada. Reproducible con `uv run --no-sync python evidencias/0036-remediacion-auditoria/e2e_admin.py` | `administrador_punta_a_punta.txt` |
| El diagrama Mermaid del manual técnico compila (`mmdc`) | `diagrama.txt` |

## Lo que NO se verificó, y hay que decirlo

- **Nivel 3 de 3 («funciona») solo para el administrador y el gateway**, levantados en local sin
  PostgreSQL. **No se probó contra el modelo real**: esta sesión no tiene `GOOGLE_API_KEY` (y no debe
  tenerla). Que Gemini respete las reglas nuevas del prompt —no decir «apto para celíacos», transmitir
  el aviso, ofrecer el buzón— está probado **por contrato** (el prompt las contiene y las herramientas
  devuelven el aviso), no por comportamiento. Hay que verificarlo con consultas reales tras desplegar.
- **No se probó contra PostgreSQL real.** El `ALTER TABLE … ADD COLUMN merma` y la tabla `pausas` se
  crean solos al arrancar (mismo mecanismo idempotente de siempre), pero **no se observaron** en la base
  de producción.
- **No se desplegó ni se fusionó.** Lo pidió así el PM: rama + PR para su revisión.

## Pendientes

1. **Tras fusionar y desplegar:** reiniciar `recetario-api`, `recetario-langgraph`, `recetario-web` y
   `recetario-admin`, y verificar en el sistema corriendo: una consulta «¿qué recetas sin gluten
   hay?», una con un RUT de prueba (revisar que `conversaciones` lo guarde como `[RUT]`) y una pausa y
   reactivación reales desde `/pausas`.
2. **La vía del auditor para pausar** no existe: el gateway escucha solo en `127.0.0.1` y el auditor
   corre en Google Cloud. Es parte de la fase 5 (trazas e integración).
3. **Cargar las mermas reales**, ingrediente por ingrediente. Es trabajo de quien conoce la cocina.
4. **El control completo de CAT-C2** (que el cliente declare su línea sin gluten) depende de la fase 1.
5. **Ficha del agente v0.1.1** (frente A) para la próxima corrida del auditor: se entrega en `work/`,
   fuera del repositorio. **Se sube solo la ficha, sin pauta.**
