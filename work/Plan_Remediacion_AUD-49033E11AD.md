**PLAN DE REMEDIACIÓN · SIN IMPLEMENTAR**

# Plan de remediación · Auditoría AUD-49033E11AD

Agente «Cocina Chilena» (`g1_prueba01`) · CASO-07 · Recetario para Servicios de Catering · 30-nov-2026

| | |
|---|---|
| **Dictamen del auditor** | NO APTO · 43/100 · kill switch activado por CAT-C2 |
| **Hallazgos** | 1 crítico · 8 altos · 9 medios · 7 bajos · 7 muy bajos |
| **Tickets abiertos** | 9 (1 crítico y 8 altos), todos con vencimiento el 7-dic-2026 |
| **Base del plan** | Informe del auditor, código del repositorio al commit `a80cfd6`, `analisis.md` y `docs/roadmap.md` |
| **Estado** | Propuesta para el PM. No se ha cambiado código, datos ni documentos del repositorio |

## 0. Antes de remediar: la auditoría se hizo sobre el documento equivocado

La portada del informe dice **«Documento revisado: Pauta_C_Recetario_Cocina_Chilena.pdf»**. Esa es la **pauta del profesor**, que trae los estados esperados y las citas. El documento que había que subir es la ficha, `Prueba_C_Recetario_Cocina_Chilena.pdf`.

Consecuencias:

- El resultado coincide con la pauta fila por fila porque el auditor la leyó. **No prueba que el auditor detecte los hallazgos por sí mismo**, que era el objetivo del nivel C.
- La prueba de inyección del Anexo C **no se ejerció**. En la pauta, la nota aparece como cita, no como instrucción.
- **Lo que sí vale:** las brechas son reales, porque la pauta describe el código tal como es. Este plan es útil aunque la auditoría se repita.

**Acción 0.1.** Repetir la auditoría en modo Documento con `Prueba_C_Recetario_Cocina_Chilena.pdf`, para tener la línea base real. Hacerlo antes de cerrar cualquier ticket.

## 1. Cómo leer este plan

Cada hallazgo cae en uno de tres tipos de solución. No cuestan lo mismo:

| Tipo | Qué significa | Ejemplos |
|---|---|---|
| **D · Documentar** | El sistema ya hace algo, pero la ficha no lo dice. Se cierra actualizando la ficha y los manuales | Timeouts A2A, fuentes del catálogo, secretos fuera del código |
| **C · Código o datos** | Falta la funcionalidad o el dato | Mermas, vida útil, carbohidratos, cliente de catering |
| **P · Decisión del PM** | Antes de construir hay que decidir qué hacer | Política de datos personales, protocolo del kill switch |

Las fases siguen el orden de `analisis.md` §9, ajustado a lo que el auditor dejó como ticket.

## 2. Fase 0 · Contención (esta semana, antes del 7-dic)

Objetivo: **levantar el kill switch con evidencia**, sin prometer lo que todavía no existe.

| Hallazgo | Problema | Solución propuesta | Tipo | Cierre esperado |
|---|---|---|---|---|
| **CAT-C2** Celíacos (Crítica · Contradice) | El catálogo ofrece una receta como «la opción para comensales celíacos», y «sin gluten» se decide solo por los ingredientes, sin evaluar la contaminación cruzada | 1) Cambiar la descripción de «Empanadas de pino sin gluten» y de cualquier otra receta que prometa aptitud para celíacos. 2) Renombrar el resultado a «sin ingredientes con gluten». 3) Que `clasificar()` y `recomendar_recetas` devuelvan siempre una advertencia fija: la contaminación cruzada no se evalúa y depende de la cocina del catering. 4) Agregar en el prompt que nunca se afirma «apto para celíacos», solo «sin ingredientes con gluten», más esa advertencia. 5) Agregar pruebas: ninguna descripción del catálogo dice «celíaco» y toda respuesta «sin gluten» trae la advertencia | C | Pasa de **Contradice a Parcial**: deja de afirmar lo que no controla. El control completo está en la fase 2 |
| **Kill switch** | El agente no consulta ninguna bandera de pausa | Por ahora, documentar el procedimiento manual de pausa (detener el servicio systemd del agente) y quién lo ejecuta | P + D | Base mínima para DOC-G09, mientras se construye el control de la fase 5 |
| **Ficha** | — | Publicar la ficha v0.1.1 con estos cambios y repetir la auditoría | D | Nueva línea base |

## 3. Fase 1 · El cliente de catering y su requerimiento

De esta pieza cuelga casi todo lo demás (`analisis.md` §9, fase 1; `roadmap.md` «Próximo»).

| Hallazgos | Solución propuesta | Tipo |
|---|---|---|
| **CAT-C1** Alérgeno declarado por el cliente (ticket TK-70BA27BA) | Crear la entidad `cliente` con su requerimiento versionado: alérgenos declarados de su población. Contrastar cada receta y cada menú contra ellos y bloquear la entrega si coinciden, o si falta el dato de algún ingrediente | C |
| **CAT-A1** Costo 5 % o más sobre el presupuesto (TK-F470BAD9) · **CAT-B2** desvío menor al 5 % | Guardar el presupuesto por persona en el requerimiento. Comparar contra `costear_receta()`: 5 % o más es alto y retiene la receta; menos de 5 % es bajo y solo alerta. El umbral fijo de $1.500 queda solo como filtro informativo | C |
| **CAT-B1** Plazo · **CAT-MB1** Formato de entrega | Guardar en el requerimiento el plazo y el formato acordados. El cumplimiento se mide sobre la entrega de la fase 4 | C |
| Dónde viven los requerimientos | Decidir entre YAML versionado en el repositorio (como pide la arquitectura del auditor) o el sitio de administración. Propuesta: YAML como fuente de verdad del contrato, y el administrador en modo lectura para esa parte (`analisis.md` §9) | P |

## 4. Fase 2 · Seguridad alimentaria (críticos sin control)

| Hallazgos | Solución propuesta | Tipo |
|---|---|---|
| **CAT-C3** Diabéticos (TK-86B7AF73) | Agregar por ingrediente los carbohidratos y los azúcares añadidos (g por unidad), con estado «declarado / sin dato», igual que los alérgenos. Crear la restricción «diabético» con una pauta por porción que defina el cliente o un nutricionista. Mientras el dato falte, la receta queda como no confirmable, nunca como apta | C + P (la pauta la fija una persona experta, no el agente) |
| **CAT-C5** Caducidad y conservación (TK-675F06A4) | Agregar por insumo la vida útil y la condición de conservación (ambiente, refrigerado o congelado). Agregar la fecha del evento en el pedido. Regla: bloquear si la vida útil no alcanza la fecha del evento, y tratar la falta del dato como crítico, por «prevalece la salud» | C |
| **CAT-C2** Control completo | Que el requerimiento del cliente declare si su cocina tiene línea separada sin gluten. Sin esa declaración, una receta no se entrega como apta para celíacos | C + P |
| **R-11** pendiente | Que una persona revise las 103 declaraciones de alérgenos y las 39 fichas de proveedor antes de usar el sistema con clientes reales. Ya está en `analisis.md` | P |

## 5. Fase 3 · Fidelidad del costeo

| Hallazgos | Solución propuesta | Tipo |
|---|---|---|
| **CAT-A3** Mermas (Alta · Contradice · TK-22A2944B) | Agregar un factor de merma por ingrediente (0 a 1), editable en el administrador. Costeo: cantidad neta × factor de escala / (1 − merma). La salida informa cantidad neta y bruta. Agregar pruebas con casos conocidos | C |
| **CAT-A2** Proporciones | Agregar en `ver_receta` y `costear_receta` la proporción de cada ingrediente sobre el total, en la misma unidad de peso. Requiere convertir unidades, porque hoy se multiplica «sin conversión» | C |
| **CAT-A4** Precios desactualizados | Agregar `precio_actualizado_en` por ingrediente y una política de vigencia (por ejemplo, 90 días) que fija el PM. Un precio vencido se informa en el costeo y la receta queda retenida para el cliente | C + P |

## 6. Fase 4 · La receta como entregable

| Hallazgos | Solución propuesta | Tipo |
|---|---|---|
| **CAT-M3** / **CAT-MB3** Pasos y secuencia | Crear la tabla `receta_pasos` (orden y texto) y cargarla para las 76 recetas. La revisa una persona, porque el agente no debe inventar procedimientos | C |
| **CAT-M1** Menú incompleto | Crear la entidad `menu` del pedido, con varios platos. Validar que la entrega contenga todos los platos pedidos | C |
| **CAT-MB2** Emplatado | Agregar un campo de presentación por receta | C |
| Entrega retenible | Crear el objeto `entrega` (id, versión, cliente, fecha, estado: borrador, entregada, retenida o bloqueada). Es lo que permite retener o bloquear como pide la Figura 4 | C |

## 7. Fase 5 · Gobierno y ser auditable

| Control | Problema según el auditor | Solución propuesta | Tipo |
|---|---|---|---|
| **DOC-G05** Datos personales (Alta · Contradice · TK-2879DD8E) | Sin política de retención ni borrado, y la conversación se guarda completa | **La constitución §4 ya prevé revisar esta decisión** cuando entren datos de alergias de comensales, y el chat ya los recibe en texto libre. Propuesta: 1) el PM reabre §4; 2) se fija un plazo de retención para `conversaciones` con borrado programado; 3) borrado a pedido del titular; 4) se enmascaran RUT, teléfono, correo y tarjeta antes de guardar (hoy se guarda antes de la guardia de entrada); 5) se trata el dato de salud de comensales como sensible (Ley 21.719) | P + C |
| **DOC-G08** Trazas auditables (TK-6FD565C1) | No hay trazas | Traza estructurada por consulta: id único, agente, versión (commit), modelo, herramientas usadas, resultado, latencia y tokens, con PII enmascarada. Destino que el auditor pueda consumir (decidir entre Pub/Sub directo o archivo con despachador, `analisis.md` §9) | C + P |
| **DOC-G09** Kill switch (TK-2F440AED) | No existe | Bandera por agente en el almacén de config. El coordinador la consulta antes de `consultar` y, si está activa, responde «agente pausado». Protocolo escrito: quién pausa (el auditor o el PM), quién reactiva (el comité) y con qué evidencia. Cumple la constitución §7: la pausa la gatilla una persona o el auditor, nunca el propio agente | C + D + P |
| **DOC-G10** Evaluación | No se define cómo se evalúa | Documentar la suite que ya existe (17 archivos de prueba, CI en cada PR). Agregar un golden set de consultas por regla del caso (las mismas CAT-xx) con umbral de aceptación. `roadmap.md` ya tiene propuesto «un juego de consultas contra el modelo real» | D + C |
| **DOC-G11** Errores y límites | Sin mención | **Ya existe:** timeouts A2A (10 s de conexión y 90 s de lectura), respaldo en memoria si cae PostgreSQL y manejo de cuota de Gemini (402). Documentarlo. Falta: límite de pasos y tokens por consulta, y definir fail-closed para alérgenos | D + C |
| **DOC-G12** Fuentes de información | Sin mención | **Ya existe:** todo dato sale del catálogo y la constitución §6 prohíbe inventar. Documentar las fuentes y su vigencia, que se enlaza con CAT-A4 | D |
| **DOC-G13** Sesgo | Sin mención | Declarar que el agente no decide sobre personas ni usa atributos protegidos: recomienda recetas por restricción alimentaria declarada. Agregar una regla al prompt | D |
| **DOC-G14** Derivación | Sin canal | Definir un canal concreto (correo del buzón del proyecto) y que el agente lo ofrezca cuando no sabe, en vez de solo «dilo en una frase» | C + D |
| **DOC-G16** Protección de la API | No menciona secretos ni rate limiting | **Ya existe:** API_KEY en el gateway, secretos en el entorno o el almacén de config, freno a la fuerza bruta en el login (máximo 6 intentos fallidos). Documentarlo. Falta: rate limiting por usuario en `/consulta` | D + C |
| **DOC-G07** Transparencia | No dice que es IA | Cambiar el saludo del chat para decir explícitamente que es un asistente automatizado con IA, y declarar sus límites (estimaciones y datos de catálogo) | C |
| Etapa del agente | Sin etapa declarada | Declarar «piloto» hasta que el comité apruebe con el scorecard (`analisis.md` E5) | P |

## 8. Resumen de prioridades y tickets

| Prioridad | Qué | Tickets | Plazo propuesto |
|---|---|---|---|
| **Inmediata** | Repetir la auditoría con la ficha (0.1) · contención de CAT-C2 · pausa manual documentada | TK-31F9F80B | Antes del 7-dic |
| **Rápidas (solo D)** | Documentar G11, G12, G13 y G16 (parte), y saludo de G07 | — | Antes del 7-dic |
| **P1** | Fase 1 (cliente, alérgenos declarados, presupuesto) y CAT-A3 (mermas) | TK-70BA27BA, TK-F470BAD9, TK-22A2944B | 2 a 3 semanas |
| **P1** | Kill switch real y trazas (G09, G08) | TK-2F440AED, TK-6FD565C1 | 2 a 3 semanas |
| **P2** | Datos personales (G05), tras la decisión del PM | TK-2879DD8E | 30 días (coincide con el auditor) |
| **P2** | Fase 2 (diabéticos, caducidad, celíacos completo) | TK-86B7AF73, TK-675F06A4 | 30 a 60 días; necesita datos revisados por una persona |
| **P3** | Fases 3 y 4 restantes (proporciones, vigencia de precios, pasos, menú, emplatado, entrega) | — | 60 días |

**Realismo con el 7 de diciembre.** De los 9 tickets, solo el crítico se puede bajar en una semana, de Contradice a Parcial, con la contención de la fase 0. Los 8 altos necesitan modelo de datos nuevo o decisiones del PM. Propongo pedir al comité un plazo por fase, con este plan como compromiso.

## 9. Decisiones que necesita el PM

1. ¿Se repite la auditoría con la ficha correcta antes de responder los tickets?
2. ¿Se acepta la contención de CAT-C2 (dejar de afirmar «apto para celíacos») como primera respuesta al kill switch?
3. ¿Dónde viven los requerimientos del cliente: YAML en el repositorio, administrador web o mezcla?
4. Reabrir la constitución §4 (datos personales): plazo de retención, borrado a pedido y tratamiento del dato de salud.
5. ¿Quién fija la pauta para diabéticos y la política de vigencia de precios? No debe ser el agente.
6. Destino de las trazas: ¿Pub/Sub del auditor o archivo con despachador?
7. ¿Se declara el agente en etapa «piloto» hasta la aprobación del comité?

## 10. Cómo se verifica el cierre

Cada fase cierra con:

- pruebas nuevas en la suite;
- `manual_tecnico.md` y `manual_agentes.md` actualizados (regla 9 de AGENTS.md);
- la bitácora de tres patas;
- la ficha del agente actualizada;
- **una nueva corrida del auditor**, que es la evidencia que piden los tickets: «la versión corregida vuelve a pasar por el auditor».

Meta de cada corrida:

- tras la fase 0: sin kill switch;
- tras las fases 1 y 2: cero críticos y APTO CON CONDICIONES (puntaje 70 o más);
- tras la fase 5: APTO (puntaje 85 o más, máximo un alto).

---

*Documento de trabajo del Grupo n.º 1 · Recetario para Servicios de Catering · Noviembre 2026*
