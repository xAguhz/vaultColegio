#!/bin/bash
# Exporta las capas de a dos procesos a la vez (más de dos no entra en la memoria de la placa).
# Uso: ./exportar.sh [capa …]   (sin nada: todas)
cd "$(dirname "$0")" || exit 1
f() { blender -b --factory-startup --python exportar.py -- "$@" 2>&1 | grep -E "CAPA|rror|OOM|memory"; }
if [ $# -gt 0 ]; then a=(); b=(); i=0; for c in "$@"; do if ((i++ % 2)); then b+=("$c"); else a+=("$c"); fi; done
else a=(motor exterior electrico); b=(mecanismos chasis interior); fi
f "${a[@]}" & [ ${#b[@]} -gt 0 ] && f "${b[@]}" & wait
