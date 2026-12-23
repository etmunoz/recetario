> **Archivo:** `prompts_ejecutados/0107-un-reinicio-que-se-puede-ejecutar.md`
> **Objetivo:** El manual mandaba un comando imposible de ejecutar, y el hook ofrecía una salida que no existe
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 2145 · **Última modificación:** 20261223 2145

# 0107 · Un reinicio que sí se puede ejecutar

## Las instrucciones, textuales

> «SOLUCIONALO DE INMEDIATO» —sobre las dos cosas que yo mismo había dejado anotadas: que `jq` no
> está en la máquina, y que `RECETARIO_PERMITIR_MAIN=1` es una excepción que el remoto no honra.

> «NO ENTIENDESD QUE NO ME SEE LA CLAVE???????»

> «DAME UNA ALTERNATIVA»

> «dime como cambiarle la clave a web6 en ispconfig y lo hago»

> «estos: hay 5 de agente2, 8 de ia_vetdesk_back y 3 de demo_agente corriendo ahí mismo no son de
> Recetario.»

## Lo que pedía, y lo que yo hice mal en el medio

El pedido era simple: **que el despliegue se pueda terminar**. El reinicio pedía una clave de `sudo`
que el PM no tenía.

**Le di tres alternativas que eran la misma cosa disfrazada: las tres pasaban por `sudo`.** Y cuando
dijo que no la sabía, en vez de preguntarme por qué hacía falta, le expliqué cómo cambiarla en
ISPConfig — mandándolo a una pantalla que, como se vio después, **cambia la clave de otra entrada de
`/etc/passwd`**. Media hora perdida en el camino equivocado.

Recién cuando ya estaba en el panel fui a mirar la cuenta. **La pregunta correcta no era «¿cuál es la
clave?» sino «¿de quién son estos procesos?»** — y la respuesta, que estaba a un `id` de distancia,
era: nuestros.

Y la última instrucción no fue una pregunta sino **una corrección**: me recordó que en esa máquina
corren otros tres proyectos, uno de ellos **el Agente Auditor**. Tenía razón en subrayarlo: la
herramienta que estaba escribiendo manda señales a procesos.
