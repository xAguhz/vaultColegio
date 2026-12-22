#!/bin/bash
# Varias fotos de control: foto.sh GRUPO "opciones comunes" vista1 vista2 ...
# Un solo Blender saca todas las vistas; un turno común (3 lugares) cuida la memoria de la placa de video.
cd "$(dirname "$0")" || exit 1
G=$1; OP=$2; shift 2
VS=$(IFS=,; echo "$*")
T=${XDG_RUNTIME_DIR:-/tmp}/swift_foto
for intento in 1 2 3; do
  while :; do
    for i in 1 2 3; do exec 9>"$T.$i"; flock -n 9 && break 2; done
    sleep 1
  done
  S=$(blender -b --factory-startup --python armar.py -- $G --solo-foto --foto "$VS" $OP 2>&1)
  exec 9>&-
  echo "$S" | grep -q 'out of GPU memory' || break
  sleep 3
done
echo "$S" | grep -E '^foto|rror' | grep -v HIPEW
