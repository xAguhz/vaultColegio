# Corre dentro de FreeCADCmd (lo llama plano_dwg.sh). Abre el .FCStd del plano, exporta la hoja a DXF
# (vistas y cotas) y guarda los textos del rótulo en un .json al lado, para que rotulo_dxf.py
# agregue el marco y el rótulo (FreeCAD no exporta la plantilla SVG al DXF).
import json
import os
import traceback

log = open(os.environ["DXF_LOG"], "w")
try:
    import FreeCAD
    import TechDraw
    doc = FreeCAD.openDocument(os.environ["DXF_FC"])
    doc.recompute()
    page = [o for o in doc.Objects if o.TypeId == "TechDraw::DrawPage"][0]
    TechDraw.writeDXFPage(page, os.environ["DXF_OUT"])
    datos = {"plantilla": page.Template.Template, "textos": dict(page.Template.EditableTexts)}
    with open(os.environ["DXF_OUT"] + ".json", "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False)
    log.write("ok\n")
except Exception:
    log.write(traceback.format_exc())
log.close()
