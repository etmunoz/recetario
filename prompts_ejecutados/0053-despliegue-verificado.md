> **Archivo:** `prompts_ejecutados/0053-despliegue-verificado.md`
> **Objetivo:** Cerrar el ciclo 3 con la verificación contra producción, y que esa comparación sea repetible
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1945 · **Última modificación:** 20261201 1945

# 0053 · El despliegue verificado, y la comparación que ya no se transcribe a mano

## Instrucción del PM

> «fusiona» · «y despliega el 40»

Y después, la salida del verificador corrida con `sudo` contra el PostgreSQL de producción, pegada
completa en el chat.

## Qué pedía eso

Cerrar el **paso 4 del ciclo 3** —*verificar*—, que llevaba abierto todo el día. El ciclo es
`fusionar → desplegar → reiniciar → verificar`, y hasta acá lo que había era evidencia de que
*debería* estar bien: el archivo correcto en la VPS, el reinicio posterior al despliegue, los puertos
respondiendo. Nada de eso es el dato.
