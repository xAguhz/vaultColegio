#!/bin/bash
# Uso: plano.sh <pieza.json> <carpeta_salida>
# Genera <NOMBRE>.FCStd y "<NOMBRE> plano.pdf" con FreeCAD (flatpak) en modo offscreen.
set -e
if [ $# -lt 2 ]; then echo "Uso: $0 <pieza.json> <carpeta_salida>"; exit 2; fi
AQUI="$(cd "$(dirname "$0")" && pwd)"
JSON="$(realpath "$1")"
mkdir -p "$2"
OUT="$(realpath "$2")"
# FreeCAD (GUI) abriria el .json como archivo si lo pasamos por argumento: se pasan por entorno
# En la pantalla oculta :99 (Xvfb) para que FreeCAD no aparezca en la pantalla del usuario.
# Con QT_QPA_PLATFORM=offscreen FreeCAD 1.1 se cuelga (no hay contexto GL): va con xcb sobre Xvfb.
# La carpeta de salida tiene que estar en el home (el flatpak no ve /tmp/claude-*).
D="${PLANO_DISPLAY:-:99}"
DISPLAY="$D" flatpak run --env=DISPLAY="$D" --env=QT_QPA_PLATFORM=xcb --env=PLANO_JSON="$JSON" --env=PLANO_OUT="$OUT" org.freecad.FreeCAD "$AQUI/plano_freecad.py"
