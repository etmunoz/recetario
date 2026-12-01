> **Archivo:** `resultados/0039-buzon-enmascarado.md`
> **Objetivo:** Resultado — el kill switch verificado, y el enmascarado que borraba el canal de derivación
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 2159 · **Última modificación:** 20261201 2159

# 0039 · El sistema se borraba su propio buzón

## El kill switch funciona

Pausado `cocinachilena` desde `/pausas`:

```
usuario: como se hace el pebre?
agente : El Agente de Cocina Chilena está pausado por un control de seguridad
         y no está respondiendo consultas por ahora. Si necesitas ayuda,
         escribe a [CORREO].

traza  : guardia_entrada → supervisor → agente_pausado → guardia_salida
origen : pausado
```

Reactivado con motivo y acta, la misma pregunta devuelve la receta completa. **Corta y levanta.**

Y en la respuesta de vuelta se ven funcionando **solas** dos cosas de este mismo día: la nota de
`ficha_proveedor` sobre el aceite y el aviso de celíacos. Ninguna se la pidió nadie.

## El defecto

> *«Si necesitas ayuda, escribe a **[CORREO]**.»*

**El sistema se borró su propio canal de derivación.** Dos controles del **mismo** cambio (PR 25)
chocando:

| | |
|---|---|
| **DOC-G05/G08** | enmascara los correos de la respuesta |
| **DOC-G14** | publica un correo en la respuesta |

Y chocan **justo en el mensaje donde alguien necesita ayuda humana**: un agente pausado es, por
definición, el momento en que el canal de derivación importa.

**Sólo aparece ejerciéndolo.** Las pruebas del PR 25 cubrían el enmascarado y cubrían la pausa, cada
uno por su lado. El choque vive en la intersección, y la intersección no se prueba sola.

## El arreglo

La dirección del proyecto **no es dato personal de nadie**: es el canal publicado del servicio, y su
razón de ser es estar a la vista. Se exime del enmascarado, leyendo del entorno **en cada llamada**
(`CORREO_DERIVACION`, `MAIL_FROM`, `SMTP_USER`) para que cambiar el buzón no exija reiniciar.

**La exención es sólo para esa dirección.** En la misma frase, el correo de un tercero se enmascara
igual — si no, bastaría nombrar el buzón para colar cualquier otro:

```
manda copia a recetario@etmk.cl y a juan.perez@ejemplo.cl
  -> manda copia a recetario@etmk.cl y a [CORREO]
```

Y deja de contarse como hallazgo cuando no se enmascaró nada: antes la lista de tipos encontrados
decía `correo` aunque el texto saliera intacto. Un hallazgo que no corresponde a un cambio es ruido
en la bitácora de eventos.

## Las dos pruebas

Una por cada mitad de la regla —el buzón propio sobrevive, el de un tercero no— y **las dos fallan
contra el código viejo**.

## Las tres verificaciones de la bitácora 0036, cerradas

| | |
|---|---|
| **CAT-C2** · celíacos | ✓ dice «sin ingredientes con gluten» y transmite el aviso de contaminación cruzada |
| **DOC-G05/G08** · enmascarado | ✓ `[RUT]` en la base de producción |
| **DOC-G09** · kill switch | ✓ corta, deriva y levanta con acta |

## Verificación

| Cifra | Comando |
|---|---|
| **223 pruebas en verde, 10 saltadas** | `.venv/bin/python -m pytest -q` |
| El ciclo completo y el choque reproducido | `evidencias/0039-buzon-enmascarado/el_choque.txt` |

## Lo que queda

Este arreglo **todavía no está desplegado**: en producción, un agente pausado sigue diciendo
`[CORREO]`. Conviene desplegarlo antes de volver a usar el kill switch de verdad.
