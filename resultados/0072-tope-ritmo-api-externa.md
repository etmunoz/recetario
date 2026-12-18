> **Archivo:** `resultados/0072-tope-ritmo-api-externa.md`
> **Objetivo:** Resultado del tope de ritmo propio para la API externa
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 0120 · **Última modificación:** 20261218 0120

# 0072 · El tope de ritmo de la API externa · resultado

## Lo medido, que es de donde sale todo

Del log de ModSecurity en el VPS, no de una suposición:

| | |
|---|---|
| Peticiones a `/v1/chat/completions` | **35**, todas con `User-Agent: AgenteAuditorIA/1.0 (+auditoria-local)` |
| Cuándo | **34 en el mismo minuto** (00:51), 1 en el siguiente |
| **429** · límite de frecuencia | **30** |
| 400 · cuerpo inválido | 2 |
| 501 · 408 | 1 y 1 |
| **200** | **1** |

**La auditoría completa dio 1 de 35.** No falló el agente: falló el tope, justo en el caso para el
que se abrió la puerta hace unas horas.

Y una corrección que vale la pena dejar escrita: al principio atribuí el baneo a mis propias
peticiones de verificación. **El log dice que ninguna fue mía** — las 35 eran del auditor. La
hipótesis era razonable y era falsa, y lo decidió el dato.

## El cambio

Un tope por identidad, declarado, en `src/api/limites.py`:

```python
USUARIO_API_EXTERNA = "api-externa"
MAX_POR_USUARIO_ESPECIAL = {
    USUARIO_API_EXTERNA: int(os.environ.get("RITMO_MAX_API_EXTERNA", "60")),
}
```

El tope general sigue en **20** porque está dimensionado para **una persona escribiendo**; la API
externa la usa **un programa**. Son dos cosas distintas y ahora el código lo dice.

Medido contra el código nuevo:

```
api-externa          · 34 seguidas -> pasaron 34
un usuario del chat  · 34 seguidas -> pasaron 20   (sin cambios)
```

El techo global de 200 sigue mandando por encima de la excepción: es el que protege la cuota de
Gemini, que es dinero.

## La prueba que más importa, y no es la del tope

`test_la_identidad_exenta_es_la_misma_que_usa_la_api_externa`.

El tope se busca por una cadena —`api-externa`— y quien la manda es **otro módulo**
(`src/canales/api_externa.py`). Si alguien renombra la identidad allá, acá **no falla nada**: el
tope simplemente deja de aplicarse, el auditor vuelve a comer 429, y nadie entiende por qué.

Es *una lista mantenida a mano al lado de lo que enumera*, que es el defecto que más veces costó
tiempo en este proyecto. La prueba ata las dos puntas.

## El efecto de segundo orden, que fue peor que el 429

Los rechazos no son gratis. La ráfaga de 429 la leyó ModSecurity como un ataque y fail2ban baneó la
IP, lo que dejó **los tres sitios** sin servicio para quien probaba — no sólo la API.

**El síntoma no se parecía a la causa:** parecía que el sistema se había caído. Lo que lo distinguió
fue que **el puerto 22 seguía abierto y el 443 no**, y que desde dentro del VPS los tres sitios
respondían 200/302/200.

Se resolvió exentando las dos IP del equipo en las dos jaulas **web** (`modsecurity`,
`apache-escaneos`), con respaldo previo de los dos `.conf`. **Esa exención es deuda con fecha de
vencimiento** y quedó anotada como tal en R-21: son IP domésticas, cambian, y mientras estén
declaradas esas direcciones no tienen protección de fuerza bruta en el frente web.

## Verificación

| Qué | Resultado |
|---|---|
| Suite | **549 pruebas en verde**, 10 omitidas |
| Las del tope | 5, con **4 mutaciones** que fallan como deben |
| Recuento de riesgos | coincide con los 21 declarados |
| Los tres sitios, desde la máquina del PM | 302 · 200 · 200, de vuelta |

## Lo que queda abierto

| Qué | Dónde |
|---|---|
| No hay **tope de gasto** por clave, sólo de frecuencia | **R-21**, abierto |
| La exención de fail2ban se quita al terminar la evaluación | **R-21**, anotado con su motivo |
| La clave vigente es débil y pasó por el chat: hay que rotarla | pendiente del PM |
