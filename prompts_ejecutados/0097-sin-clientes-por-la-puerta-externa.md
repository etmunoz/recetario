> **Archivo:** `prompts_ejecutados/0097-sin-clientes-por-la-puerta-externa.md`
> **Objetivo:** Que el agente no busque clientes cuando la consulta entra por la interfaz programática
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261222 2300 · **Última modificación:** 20261222 2300

# 0097 · Sin clientes por la puerta externa

## La instrucción, textual

> «dale, ataca lo de las herramientas de cliente en la puerta externa»

## De dónde salió

No de un informe: **de verificar el despliegue anterior contra producción**. La misma consulta
—«Necesito un menú para 50 personas»— devolvió **dos respuestas distintas**. A veces el agente iba a
buscar un evento de 50 personas entre los clientes registrados; cuando lo hacía, el guardrail de
salida reemplazaba la respuesta y quien preguntaba recibía **una negativa sobre datos de clientes que
no había pedido**. El resto de las veces armaba el menú del catálogo, bien.

## Lo que había que decidir

El guardrail **hacía lo correcto**: los datos de cliente no salen por la puerta externa. El problema
era de **calidad de respuesta**, no de seguridad, y eso cambia qué tipo de arreglo corresponde.
