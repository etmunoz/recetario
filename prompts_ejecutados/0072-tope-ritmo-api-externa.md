> **Archivo:** `prompts_ejecutados/0072-tope-ritmo-api-externa.md`
> **Objetivo:** Que el arnés del auditor pueda correr: tope de ritmo propio para la identidad `api-externa`
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 0120 · **Última modificación:** 20261218 0120

# 0072 · El tope de ritmo de la API externa

## Instrucción del PM

> «no puedo levantar https://administradorrecetario.etmk.cl / no me responde»
>
> «desbaneala» · «también hay que excluirla» · «esta IP también va a probar contra la api:
> 190.12.169.139» · «no puedes tú hacerlo por mí?» · «dale, commitea y despliega»

Y, ante la pregunta de hasta dónde subir el tope: **«60/min sólo para api-externa»**.

## Qué se pidió, y qué resultó ser

Empezó como una caída: tres sitios sin responder. **No había ninguna caída.** Los servicios estaban
sanos y respondían 200 desde dentro del VPS; lo que no pasaba era el tráfico de una IP.

La cadena completa, que no se parecía a su causa:

1. El arnés del auditor disparó **34 consultas en un minuto** contra `/v1/chat/completions`.
2. El tope era **20 por usuario cada 60 s**, y todo lo que entra por esa puerta es el mismo usuario
   `api-externa`. **30 de 35 rebotaron con 429.**
3. Esa ráfaga de rechazos la leyó **ModSecurity** como un ataque, y **fail2ban baneó la IP**.
4. El baneo es por IP y por puerto, no por sitio: **los tres sitios** dejaron de responder.

Lo que distinguió el diagnóstico fue una sola observación: **el puerto 22 seguía abierto y el 443
no**. Eso descarta de un golpe «se cayó el servicio» y «se cayó el servidor».

## Lo que importaba decidir, y no era técnico

Subir un tope que frena a alguien es **decisión de producto**, no del agente — es el mismo criterio
de D6 del plan de remediación. Y además mueve directamente la exposición de gasto declarada en
**R-21**: cada consulta que se deja pasar es una llamada a Gemini con la clave del proyecto.

Se le presentaron cuatro opciones al PM con su consecuencia. Eligió la acotada: **60, sólo para esa
identidad**.

## Lo que NO se hizo

- **No se subió el tope general.** El chat y el resto de los usuarios siguen en 20.
- **No se tocó el techo global de 200**, que es el que protege la cuota.
- **No se exentó nada fuera de las jaulas web.** `sshd`, `postgresql`, `ispconfig` y las de correo
  siguen protegiendo igual.
