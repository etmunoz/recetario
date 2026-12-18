> **Archivo:** `prompts_ejecutados/0074-suite-hermetica-sin-clave.md`
> **Objetivo:** Que la suite corra igual con `.env` y sin él — verde en local y rojo en CI es el peor estado
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 0240 · **Última modificación:** 20261218 0240

# 0074 · La suite, hermética también respecto del modelo

## Instrucción del PM

> «Dale con el 79» · y al ver por qué CI estaba en rojo: **«Arréglalos entonces»**

## Cómo apareció

Al ir a fusionar el PR #79 se miró CI por primera vez en la sesión. Estaba **en rojo**, y no por
ese cambio: **los PR #80, #81 y #82 también lo estaban, y se habían fusionado sin mirarlo.**

Eso es lo primero que hay que decir, porque es el hallazgo real: no es que CI haya fallado hoy, es
que llevaba fallando y **se fusionó cuatro veces por encima**. Un control que falla siempre es un
control que se ignora, y éste ya se estaba ignorando.

## Qué fallaba

Cuatro pruebas de `tests/test_limites_y_traza.py`, todas por lo mismo:
`src/coordinador/graph.py` construye el cliente de Gemini **al importarse**, y desde
`langchain-google-genai` 3.x esa construcción **exige una clave**. Sin ella revienta con
`ValidationError` antes de que la prueba llegue a su primera línea.

En una máquina de desarrollo pasaba porque `dotenv` lee el `.env`, que tiene la clave real. **CI no
tiene `.env`.** Verde en local, rojo en el servidor — y la regla 2 del proyecto dice que la suite es
*hermética por construcción*.

## Lo que NO se arregló, y por qué

La segunda comprobación roja —`cifras de la documentación`— sale `2` (NO SÉ) porque el verificador
vive en `etmunoz/ingenieria`, que es **privado**. Hacerlo correr en CI exige un token: es una
decisión del PM sobre un secreto y sobre una dependencia entre repositorios, no una corrección
técnica. **No se tocó**, y queda informado.
