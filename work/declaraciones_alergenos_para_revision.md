# Declaraciones de alérgenos para revisión independiente

> **Este archivo se genera.** No lo edites a mano: lo regenera
> `tools/exportar_declaraciones_alergenos.py` desde el catálogo. La versión anterior se escribió a
> mano con 88 ingredientes y dos días después el catálogo tenía 103 — una foto que envejeció mientras
> su asunto cambiaba, en una carpeta que existe para **pasar cosas entre equipos**.

**Generado:** 2026-12-02 · **Fuente:** `src/agente_cocinachilena/bd_recetas.py` (constante `CATALOGO`)
**Qué se pide:** revisar las **103 declaraciones** de abajo y marcar las que estén mal.

---

## Por qué esto importa

Este catálogo alimenta un recetario para **servicios de catering**. Cuando alguien pregunta «¿esta
receta es sin gluten?», el sistema responde a partir de estas filas. **Una declaración equivocada
puede hacer que se le sirva un alérgeno a una persona alérgica.**

Las 103 declaraciones **las escribió un modelo de lenguaje** a partir de la composición de cada
alimento — no un proveedor, no un nutricionista, no un laboratorio. Por eso se piden revisar. Es el
único paso del sistema que no puede hacer el propio modelo que las escribió, y es el riesgo **R-11**
del registro de riesgos.

## El vocabulario

Los alérgenos del **Reglamento Sanitario de los Alimentos de Chile (DS 977/96, art. 107)**, más
**sésamo** y **mostaza**, habituales en catering:

`gluten` · `lactosa` · `huevo` · `pescado` · `crustaceos` · `moluscos` · `soya` · `mani` · `frutos_secos` · `sesamo` · `mostaza` · `sulfitos` · `apio`

## La regla que se usó al declarar

1. **Alimento íntegro** (una papa, una cebolla, un trozo de posta): su composición es una propiedad
   del alimento, no de una fábrica. **Se declara con confianza.**
2. **Producto elaborado** (embutido, salsa, cubo de caldo, premezcla, pan): la fórmula la decide la
   marca. Se declara **lo que ese tipo de producto lleva siempre**, y la fila se marca
   **¿Pide ficha? = sí**, que hace que el sistema pida confirmar la ficha del proveedor.
3. **Ante la duda en un elaborado, se declara el alérgeno.** Las dos equivocaciones no cuestan lo
   mismo: declarar de más saca un plato de un menú; declarar de menos manda a alguien al hospital.

## Las tres preguntas que la columna «¿Tenemos el dato?» separa

- **`declarado` con la lista vacía** → el ingrediente **no tiene** alérgenos.
- **`sin_dato`** → **no se sabe**, y el sistema no afirma ausencia de nada en ninguna receta que lo
  use. *Hasta el 2026-11-30 esa distinción no existía y la lista vacía significaba las dos cosas: 30
  de 37 ingredientes se presentaban como seguros sin que nadie lo hubiera verificado.*
- **¿Pide ficha?** es un eje **distinto**: no apaga la afirmación, dice **quién es la autoridad** sobre
  el resto de la fórmula.

## Qué se pide contestar

Para **cada fila que esté mal**, indicar:

- **el ingrediente**,
- **qué está mal**: ¿falta un alérgeno? ¿sobra uno? ¿la marca de ficha debería estar y no está (o al
  revés)? ¿la aptitud vegetariana/vegana está equivocada?
- **por qué**, en una línea.

Y al final, estas cuatro:

1. ¿Hay algún alérgeno del vocabulario **sistemáticamente sub-declarado** en toda la tabla?
2. ¿Hay **alimentos íntegros** marcados con ficha sin que corresponda, o **elaborados** sin marcar que
   deberían estarlo?
3. En el contexto **chileno** específicamente, ¿hay algún ingrediente cuya composición típica difiera
   de lo declarado? (Ejemplo del tipo que se busca: el **mote** chileno es de **trigo**, así que lleva
   gluten — cosa que suele pasarse por alto.)
4. ¿Falta algún ingrediente habitual en cocina chilena que un servicio de catering necesitaría?

**No hace falta reescribir la tabla entera.** Sólo la lista de correcciones.

---

## Lo declarado, en números

| | |
|---|---|
| Ingredientes | **103** |
| Con alérgenos declarados | 53 |
| Declarados **sin** alérgenos | 50 |
| En `sin_dato` (no se sabe) | **0** |
| Que piden ficha del proveedor | 39 |
| Aptos vegetarianos | 78 |
| Aptos veganos | 65 |
| Sinónimos que resuelven a un ingrediente | 82 |

*Todas estas cifras se cuentan sobre las mismas filas que están abajo, en la misma corrida.*

## Lo que esta tabla NO incluye

- **Las ediciones del administrador en producción.** Se lee `CATALOGO`, la constante versionada, para
  que cualquiera pueda regenerar exactamente esto. Lo que alguien corrigió por la pantalla vive en la
  base y no en ningún commit.
- **Las recetas.** Acá están los ingredientes, que es donde vive el dato de alérgenos. Una receta
  hereda los de sus ingredientes y de sus componentes.
- **La contaminación cruzada de la cocina.** El sistema decide «sin gluten» **sólo** por composición,
  y lo dice en cada respuesta. Eso no se revisa acá porque no está modelado.

---

## Las 103 declaraciones

| Ingrediente | Grupo | Alérgenos declarados | ¿Tenemos el dato? | ¿Pide ficha? | Veget. | Vegano | Se compone de |
|---|---|---|---|---|---|---|---|
| aceite | condimento | — | declarado | sí | sí | sí | — |
| aceite de oliva | condimento | — | declarado | — | sí | sí | — |
| aceitunas | fruta | sulfitos | declarado | sí | sí | sí | — |
| ají verde | verdura | — | declarado | — | sí | sí | — |
| ajo | verdura | — | declarado | — | sí | sí | — |
| albahaca | verdura | — | declarado | — | sí | sí | — |
| almejas | marisco | moluscos | declarado | — | no | no | — |
| almendras | fruta | frutos_secos | declarado | — | sí | sí | — |
| apio | verdura | apio | declarado | — | sí | sí | — |
| arrollado de huaso | carne | sulfitos,soya | declarado | sí | no | no | — |
| arroz | cereal | — | declarado | — | sí | sí | — |
| arvejas | legumbre | — | declarado | — | sí | sí | — |
| avena | cereal | gluten | declarado | sí | sí | sí | — |
| azúcar | condimento | — | declarado | — | sí | sí | — |
| bebida de almendras | bebida | frutos_secos | declarado | sí | sí | sí | almendras |
| betarraga | verdura | — | declarado | — | sí | sí | — |
| caldo de pollo | condimento | gluten,apio,soya | declarado | sí | no | no | — |
| caldo de verduras | condimento | gluten,apio,soya | declarado | sí | sí | sí | — |
| camarón | marisco | crustaceos | declarado | — | no | no | — |
| canela | condimento | — | declarado | — | sí | sí | — |
| carne molida | carne | — | declarado | — | no | no | — |
| cebolla | verdura | — | declarado | — | sí | sí | — |
| chancaca | condimento | sulfitos | declarado | sí | sí | sí | — |
| charqui | carne | — | declarado | sí | no | no | posta de vacuno |
| choclo | verdura | — | declarado | — | sí | sí | — |
| choritos | marisco | moluscos | declarado | — | no | no | — |
| chuchoca | cereal | — | declarado | sí | sí | sí | — |
| cilantro | verdura | — | declarado | — | sí | sí | — |
| cochayuyo | alga | — | declarado | — | sí | sí | — |
| coco rallado | fruta | sulfitos | declarado | sí | sí | sí | — |
| comino | condimento | — | declarado | — | sí | sí | — |
| congrio | pescado | pescado | declarado | — | no | no | — |
| costillar de cerdo | carne | — | declarado | — | no | no | — |
| crema | lacteo | lactosa | declarado | sí | sí | no | leche |
| espinaca | verdura | — | declarado | — | sí | sí | — |
| fideos | cereal | gluten | declarado | sí | sí | sí | harina |
| frambuesa | fruta | — | declarado | — | sí | sí | — |
| garbanzos | legumbre | — | declarado | — | sí | sí | — |
| hallulla | cereal | gluten,soya,lactosa | declarado | sí | sí | no | — |
| harina | cereal | gluten | declarado | — | sí | sí | — |
| harina sin gluten | cereal | — | declarado | sí | sí | sí | — |
| huesillo | fruta | sulfitos | declarado | sí | sí | sí | — |
| huevo | huevo | huevo | declarado | — | sí | no | — |
| jaiba | marisco | crustaceos | declarado | — | no | no | — |
| leche | lacteo | lactosa | declarado | — | sí | no | — |
| leche condensada | lacteo | lactosa | declarado | sí | sí | no | leche, azúcar |
| lechuga | verdura | — | declarado | — | sí | sí | — |
| lentejas | legumbre | — | declarado | — | sí | sí | — |
| limón | fruta | — | declarado | — | sí | sí | — |
| locos | marisco | moluscos | declarado | — | no | no | — |
| longaniza | carne | gluten,soya,lactosa | declarado | sí | no | no | carne molida |
| machas | marisco | moluscos | declarado | — | no | no | — |
| maicena | cereal | — | declarado | sí | sí | sí | — |
| maní | legumbre | mani | declarado | — | sí | sí | — |
| manjar | lacteo | lactosa | declarado | sí | sí | no | — |
| manteca | grasa_animal | — | declarado | sí | no | no | — |
| mantequilla | lacteo | lactosa | declarado | sí | sí | no | leche |
| manzana | fruta | — | declarado | — | sí | sí | — |
| marraqueta | cereal | gluten,soya | declarado | sí | sí | sí | — |
| masa de empanada | cereal | gluten,soya,lactosa | declarado | sí | no | no | — |
| mayonesa | huevo | huevo,mostaza,soya | declarado | sí | sí | no | huevo, aceite |
| merkén | condimento | — | declarado | sí | sí | sí | ají verde, cilantro, sal |
| merluza | pescado | pescado | declarado | — | no | no | — |
| miel | condimento | — | declarado | — | sí | no | — |
| mostaza | condimento | mostaza,sulfitos | declarado | sí | sí | sí | — |
| mote | cereal | gluten | declarado | — | sí | sí | — |
| nueces | fruta | frutos_secos | declarado | — | sí | sí | — |
| orégano | condimento | — | declarado | — | sí | sí | — |
| ostión | marisco | moluscos | declarado | — | no | no | — |
| palta | fruta | — | declarado | — | sí | sí | — |
| pan de completo | cereal | gluten,soya,lactosa | declarado | sí | sí | no | harina |
| pancutras | cereal | gluten,huevo | declarado | sí | sí | no | harina, huevo |
| papa | verdura | — | declarado | — | sí | sí | — |
| pasas | fruta | sulfitos | declarado | sí | sí | sí | — |
| pechuga de pollo | carne | — | declarado | — | no | no | — |
| perejil | verdura | — | declarado | — | sí | sí | — |
| pimentón | verdura | — | declarado | — | sí | sí | — |
| pimienta | condimento | — | declarado | — | sí | sí | — |
| piure | marisco | moluscos | declarado | — | no | no | — |
| polvos de hornear | condimento | — | declarado | sí | sí | sí | — |
| poroto verde | verdura | — | declarado | — | sí | sí | — |
| porotos | legumbre | — | declarado | — | sí | sí | — |
| posta de vacuno | carne | — | declarado | — | no | no | — |
| prieta | carne | gluten,soya,frutos_secos | declarado | sí | no | no | — |
| queso | lacteo | lactosa | declarado | sí | sí | no | leche |
| queso parmesano | lacteo | lactosa,huevo | declarado | sí | sí | no | leche |
| quinoa | cereal | — | declarado | — | sí | sí | — |
| reineta | pescado | pescado | declarado | — | no | no | — |
| repollo | verdura | — | declarado | — | sí | sí | — |
| sal | condimento | — | declarado | — | sí | sí | — |
| salmón | pescado | pescado | declarado | — | no | no | — |
| salsa de soya | condimento | soya,gluten | declarado | sí | sí | sí | — |
| sémola | cereal | gluten | declarado | — | sí | sí | — |
| sésamo | condimento | sesamo | declarado | — | sí | sí | — |
| tomate | fruta | — | declarado | — | sí | sí | — |
| trutro de pollo | carne | — | declarado | — | no | no | — |
| vienesa | carne | gluten,soya,lactosa | declarado | sí | no | no | carne molida |
| vinagre | condimento | sulfitos | declarado | sí | sí | sí | vino tinto |
| vino blanco | bebida | sulfitos | declarado | sí | sí | sí | — |
| vino tinto | bebida | sulfitos | declarado | sí | sí | sí | — |
| zanahoria | verdura | — | declarado | — | sí | sí | — |
| zapallo | verdura | — | declarado | — | sí | sí | — |
| zapallo italiano | verdura | — | declarado | — | sí | sí | — |
