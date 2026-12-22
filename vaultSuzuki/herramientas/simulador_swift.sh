#!/bin/bash
# Abre el simulador de taller del Swift en Firefox, servido desde esta compu. Sirve la carpeta vaultColegio entera
# (solo para 127.0.0.1) porque, si existe, suma los datos ampliados de vaultSuzukiPablo, que no se publican.
# La primera vez necesita internet para la librería 3D; después anda sin conexión.
DIR="$(cd "$(dirname "$0")/../.." && pwd)"
PUERTO=8785
URL="http://127.0.0.1:$PUERTO/vaultSuzuki/3D/simulador/index.html"
if ! curl -s -o /dev/null "$URL"; then
  nohup python3 -m http.server "$PUERTO" --bind 127.0.0.1 --directory "$DIR" >/dev/null 2>&1 &
  for _ in $(seq 20); do curl -s -o /dev/null "$URL" && break; sleep 0.2; done
fi
exec firefox --new-window "$URL"
