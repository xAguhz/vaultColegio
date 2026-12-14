#!/bin/bash
# Uso: plano_dwg.sh <carpeta del plano>   (la que tiene <NOMBRE>.FCStd)
# Genera "<NOMBRE> plano.dxf" y "<NOMBRE> plano.dwg" (AutoCAD 2018) con el marco y el rótulo EEST3.
# Pasos: FreeCADCmd exporta la hoja a DXF -> rotulo_dxf.py agrega la plantilla -> ODA File Converter.
# ODA File Converter (AppImage) va en ~/Aplicaciones/ODA; necesita una pantalla X (usa :99 si no hay otra).
set -e
if [ $# -lt 1 ]; then echo "Uso: $0 <carpeta del plano>"; exit 2; fi
AQUI="$(cd "$(dirname "$0")" && pwd)"
CARP="$(realpath "$1")"
FC="$(ls "$CARP"/*.FCStd | grep -v FCBak | head -1)"
NOM="$(basename "$FC" .FCStd)"
ODA="${ODA:-$HOME/Aplicaciones/ODA/ODAFileConverter.AppImage}"
TMP="$(mktemp -d)"
mkdir -p "$TMP/in" "$TMP/out"
DXF="$TMP/in/$NOM plano.dxf"
flatpak run --command=FreeCADCmd --filesystem="$TMP" --env=DXF_LOG="$TMP/log.txt" --env=DXF_FC="$FC" \
  --env=DXF_OUT="$DXF" org.freecad.FreeCAD "$AQUI/plano_dxf_fc.py" >/dev/null 2>&1 || true
if ! grep -q '^ok' "$TMP/log.txt" 2>/dev/null; then cat "$TMP/log.txt"; exit 1; fi
python3 "$AQUI/rotulo_dxf.py" "$DXF"
rm -f "$DXF.json"
DISPLAY="${PLANO_DISPLAY:-:99}" "$ODA" "$TMP/in" "$TMP/out" "ACAD2018" "DWG" "0" "1" "*.dxf" >/dev/null 2>&1
cp "$DXF" "$CARP/"
cp "$TMP/out/$NOM plano.dwg" "$CARP/"
echo "DWG: $CARP/$NOM plano.dwg"
rm -rf "$TMP"
