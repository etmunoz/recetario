set -u
# Excepcion DEL PROYECTO, con motivo obligatorio: las comprobaciones que no pueden correr
# en un runner sin el manual central. Una por linea, "<etiqueta>|<motivo>".
OMITIBLES='cifras de la documentacion|su verificador vive en el manual central (repositorio privado, no autocontenido); la frena el post-commit, que es bloqueante'

# La lista no puede rotar: cada etiqueta nombrada tiene que existir en comprobaciones.
# Una lista mantenida a mano al lado de lo que enumera se desincroniza en silencio.
rotas=0
while IFS= read -r fila; do
  [ -n "$fila" ] || continue
  nombre="${fila%%|*}"
  if ! cut -d'|' -f1 .githooks/comprobaciones | sed 's/^!//' | grep -qxF "$nombre"; then
    echo "::error::la lista de omitibles nombra «$nombre», que ya no existe en .githooks/comprobaciones"
    rotas=$((rotas + 1))
  fi
done <<EOF
$OMITIBLES
EOF
[ "$rotas" -eq 0 ] || exit 1

fallos=0; omitidas=0; corridas=0
# Un comando que sale con 2 significa NO SE, y en CI eso FALLA: el punto de este trabajo
# es tener certeza, no un verde sobre algo que no se midio. Distinto es "no puede correr
# aqui, y esta declarado por que": eso se OMITE nombrando el motivo.
while IFS= read -r linea; do
  case "$linea" in ''|\#*) continue ;; esac
  etiqueta="${linea%%|*}"
  comando="${linea#*|}"
  etiqueta="${etiqueta#!}"
  motivo=$(printf '%s\n' "$OMITIBLES" | grep -F "$etiqueta|" | cut -d'|' -f2- || true)
  if [ "$CENTRAL" != "si" ] && [ -n "$motivo" ]; then
    printf '\n::group::%s (omitida)\n' "$etiqueta"
    echo "OMITIDA $etiqueta — $motivo"
    echo '::endgroup::'
    omitidas=$((omitidas + 1))
    continue
  fi
  printf '\n::group::%s\n' "$etiqueta"
  if sh -c "$comando"; then
    echo "ok    $etiqueta"
    corridas=$((corridas + 1))
  else
    codigo=$?
    if [ "$codigo" -eq 2 ]; then
      echo "NO SE $etiqueta (salida 2) — en CI se cuenta como fallo"
    else
      echo "FALLA $etiqueta (salida $codigo)"
    fi
    fallos=$((fallos + 1))
  fi
  echo '::endgroup::'
done < .githooks/comprobaciones

echo
echo "$corridas comprobacion(es) pasaron · $omitidas omitida(s) con motivo · $fallos fallaron."
if [ "$omitidas" -ne 0 ]; then
  echo "::warning::$omitidas comprobacion(es) no corrieron aqui. Para que corran, crear el secreto TOKEN_MANUAL_CENTRAL (PAT de alcance fino, contents:read sobre etmunoz/ingenieria)."
fi
if [ "$fallos" -ne 0 ]; then
  exit 1
fi
