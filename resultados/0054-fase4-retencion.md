> **Archivo:** `resultados/0054-fase4-retencion.md`
> **Objetivo:** Qué quedó de DOC-G05 y el agujero de autorización que apareció al implementarlo
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 1330 · **Última modificación:** 20261202 1330

# 0054 · Resultado · Fase 4 · DOC-G05 cerrado

## 1 · La política

`src/memoria/retencion.py` es **el único lugar que declara los plazos**. La documentación no los
repite: los imprime `tools/purgar_datos_antiguos.py --plazos`. Un manual que copia los números se
desincroniza, y el síntoma es un manual que afirma un plazo que el sistema no aplica.

El criterio, que sí vale escribir:

- **Lo que puede llevar un dato personal, el plazo más corto**: las conversaciones.
- **La traza de auditoría, el más largo.** Es lo que permite responder *«¿quién hizo esto?»*. Hay una
  prueba que falla si alguien invierte los dos.
- **Lo que es estado actual no tiene plazo.** `perfiles` y `destinatarios` no son histórico: son el
  nombre con que alguien quiere que se le hable y a quién puede escribirle el sistema. Purgarlos por
  antigüedad le quitaría a alguien su configuración por no haber entrado en tres meses. **Se borran a
  pedido.** Están en `SIN_PLAZO` **con su motivo**, para que la decisión sea explícita y no un olvido.

**Por qué los plazos son constantes del código y no configuración:** si vivieran en el almacén de
config, la política efectiva podría diferir en silencio de la documentada. Cambiarlos es un PR de una
línea, revisado y fechado. Eso es una ventaja.

## 2 · La purga, automática

`recetario-purga.timer`, diaria, con **`Persistent=true`**: si el servidor estuvo apagado a la hora
prevista, corre al arrancar en vez de saltarse el día. *Una purga que se saltea no es una política.*

Y un detalle que resolvió un riesgo antes de que existiera: **la unidad no declara `WantedBy=`**, y el
script de despliegue pasó a listar para reiniciar **sólo las unidades que lo declaran**, decidiéndolo
por el **contenido** de cada archivo y no por su nombre. Con la derivación anterior —`ls
recetario-*.service`— el hint habría dicho `systemctl restart recetario-purga`, y eso **ejecutaría la
purga**: una acción destructiva en una línea pensada para copiarse y pegarse.

## 3 · El borrado a pedido

Pestaña **Datos** del administrador. Tres decisiones que están escritas porque tienen consecuencias:

- **Se lleva la traza de auditoría** de la persona. Es lo que pidió D4, y el costo es perder el
  registro de qué hizo. Lo que sobrevive es **el hecho del borrado** —quién, sobre quién, cuántas
  filas— en `eventos`.
- **No borra la cuenta.** Dar de baja es otro pedido. Si el borrado diera también de baja, pedir que
  borren tus datos te dejaría sin poder entrar.
- **No toca la allowlist.** No es un dato de la persona: es a quién puede escribirle el sistema.

**La lista de personas sale de los datos, no del padrón de cuentas.** Quien fue dado de baja
desaparece de la pestaña Usuarios y sus datos siguen ahí — y es **la persona más probable que pida el
borrado**. Aparece con la marca `sin cuenta`.

## 4 · El agujero de autorización, que es lo más grave de esta fase

No lo trajo la auditoría: apareció al implementar. El permiso del `POST` del administrador se
gobernaba con una **lista de prefijos escrita a mano** —`/usuarios/`, `/pausas/`, `/config`— **al lado**
de la tupla de páginas admin del `GET`. Al agregar `/datos`, quedó fuera de la segunda:

> **un usuario logueado sin rol admin podía borrar los datos de otra persona** armando el `POST` a
> mano.

No falló nada y no avisó nada: la pestaña estaba oculta, y **ocultar una pestaña nunca fue el
control**. Es la misma familia que el inventario de herramientas y el recuento de riesgos; acá la
consecuencia no era una cifra vieja.

**El arreglo:** una sola tupla `SOLO_ADMIN` de la que derivan las pestañas, el gate del `GET` y el del
`POST`. **Y la primera prueba por HTTP del administrador**: levanta el servidor, arma el pedido con
una sesión sin rol y su CSRF real, y exige **403**. Verificado revirtiendo el arreglo: con el gate
viejo, `/datos/purgar` y `/datos/borrar` devuelven **200**.

*La primera versión de esa prueba usaba un CSRF inventado y daba verde sin medir nada: el control de
CSRF corre primero y el pedido nunca llegaba al gate de permiso.*

## 5 · Tres cifras que habían dejado de ser verdad

El `post-commit` venía avisando todo el día que **el verificador de cifras del manual central no
estaba declarado** en este clon. Lo declaré y encontró:

| Dónde | Decía | Era |
|---|---|---|
| `README.md` | 23 archivos de prueba | **27** |
| `README.md` | 6 servicios systemd *(contando los `.service` a secas)* | 6 permanentes **+ 1 por timer** |
| `manual_riesgos.md` | «Mitigados 10» | **11**, al mover R-13 |

La del README la encontró la herramienta; las otras dos, mirarlas. **Y la de los riesgos la había
dejado yo diez minutos antes**, al mover R-13: el recuento es otra lista a mano al lado de lo que
enumera.

Por eso hay dos mecanismos nuevos, no dos números corregidos:

- `tools/verificar_recuento_de_riesgos.py` — compara la tabla del recuento con el estado que declara
  cada bloque, en las dos direcciones. En el `pre-push`.
- `tools/verificar_cifras_vivas.sh` — corre el verificador **del manual central** sobre los documentos
  **vivos**. En el `pre-push`, y `tools/instalar_hooks.sh` ya declara la ruta en un clon nuevo.

**Por qué sólo los vivos:** de 72 cifras, 46 salían «mal formadas» y las 46 estaban en la bitácora, que
**afirma un momento y no el presente** —y por eso no se edita—. Un reporte mitad ruido no se lee: la
única discrepancia real estaba enterrada ahí. Sobre los vivos: **6 cifras, 6 verificadas, 0 ruido**.
La necesidad de declarar esa exclusión subió como **propuesta al manual central** en
`docs/revisiones/propuestas_al_manual_20261202_1300.md`; el envoltorio **no** sube, porque nombra las
carpetas de este proyecto.

## 5b · Y el control nuevo empezó gritando

Declarar el verificador dejó el **`post-commit` en rojo en todos los commits**: corre la herramienta
**sin argumentos**, así que revisaba también la bitácora —46 «mal formadas»— con **cero discrepancias
reales**. Acababa de introducir yo exactamente lo que el manual advierte: *un control que avisa de más
es el que se aprende a ignorar.*

El arreglo son **dos claves de config**, y la distinción es lo que lo resuelve:

| Clave | Qué apunta |
|---|---|
| `ingenieria.verificar-cifras-central` | la herramienta del manual |
| `ingenieria.verificar-cifras` | `tools/verificar_cifras_vivas.py`, que es lo que el `post-commit` ejecuta |

Tres trampas que hubo que resolver, y las tres se vieron sólo al ejercer el hook de verdad:

1. **Recursión.** El envoltorio leía `ingenieria.verificar-cifras` para encontrar la herramienta, y
   esa clave ahora apunta a él. Lee la otra, y **se niega** si apunta a sí mismo.
2. **El hook lo invoca con el intérprete de Python.** La primera versión era un `.sh`: Python se la
   comió y devolvió un `SyntaxError` que el hook reportó como *«el commit no coincide con lo que
   afirma»*. Un envoltorio tiene que cumplir **el contrato de quien lo invoca**, no el que uno supone.
3. **Corre en un `git worktree` temporal del commit y sin argumentos.** No puede depender de rutas
   absolutas ni de estar en el repo principal.

Y la verificación no fue leer el hook: fue **correrlo**. Resultado:
`[post-commit] El commit coincide con lo que afirma. 6 cifras, 6 verificadas, 0 mal formadas.`

## 6 · R-13

Pasa de **aceptado** a **mitigado**, con la evidencia y con lo que **no** cambia escrito al lado: una
política de retención no vuelve al sistema apto para datos reales de personas —no hay cifrado en
reposo, no hay contrato de tratamiento, la base vive en una instancia compartida—. **El README y el
manual de usuario siguen diciendo «no usar con datos reales de personas»**, y eso es deliberado.

Recuento verificado mecánicamente: **5 abiertos · 11 mitigados · 2 aceptados = 18**.

## Cómo se verificó

| Qué | Cómo | Resultado |
|---|---|---|
| Suite completa | `.venv/bin/python -m pytest -q` | **360 pasan, 10 se saltan** |
| Las propiedades de seguridad atrapan el error | tres mutaciones del módulo de retención | las tres detectadas |
| El agujero de permiso | revertir el gate y correr la prueba por HTTP | `/datos/purgar` y `/datos/borrar` dan **200** |
| Ninguna tabla sin plazo | `tablas_sin_decidir()`, derivado del DDL | ninguna |
| La purga es idempotente | correrla dos veces | la segunda borra 0 |
| Estado actual no se purga | una prueba por cada tabla de `SIN_PLAZO` | intactas |
| Mirar la pantalla no borra | renderizarla y recontar | igual |
| Cifras de los documentos vivos | `sh tools/verificar_cifras_vivas.sh` | 6 de 6 coinciden |
| El recuento de riesgos | `tools/verificar_recuento_de_riesgos.py` | coincide con los 18 |
| Enlaces del manual nuevo | resolverlos uno por uno | los 8 resuelven |

Evidencias en `evidencias/0054-fase4-retencion/`.

## Lo que esto NO hizo

- **No está desplegado.** El timer necesita copiarse a `/etc` y un `systemctl enable --now
  recetario-purga.timer`: son pasos con sudo del PM.
- **No cierra la fase 4.** Quedan DOC-G08 (traza por decisión con modelo y versión), DOC-G11 (límite
  de pasos y tokens) y DOC-G16 (rate limiting).
- **No hace al sistema apto para datos reales de personas**, y el README sigue diciéndolo.
- **No normalizó las tablas de la bitácora** para que el verificador de cifras las lea. Son registros
  congelados; lo que se hizo fue dejarlas fuera del control, con el motivo escrito.
- **No revisó los otros formularios del administrador** —recetas, cantidades, usuarios— con la prueba
  por HTTP. Sólo `/datos`. Sigue en el roadmap.
