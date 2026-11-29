<!--encabezado-grupo-->
> **Archivo:** `resultados/0005-puntero-ingenieria.md`
> **Objetivo:** Registro 0005 — reporte de los pasos 0 (diagnóstico) y 1 (puntero) de la adopción
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261129 2045 · **Última modificación:** 20261129 2045
<!--/encabezado-grupo-->

# Registro 0005 · Adopción del manual de ingeniería — pasos 0 y 1

Prompt: [`prompts_ejecutados/0005`](../prompts_ejecutados/0005-puntero-ingenieria.md) ·
Evidencias: [`evidencias/0005-puntero/`](../evidencias/0005-puntero/) ·
Registro de adopción: [`docs/adopcion_ingenieria.md`](../docs/adopcion_ingenieria.md)

## Paso 0 · Diagnóstico — hecho

Se midió la distancia contra el estándar **leyendo**, sin modificar nada salvo crear el informe. Cada
afirmación quedó con su dato: no «hay documentación», sino «5 `.md` en la raíz, 5 en `docs/`, sin
carpeta de históricos, 0 generados versionados».

**Lo que bloquea trabajo seguro:**

1. **Sin hooks** — nada impide que un secreto entre al historial, en un proyecto que maneja claves de
   API, de base y de buzón. El riesgo está **demostrado**: durante esta misma sesión el script de
   despliegue iba a subir `credenciales/` al servidor y se detectó a mano, no por una barrera.
2. **Sin CI** — 151 tests herméticos que corren en 4 s y solo se ejecutan si alguien se acuerda.
3. **`ingenieria.rutas-prohibidas` sin declarar.**

**Lo que cuesta tiempo cada vez:** la puerta de entrada no llevaba a las reglas; `CONVENCIONES.md` no
declara stack, arquitectura, proceso ni Definition of Done; la hoja de ruta está en tres documentos; el
`README.md` no indexa la documentación; y `tools/aplicar_encabezados.py` daña archivos, así que la
herramienta que debería hacer cumplir la regla de encabezados no se puede usar.

**Cómo entró el análisis del punto 6 (registro 0004).** Reordena tres pasos: el **8 (seguridad)** deja
de ser deuda declarable, porque el punto 6 clasifica como crítico lo que puede dañar a las personas;
**dos manuales** pasan a ser requisito del negocio (integración y resolución de problemas); y los **39
requerimientos con identificador** del análisis son media especificación del sistema ya escrita.

## Paso 1 · Puntero — hecho

- **`AGENTS.md`** se **amplió, no se reemplazó**: conserva íntegras sus secciones de proyecto (Piezas,
  Flujo del coordinador, Reglas de arquitectura, Estructura, Entorno) y suma las cinco que pide el
  paso: alerta de arranque con orden de lectura numerado, por qué existe el archivo, los límites del
  agente en tres niveles, dónde está cada cosa, y la sección **`## Reglas de ingeniería`** copiada
  **tal cual** de la plantilla del paquete, dejando solo la vía que usa el proyecto (plugin de Claude
  Code). De 130 a 209 líneas.
- **`CLAUDE.md`** creado con una sola línea, `@AGENTS.md`. Los dos no pueden tener contenido: dos
  archivos con las mismas reglas divergen.

**Las cinco reglas duras** que sostienen el hueco hasta que exista `docs/reglas/reglas_desarrollo.md`
salen de lo que ya costó caro en este proyecto: el esquema propio en la base compartida, la suite
hermética por construcción, los secretos fuera del repositorio y del chat, el gateway como único acceso
con el correo limitado a la allowlist, y nada de volver a SQLite.

## Verificación

| Criterio del paso | Resultado |
|---|---|
| Todo enlace relativo resuelve, o está marcado como pendiente | **24 de 24 resuelven, 0 rotos** |
| El archivo que aún no existe, declarado | `docs/reglas/reglas_desarrollo.md` marcado con 🚧 y «lo crea el paso 3», en las dos entradas donde se ofrece como lectura |
| `CLAUDE.md` sin contenido propio | 1 línea, 10 bytes |
| El contenido nuevo enlaza en vez de duplicar | 18 enlaces a documentos existentes; las reglas duras citan su ADR o su archivo |
| Encabezado exacto de la sección del manual | `## Reglas de ingeniería` ✓ |
| Suite | 151 pasan, 10 se saltan |

## Estado y pendientes

Pasos 0 y 1 cerrados en `docs/adopcion_ingenieria.md`. **El siguiente es el 2 (`higiene`)**, que es
donde se resuelven los dos hallazgos que hoy bloquean: los hooks y la declaración de rutas prohibidas.

Quedó anotado en el registro de adopción, en «Lo que NO se va a tocar»: el encabezado de grupo en cada
archivo, la bitácora de tres patas (más estricta que el estándar), `analisis.md` en la raíz y los `.txt`
de entrega del curso. Y dos **propuestas al manual central**: que el aislamiento por rol y base no
alcanza cuando se comparte instancia —hace falta esquema propio—, y que la suite debe ser hermética por
construcción y no por disciplina.
