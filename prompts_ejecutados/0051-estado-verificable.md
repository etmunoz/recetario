> **Archivo:** `prompts_ejecutados/0051-estado-verificable.md`
> **Objetivo:** Poder verificar el estado del catálogo sin depender de que un print llegue al journal
> **Grupo del curso:** Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
> **Creación:** 20261201 1825 · **Última modificación:** 20261201 1825

# 0051 · El estado del catálogo se le pregunta a los datos, no al log

## Lo que pasó

El PM reinició los seis servicios y corrió la verificación que yo había indicado:

```
$ sudo journalctl -u recetario-api -n 40 --no-pager | grep catalogo
$
```

Nada. Y **mi comando estaba mal por dos motivos a la vez**, que es lo que hizo que el silencio no
significara nada.

## Lo que eso pide

No es «arreglar el comando». Un log que no salió y un dato que no se escribió **se ven idénticos**, y
mientras la verificación dependa de un mensaje, no es una verificación.
