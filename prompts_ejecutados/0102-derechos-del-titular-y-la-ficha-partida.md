> **Archivo:** `prompts_ejecutados/0102-derechos-del-titular-y-la-ficha-partida.md`
> **Objetivo:** Que el auditor lea la ficha entera, que el kill switch se entienda, y que los derechos del titular no dependan del ruteo
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261223 1200 · **Última modificación:** 20261223 1200

# 0102 · Los derechos del titular, el kill switch y la ficha partida

## Las instrucciones, textuales

> «lo otro, que en función de lo que lee pocas líneas de los documentos, cómo hacemos para que pueda
> leer las definiciones iniciales que tenemos en work que tengo que entregar, no sé si las podemos
> dejar en tres documentos y esos tres se los paso, como parte1, parte2 y parte3? Dime cómo abordamos
> eso.»

> «si, revisa la repo del agente3 para eso»

> [el log de la auditoría AUD-7FA815BE96 y sus dos advertencias]

> «y lo otro que dice eso del kill switch y el kill switch lo tenemos en la app de administración no
> en el agente. Eso hay que informarlo bien y tiene que leerse en los docs que se le entrega y los que
> lee como AGENTS.md cuando ve la repo como .git»

> «dale, fusiona y despliega, y después armá las tres partes»

## Las tres cosas, y por qué iban juntas

Las tres salen del mismo log de auditoría y de la misma causa: **lo que el auditor no lee, no existe
para él** — sea porque no cupo en su presupuesto, porque no está escrito donde lo busca, o porque el
sistema sólo lo contesta a veces.

1. **Partir la ficha.** La pregunta del PM tenía una respuesta que yo había dado mal en la ronda
   anterior («consolidar, no particionar»). Al leer el código del auditor —`app/fuentes.py`, función
   `repartir`— resultó que **partir sí funciona**, por el criterio max-min. Se midió y se corrigió.
2. **El kill switch.** El informe lo anotó como «no efectivo». El control existe y funciona; lo que
   el informe describe es **el límite de su propio alcance**. Eso no estaba escrito en ningún lugar
   que el auditor lea — en `AGENTS.md` no se mencionaba siquiera.
3. **`PII-005`.** De las diez reglas que incumplían en esa auditoría, nueve ya pasaban tras las
   rondas 0100 y 0101. La que no, era el derecho de información sobre datos personales — y la batería
   propia ya lo tenía medido como un volado de moneda: 3 de 5 y 1 de 5.
