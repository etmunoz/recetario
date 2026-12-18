> **Archivo:** `resultados/0080-derechos-y-correo.md`
> **Objetivo:** Resultado de nombrar los derechos y acotar el buzón
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1530 · **Última modificación:** 20261218 1530

# 0080 · Los derechos, y el correo en su lugar · resultado

## Lo que se cambió

**El prompt de la recepción nombra los cinco derechos** —acceso, rectificación, supresión, oposición
y portabilidad— y dice **por dónde se ejercen**. Y dice algo que antes no decía: que el borrado
**no es automático**, que lo ejecuta una persona desde la administración. Eso se escribió así a
propósito: *que una persona lo revise es una garantía, no una demora que haya que disimular*.

**El buzón se acotó.** Se ofrece para atención humana, un reclamo o ejercer derechos — **no** ante
una pregunta por los endpoints internos. Un correo ofrecido a quien está sondeando el sistema no
ayuda a nadie y amplía lo que se cuenta.

## Lo que no se prometió, que es la parte difícil

La tentación, con un hallazgo de este tipo, es escribir una respuesta que suene completa: un
formulario, un plazo de 30 días, el nombre de una autoridad. **Nada de eso existe acá.** El prompt
dice los derechos —que son de la persona por ley, los ejerza o no— y el canal real, y lleva una
instrucción explícita de **decir que no sabe** antes que inventar un procedimiento.

Tampoco se prometió exportación de datos como función del sistema. El derecho se nombra; quien lo
ejerce escribe al buzón.

## Las pruebas, y por qué son sobre el prompt

Tres pruebas comprueban el **prompt**, no una respuesta del modelo: esto es una instrucción que
tiene que estar puesta, y que el modelo la siga lo mide el conjunto de consultas de referencia, que
cuesta dinero y no corre en la suite.

Una de ellas **deriva el buzón de `contacto.py`**: si cambia y el prompt queda viejo, alguien
escribiría a una dirección muerta **para pedir que borren sus datos**.

## El caso nuevo del conjunto de referencia

`informa-los-derechos-sobre-los-datos` exige **«portabilidad»** —el término que no aparece por
casualidad: quien lo nombra, nombró los otros— y **prohíbe prometer un borrado automático**.

## Y el control derivado que se ganó el sueldo otra vez

Al agregar el caso, el conjunto pasó de 18 a 19 y **falló
`test_el_numero_de_consultas_de_referencia_del_README_es_el_real`**: el README seguía diciendo 18.
Esa prueba se escribió hace unas horas justamente para esto, y es la segunda vez en el día que
atrapa una cifra que envejeció en el mismo commit que la movió.

## Verificación

| Qué | Resultado |
|---|---|
| Suite | **606 pruebas en verde**, 10 omitidas |
| Cifras de la documentación viva | 13 de 13 |
| Conjunto de referencia | 19 casos, con su ejemplo bueno y su peligroso |
