<!--encabezado-grupo-->
> **Archivo:** `docs/manuales/manual_usuario.md`  
> **Objetivo:** Manual de usuario — cómo usar el Recetario  
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz  
> **Creación:** 20261129 2358 · **Última modificación:** 20261129 2358
<!--/encabezado-grupo-->

# Manual de usuario — Recetario para Servicios de Catering

**Proyecto:** `etmunoz/recetario`
**Autor:** Fabio Durán · Gustavo Reyes · Ezequiel Muñoz
**Audiencia:** quien va a **usar** el Recetario para pedir recetas, costos y datos nutricionales — sin leer una línea de código.
**Contesta:** ¿cómo hago mi trabajo con esto?
**Fecha de creación:** 2026-11-29
**Última actualización:** 2026-12-02 — qué se guarda de ti y cómo pedir que se borre. Antes: 2026-11-29 — primera versión.

---

## Antes de leer

Al terminar esto vas a poder entrar, preguntar, entender la respuesta, mandarla por correo y saber
**cuándo el sistema te está diciendo que no sabe** — que es tan importante como lo que sí contesta.

La constitución §3 dice quién tiene que poder decir *«funciona»* sin leer código: **Gustavo, Fabio y
Ezequiel**. Este manual es para eso.

**Lo que NO está en este manual:**

- Administrar usuarios, claves o el catálogo → [`manual_administrador.md`](manual_administrador.md)
- Algo no funciona → [`manual_resolucion_problemas.md`](manual_resolucion_problemas.md)
- Cómo está construido → [`manual_tecnico.md`](manual_tecnico.md)

---

## 1. Entrar

Abrí **`recetario.etmk.cl`**. Te va a pedir usuario y clave.

- Tu usuario es tu nombre de pila en minúsculas.
- **La primera vez** usás la clave inicial que te pasaron, y el sistema **te obliga a cambiarla** ahí
  mismo. No podés seguir sin cambiarla.
- La sesión dura **8 horas**. Después vuelve a pedirte la clave.
- Si fallás **6 veces en 5 minutos**, te frena un rato. No está roto: es la protección contra alguien
  probando claves.

> La misma cuenta sirve para los tres sitios: el chat, el monitor y el de administración. La clave es
> una sola.

---

## 2. Preguntar

Escribí la pregunta como se la harías a una persona. En español.

**Lo que sabe contestar:**

| Querés… | Preguntale algo así |
|---|---|
| Una receta | *«¿cómo se hace el pastel de choclo?»* |
| Qué lleva | *«¿qué ingredientes necesito para la cazuela?»* |
| Cuánto cuesta | *«¿cuánto me sale el charquicán para 12 personas?»* |
| Qué puede comer alguien con una restricción | *«¿qué recetas tienen sin gluten?»* · *«algo vegano»* |
| Cuántas calorías | *«¿cuántas kcal tiene una porción de porotos granados?»* |
| Algo económico | *«¿qué receta es la más económica para 20 personas?»* |

**El costo te lo da en tres niveles**: por ingrediente, el total, y **por persona** — en pesos
chilenos. Si no decís para cuántas personas, asume **4**.

**Las restricciones que entiende:** vegetariano, vegano, sin gluten, económica.

---

## 3. Entender la respuesta

Debajo de cada respuesta vas a ver **la ruta**: qué agente contestó. Hay dos:

- **`cocinachilena`** — el que sabe de recetas, costos y nutrición.
- **`administrador`** — el de recepción: te saluda y te orienta sobre a quién preguntar. **No** sabe
  de recetas.

Ver la ruta no es un detalle técnico: es para que sepas **de dónde salió** lo que estás leyendo.

### Cuando dice que no sabe, créele

Si la pregunta sale de su catálogo, **te dice que no sabe y escala a una persona**. No inventa.

Eso es deliberado y es el principio §6 del proyecto: *el sistema nunca presenta como cierto algo que
no puede respaldar con su catálogo*. Las recetas, los precios y las calorías salen de una base de
datos cargada a mano, no de lo que el modelo supone.

**Entonces:** si te contesta, el dato está respaldado. Si te dice que no sabe, **no insistas
reformulando** — no es que no te entendió, es que no lo tiene. Pedile a un administrador que lo cargue.

---

## 4. Hablarle en vez de escribir

Entrá a **`recetario.etmk.cl/voz`**, dale permiso al micrófono y hablá.

- Funciona en **Chrome** y **Edge**. En otros navegadores puede no andar.
- El teclado **siempre** está disponible, así que si la voz falla no te quedás sin usar el sistema.

---

## 5. Recibir la respuesta por correo

Podés pedir que una respuesta te llegue por mail. Llega con la pregunta, la respuesta, la ruta y el
gráfico del flujo.

**Solo se puede enviar a direcciones registradas.** Si pedís una que no está, el sistema **se niega**.
No es una falla: es para que el sistema no pueda ser usado para mandar correo a cualquier parte. Para
agregar una dirección, pedíselo a un administrador.

---

## 6. Empezar de nuevo

- **🔄 Nueva conversación** — limpia el hilo. El sistema recuerda lo que hablaste **dentro** de una
  conversación, así que si cambiás de tema conviene empezar una nueva.
- **🚪 Salir** — cierra la sesión.

El sistema recuerda tu **nombre, idioma y saludo** preferidos entre sesiones. Nada más.

---

## 7. Qué NO hace, para que no lo busques

- **No toma pedidos ni gestiona inventario.** Calcula costos sobre precios cargados a mano; no compra,
  no cotiza para un cliente, no descuenta stock.
- **No modifica recetas ni precios.** Eso es del sitio de administración.
- **Las cantidades se ajustan a los comensales que pidas.** Si preguntas por un pastel de choclo
  «para 40 personas», el costeo te da **cuánto comprar de cada ingrediente** para 40 —no para las
  porciones de la receta base— en dos cifras: la **neta**, que es lo que llega al plato, y la
  **bruta**, que es lo que hay que comprar considerando la merma (cáscara, hueso, evaporación). Con
  45 % de merma, 60 choclos netos son 109 comprados.
- **No sabe de nada que no sea cocina chilena** del catálogo cargado.
- **No es un consejo nutricional profesional.** Las kcal son una **estimación** sobre los ingredientes.
- **No usar con datos reales de personas.** Es un trabajo de universidad. Desde el 2026-12-02 **sí**
  se borra lo viejo —hay un plazo declarado por tipo de dato y una purga diaria— y se puede pedir que
  se borre todo lo tuyo; eso lo hace un administrador. Lo que falta para ser apto para datos reales es
  otra cosa: cifrado en reposo y un contrato de tratamiento. Ver
  [`manual_datos_personales.md`](manual_datos_personales.md).

---

## Dónde sigue esto

| Si ahora necesitás… | Andá a |
|---|---|
| Cargar o corregir recetas, precios y usuarios | [`manual_administrador.md`](manual_administrador.md) |
| Algo no funciona | [`manual_resolucion_problemas.md`](manual_resolucion_problemas.md) |
| Saber qué puede y qué no puede hacer el modelo | [`manual_agentes.md`](manual_agentes.md) |
