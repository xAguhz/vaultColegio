---
tipo: procedimiento
idioma: en (ASD-STE100)
tags: [procedimiento, cnc, ste100, agentes]
---

# Procedimiento para IA (STE100)

Este procedimiento está escrito en inglés técnico simplificado (ASD-STE100) para otras sesiones y modelos de IA. Va de «recibir un TP nuevo» a «entregar e informar». Cada regla enlaza con el error que evita en [[Errores y correcciones]]. Contexto: [[01 Método de trabajo]], [[00 Inicio]], [[Bitácora]].

> [!warning] Who edits the vault
> Only the main session edits the vault and uses git. Other sessions send a report (see section 13).

## Terms (use the same word for the same thing)

| Term | Meaning |
|---|---|
| TP | one practical job for one student |
| piece | one chess piece (pawn, bishop, rook, queen, king) |
| JSON | the file `Piezas/<name>.json` |
| program | the `.nc` file |
| project | the WinUnisoft files `.prj .nc .txt .wmf` |
| plunge | one cut down in X with the T0505 grooving tool |
| report | the student document (Word and Google Doc) |
| main session | the session that edits the vault and uses git |
| stage | one part of the work. It has one process and one control |
| control | a check with a limit and written evidence |
| draft | a TP with one or more assumed data |

## 0. Work in stages: process, then control

Do one stage at a time. Do the process. Then do the control. Start the next stage only when the control passes.

| Stage | Process | Control: limit to pass | Who or what controls | If it fails |
|---|---|---|---|---|
| 1 Data | section 2 | Each datum has a value and a source. No datum is assumed. | `control_tp.py 1` | Ask the user. |
| 2 JSON | section 3 | Round values, diameter below the bar, possible arcs, no equal arcs in a row. The inserts reach the full profile (HC-12). No square groove is narrower than the blade (RG-16). | `control_tp.py 2` | Correct the JSON. |
| 3 Drawing | section 4 | PDF and DWG newer than the JSON. All dimensions present. You looked at the PDF and at the DWG converted to DXF. | `control_tp.py 3 --vi` | Go back to stage 2 or 3. |
| 4 Tools | section 5 | Radius and width of the `.prj` agree with the inserts. The tools pass all the rules of the selector. The captures show no REVISAR and no NO PASA. | `control_tp.py 4 --vi` | Go back to stage 4. |
| 5 Program | section 6 | 0 errors, one G94 for each plunge, facing from X-1.6. The program agrees with the generator and with the data of stage 1. `control_programa.py` shows PASA. | `control_tp.py 5` | Correct the generator or the JSON. |
| 6 Material | section 7 | Missing material 0,21 mm or less. Rest 0,45 mm or less. No G00 in the material. | `control_tp.py 6` | Go back to stage 5. |
| 7 WinUnisoft | section 8 | 0 collisions, 0 errors, time above 0:00. | `control_tp.py 7 --vi` | Go back to stage 5. |
| 8 Report | section 9 | Program and time agree with stages 5 and 7. No mention of other TP. You read each page of the PDF. | `control_tp.py 8 --vi` | Go back to stage 8. |
| 9 Delivery | sections 10 to 12 | The `.nc` in the zip is equal to the `.nc` in the folder. The user said yes to this delivery. | `control_tp.py 9 --vi` | Do not send. |

1. Run `herramientas/control_tp.py iniciar <folder>`. Fill `control.json`: the data, the source of each datum and the file paths.
2. Run `herramientas/control_tp.py <folder> <stage>` after each process. Use `--vi "<what you saw or measured>"` where the table shows it.
3. Do not continue when the result is NO PASA, FALTA MIRAR or FRENO.
4. Do not write evidence for a check that you did not do.
5. If you change a file, go back to its stage. The tool cancels that stage and the stages after it.
6. If you change the program by hand, write the change and the reason in `arreglo_a_mano`. Report it, because the generator still has the error. (AG-6)
7. A draft stops after stage 7. Show the sheet to the user and ask for the missing data. Do not make the full report. (AG-5)
8. If the user orders the delivery of a draft, tell the user which stages did not pass. Then obey the user. Write DRAFT on each file.
9. Before you write a fact in a mail, compare it with `control.json`. (ML-3)
10. Send `Control.md` with the report of each stage. Keep `control.json` and `Control.md` local.
11. The tool does not check the tool holder, the look of the drawing or the look of the report. You must look.

## 1. Receive a new TP

1. Read [[00 Inicio]], [[01 Método de trabajo]] and `Piezas/FORMATO.md`.
2. Read the last 10 entries of [[Bitácora]]. Use `rg` to find the topic.
3. Read [[Errores y correcciones]]. Do not repeat a listed error.
4. Ask the user for the data in step 2 before you start. Do not guess.

## 2. Data to ask the user

1. Ask for the course. Prevents a wrong title block. [[Errores y correcciones#Planos e IRAM 4502]] (PL-9).
2. Ask for the student, the TP number and the date. Use the TP number in the vault. Do not write names.
3. Ask for the pieces and the sketch or drawing.
4. Ask for the bar diameter. The default is Ø30 with a base of Ø26.
5. Ask for the material. SAE 4140 is group P. Prevents wrong speeds. [[Errores y correcciones#Herramientas y catálogo]] (HC-1).
6. Ask which rules apply to this TP:
   - Grooving with G90 or with vertical G94 plunges. [[Errores y correcciones#Ranurado T0505 y G94]] (RG-4).
   - Tip radius compensation on or off. [[Errores y correcciones#Radio de punta y compensación]] (RP-7, RP-8).
   - Which students get a changed rule. Do not apply a new rule to an old TP without a request.
7. If the sketch has dimensions that do not agree, tell the user. Measure with a known scale. [[Errores y correcciones#Planos e IRAM 4502]] (PL-23).

## 3. Write the JSON of the piece

1. Write `Piezas/<name>.json` in the format of `Piezas/FORMATO.md`.
2. Use diameter for `x`. Use negative `z` toward the base.
3. Put the points in order from the tip (Z0) to the base.
4. Use round values. Use 0,1 mm, or 0,05 mm for R3,25 and Z-32,25. [[Errores y correcciones#Coordenadas y redondeos]] (CR-2, CR-3).
5. Check that no arc goes outside its neighbor diameter. [[Errores y correcciones#Planos e IRAM 4502]] (PL-10).
6. Replace two equal arcs in a row with one tangent arc. (PL-6).
7. Mark small fillets with `"empalme": true` when the teacher asks for them. (PL-17).
8. Set `"ranurado": "g90"` only for a TP that keeps G90 grooving. [[Errores y correcciones#Ranurado T0505 y G94]] (RG-2).
9. Keep the maximum diameter below the bar diameter. Check the fillet bulges. [[Errores y correcciones#Coordenadas y redondeos]] (CR-1).
10. Keep the JSON local. It holds title block data. [[Errores y correcciones#Privacidad y git]] (PG-2).

## 4. Make the drawing (IRAM 4502)

1. Run `herramientas/plano.sh <json> <output folder>`. Put the output folder inside the home folder.
2. Run it without `HOME=/home/chagus`. It fails silently with that variable. [[Errores y correcciones#Entorno y pantalla oculta]] (EN-3).
3. Run every graphic program on a hidden display. Use one display for each session. Make sure that no other session uses the number. Do not open windows on the user screen. (EN-1, EN-5).
4. Use the line group 0,5: outlines 0,5; dimensions and axes 0,25; title block frame 0,7. [[Errores y correcciones#Planos e IRAM 4502]] (PL-19).
5. Use the axis line 04.1 (long dash and dot). Look at the PDF. A continuous axis is wrong. (PL-18).
6. Write the scale 1:1 in the title block. Use the real piece size in the dimensions. (PL-11).
7. Use the value of the JSON for each dimension. (PL-3).
8. Put a large radius (R25, R40, R80) as text with a short line. (PL-4, PL-22).
9. Use one dimension for two equal arcs in a row. (PL-5).
10. Make the axes agree in the three views. The vertical axis is the same in views 1 and 2. The horizontal axis is the same in views 2 and 3. (PL-20).
11. Check that no number touches another dimension or the title block. (PL-7, PL-14).
12. Use `MAX_ARRIBA` = 6 diameters above the piece. Put the others below. (PL-14).
13. Make the DWG with `HOME=/home/chagus herramientas/plano_dwg.sh <folder>`. Check the file date. [[Errores y correcciones#Entorno y pantalla oculta]] (EN-2).
14. Convert the DWG to DXF with ODA. Draw it with `ver_dxf.py`. Look for broken characters. [[Errores y correcciones#Planos e IRAM 4502]] (PL-13).
15. If FreeCAD stops, look for a dialog on your hidden display. (PL-21).

## 5. Select the tools

1. Read [[Elegir herramienta desde el plano]]. Then use these commands. The catalogs are local only.
   - `herramientas/alcance.py <json>`: it tells you if each insert shape reaches the profile. (HC-12)
   - `herramientas/elegir_herramienta.py <json> --marca <ken|mit|san|kor|isc>`: it gives the tools and the reason for each rejected tool. (HC-11)
   - `herramientas/probar_marcas.py <output folder> <json> --juegos san-v,mit-v`: it selects, generates, controls and measures the program for each tool set. It works on copies.
   - Select the insert again after you generate the program. Use the measured passes and feeds. The first selection is temporary. (HC-15)
   - If the insert shape changes, put `radio`, `alfa`, `filo`, `sep_x`, `sep_z` and `ang_mango` in `herramientas_prj`. (FS-6)
   - A D55 insert that needs the T0505 to complete the profile is on trial until `control_filos.py` passes. (HC-16)
   - Do not copy `"ranurado": "g90"` from the TP2 to a new piece. (RG-19)
   - `herramientas/capturas_manual.py <json> --marca <brand> --nc <nc> --salida <folder>`: it makes one capture for each datum. (CI-16)
   - `herramientas/ficha_herramientas.py <json> --marca <brand> --nc <nc> --dueno "<owner>"`: it makes one sheet for the user. Keep it local.
   - If a capture shows REVISAR, look at the image. Make sure that the marked row is for your material. Then write the result in `Catálogos/datos/ajustes_capturas.json`. (CI-17)
   - If the selector shows INCOMPLETA or NO HAY OPCION, use a different brand. Do not write a code that the catalog does not have.
   - Write the selected brand and options in `herramientas` in `control.json`.
2. Use the speeds of group P for SAE 4140: T0101 150 m/min; T0303 and T0404 200 m/min; T0505 120 m/min. [[Errores y correcciones#Herramientas y catálogo]] (HC-1).
3. Select the tool by material. Use the A4G…GMN insert for steel. (HC-2).
4. Look at the full range of each catalog value. Compare the values. Then choose one and write the reason. [[Errores y correcciones#Herramientas y catálogo]] (HC-6).
5. Measure the depth of cut in the current `.nc` file. Check that it is in the range of the chip breaker. Kennametal RP needs 1,1 mm or more per side. Kennametal FP needs 0,3 mm or more. Other brands have other limits. (HC-3, HC-8).
6. Leave 0,6 mm per side after roughing. The T0303 and T0404 cut 0,3 mm to 2,0 mm per side. Use the maximum value to select the chip breaker. (HC-9). [[Errores y correcciones#Desbaste T0101 y refrentado]] (DB-2, DB-3).
7. Use the real insert width of the T0505: 3,05 mm. For new work, use the insert A4G0305M03U04GMN (radius 0,4) at F0,1. The generator writes this radius in the `.prj`. Do not change approved work. To generate a TP2, TP3 or TP4 piece again, write `"radio_t5": 0.2` in a copy of its JSON file. (HC-10, HC-13). Use the holder 2020K0317 (20×20). (HC-4, HC-5).
8. Write the insert nose radius in the `.prj`: 0,8 for CNMG120408; 0,4 for VNMG160404; 0,4 for A4G0305M03U04GMN. [[Errores y correcciones#Radio de punta y compensación]] (RP-1).
9. Name in the report only the tools that the piece uses. [[Errores y correcciones#Capturas e informes]] (CI-3).
10. Do not run installers or cracks from unknown sources. The student installs the program. [[Errores y correcciones#Pendrive y Drive]] (PD-5).

## 6. Generate the program

Run `herramientas/generar_winunisoft.py <json> <output folder>`. Then apply these rules.

1. Rough with G90. Do not use G71, unless the user asks for it (see section 6b). [[Errores y correcciones#Desbaste T0101 y refrentado]] (DB-1).
2. Start the first G90 at 1,2 mm per side or more. Round the diameters to 0,5 mm. (DB-2). [[Errores y correcciones#Coordenadas y redondeos]] (CR-3).
3. Round to the safe side. Round the groove walls and the parting off outward. (CR-4).
4. Start the facing at X-1.6 (X minus 2 times the nose radius). The tool then cuts to X0. [[Errores y correcciones#Desbaste T0101 y refrentado]] (DB-8).
5. Write one F for each tool. Write F again only when the tool or the value changes. [[Errores y correcciones#Avances y F]] (AV-1, AV-5).
6. Do not repeat G90 or G94 inside the same cycle. Write only the coordinate that changes. Exception: a G94 continuation line must not change Z (see step 10). (AV-3, AV-6).
7. Use F0,1 for the T0505. A bigger F makes WinUnisoft slow. [[Errores y correcciones#Ranurado T0505 y G94]] (RG-6).
8. Write a `G00 X.. Z..` before and after each G90 and G94 cycle. Write `G00 Z100` for the tool change. (RG-3).
9. Cut with the T0505 only when it goes down in X. Do not turn in Z with it.
10. Write one G94 for each plunge. Start each G94 at its own Z. (RG-10).
11. Write no continuation line that changes only Z. That line moves the tool in Z at feed rate. (RG-10).
12. Use a Z step of 2,9 mm between plunges (insert 3,05 mm wide). Write one `G00 X Z` between two G94 cycles. (RG-10).
13. Use up to 13,6 mm radial depth per plunge (80 % of 17 mm). Go to full depth in one pass. (RG-10).
14. Use the fewest plunges. Keep them 1,5 mm apart or more. Leave 2,5 mm or less for the finishing tool. (RG-7, RG-8).
15. Leave the finishing tool 2,0 mm or less on steep walls. Add a plunge if the step is bigger. [[Errores y correcciones#T0303, T0404 y rincones]] (T3-5, T3-6).
16. Leave each plunge exactly at the bottom of a round groove. Use the grid-exact X (for example X20). (T3-3).
17. Add a plunge against a wall where a cylinder ends in a corner. The T0505 then cuts the sharp corner. (T3-4).
18. Leave the plunge flush with the wall. Its Z is the wall minus 3,05 mm. Do not round this Z to 0,1 mm. A rounded Z leaves a lip or cuts the ring. (T3-2, RG-13).
19. Exit a pass with a short G01 before the G00. Use a margin of ±8 mm in Z and +4 mm in diameter. [[Errores y correcciones#Ranurado T0505 y G94]] (RG-11); [[Errores y correcciones#Radio de punta y compensación]] (RP-7).
20. Do not use a diagonal G00 near the piece. Go to a safe X, move in Z, then go down. [[Errores y correcciones#Ejercicios DPM III]] (DP-1).
21. Use the tip radius compensation of the generator only when the TP uses it. Ask the user. (RP-2, RP-8).
22. Write sharp convex corners with G01 (extend the two tangents). Do not add small arcs. [[Errores y correcciones#Radio de punta y compensación]] (RP-6).
23. Check the secondary cutting edge. See section 7.
24. Do not regenerate a program that you already delivered. Patch it with a function. Compare the paths. [[Errores y correcciones#Desbaste T0101 y refrentado]] (DB-9); [[Errores y correcciones#Avances y F]] (AV-4).
25. For an old TP, ask which rule applies. The TP2 keeps G90 grooving. [[Errores y correcciones#Ranurado T0505 y G94]] (RG-2, RG-4).
26. Do not finish a collar with the neutral T0909. Use the pair T0303 and T0404. (FS-8).
27. After you change a cycle, check the start point of the next line. (DP-13).

## 6b. Fixed cycles and threads (only when the user asks)

Use this section when the user asks for G71, G72, G70, G75 or G76. For a normal TP, use section 6 (G90 and G94).

Run `herramientas/ciclos_fijos.py <json> <output folder> --desbaste g71`. Use `g72` for face roughing. The script makes the program and does the checks. Do not write these files in the folder of an approved TP.

1. Make a P-Q profile that only increases in diameter toward the base. If the profile decreases, WinUnisoft does not rough the part and gives no message. [[Errores y correcciones#Ciclos fijos y roscado]] (CF-1).
2. Keep each valley closed in the P-Q profile. Open the valley with the T0505 after the G70. (CF-1).
3. Divide each long arc of the P-Q profile into short arcs with the same radius. WinUnisoft roughs an arc along its chord. The chord must not go more than 0,3 mm into the stock. (CF-7).
4. Write a block number on the first block, on the last block and on the block after the last block. (CF-2).
5. Start the G70 at the same X and Z as the G71 or G72. Write `G99 F.2` before the G70. (CF-3).
6. In the G75, P is the peck depth in X. Q is the step in Z. Write the two values in micrometres. (CF-4).
7. Do not use the G75 for only one plunge. Use G94 for one plunge. Use G01 for the parting off. (CF-5).
8. Cut the relief groove with the G75 before you cut the thread with the G76. (RO-4).
9. Make the relief groove 2 pitches wide or more. Put the final Z of the G76 in the middle of the groove. (RO-4).
10. Use G97 for the thread. Start the G76 2 pitches before the thread. (RO-1, RO-3).
11. Get the core diameter from the table. Do not round it. (RO-2).
12. Use a first pass of 0,5 mm or less. (RO-5).
13. Put a cutter height in the `.prj` that is larger than the thread height. (RO-6).
14. Simulate the program. Then run `herramientas/silueta_wus.py <json> <screenshot>`. Zero collisions do not show that the tool cut the part. (CF-6).

## 7. Check the secondary cutting edge and the corners

1. Remember: the secondary edge of the T0101 (CNMG) is at 5° from Z toward +Z.
2. Remember: the secondary edge of the T0303 and T0404 (VNMG) is at 52°.
3. Run `herramientas/control_filos.py <json> <nc>`. It simulates the material with the secondary edges. Do not check only the tip. [[Errores y correcciones#Filo secundario]] (FS-1).
4. Check each thin ring (for example 1,5 mm). Each ring must be within 0,21 mm of the drawing.
5. Check the corners at the bottom of each groove. The T0303 finishes a corner that the T0404 cannot reach. [[Errores y correcciones#T0303, T0404 y rincones]] (T3-1).
6. Check the groove bottoms for a line in the middle (a mark of two tools). (T3-3).
7. Check the tip of the piece (neck, small disc). (T3-2).
8. Check the center of the front face. It must reach X0. [[Errores y correcciones#Desbaste T0101 y refrentado]] (DB-8).
9. Write in the report each area that the insert cannot reach. (T3-8).
10. Check the start of each pass near a ring. The secondary edge must not touch the ring. (FS-4).
11. Run `herramientas/control_programa.py <nc>`. The shape controls do not find a wrong F, speed, offset or retract. (PR-1 to PR-4, RG-17).
12. If you change the generator, run `herramientas/entrenar_programa.py`. Then compare the real pieces before and after the change.

## 8. Simulate and take screenshots

1. Start WinUnisoft with `herramientas/winunisoft_oculto.sh`. Set `HOME=/home/chagus` and `WUS_PANT=:<number>` with your own display (section 4, step 3). [[Errores y correcciones#Tiempos y simulación en WinUnisoft]] (SW-6).
2. Check that WinUnisoft is open and that the temporary folder exists after a restart. (SW-3).
3. Simulate with `sim_lote.py`. A time of 0:00 means that the simulation did not run. Press Run. (SW-4).
4. Do not trust a `Ttime` of 0. Look at the Abort button. (SW-1).
5. Read the `.ERR` two lines before the reported line. [[Errores y correcciones#Ejercicios DPM III]] (DP-2).
6. Require 0 collisions and 0 errors. Write the time of each piece.
7. Run `simular_nc.py` to compare the profile with the JSON. Write the maximum excess and the maximum rest.
8. Take one screenshot for each tool with `esquemas_wus.py`. Check the box «Cambio Hta.» (not «Colisión»). (SW-5).
9. Frame the screenshots with `encuadrar_esquemas.py`. The tip must not touch the edge. The full red path must be visible. [[Errores y correcciones#Capturas e informes]] (CI-11, CI-12).
10. Redraw the path images with `dibujar_png` after each program change. (CI-8).
11. Show the user the final result: send one sheet with the final images. Write on each image whose piece it is. Names stay in local images only. [[Errores y correcciones#Privacidad y git]] (PG-4).
12. Measure the part in the last screenshot with `silueta_wus.py`. It must give PASA. (CF-6, SW-10).
13. For the measurement, read the profile from the drawing again. Do not take it from the program or from the generator. An error in the two places gives a false PASA. (DP-9 to DP-12).
14. When the teacher corrects one program, run `control_programa.py` and `control_filos.py` on all the programs of the vault. (RG-20).
15. Take the tool screenshots from the `.prj` of the same part. (CI-18).

## 9. Write the report

1. Run `herramientas/informe_tp.py`. Follow [[01 Método de trabajo]]. For a brand that is not Kennametal, put `herramientas_prj` in the part JSON and use `--catalogo data.json`. (HC-14).
2. Put a row with the drawing of the piece in the process sheet (height 150 pt). (CI-7).
3. Do not add the page «Aclaraciones». Put the speed screenshots (A5, A71) in «Características pieza». (CI-5).
4. Write only about the pieces of this TP. Do not write «original», «anterior», «grupo M» or other TP. [[Errores y correcciones#Capturas e informes]] (CI-4).
5. Write the real time, the real length and the real rule of each piece. Update them after each change. (SW-7, CI-10).
6. Write the form error of the method in the report (for example «menor que 0,1 mm»). [[Errores y correcciones#Coordenadas y redondeos]] (CR-5).
7. Check the radii of any summary against the real programs. [[Errores y correcciones#Capturas e informes]] (CI-6).
8. Check the title and the cover of each report. They must name the right piece. (CI-9).
9. Export a Google Doc to PDF. Read it page by page. (CI-1). Leave height margin. Do not trust keepNext. (CI-2).

## 10. Edit Google Docs

1. Do not overwrite student edits. Students edit many reports by hand. [[Errores y correcciones#Google Docs]] (GD-1).
2. Edit the same document in place. The link stays the same. (GD-3).
3. Read the document again just before the edit. Use `writeControl.requiredRevisionId` from that read. (GD-8).
4. Change only the text and images that changed. Do not change dates or titles the student edited. (GD-3).
5. The program is in a table with 3 columns. A delete range cannot cross table cells. Replace the text cell by cell. (GD-5, GD-4).
6. Replace only the images that changed. Upload a temporary Doc and use its `contentUri`. Move the temporary Doc to the trash after use. (GD-6).
7. Verify the program of each Doc against its `.nc` in the exported PDF. (GD-7).
8. Do not replace a Doc that is shared for editing. A new file has no permission. (GD-1).
9. If the owner edited the report, do not replace it. Tell the user first. (GD-2).

## 11. Drive and pendrive

1. Upload the drawing (PDF and DWG), the report and the WinUnisoft zip to the Drive folder of the student.
2. Rename an old file «(versión anterior)». Move an old file to the trash only with permission. [[Errores y correcciones#Pendrive y Drive]] (PD-4).
3. Share a file from the browser. The Drive connector cannot share files that it did not upload. (PD-1).
4. For the pendrive, export Word and PDF from Drive. Then the student corrections go with the files. (PD-2).
5. Copy the programs, the drawings and the reports. Then run `cmp` on each copy. Then run `sync`.
6. Update the pendrive after each change. (PD-3).
7. Do not run an installer or a crack. (PD-5).

## 12. Mail (ask first)

1. Ask the user before you send a mail. Do not send without a clear yes. [[Errores y correcciones#Mails y adjuntos]] (ML-2).
2. Put the attachments in the scratchpad folder of the session. Files in `~/.claude/projects/.../tool-results` do not attach. (ML-1).
3. Attach the report (Word and PDF), the zip and the screenshots.
4. Do not put names or phone numbers in the repository. Mails go from the user account only.

## 13. How a work session reports to the main session

Only the main session edits the vault and uses git. A work session does not edit `Bitácora.md`. It sends this report. Write it in ASD-STE100. Use this format without changes.

```
REPORT
TP: <number, for example TP4>
Date: <YYYY-MM-DD>
What changed: <one sentence for each change>
Errors found: <one sentence for each error, with the piece and the size>
Corrections: <one sentence for each correction>
New rules: <one sentence for each rule>
Files changed: <absolute paths, one for each line>
Open items: <one sentence for each item>
```

Rules for the report:
1. Write one fact in each sentence. Use 20 words or fewer.
2. Write the TP number. Do not write the name of a student or a teacher.
3. Write the times from WinUnisoft, before and after.
4. Write «0 collisions» only if you ran the simulation.
5. List each file you changed. Say which files are local only.
6. The main session adds new errors to [[Errores y correcciones]] and to the [[Bitácora]].

## 14. Privacy and commit rules

1. The repository `vaultColegio` is PUBLIC. Never write student names, teacher names, mails or phone numbers. [[Errores y correcciones#Privacidad y git]] (PG-1).
2. Write «el alumno», «la alumna», «el profesor» and the TP number.
3. Keep these files local only: `Piezas/*.json`, `Planos/`, `Informes/`, `Kennametal/`, `Manuales_PDF/`, `Catálogos/*/`. (PG-2).
4. Search your text for names before you finish. Use `grep`.
5. Only the main session commits. Use this flow: `git fetch`; `git worktree` from `origin/main`; copy the changed files; commit; push to `main`; remove the worktree. (PG-3).
6. Do not commit files of other vaults that the user changed.
7. Do not stop processes of the user. Stop only the programs that you started.
8. Write the notes in Spanish. Write messages between agents in ASD-STE100. Write to the user in Spanish.

## 15. Final checklist

Check each box before you deliver. This list does not replace the controls of section 0.

- [ ] `Control.md` shows PASA in stages 1 to 9. (section 0)
- [ ] I read [[Errores y correcciones]] and the last entries of [[Bitácora]]. (section 1)
- [ ] I know the course, the TP number, the material and which rules apply to this TP. (section 2)
- [ ] The JSON has round values, a diameter below the bar and no equal arcs in a row. (section 3)
- [ ] The drawing follows IRAM 4502: group 0,5, axis 04.1, scale 1:1, axes in line in three views. (section 4)
- [ ] The DWG is new and has no broken characters. (PL-13, EN-2)
- [ ] The tools pass the selector. I looked at each capture with REVISAR. (section 5)
- [ ] The program has G90 roughing, one F for each tool and a G00 X Z before and after each cycle. (section 6)
- [ ] Each T0505 plunge is its own G94, with a 2,9 mm Z step and no continuation line. (RG-10)
- [ ] `control_programa.py` shows PASA. (PR-1 to PR-4)
- [ ] The facing starts at X-1.6 and reaches X0. (DB-8)
- [ ] I simulated the material with the secondary cutting edges. Rings and corners are good. (section 7)
- [ ] WinUnisoft shows 0 collisions and a time above 0:00. (section 8)
- [ ] The screenshots show the tip and the full red path. (CI-11, CI-12)
- [ ] The report has the drawing row, the real time and no mention of other TP. (section 9)
- [ ] I edited the Google Docs in place and checked the program against the `.nc`. (section 10)
- [ ] I did not overwrite any student edit. (GD-1, GD-3)
- [ ] The pendrive copy passed `cmp`, then `sync`. (section 11)
- [ ] I asked the user before I sent any mail. (section 12)
- [ ] I searched for names, mails and phone numbers with `grep`. (section 14)
- [ ] I sent the user one sheet with the final images, with the owner of each piece. (section 8)
- [ ] I sent the report in the fixed format to the main session. (section 13)
