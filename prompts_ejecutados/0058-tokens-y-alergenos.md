> **Archivo:** `prompts_ejecutados/0058-tokens-y-alergenos.md`
> **Objetivo:** Regenerar el documento de alérgenos, arreglar los tokens de la traza
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261202 2130 · **Última modificación:** 20261202 2130

# 0058 · El documento de alérgenos y los tokens

## Instrucción del PM

> «fusiona el 45, regenera el documento de los alèrgenos, arregl alo de los tokens como te parezca
> mejor. y me explicas en detalle la Fase 5, para entender què hacemos de ahì.»

## Lo que encontró cada una

Las dos tareas, que parecían de limpieza, destaparon un defecto cada una:

- **Los tokens:** no los negaba el proveedor. **Los descartaba nuestro código.**
- **El documento:** para imprimir el vocabulario de alérgenos hacía falta una constante, y no
  existía — vivía en un comentario. **Nada lo validaba**, y un tipeo hacía que una receta se
  declarara libre de un alérgeno que llevaba.
