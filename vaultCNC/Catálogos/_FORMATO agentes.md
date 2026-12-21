---
tags: [catalogos, interno]
---
# Format for catalog notes (instructions for agents, ASD-STE100)

Language of the notes: **Spanish (castellano rioplatense, "vos")**. Instructions in this file: ASD-STE100.
This format is for all manufacturer catalogs. The Kennametal Universal catalog is already done in `Kennametal/` (format in `Kennametal/_FORMATO agentes.md`). Do not do it again.

## Sources
- PDFs: `~/Colegio/vaultColegio/vaultCNC/Manuales_PDF/ESCUELA/CNC/MANUALES Y CATALOGOS/`. Do not move, change or delete them.
- Text: `pdftotext -layout -f N -l N <pdf> -`.
- The text layer mixes table columns. For each table and chart, render the page and look at the image before you write values:
  `pdftoppm -f N -l N -r 110 -png <pdf> <your scratch folder>/<prefix>_pN`. Read the PNG with the Read tool.
- If a value is not clear, write `(?)`. Do not guess.
- Always write the printed page label AND the PDF page (example: `A034 (PDF 52)`).

## Where to write
- Notes: `~/Colegio/vaultColegio/vaultCNC/Catálogos/<catalog folder>/<your subfolder>/`. Write only in your folder.
- Images: `~/Colegio/vaultColegio/vaultCNC/Catálogos/img/` with names `<prefix>-p<PDFpage>-<short-name>.png`. Use your own prefix. Crop with PIL to the figure only. Max width 1400 px. Embed with `![[<file>.png]]`.
- Use an image only when text cannot explain it: dimension drawings, ISO designation charts, chip-breaker application charts, tool shapes. Transcribe plain tables as Markdown tables.
- Do not write in other folders of the vault. Do not use git.

## What to transcribe
- **Turning data: complete** for external turning, grooving, parting, threading: designation tables, dimensions, grades, cutting data (Vc, feed, depth of cut), application ranges. Use metric values.
- **Other sections (milling, drilling, spare parts, tool systems): short summary only.** One note per section with the page range, the product families and one line for each family.
- **Prose and marketing text: summarize in your own words.** Do not copy paragraphs.
- One note per product family (example: `CNMG - placas rómbicas 80°.md`), plus one `00 <section>.md` with the list of notes and page ranges.

## Note template
```
---
tags: [<fabricante>, <familia>]
catalogo: "<catalog name>"
paginas: "A034 (PDF 52)"
comando: T0101 | T0303 | T0505 | otros | no-torno
ajedrez: alta | media | baja | no
equivale: "<ISO equivalent or Kennametal equivalent, if known>"
---
# <Family name>
**Qué es:** one or two lines.
**Para qué comando:** T0101 desbaste / T0303 definición del perfil / T0505 ranurado y tronzado / otros / no-torno. Give the reason.
**Para piezas de ajedrez:** reason for the `ajedrez` value.

## Datos
(tables)

## Cómo se lee
(how to read this page, traps, units)
```

## Classification rules
- `T0101` (desbaste): external turning for roughing: strong shapes (C 80°, W 80°, S 90°, T 60°), roughing or medium chip breakers, bigger nose radius.
- `T0303` (definición del perfil): external turning tools that copy a profile: V 35°, D 55° inserts, holders with lead angle that permit back cutting (example: DVJN, SVJB, DDJN), finishing chip breakers, small nose radius.
- `T0505` (ranurado y tronzado): external grooving, grooving-turning, parting.
- `otros`: threading, boring bars, internal tools, internal grooving, drills for the tailstock.
- `no-torno`: milling, end mills, machining-center holders, collets.
- A family can have two commands. Write the main one in `comando` and explain.

## Chess-piece criteria (`ajedrez`)
The students make chess pieces on a CNC lathe (WinUnisoft, Fanuc):
- Material: **SAE 4140 steel (ISO group P)**. Bar **Ø30 mm**. Pieces Ø26 max, 32–39 mm long.
- Profiles: concave arcs R1.5–R40, small necks, steep walls, grooves 3 mm wide, parting.
- Turret: **20×20 mm shank** holders.
- Current Kennametal choice: T0101 DCLN2020K12 + CNMG120408RP; T0303 DVJN2020K16 + VNMG160404FP; T0505 A4SM 2016K0317 + A4G0305M03U02GMN (3.05 mm wide, 17 mm max depth).
- `alta`: external tool, fits 20×20 shank, good for steel P, can make these profiles.
- `media`: usable but not ideal (bigger shank, only roughing, other material group).
- `baja`: lathe tool but not for these pieces (internal, threading, large sizes).
- `no`: not a lathe tool.

## Equivalence
For each `alta` item, write the closest equivalent of the current Kennametal choice in `equivale` (same ISO shape, size, nose radius, holder style). If there is no clear equivalent, write `—`.

## Report to the orchestrator (ASD-STE100, max 250 words)
List of notes written, number of images, pages you could not read clearly, and the 3–6 items with `ajedrez: alta` (catalog number + page + equivalent).
