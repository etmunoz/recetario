<!--encabezado-grupo-->
> **Archivo:** `prompts_ejecutados/0036-remediacion-auditoria.md`  
> **Objetivo:** Instrucción recibida — aplicar el plan de remediación de la auditoría AUD-2E9A9EA757  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261130 2240 · **Última modificación:** 20261130 2240
<!--/encabezado-grupo-->

# 0036 · Remediación de la auditoría AUD-2E9A9EA757

## Contexto

El Agente Auditor del taller (UAI × Xerax) auditó al agente «Cocina Chilena» en modo Documento
(corrida `g1_prueba02`, informe `AUD-2E9A9EA757`, 1-dic-2026 00:06): **NO APTO · 51/100**, kill switch
activado por **CAT-C2** (celíacos, *Contradice*) y 8 tickets con vencimiento el 8-dic-2026. Sobre ese
informe se escribió `Plan_Remediacion_AUD-2E9A9EA757.md` (en `work/`, fuera del repositorio), con tres
frentes: A (ficha), B (código acotado) y C (funcionalidad nueva por fases).

## Instrucción, tal como se dio

> Toma el plan de remediación y aplica las mejoras.

## Decisiones del PM antes de empezar

Se le preguntó al PM lo que el plan dejaba abierto. Respuestas:

| Pregunta | Respuesta |
|---|---|
| Alcance | **Frentes A + B + merma** (CAT-A3 adelantada). El frente C completo no: necesita datos revisados por una persona experta |
| Protocolo del kill switch | **Pausa** un usuario con rol admin, o el auditor cuando exista su integración; **reactiva solo un admin**, con motivo y la referencia al acta del comité |
| Canal de derivación (DOC-G14) | **El buzón `recetario@etmk.cl`** |
| Entrega en el repositorio | **Rama + commit + push + PR** para su revisión. Sin fusionar ni desplegar |

## Alcance

- **B1 · CAT-C2:** contención de celíacos (descripción, aviso de contaminación cruzada, prompt, regla
  en el administrador).
- **B2 · DOC-G07:** el saludo del chat declara la IA y sus límites.
- **B3 · DOC-G13:** regla de no usar atributos personales en el prompt.
- **B4 · DOC-G09:** kill switch por agente, con el protocolo decidido.
- **B5 · DOC-G05/G08:** enmascarado de RUT, teléfono, correo y tarjeta en el gateway.
- **DOC-G14:** derivación al buzón del proyecto.
- **CAT-A3:** merma por ingrediente en el costeo.
- **Frente A:** ficha del agente v0.1.1 para la próxima auditoría (en `work/`, fuera del repositorio).
