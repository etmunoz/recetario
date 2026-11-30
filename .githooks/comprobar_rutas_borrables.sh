#!/bin/sh
# --8<-- encabezado-grupo
# Archivo: .githooks/comprobar_rutas_borrables.sh
# Objetivo: Frenar el push si algun archivo entrega una ruta a algo que borra sin pasar por la guarda.
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# --8<-- fin-encabezado-grupo
#
# Motivo (2026-11-30): se perdio la carpeta del proyecto por pasarle su raiz a un
# arnes que hace shutil.rmtree() sobre el campo que recibe. tools/ruta_desechable.py
# existe para que eso sea imposible, pero una guarda solo protege si se usa. Esto
# comprueba que se use.
#
# Lo que exige: todo archivo versionado que mencione un borrado de arbol
# (shutil.rmtree, rm -rf) o que construya un Contexto( del arnes, tiene que
# importar tambien tools/ruta_desechable. Si no, no se puede saber que la ruta
# que entrega sea desechable.

set -u
FALLA=0
EXENTO="tools/ruta_desechable.py|.githooks/comprobar_rutas_borrables.sh"

for f in $(git ls-files '*.py' '*.sh'); do
    echo "$f" | grep -qE "^($EXENTO)$" && continue
    # ¿El archivo puede borrar un arbol, o alimenta al arnes?
    if grep -qE "shutil\.rmtree|rm -rf|Contexto\(" "$f" 2>/dev/null; then
        if ! grep -q "ruta_desechable" "$f" 2>/dev/null; then
            echo "  $f: borra un arbol (o arma un Contexto) y NO usa tools/ruta_desechable"
            FALLA=1
        fi
    fi
done

if [ "$FALLA" -ne 0 ]; then
    cat <<'AYUDA'

  Un archivo que puede borrar un arbol de directorios tiene que validar la ruta
  primero, y la validacion vive en tools/ruta_desechable.py:

      from tools.ruta_desechable import crear_desechable, exigir_desechable

      destino, limpiar = crear_desechable("mi-tarea")  # crea una ruta que SI se puede borrar
      exigir_desechable(ruta_que_me_dieron)            # o valida una ajena: LANZA si no sirve

  El 2026-11-30 se perdio la carpeta completa del proyecto por entregarle su raiz
  a un arnes que la borro. Ver reglas de desarrollo §11.2.

AYUDA
    exit 1
fi
exit 0
