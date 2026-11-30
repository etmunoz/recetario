<!--encabezado-grupo-->
> **Archivo:** `resultados/0019-seguridad.md`  
> **Objetivo:** Resultado 0019 — paso 8: 17 riesgos, 12 de 12 superficies declaradas, 0 hallazgos Alta  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261130 1100 · **Última modificación:** 20261130 1100
<!--/encabezado-grupo-->

# Resultado 0019 — el paso 8

Los dos manuales nuevos son [`manual_seguridad.md`](../docs/manuales/manual_seguridad.md) (modelo de
amenaza, superficie y verificacion) y [`manual_riesgos.md`](../docs/manuales/manual_riesgos.md)
(17 riesgos). Aca va lo que hay que saber sin leerlos enteros.

## 1. El registro: 17 riesgos, todos observados

**Ninguno es teorico.** Cada uno salio de algo que paso o que se midio.

| Estado | Cuantos |
|---|---|
| Abiertos | **8** |
| Mitigados, con evidencia de verificacion | **7** |
| Aceptados, con nombre y fecha | **2** |

**El mas grave abierto es R-01** y se puede cerrar hoy: `/etc/recetario.env` es `root:client1` modo
640, y `client1` incluye **`www-data`**, el usuario de Apache que sirve **15 sitios** en ese host.
Cualquier falla de lectura de archivos en cualquiera de esos sitios expone `GOOGLE_API_KEY` —que tiene
credito comprado—, `API_KEY`, `SMTP_PASS` y la clave de PostgreSQL. Y **systemd lee ese archivo como
root**, asi que `chmod 600` no romperia los servicios: solo la invocacion documentada de
`resetear_clave.py`.

**El unico con daño fisico posible es R-11:** los alergenos salen del catalogo y el sistema **no
distingue «sin dato» de «sin alergenos»**.

## 2. Dos riesgos nuevos que aparecieron ejecutando, no leyendo

**R-15 · el coordinador le hablaba al langgraph de otro proyecto.** `A2A_BASE` no estaba en
`/etc/recetario.env`, asi que el codigo usaba su valor por omision —el de desarrollo local,
`:2024`— y ahi escucha el langgraph de `tarea_1_curso_2`, con siete agentes. El PM lo corrigio;
verificado en dos pasos: la variable esta en el entorno **del proceso que corre**, y **los hilos de
`:2026` pasaron de 5 a 6** con una consulta real.

**R-17 · la busqueda de recetas distinguia mayusculas.** Preguntar «pastel de choclo» en minusculas
respondia que la receta **no estaba en el catalogo**, con la receta cargada. `LIKE` no distingue
mayusculas en SQLite y SI en PostgreSQL: la migracion lo perdio en silencio. Arreglado con
`lower(...) LIKE lower(...)` —no con `ILIKE`, que no existe en SQLite y habria roto el fallback— y
verificado en produccion.

**Los dos salieron de correr algo de verdad y leer la respuesta**, no de leer codigo.

## 3. El arnés: 0 hallazgos Alta, 52 controles verificados

| Hallazgo | Severidad | Estado |
|---|---|---|
| Con la `API_KEY` se puede actuar como cualquier usuario | Media | **confirmado** (es R-03) |
| No se puede medir desde aca si los puertos internos estan cerrados | Info | sospecha |
| Intentos fallidos repetidos sobre un usuario inexistente | Info | sospecha |

### Y lo que costo llegar a ese numero

**La primera corrida reporto 17 hallazgos, 15 de severidad Alta. DOCE eran defectos de mis propios
chequeos.** No se descubrieron leyendo los chequeos: se descubrieron **probandolos contra un control**.

- **Los 5 de «puerto alcanzable desde internet»:** un `connect()` exitoso **no prueba** que haya un
  servicio. Se probo el puerto **65001**, donde no hay nada, y **tambien «conectaba»**. El chequeo
  ahora prueba ese puerto de control **primero** y, si responde, devuelve **NO SE** en lugar de un
  hallazgo. Es la version de red del defecto que el manual nombra: *«no devuelve 200 tambien es cierto
  de un 404»*.
- **Los 7 de «accesible sin sesion» y «sirve .env»:** el chequeo buscaba la palabra «login» en el
  cuerpo, y esta aplicacion dice **«Entrar»**. La señal que no se confunde es un campo
  `type="password"`. Ademas leia 2048 bytes y truncaba el formulario.

**Quince hallazgos Alta falsos habrian sido peor que no correr el arnes**, y por eso se arreglaron
antes de entregar el reporte y no despues.

## 4. Cobertura: 7 de 12 superficies cubiertas

Y las cinco que no, **dichas con su motivo**: 3 descubiertas (los agentes sin credencial propia, los
secretos del host, el repositorio), 1 solo con pruebas en aislamiento (PostgreSQL) y 1 **no medible
desde aca** (el anti-fuerza-bruta, porque confirmarlo habria bloqueado la cuenta de una persona del
grupo por 5 minutos).

## 5. Lo no destructivo, cumplido

Contra la VPS, que esta en produccion: **no se escribio en el catalogo, no se creo ningun usuario, no
se envio correo**, y el anti-fuerza-bruta se probo con un usuario **inexistente** y 8 intentos
acotados, para no bloquear a nadie.

## 6. El incidente que atraveso este paso

**R-16 · el arnes borro la carpeta completa del proyecto.** Se le paso la raiz del repositorio en el
campo `root`, que `nucleo.py` borra con `shutil.rmtree` en un `finally`, y que estaba documentado dos
lineas mas arriba como «el directorio desechable de la corrida». Se leyo el nombre del campo, no su
significado.

Se recupero todo lo commiteado desde `origin`, se reconstruyo el `.env` desde la VPS **sin que ningun
valor pasara por el chat**, y se rehizo el trabajo perdido. Las cuatro capas que lo impiden estan en
R-16 y en reglas §11.2, y el arnes volvio a correr **dos veces** con el repositorio intacto.

## 7. Errores propios de este paso, para que queden contados

1. **El borrado del proyecto** (R-16). El mas grave de toda la adopcion.
2. **Doce falsos positivos Alta** en la primera corrida del arnes, por chequeos mal escritos.
3. **Tres errores de patron** en comandos de medicion: comillas dobles en SQL donde iban cadenas
   (dos veces), y un `^[A-Z_]+=` que no admite digitos y por eso «no veia» `A2A_BASE` — eso produjo
   una falsa alarma de que faltaban claves en el `.env` del servidor.
4. **Una afirmacion de mas:** dije que antes del arreglo de R-15 el sistema «respondia por su replica
   local». Era una inferencia; la etiqueta `agente_local` significa «nuestro propio servidor» y no
   distingue el camino. Corregido en R-15.
5. **Una errata** que se colo en el manual de seguridad y se limpio antes de commitear.

**El patron de los cuatro primeros es el mismo:** afirmar sobre la base de una medicion que no medi
bien. Lo que los encontro, en todos los casos, fue **probar el instrumento contra un control** —el
puerto 65001, el patron con digitos, el conteo mecanico de las tablas— en vez de confiar en su salida.
