> **Archivo:** `resultados/0030-agente-se-nego-sin-mirar.md`
> **Objetivo:** Resultado — el agente negaba una consulta de alérgeno sin consultar el catálogo
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1500 · **Última modificación:** 20261130 1500

# 0030 · Resultado

## El defecto

```
Usuario : «el mote con huesillo es sin gluten?»
Agente  : «[Agente de Cocina Chilena] Eso no es de cocina chilena.»
```

**El mote con huesillo está en el catálogo** — aparece en la lista vegetariana a $372 por persona, en
la misma sesión. Y la herramienta, si se la llama, devuelve exactamente la respuesta:

```
sin_gluten            = 'no'
alergenos_declarados  = ['gluten', 'sulfitos']
```

**El supervisor ruteó bien.** El motivo que mostró el panel era correcto: *«corresponde al Agente de
Cocina Chilena por tratar restricciones alimentarias y recetas tradicionales»*. El que falló fue el
agente, después de recibir la pregunta que le correspondía.

### Por qué importa más que un fallo cualquiera

De las cuatro consultas de verificación, **ésta era la de seguridad alimentaria**. Quien pregunta «¿el
mote con huesillo es sin gluten?» suele tener una razón para preguntarlo. Y el mote **es de trigo**:
la respuesta correcta es *no*, que es precisamente uno de los hallazgos de este lote.

Y hay una ironía que conviene registrar: **el trabajo de alérgenos funcionaba**. El dato estaba
completo, la clasificación era correcta, el hallazgo del mote era real. Lo que falló fue la frase del
prompt que decidía si la pregunta merecía ser contestada — una pieza que nadie estaba mirando porque
no era parte del cambio.

## La causa

La última regla del prompt decía:

> «Si te preguntan algo que no es de cocina chilena (o una parte de la pregunta no lo es), dilo en una
> frase y no lo respondas»

**La respuesta del agente es esa frase literal.** El modelo clasificó mal la pregunta y se negó, pese
a que la primera regla dice *«usa SIEMPRE las herramientas antes de responder»*: **declaró algo fuera
de alcance sin mirar si estaba dentro**.

Contribuyó la regla de al lado, *«no des consejos dietéticos ni médicos»*: «¿es sin gluten?» se parece
a una pregunta de dieta, y nada decía que no lo es.

## El arreglo

Dos cambios, y el primero es el estructural:

1. **Mirar antes de negarse.** Ahora la regla de alcance empieza por ahí: *antes* de decir que algo
   está fuera de alcance, usar `ver_receta` o `listar_recetas` si la pregunta nombra una receta o un
   ingrediente. El rechazo pasa a ser la **segunda** mitad de la regla, no la primera.
2. **La pregunta de alérgeno es explícitamente suya.** Se nombra el caso concreto —*«¿el mote con
   huesillo es sin gluten?» es exactamente tu trabajo, no una consulta médica»*— y se dice la
   consecuencia: *negarse a contestar si una receta del catálogo contiene un alérgeno es el peor error
   que puedes cometer; quien pregunta eso suele tener una alergia*. Y a la regla de dieta se le agrega
   el límite: no impide decir qué lleva una receta ni si tiene un alérgeno, porque eso es un dato del
   catálogo y no un consejo.

## Lo que NO se puede afirmar de este arreglo

**No está verificado por ejecución, y no voy a decir que lo está.** Es un cambio de *prompt*: la suite
no lo prueba —183 en verde no dicen nada sobre él— y comprobarlo exige correr el modelo de verdad,
que es crédito del PM y no está en mi alcance. Lo que sí está verificado es que **el dato y la
herramienta estaban bien**: el defecto era del prompt, no del catálogo.

La verificación la hace el PM repitiendo esa consulta en producción después de desplegar. Si el agente
vuelve a negarse, el arreglo no sirvió y hay que cambiar de enfoque —por ejemplo, que la regla de
alcance deje de ser una instrucción y pase a ser una comprobación en el código del nodo.

## Lo que quedó bien, medido en las capturas

| Consulta | Resultado |
|---|---|
| «recomiéndame recetas sin gluten» | **44**, ordenadas por costo, ninguna con gluten |
| «qué lleva el charquican» (sin tilde) | encontró **Charquicán** |
| «tienen algo vegetariano?» | **33** exactas, sin las 5 con manteca |
| «el mote con huesillo es sin gluten?» | ❌ el defecto de arriba |

## Verificación

| Cifra | Comando |
|---|---|
| 183 pruebas en verde, 10 saltadas | `.venv/bin/python -m pytest -q` |
| El dato correcto que el agente no fue a buscar | `evidencias/0030-agente-se-nego-sin-mirar/el_defecto.txt` |

## Al roadmap

**Las reglas del prompt no tienen ninguna comprobación.** Este defecto vivía en una frase de
`prompts.py`, y ni la suite ni CI ni los hooks miran ahí. Un juego chico de consultas contra el modelo
real —diez preguntas con su respuesta esperada, corrido a mano antes de un despliegue que toque un
prompt— habría encontrado esto antes que el PM.
