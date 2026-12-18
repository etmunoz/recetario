> **Archivo:** `resultados/0076-el-repo-se-presenta.md`
> **Objetivo:** Resultado de hacer que el repositorio cuente lo que el sistema hace
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261218 1200 · **Última modificación:** 20261218 1200

# 0076 · El repositorio se presenta mal · resultado

## Qué se hizo

**1 · Una sección «Gobierno del agente» en el `README.md`**, con la ficha nombrada y enlazada
arriba de todo, y una tabla de trece preguntas —quién responde, qué puede ejecutar, cómo se apaga,
qué pasa con los datos de las personas, cómo se sabe que funciona…— cada una con su respuesta de una
línea y dónde está en detalle.

Va en el README porque **es lo primero que se lee**, y es corto: sobrevive al truncado. Cada fila es
un hecho verificable del sistema, no una promesa.

**2 · `AGENTS.md` nombra la ficha** en la tabla de entrada y en el orden de lectura.

**3 · `analisis.md` dice de cuándo es.** Un aviso arriba de todo: *esto es la brecha del 2026-12-01,
no el estado del sistema*, con el puntero a dónde está el presente. **No se reescribió el cuerpo**:
su valor es registrar contra qué se midió.

**4 · `docs/revisiones/` tiene README.** Explica que cada archivo es la foto de un momento, que
varios enumeran defectos ya corregidos, y que **no se reescriben**.

## Lo que lo sostiene

Tres pruebas, una verificada por mutación:

- `test_la_puerta_de_entrada_nombra_la_ficha_VIGENTE` — sobre `README.md` **y** `AGENTS.md`, con el
  nombre **derivado** de `work/`. Si mañana sale una v0.3.0 y los enlaces quedan en la vieja, falla.
  Es la misma forma del defecto, un paso más adelante.
- `test_los_documentos_de_brecha_dicen_de_cuando_son`
- `test_la_carpeta_de_revisiones_se_explica`

## Lo que esto no es

No es maquillaje para el auditor. La prueba de eso es qué **no** se tocó: no se copió la ficha a
`docs/` para que entrara en la lectura, no se recortó `analisis.md` para que no se viera feo, y no se
movió nada de sitio. Lo que cambió es que el repositorio **dice dónde está lo que responde** — y eso
le sirve igual a una persona que llega mañana.

Queda una pregunta honesta, que sólo contesta la próxima corrida: **cuánto del 51,4 era presentación
y cuánto es brecha real.** Si sube mucho, era presentación; si sube poco, el repositorio decía la
verdad y hay trabajo.

## Verificación

| Qué | Resultado |
|---|---|
| Suite | **582 pruebas en verde**, 10 omitidas |
| Enlaces de los cuatro archivos tocados | 100 · **0 rotos** |
| Cifras de la documentación viva | 13 de 13 |
| Mutación | quitar el nombre de la ficha del README hace fallar la prueba |
