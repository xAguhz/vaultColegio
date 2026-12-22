#!/bin/bash
# Fotos + hoja de contacto: ver.sh NOMBRE GRUPO "opciones" vistas...
N=$1; G=$2; O=$3; shift 3
F=~/.cache/swift_simulador/fotos; cd "$(dirname "$0")" || exit 1
rm -f $F/${N}_*.png
./foto.sh $G "$O --nombre $N" "$@" | grep -v ^foto
python3 hoja.py $F/hoja_$N.png $(ls -tr $F/${N}_*.png)
