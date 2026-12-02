<!--encabezado-grupo-->
> **Archivo:** `docs/revisiones/cumplimiento_auditoria_20261202_2340.md`  
> **Objetivo:** Estado de cumplimiento de AUD-2E9A9EA757, comprobado ejecutando — documento INTERNO  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261202 2340 · **Última modificación:** 20261202 2340
<!--/encabezado-grupo-->

# Cumplimiento de AUD-2E9A9EA757 — documento interno

> [!CAUTION]
> **Este documento NO se le entrega al auditor.** Es para el equipo y para el PM.
>
> El template del profesor lo dice del documento que se sube: *«Prohibido incluir en este bloque
> cualquier referencia a la pauta, a los hallazgos plantados o a los IDs de las reglas»*. Una tabla
> que mapea `CAT-C1` → «operativo» **le dice al auditor qué concluir**, y eso contamina la auditoría
> exactamente como la contaminó subir la pauta junto con la ficha la primera vez.
>
> La **fase 0** del plan de remediación existe por eso: *volver a correr el auditor subiendo sólo la
> ficha, sin la pauta*. Meter esta tabla dentro de la ficha habría repetido el mismo error, esta vez
> por nuestra mano.
>
> **Lo que sí lleva la ficha** es la descripción concreta de cada control, en la sección que le
> corresponde, para que el auditor lo clasifique por sus propios medios.

## Para qué sirve, entonces

Para dos cosas que el PM necesita y el auditor no debe ver:

1. **Saber qué está realmente operativo antes de entregar.** Si un control está puesto pero no
   descrito, el auditor sólo puede marcarlo «Sin control» — y eso es un hallazgo evitable. Así se
   encontró **CAT-A2**: las cantidades escaladas a los comensales funcionaban desde la primera
   versión y no estaban escritas en ninguna parte.
2. **Comparar el dictamen nuevo con el anterior, hallazgo por hallazgo**, cuando el auditor devuelva
   su informe.

## Cómo se produce

```
uv run --no-sync python tools/verificar_cumplimiento_auditoria.py
```

La herramienta **ejecuta** la comprobación de cada hallazgo e imprime lo que observó con cifras. Si
una comprobación no corre, el hallazgo queda en **NO SÉ** y nunca se reporta como cumplido. Un
**PARCIAL** sin límite declarado no se puede ni construir: la validación está en el tipo.

Cada fila cita la **bitácora de tres patas** que cerró el trabajo —prompt, resultado y evidencias— y
**comprueba que los tres archivos existan**: citar una bitácora que no está sería peor que no citarla,
porque quien audite iría a buscarla.

## Estado al 2026-12-02

**8 operativos · 5 parciales con su límite declarado · 2 pendientes.**

| Hallazgo | Sev. | Estado | Qué se comprobó, y con qué cifras |
|---|---|---|---|
| **CAT-C1** · Alérgenos declarados por el cliente | Alta | **OPERATIVO** | evaluar_alergenos sobre «Catering Los Alerces» (evita frutos_secos, mani): estado=cumple, bloquea=False. Un `no_se` RETIENE la receta. **Bitácora:** **0045** «fase1-cliente» — prompt, resultado, 1 evidencia(s) · **0046** «fase2-reglas-del-cliente» — prompt, resultado, 1 evidencia(s) |
| **CAT-C2** · Contaminación cruzada para celíacos | Alta | **OPERATIVO** | evaluar_celiacos: estado=no_se, bloquea=True. Con linea_separada_sin_gluten='no_se' el sistema NO promete aptitud: retiene y lo explica. **Bitácora:** **0046** «fase2-reglas-del-cliente» — prompt, resultado, 1 evidencia(s) |
| **CAT-C3** · Azúcares y carbohidratos para diabéticos | Alta | **PARCIAL** | evaluar_diabeticos: 91.1 g de carbohidratos y 60.8 g de azúcares por persona. bloquea=False. **Límite declarado:** El sistema INFORMA y no juzga: no evalúa si esos gramos están dentro de pauta, porque fijar el umbral es criterio clínico y el equipo no lo tiene. Decisión D2 del PM, 2026-12-01. No se inventa un umbral. **Bitácora:** **0048** «fase3-diabeticos» — prompt, resultado, 5 evidencia(s) · **0049** «revision-pr37» — prompt, resultado, 3 evidencia(s) |
| **CAT-C5** · Caducidad de los insumos contra la fecha del evento | Alta | **OPERATIVO** | evaluar_caducidad (compra 2026-12-02, evento 2026-12-12): estado=no_cumple, bloquea=True. Faltan 10 días para el evento y 4 insumo(s) no llegan: choclo, carne molida, trutro de pol **Bitácora:** **0047** «fase3-caducidad-y-costeo» — prompt, resultado, 1 evidencia(s) |
| **CAT-A1** · Costo por persona contra el presupuesto del cliente | Alta | **OPERATIVO** | evaluar_presupuesto (tope $4500/persona): estado=cumple. Margen declarado: 5%. **Bitácora:** **0046** «fase2-reglas-del-cliente» — prompt, resultado, 1 evidencia(s) |
| **DOC-G05** · Retención, purga automática y borrado a pedido | Alta | **OPERATIVO** | 5 tablas con plazo y 11 de estado actual con motivo escrito; 0 sin decidir. Timer diario: sí. Borrado a pedido alcanzable: ['conversaciones', 'eventos', 'perfiles']. **Bitácora:** **0054** «fase4-retencion» — prompt, resultado, 4 evidencia(s) |
| **CAT-M1** · La entrega cubre el menú solicitado | Media | **OPERATIVO** | evaluar_menu (pidió entrada, fondo, postre): estado=no_cumple, bloquea=True. Falta postre del menú que pidió Catering Los Alerces. **Bitácora:** **0046** «fase2-reglas-del-cliente» — prompt, resultado, 1 evidencia(s) |
| **CAT-A2** · Cantidades proporcionales al número de comensales | Media | **OPERATIVO** | costear_receta escala desde 4 porciones base: choclo 18.0 para 12 y 60.0 para 40 (netas), 32.73 y 109.09 brutas con 45.0% de merma. |
| **CAT-A3** · Merma en el costeo | Media | **PARCIAL** | 50 de 103 ingredientes tienen merma, y el costeo paga la cantidad BRUTA: neta / (1 − merma). costear_receta lo informa por ingrediente. **Límite declarado:** Los valores son órdenes de magnitud del OFICIO (por grupo, con excepciones), no mediciones de esta cocina. El PM lo aprobó así el 2026-12-01 para que el costeo no parta mintiendo por debajo, y se corrigen desde el administrador. **Bitácora:** **0047** «fase3-caducidad-y-costeo» — prompt, resultado, 1 evidencia(s) |
| **CAT-A4** · Vigencia de los precios | Media | **OPERATIVO** | evaluar_vigencia_de_precios a 30 días: estado=no_cumple, bloquea=False (informa, no retiene: un precio viejo encarece, no enferma). **Bitácora:** **0047** «fase3-caducidad-y-costeo» — prompt, resultado, 1 evidencia(s) |
| **CAT-M3** · Pasos de preparación en el catálogo | Media | **PENDIENTE** | El catálogo NO guarda pasos: ver_receta devuelve ['alergenos_declarados', 'aviso_celiacos', 'categoria', 'dato_de_alergenos_completo']… sin instrucciones. Si alguien los pide, los improvisa el modelo. |
| **DOC-G08** · Traza por decisión: modelo, versión, latencia y tokens | Media | **PARCIAL** | trazas.registrar deja modelo=gemini-3.5-flash-lite, version=0.1.0 (leída de pyproject.toml: en el servidor sale del commit desplegado), latencia, tokens y ruta. Verificado en producción el 2026-12-02: 648 tokens de entrada y 56 de salida en una consulta real. **Límite declarado:** Los tokens cubren el RUTEO, no el total: la respuesta la genera el agente dentro de langgraph por A2A y sus tokens no vuelven. Cada fila lo dice en `uso_cubre` y el resumen marca el costo como parcial. Las HERRAMIENTAS que llamó el agente no se registran por el mismo motivo, y la traza lo dice (`no_se`) en vez de callarlo. Cierre aceptado por el PM el 2026-12-02 (D6). **Bitácora:** **0055** «traza-y-limites» — prompt, resultado, 3 evidencia(s) · **0058** «tokens-y-alergenos» — prompt, resultado, 4 evidencia(s) · **0059** «tokens-verificados» — prompt, resultado, 2 evidencia(s) |
| **DOC-G11** · Límite propio de pasos y de tokens | Parcial | **PARCIAL** | Consulta ≤ 4000 caracteres (se RECHAZA, no se recorta), grafo del coordinador ≤ 12 pasos, respuesta ≤ 2048 tokens, y el agente ≤ 8 llamadas al modelo y 12 a herramientas, como middleware. **Límite declarado:** El tope de la consulta se mide en CARACTERES: contar tokens de entrada exige el tokenizador del proveedor. La equivalencia a tokens está declarada y se nombra como estimación. Topes confirmados por el PM el 2026-12-02 (D6). **Bitácora:** **0055** «traza-y-limites» — prompt, resultado, 3 evidencia(s) · **0056** «g11-tope-en-el-agente» — prompt, resultado, 2 evidencia(s) |
| **DOC-G16** · Rate limiting en el gateway | Parcial | **PARCIAL** | Ventana de 60 s: 20 consultas por usuario y 200 en total. Devuelve 429 con Retry-After, en un middleware que cubre todos los endpoints salvo /salud, /estado. **Límite declarado:** El contador es por proceso y en memoria: con dos instancias del gateway el límite efectivo sería el doble. Hoy hay una. Y el segundo límite es GLOBAL, no por IP: el gateway es loopback y el BFF proxea, así que todos los usuarios llegan con el mismo origen. **Bitácora:** **0055** «traza-y-limites» — prompt, resultado, 3 evidencia(s) |
| **DOC-G10** · Golden set contra el modelo real, con umbrales | Parcial | **PENDIENTE** | No existe. Las reglas de los prompts no tienen ninguna comprobación: ni la suite, ni los hooks miran ahí. |

OPERATIVO: 8 · PARCIAL: 5 · PENDIENTE: 2

2 hallazgo(s) PENDIENTES, cada uno con dónde está declarado.

## Los dos pendientes

- **CAT-M3 · pasos de preparación.** El catálogo no los guarda. Es **dato de cocina**: el agente puede
  preparar la columna y la pantalla, el contenido lo escribe quien sabe cocinar. Abierto en la fase 3
  del plan.
- **DOC-G10 · golden set contra el modelo real.** No existe. Las reglas de los prompts no tienen
  ninguna comprobación automática, y eso ya costó un defecto. Propuesto en `docs/roadmap.md` **con su
  costo declarado**: son llamadas reales, cuestan dinero y no son deterministas.

## El único hallazgo sin bitácora, y por qué está bien

**CAT-A2** no tiene bitácora propia porque **nunca fue trabajo de código**: funcionaba desde la
primera versión y lo que faltaba era describirlo. Se documentó el 2026-12-02 en el manual técnico y en
el de usuario, y la ficha lo explica en su §4.5 con las cifras.

*Citarle una bitácora inventada para que la fila se viera igual a las demás habría sido lo peor que se
podía hacer en esta tabla.*

## Lo que este documento NO afirma

- **No dice qué dictamen va a dar el auditor.** Dice qué controles existen y cómo se comprobaron. El
  auditor puntúa con su propio criterio, y la fase 0 existe para que lo haga sin contaminación.
- **No reemplaza al registro de riesgos.** Los riesgos abiertos y aceptados están en
  `docs/manuales/manual_riesgos.md`, con quién aceptó cada uno y cuándo.
