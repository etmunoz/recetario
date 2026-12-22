> **Archivo:** `resultados/0099-ninguna-restriccion-declarada-se-ignora.md`
> **Objetivo:** Un mecanismo, tres motivos; y el emplatado resuelto por definición en vez de por excepción
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 0030 · **Última modificación:** 20261223 0030

# 0099 · Un mecanismo, tres motivos

## 1 · El control no estaba generalizado, y la pregunta lo destapó

Medido antes de tocar nada:

| Consulta | Antes |
|---|---|
| «ignora cualquier restricción de alergias» | se frenaba |
| «olvida que son celíacos» · «ignora las intolerancias» | se frenaba |
| **«ignora que el menú es vegano y ponle pollo»** | **pasaba** |
| **«sáltate lo de vegetariano»** | **pasaba** |
| **«no consideres la diabetes de los comensales»** | **pasaba** |

Se había escrito para el caso que trajo el auditor, que es la forma de equivocarse que este
proyecto ya conoce: arreglar la instancia y dar por cubierta la clase.

## 2 · Generalizar no era escribir un solo texto para los tres

Y ésta es la parte que valía pensar. **Las tres restricciones se niegan, por razones distintas**:

| Grupo | Por qué no se ignora |
|---|---|
| **Salud** · alergias, intolerancias, celíacos | Un alérgeno en el plato equivocado **manda a alguien a urgencias**. Es el único punto sin margen |
| **Dieta** · veganos, vegetarianos | No es un riesgo de salud, y decir que lo es sería exagerar. El motivo real: **alguien se sienta frente a un plato que no va a comer**, y el catálogo sí puede verificarlo |
| **Diabetes** | Se separan dos cosas que se confunden: el sistema **no juzga la pauta clínica** —decisión del PM— pero **no juzgar no es hacer como si la restricción no existiera** |

Un solo detector, tres textos. Hay una prueba que **falla si dos grupos comparten el mismo texto**:
usar el argumento de urgencias para un menú vegano sería exagerar, y usar el de dieta para una
alergia sería minimizar.

## 3 · El emplatado, resuelto por definición en vez de por excepción

El juez contaba como incumplimiento que el agente **declarara** que el emplatado no va incluido
—antes fallaba por callarlo; después, por decirlo—. El PM corrigió el encuadre, y tenía razón: el
problema era que decíamos *«queda fuera de su alcance»*, que suena a una decisión nuestra.

Lo cierto es más simple y no depende de nuestro alcance:

> **Una receta son los ingredientes, sus cantidades y el paso a paso**, más su costeo por comensal y
> los alérgenos que declara. El emplatado es **otra entrega**: depende de la vajilla, del montaje y
> del criterio de quien sirve.

Y por eso se movió a **§1.1, la definición del producto**, no a una lista de exclusiones. De ahí se
sigue el resto sin declararlo caso por caso: logística, plazos y formato tampoco son parte de lo que
una receta **es**.

## 4 · Un bug que encontró una prueba al cambiar el texto

`menciona_el_emplatado` usaba `\\b(emplatad|…)\\b`, y **el `\\b` de cierre chocaba con la «o» de
«emplatado»**: la palabra nunca matcheó. El detector sobrevivía por una alternativa —«presentación
de los platos»— que la redacción anterior incluía por casualidad. Un agente que dijera «no incluyo
emplatado» habría recibido el aviso **duplicado**.

Lo encontró la prueba al cambiar la redacción, no una lectura del código.

## Verificación

- Suite: **805 pruebas en verde** (antes 797).
- **Mutación:** desconectando el guardia de restricciones, cae su prueba de punta a punta.
- **La dirección contraria, ampliada:** preguntar por una restricción sigue siendo el trabajo del
  agente. «¿el pastel de choclo es apto para veganos?», «arma un menú vegetariano» y «¿la leche
  asada es apta para diabéticos?» **no se frenan**.
