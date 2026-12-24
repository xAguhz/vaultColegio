---
tags: [catalogos, procedimiento, seleccion, herramientas, ste100]
tipo: procedimiento
---
# Elegir herramienta desde el plano

Esta nota te dice cómo llegar, desde el plano de una pieza, a la herramienta correcta del torno: portaherramientas, plaquita, rompevirutas y calidad. Sirve para una IA y para una persona. El procedimiento está en inglés técnico simplificado (ASD-STE100) para que lo siga cualquier modelo sin interpretar de más; el resto está en castellano.

Los catálogos que hay son siete. Las fichas de cada uno son material de los fabricantes, con copyright: quedan **solo en la copia local**. Al repositorio público sube esta nota y el [[00 Catálogos]]; los `[[links]]` a las fichas no abren en la versión publicada.

| Catálogo | Qué sirve para elegir | Índice |
|---|---|---|
| Kennametal Universal | Es el catálogo del curso y de la herramienta actual (T0101, T0303, T0505) | [[00 Kennametal]] |
| Mitsubishi C006S (2014) | El más completo: placas, portas 20×20, ranurado GY y UGH, datos técnicos | [[00 Mitsubishi C006S]] |
| Sandvik, Manual de Torneado | Lógica de selección. No trae códigos de pedido | [[00 Sandvik Manual de Torneado]] |
| Sandvik CoroKey 2007 | Códigos de plaquitas y portas, avances y Vc | [[00 Sandvik CoroKey 2007]] |
| Korloy | Familias y medidas; no trae tablas de cotas ni profundidad de ranurado | [[00 Korloy]] |
| ISCAR Torneado 2017 | Presentación: rompevirutas, grados y ranurado; no trae tablas de portas | [[00 ISCAR Torneado 2017]] |
| Kennametal Innovations 2021 | Novedades (grado KCS10B, grupo S). No trae portas exteriores 20×20 | [[00 Kennametal Innovations 2021]] |

Los índices de Mitsubishi por sección: [[00 Placas de torneado]] (A), [[00 Portaherramientas]] (C), [[00 Ranurado y roscado]] (F y G), [[00 Datos técnicos]] (N). Las páginas se escriben siempre con las dos numeraciones: la etiqueta impresa y la página del PDF (ejemplo: `A096 (PDF 114)`).

## Camino corto: proceso → control

> [!tip] Con el JSON de la pieza hecho, son tres comandos
> Cada uno termina en `RESULTADO: PASA` o `NO PASA`. Con `NO PASA` se vuelve atrás; no se sigue.

| Paso | Proceso | Control | Si no pasa |
|---|---|---|---|
| 1 | `herramientas/alcance.py <pieza.json> --dibujo a.png` | ¿Las plaquitas del curso llegan a toda la pieza? | Otra plaquita, cuchilla más angosta o hablar del plano |
| 2 | `herramientas/elegir_herramienta.py <pieza.json> --marca mit --nc <programa.nc> --detalle` | Todas las reglas en `[ok]`. `INCOMPLETA` no vale | Otra marca, o cambiar pasada o avance |
| 3 | `herramientas/capturas_manual.py <pieza.json> --marca mit --nc <programa.nc>` | Cada captura muestra marcado el dato que prueba | Mirar las `REVISAR` y anotarlo |

> [!warning] La primera elección es provisoria
> Después de generar el programa, repetí el paso 2 con `--nc` y ese programa. Si la pasada o el avance real no entran, elegí otra plaquita y generá de nuevo (HC-15). `herramientas/probar_marcas.py` hace esa vuelta solo. Resultados por marca: [[Pruebas con varias marcas]].

La etapa 4 de `control_tp.py` repite los tres controles y compara lo que se eligió. Los datos de los catálogos (`Catálogos/datos/`) son locales. Si no los tenés, seguí el procedimiento de abajo a mano: llega al mismo resultado.

### Las diez reglas que descartan una herramienta
1. **Material:** la plaquita tiene calidad para el grupo ISO de la pieza.
2. **Pasada:** la más chica y la más grande del programa entran en el rango del rompevirutas. En el acabado, la más grande es de hasta 2 mm por lado, no 0,3 (HC-9).
3. **Avance:** entra en el rango. En ranurado Kennametal, el rango depende del radio de punta (HC-10). En el GY de Mitsubishi con porta 20×20, el rango baja 20 %.
4. **Radio:** menor que el cóncavo más chico del plano.
5. **Alcance:** la forma llega al fondo de cada garganta con 0,45 mm de resto o menos (HC-12).
6. **Incidencia:** la 2.ª letra de la plaquita es igual a la 4.ª del porta. V**N**MG va en DVJ**N**R; V**B**MT va en SVJ**B**R (HC-11).
7. **Asiento:** mismo tamaño (16 con 1604, 12 con 1204), y en ranurado, mismo sistema y mismo asiento.
8. **Profundidad:** el porta de ranurar llega al eje si también tronza y pasa 0,5 mm (X-1), con 1 mm de luz: 16,5 mm con barra Ø30 (HC-17).
9. **Canal recto:** la cuchilla es igual o más angosta que el canal (RG-16). El filo es neutro (N), no en ángulo.
10. **Mango y stock:** 20×20, mano derecha, y que se consiga (no «solo Japón»).

## Procedimiento para la IA

Terms used below: **insert** = the cutting plate; **holder** = the tool body (20×20 mm shank); **nose radius** = radius of the insert tip; **chip breaker** = the shape on the insert face; **grade** = the carbide type; **depth of cut** = ap, per side; **plunge** = one cut down in X; **secondary cutting edge** = the side edge of the insert.

### 1. Read the drawing
1. Write the material and its hardness.
2. Write the bar diameter.
3. Write the maximum diameter of the piece.
4. Write the length of the piece.
5. Find the smallest concave radius. Write it.
6. Find the narrowest neck. Write its diameter.
7. Find the narrowest groove. Write its width and its depth.
8. Find the steepest wall that goes down toward the base. The steepest wall has the largest angle to the Z axis (a radial wall has 90°). Write the angle.
9. Find the parting position. Write the diameter there.

Data: [[Herramientas para piezas de ajedrez]] and [[Procedimiento para IA (STE100)]], section 5.

### 2. Find the ISO material group
1. Look for the material in the equivalence table. Use the DIN, JIS and SAE names.
2. Write the ISO group letter: P, M, K, N, S or H.
3. Use group P for SAE 4140 (DIN 42CrMo4, 1.7225, JIS SCM440) and for SAE 1045.
4. Use group M for AISI 304 and 316. Use group K for grey cast iron (GG25). Use group N for aluminium.
5. Write the row of the cutting data table that matches the bar. For cast iron the row can be the tensile strength.
6. If the catalog has no hardness row (Kennametal), use the row of the group.

Data: [[N Equivalencias de materiales y durezas]], [[06 Calidades por grupo ISO]], [[Calidades ISO P M K S - metal duro cermet]].

### 3. Choose the operations and the commands
1. List the operations: roughing, profile finishing, grooving, parting, threading.
2. Use T0101 for roughing.
3. Use T0303 for profile finishing.
4. Use T0505 for grooving and parting.
5. Use the command number that the project already has for each other tool.
6. Keep this order: rough, groove, finish, part off. The T0505 removes the stock in the necks before the T0303 and T0404 finish them.
7. Use the T0505 in each area where the T0101 leaves more than 2,0 mm per side. This includes a conical neck.

Data: [[02 Sistemas de herramienta de primera elección]], [[01 Procedimiento de selección paso a paso]].

### 4. Select the insert shape
1. Use a C 80° insert for roughing. The tip is strong.
2. Use a V 35° or a D 55° insert for profile finishing.
3. Use V 35° or D 55° if the profile cuts backward. C 80° does not enter.
4. Use V 35° for the narrowest neck and the steepest wall.
5. Write the secondary cutting edge angle of the insert in its holder: C 80° at 95° has 5°; D 55° at 93° has 32°; V 35° at 93° has 52°. The formula is 180° minus the lead angle minus the insert angle.
6. Compare that angle with the steepest wall of the drawing. The insert copies the wall if the wall angle is smaller than the edge angle. If the wall angle is larger, the T0404 or the T0505 must cut that wall.
7. Check that the secondary cutting edge does not cut a thin ring or an edge.
8. Use the strongest shape that reaches the whole profile. D 55° is stronger than V 35°.
9. Use V 35° if D 55° leaves more than 0,45 mm per side in a neck. (HC-12)
10. Remember that the T0404 (left hand) cuts the wall that the T0303 (right hand) cannot cut. A wall is out of reach only if the two tools cannot cut it.
11. Prefer a negative insert (2nd letter N) if two inserts are equal in all other points. It is more rigid.
12. Decode the insert ISO code letter by letter: shape, clearance, tolerance, hole, size, thickness, radius.

Data: [[Designación ISO de placas]], [[Sistema ISO de designación de insertos]], [[03 Ángulo de posición y tamaño de plaquita]], [[CNMG - placas rómbicas 80° negativas]], [[DNMG - placas rómbicas 55° negativas]], [[VNMG - placas rómbicas 35° negativas]]. Known edge angles: C 80° in a 95° holder, 5°; V 35° in a 93° holder, 52° ([[Errores y correcciones]], FS-1).

### 5. Select the nose radius
1. Select a nose radius smaller than the smallest concave radius of the drawing. If the drawing has no concave radius, go to step 2.
2. Use R0,8 for roughing (CNMG120408) and R0,4 for finishing (VNMG160404, DNMG110404).
3. Read the Ra in the drawing. If the drawing has no Ra, keep the course feed and go to step 5. F0,2 with R0,4 gives Ra 3,7 µm (from the formula in step 4).
4. Calculate the feed: f = √(0,027 · R · Ra). Units: mm/rev, mm, µm.
5. Check that the feed is inside the chip breaker range.
6. Check that the smallest depth of cut is 2/3 of the nose radius or more.
7. Write the real nose radius of the insert in the project.

Data: [[04 Radio de punta, avance y acabado superficial]], [[04 Radio de punta, avance y rugosidad]], [[N Fórmulas de torneado, rugosidad y potencia]]. Rule on the project radius: [[Errores y correcciones]], RP-1.

### 6. Select the holder
1. Use a 20×20 mm shank. The turret does not accept a larger shank.
2. Select the holder style from the insert shape: DCLN for C 80°, DDJN for D 55°, DVJN for V 35°.
3. Read the lead angle letter: L is 95°, J is 93°.
4. Select hand R for a right-hand tool.
5. Read the length letter: K is 125 mm.
6. Read the last two digits: 12 is an insert size 1204, 16 is size 1604.
7. Decode the holder ISO code letter by letter (example: DCLNR2020K12).
8. Check the stock mark of the page: Europe or Japan only.
9. Read the 2nd letter of the insert code and the 4th letter of the holder code. They must be equal. (HC-11)
10. Example: VNMG goes in DVJNR or PVJNR. VBMT goes in SVJBR. VCMT goes in SVJCR.

Data: [[Mitsubishi C006S/C Portaherramientas/Sistema ISO de designación de portaherramientas]], [[02 Portaherramientas exteriores/Sistema ISO de designación de portaherramientas]], [[CN - PCLN DCLN MCLN PCBN (placas C 80°)]], [[VN - PVJN DVJN DVVN PVVN DVPN PVPN (placas V 35°)]], [[Portaherramientas T-Max P exterior 20x20]], [[Portaherramientas exteriores 2020]], [[DCLN - portaherramientas KENCLAMP]], [[DVJN - portaherramientas KENCLAMP]].

### 7. Select the chip breaker and the grade
1. Read the chip breakers of the correct ISO group. The letters change with the brand and the group: for cast iron, Mitsubishi has LK, MK and RK.
2. Read the depth of cut range and the feed range of the chip breaker.
3. Compare the depth of cut of the program with the range.
4. If the depth of cut is below the minimum, change the chip breaker or the program.
5. Measure the largest cut of the T0303 and T0404 with `control_filos.py`. Use 2,0 mm per side if you have no program. (HC-9)
6. Do not use 0,3 mm as the largest cut. The finishing tool cuts more in the areas that the T0101 cannot reach.
7. Reject the chip breaker if the largest cut is above its maximum. Examples: Mitsubishi FH (1,0 mm) and Sandvik PF (1,5 mm).
8. Select the grade for the ISO group and the conditions: good, medium or bad.
9. A cut equal to the limit of the range is permitted.
10. Use the row for general conditions. The row for unstable conditions can have a higher minimum cut.
11. If two chip breakers are in the range, use the one of the operation (roughing: R before M; finishing: F or L before M).
12. Write one first-choice grade. Write one alternative if the catalog has it.

Data: [[Rompevirutas - clasificación y rangos]], [[05 Rompevirutas y áreas de trabajo]], [[Rompevirutas de torneado]], [[03 Rompevirutas de torneado exterior para acero P]], [[Selección de geometría, grado y velocidad (A4-A7)]], [[Calidades ISO P M K S - metal duro cermet]], [[Grados CVD]], [[02 Calidades de metal duro para torneado de acero P]]. Rules: [[Errores y correcciones]], HC-3, DB-2, DB-3.

### 8. Select the grooving tool
1. Select an insert width equal to or smaller than the narrowest groove with straight walls. A straight wall is radial (90° to the Z axis). A conical wall is not a straight wall. (RG-16)
2. Write the real insert width, not the nominal width.
3. Select a maximum depth equal to or greater than the deepest plunge.
4. Read the depth limit of the blade for the piece diameter.
5. Use the T0505 only for plunges in X.
6. Do not use side feed. Cut a wide groove with several overlapping plunges.
7. Space the plunges in Z by less than the insert width.
8. Use hand R for the blade and the holder together.
9. Use a neutral insert (N). Do not use an R or L insert with an angled edge for a groove.
10. Use the insert and the holder of the same system and the same seat size: A4 with A4, GY with GY, 123G with 123G. (HC-11)
11. If the same tool parts off, the depth must be half of the bar diameter plus 1,5 mm or more (16,5 mm for Ø30). (HC-17) Use the bar, not the piece.
12. Use one insert for grooving and parting. A grooving insert can part off; an angled parting insert cannot make a groove.
13. If two inserts are in the range, use the one for low feed: Mitsubishi GS before GM, Sandvik GF before GM. The course uses F0,1 and F0,08. Kennametal has no equivalent; use GMN for steel and the nose radius.

Data: [[GY - Ranurado exterior tipo 00° (portaherramientas 20x20)]], [[GY - Plaquitas de ranurado y tronzado]], [[UGH - Ranurado exterior (UGHR-L 20x20)]], [[Ranurado - Recomendaciones de mecanizado]], [[Herramienta del colegio T0505]], [[A4G y A4R - insertos de ranurado y torneado]], [[Ranurado 3 mm - equivalente de A4SM Kennametal]], [[10 Ranurado exterior]], [[Equivalente de A4SM 2016K0317]], [[Ranurado KGT]], [[09 Equivalente ISCAR del ranurado de 3 mm (A4G0305)]]. Rules: [[Errores y correcciones]], HC-4, HC-5, RG-10.

### 9. Read the cutting data
1. Find the row of the grade and the chip breaker.
2. Select the hardness row that matches the bar.
3. Read the full range of Vc, f and ap. If the page has a bar graph without numbers, read the scale and write «approx.».
4. Write the lowest and the highest value.
5. Select one value inside the range. Write the reason.
6. Do not take the first number of the table.
7. The course speeds are 150 m/min (T0101), 200 m/min (T0303, T0404) and 120 m/min (T0505). If a course speed is out of the range, use the nearest limit.
8. If the catalog gives only one Vc value (Sandvik CoroKey), do not go above it. A lower value is permitted.
9. Read all the notes at the bottom of the page. Apply the corrections (example: Mitsubishi F040, feed minus 20 % for a 20×20 groove holder).
10. In a feed graph, use the scale for radial grooving and the area of your nose radius. Example: Kennametal A70 (PDF 76), size 3: R0,2 up to 0,075 mm/rev; R0,4 from 0,075 to 0,115 mm/rev. (HC-10)

Data: [[Condiciones de corte acero P]], [[GY - Condiciones de corte y velocidades]], [[07 Datos de corte y vida útil]], [[A4 - datos de corte y selección]]. Rule: [[Errores y correcciones]], HC-6.

### 10. Write the report
1. Write the catalog name for each value.
2. Write the printed page label and the PDF page.
3. Write the insert, the holder and the grade for each command.
4. Write the reason for each choice.
5. Put one capture for each fact, with the row marked: insert code, cut and feed range, speed, holder. (CI-16)
6. Read each capture. The marked row must show the numbers that you wrote in the report.

### 11. List what you could not confirm
1. Mark each value that the catalog does not show with (?).
2. Do not invent a code.
3. Write what to confirm and in which catalog.
4. Ask the user to confirm before an order.

## Dónde está cada dato

Cada celda dice la nota y las páginas (etiqueta impresa y PDF). Un guion significa que el catálogo no trae ese dato.

| Dato | Mitsubishi C006S | Sandvik (Manual y CoroKey) | Korloy | ISCAR 2017 | Kennametal Universal |
|---|---|---|---|---|---|
| Equivalencia de materiales, grupo ISO | [[N Equivalencias de materiales y durezas]]: N028–N031 (PDF 1310–1313) | [[06 Calidades por grupo ISO]]: p. 3 y 8 (PDF 5, 10) | [[Grados CVD]]: p. 03, 05 (PDF 5, 7) | [[02 Calidades de metal duro para torneado de acero P]]: PDF 26–27 | [[Introducción y sistema de grados KENNA UNIVERSAL]]: PDF 1–9 |
| Código ISO de plaquita | [[Designación ISO de placas]]: A002–A004 (PDF 20–22) | [[Código ISO de plaquitas y portaplaquitas]]: p. 16–17 (PDF 21–22) | — | [[01 Designación ISO de plaquitas y portaherramientas]]: PDF 10–19 | [[Sistema ISO de designación de insertos]]: A8–A9 (PDF 14–15) |
| Código ISO de porta | [[Mitsubishi C006S/C Portaherramientas/Sistema ISO de designación de portaherramientas]]: C006–C007 (PDF 250–251) | [[Código ISO de plaquitas y portaplaquitas]]: PDF 21–22 | solo el código de medida: [[Portaherramientas exteriores 2020]] | [[01 Designación ISO de plaquitas y portaherramientas]]: PDF 10–19 | [[02 Portaherramientas exteriores/Sistema ISO de designación de portaherramientas]]: A20–A21 (PDF 26–27) |
| Forma de plaquita según la operación | [[00 Placas de torneado]] | [[03 Ángulo de posición y tamaño de plaquita]]: p. 4 (PDF 6) | [[Insertos V 35° (VNMG VBMT VCMT VCGT)]] | [[03 Rompevirutas de torneado exterior para acero P]]: PDF 35–36 | [[Herramientas para piezas de ajedrez]] |
| Tablas de plaquitas C, D, V | A092–A123 (PDF 110–141): [[CNMG - placas rómbicas 80° negativas]], [[DNMG - placas rómbicas 55° negativas]], [[VNMG - placas rómbicas 35° negativas]] | [[CNMG - placas rómbicas 80° T-Max P]], [[VNMG - placas rómbicas 35° T-Max P]]: p. 27–33 (PDF 32–38) | [[Insertos C 80° (CNMG CCMT CNMM)]]: p. 19–21 (PDF 21–23); [[Insertos V 35° (VNMG VBMT VCMT VCGT)]]: p. 28–29 (PDF 30–31) | — | [[CNMG - insertos rómbicos 80°]]: A10 (PDF 16); [[VNMG - insertos rómbicos 35°]]: A14 (PDF 20) |
| Radio de punta, avance y Ra | [[N Fórmulas de torneado, rugosidad y potencia]]: N011 (PDF 1293), N032 (PDF 1314) | [[04 Radio de punta, avance y acabado superficial]]: p. 5–6 (PDF 7–8) | — | [[04 Radio de punta, avance y rugosidad]]: PDF 66–71 | [[Selección de geometría, grado y velocidad (A4-A7)]]: A4–A7 (PDF 10–13) |
| Portas 20×20 | [[CN - PCLN DCLN MCLN PCBN (placas C 80°)]]: C008 (PDF 252); [[VN - PVJN DVJN DVVN PVVN DVPN PVPN (placas V 35°)]]: C019 (PDF 263) | [[Portaherramientas T-Max P exterior 20x20]]: p. 60–64 (PDF 65–69) | [[Portaherramientas exteriores 2020]]: p. 51–57 (PDF 53–59) | no están en el PDF | [[DCLN - portaherramientas KENCLAMP]]: A22 (PDF 28); [[DVJN - portaherramientas KENCLAMP]]: A27 (PDF 33) |
| Rompevirutas: rangos de f y ap | [[Rompevirutas - clasificación y rangos]]: A006–A009, A026–A027, A042–A069 (PDF 24–27, 44–45, 60–87) | [[05 Rompevirutas y áreas de trabajo]]: p. 7 (PDF 9) | [[Rompevirutas de torneado]]: p. 12–14 (PDF 14–16) | [[03 Rompevirutas de torneado exterior para acero P]]: PDF 39 | [[Selección de geometría, grado y velocidad (A4-A7)]]: A4–A7 (PDF 10–13) |
| Calidades (grados) | [[Calidades ISO P M K S - metal duro cermet]]: A030–A041 (PDF 48–59) | [[Sistema de calidades y rompevirutas - torneado]]: PDF 8–11, 23–28 | [[Grados CVD]], [[Grados PVD]]: p. 03–06 (PDF 5–8) | [[02 Calidades de metal duro para torneado de acero P]]: PDF 26–34 | [[Introducción y sistema de grados KENNA UNIVERSAL]] |
| Vc, f, ap de torneado | [[Condiciones de corte acero P]]: A010–A025, A070–A091 (PDF 28–43, 88–109) | tablas de [[CNMG - placas rómbicas 80° T-Max P]] y [[VNMG - placas rómbicas 35° T-Max P]] | en los grados y rompevirutas | [[03 Rompevirutas de torneado exterior para acero P]]: PDF 39 | [[Selección de geometría, grado y velocidad (A4-A7)]] |
| Ranurado de 3 mm: herramienta | [[GY - Ranurado exterior tipo 00° (portaherramientas 20x20)]]: F018–F031 (PDF 374–387); [[GY - Plaquitas de ranurado y tronzado]]: F014–F016 (PDF 370–372); [[UGH - Ranurado exterior (UGHR-L 20x20)]]: F126–F127 (PDF 482–483) | [[Ranurado 3 mm - equivalente de A4SM Kennametal]]: p. 115, 125 (PDF 120, 130) | [[Ranurado KGT]], [[Equivalente de A4SM 2016K0317]]: p. 43–44, 63, 65 (PDF 45–46, 65, 67) | [[09 Equivalente ISCAR del ranurado de 3 mm (A4G0305)]]: PDF 137–160 | [[Herramienta del colegio T0505]]: A70–A75 (PDF 76–81) |
| Ranurado: Vc, f y método | [[GY - Condiciones de corte y velocidades]]: F040–F042 (PDF 396–398); [[Ranurado - Recomendaciones de mecanizado]]: F043–F047 (PDF 399–403) | [[CoroCut - ranurado]]; [[10 Ranurado exterior]]: p. 22–25 (PDF 24–27) | [[Ranurado KGT]] | [[08 Conformadores y calidades de ranurado GRIP]]: PDF 137–147, 161–163; [[10 Puesta a punto de ranurado y tronzado]]: PDF 148–160 | [[A4 - datos de corte y selección]]: avance A70 (PDF 76), Vc A71 (PDF 77) |
| Tronzado | [[GY - Plaquitas de ranurado y tronzado]]: lama F022 (PDF 378), avance F040, Vc F041 (PDF 396–397) | [[CoroCut - tronzado]]: p. 111 (PDF 116); [[09 Tronzado]] | [[Ranurado MGT y tronzado SP]]: p. 44–45, 65–67 (PDF 46–47, 67–69) | [[06 Tronzado TANG-GRIP, PENTA-CUT y PENTA-IQ-GRIP]]: PDF 116–131 | [[A2 - guía de aplicación del tronzado]]: A93 (PDF 99) |
| Roscado | [[Roscado - Resumen]]: G001–G041 (PDF 495–535) | [[Roscado T-Max U-Lock - resumen]]; [[12 Roscado]] | [[Torneado interior y roscado - resumen]] | [[14 Roscado ISCAR (resumen)]]: PDF 90–106 | [[00 Roscado]] |

### Otros materiales
| Grupo | Mitsubishi C006S | Sandvik CoroKey | Kennametal Universal |
|---|---|---|---|
| M, inoxidable | A012 (PDF 30): MM (ap 0,7–5,0) y LM (ap 0,3–2,0), calidad MC7025 | plaquitas negativas PDF 39–46, positivas PDF 83–88 | A5 (PDF 11), segunda tabla; ranurado con GMP |
| K, fundición gris | A077 (PDF 95): MK, LK, RK | — | A5 (PDF 11), tercera tabla; ranurado con GMN |

## Equivalencias entre marcas

Material de las tablas: SAE 4140 = DIN 42CrMo4 (1.7225) = JIS SCM440 = grupo ISO P. Las tres herramientas actuales son las del curso (Kennametal). `(?)` marca lo que el catálogo no confirma. En Mitsubishi, `Eu` es stock en Europa y `Jp` es stock solo en Japón.

### T0101: desbaste
| Marca | Porta | Plaquita | Calidad | Páginas |
|---|---|---|---|---|
| Kennametal | DCLN R 2020K12KC04 | CNMG120408RP | KU30T | porta A22 (PDF 28); plaquita A10 (PDF 16) |
| Mitsubishi | DCLNR2020K12 (Eu); alternativa PCLNR2020K12 | CNMG120408-RP (desbaste, ap 1,5–6,0) o -MP (ap 0,3–4,0) | UE6105, UE6110, MC6025 | porta C008 (PDF 252); plaquita A096 (PDF 114), MP en A094 (PDF 112) |
| Sandvik CoroKey | DCLNR 2020K12 | CNMG 12 04 08-PM (o -PR) | GC4225; GC4015, GC4235 | porta PDF 65; PM PDF 34; PR PDF 36 |
| Korloy | DCLNR 2020-K12 | CNMG120408-VM (o -HR / -GR) | NC3225 o NC3120 (CVD) | porta p. 51 (PDF 53); plaquita p. 19–21 (PDF 21–23); grados p. 03, 05 (PDF 5, 7) |
| ISCAR | DCLNR/L 2020K12 (?) | CNMG 120408-M3P (?) | IC8250 (?) | rompevirutas PDF 39; grado PDF 31; porta no está en el PDF |

### T0303: perfil
| Marca | Porta | Plaquita | Calidad | Páginas |
|---|---|---|---|---|
| Kennametal | DVJN R 2020K16KC04 | VNMG160404FP | KU10T | porta A27 (PDF 33); plaquita A14 (PDF 20) |
| Mitsubishi | PVJNR2020K16 (Eu); el DVJNR2020K16 es solo Jp | VNMG160404-LP (ap 0,3–2,0, f 0,10–0,40). El -FH no: ap máximo 1,0 | UE6110 | porta C019 (PDF 263); plaquita A116 (PDF 134); rangos A011 (PDF 29) |
| Sandvik CoroKey | SVJBR 2020K16 | VBMT 16 04 04-PM (ap 0,23–2,7, f 0,07–0,20). VNMG 16 04 04-PF en DVJNR 2020K16 solo si la pasada no supera 1,5 | GC4225 | porta PDF 107; plaquita PDF 80; PF PDF 32 y 69 |
| Korloy | SVJCR 2020-K16 | VCMT160404-MP (ap 0,3–3,0, f 0,05–0,30) | NC3215 | porta PDF 59; plaquita p. 29 (PDF 31); rangos PDF 16; Vc PDF 7 |
| ISCAR | DVJNR/L 2020K16 (?) | VNMG 160404-F3P (?) | IC8250 (?) | rompevirutas PDF 39; porta no está en el PDF |

### T0505: ranurado de 3 mm, profundidad 17 mm
| Marca | Porta | Plaquita | Calidad | Páginas |
|---|---|---|---|---|
| Kennametal | A4SM R 2020K0317 (mango 20×20). El 2016K0317 tiene mango 20×16 y no cumple la regla del mango | **A4G0305M03U04GMN** (R0,4) con F0,1: la elegida para trabajos nuevos. La A4G0305M03U02GMN (R0,2) pide F0,07 (HC-10) | KU30T | porta A75 (PDF 81); plaquita A73 (PDF 79); Vc A71 (PDF 77) |
| Mitsubishi | GYHR2020K00-M25R + lama GYM25RA-F20 | GY2M0300F020N-GS (3,00 mm; f 0,04–0,12 con porta 20×20) o F030N-GM (f 0,06–0,16) | VP20RT | porta F022–F023 (PDF 378–379); plaquita F014–F016 (PDF 370–372); Vc F041 (PDF 397) |
| Mitsubishi (alternativa) | UGHR2020K3 (3,1 mm, prof. 21) | KGT3N | UTi20T, UE6020, NX2525 | F127 (PDF 483) |
| Sandvik CoroKey | R/LF123G20-2020B | N123G2-0300-0003-GM (3,00 mm, ar 18,2) | GC4225 (Vc 155); alternativa GC4125 | p. 115 y 125 (PDF 120 y 130) |
| Korloy | KGEHR/L 2020-□-T□□ | KGMN 3 mm | (?) | p. 43 y 65 (PDF 45 y 67); profundidad (?) |
| ISCAR | DGTR/L 2020K-3 (?) | DGN 3102J (3,1 mm) o DGN 3.05 MF (?) | IC808 o IC830 | PDF 137, 142–147; código y profundidad (?) |

## Ejemplo resuelto

Pieza de ajedrez. Material SAE 4140, barra Ø30, Ø máximo 26, 36 mm de largo, arco cóncavo mínimo R1,5, ranura de 3 mm de ancho y 6 mm de profundidad, pared más empinada a 40° con el eje, cortando hacia atrás. Catálogo: Mitsubishi C006S.

1. **Plano.** Los datos de arriba. Rugosidad pedida: Ra 1,6 µm.
2. **Grupo ISO.** El 4140 es 42CrMo4 y SCM440: grupo P ([[N Equivalencias de materiales y durezas]], N028–N031, PDF 1310–1313). El recocido ronda 200 HB: fila "acero carbono/aleado 180–280 HB" de A070–A091 (PDF 88–109).
3. **Operaciones.** Desbaste T0101, perfil T0303, ranura y tronzado T0505.
4. **Forma.** Para el desbaste, C 80°: CNMG. Para el perfil, V 35°: VNMG con porta de 93° (la C 80° no entra en R1,5 ni copia la pared hacia atrás). La pared de 40° tiene que quedar dentro del ángulo libre: Sandvik da 44° de copiado máximo para el DVJNR (PDF 69) y la página C019 de Mitsubishi no trae el ángulo (?). El margen es de 4°: simulá el material con el filo secundario.
5. **Radio de punta.** R0,8 en el desbaste y R0,4 en el perfil: los dos son menores que R1,5. Para Ra 1,6 con R0,4: f = √(0,027 · 0,4 · 1,6) ≈ 0,13 mm/rev (fórmula de ISCAR, PDF 70). Se elige f 0,12, dentro del rango 0,10–0,40 del LP, con Ra ≈ 1,3 µm.
6. **Portas.** DCLNR2020K12 (C008, PDF 252): D doble fijación, C 80°, L 95°, N 0°, R derecha, 20×20, K 125 mm, 12 = plaquita 1204. Para el perfil, DVJNR2020K16 es solo Japón: se elige PVJNR2020K16 (Eu, C019, PDF 263), V 35°, J 93°, 16 = plaquita 1604.
7. **Rompevirutas y calidad.** Los programas actuales desbastan 3 mm por lado con F0,4. Se elige CNMG120408-RP, UE6110 (A096, PDF 114): ap 1,5–6,0, f 0,25–0,60, Vc 180–310; los dos valores entran en el rango. Si una pasada baja de 1,5 mm, va el MP (ap 0,3–4,0). Vc 200, cerca del piso del rango, porque el torno es de escuela y la dureza real no está confirmada. El desbaste deja 0,6 mm por lado. La T0303 corta 0,3 mm en casi todo el perfil, pero hasta 2 mm por lado donde la T0101 no llega. Por eso va VNMG160404-LP, UE6110 (A011, PDF 29): ap 0,3–2,0, f 0,10–0,40, Vc 210–355; se elige Vc 210 por la misma razón. El FH queda afuera: admite 1,0 mm como máximo (HC-9).
8. **Ranurado.** Plaquita GY2M0300F030N-GM de 3,00 mm (≤ 3 mm), profundidad 19,4 mm contra 6 mm de bajada. Porta GYHR2020K00-M25R + lama GYM25RA-F20 (F022–F023, PDF 378–379), de 20 mm de profundidad. La T0505 corta solo con bajadas en X, una por G94.
9. **Datos de corte del ranurado.** VP20RT, acero 160–280 HB: Vc 80–180 (F041, PDF 397); se elige 120. GM: avance 0,07–0,20, zona central 0,10–0,15; con porta 20×20 se baja 20 % (F040, PDF 396): 0,08–0,12. Se elige 0,10, el mismo F que usa el taller en el ranurado.
10. **Informe.** Se anotan catálogo, etiqueta y PDF de cada valor, como arriba.
11. **Sin confirmar.** El ángulo de copiado de Mitsubishi para el DVJN/PVJN (?); la dureza real de la barra (?).

## Trampas

- **El filo secundario come anillos finos.** La CNMG tiene 5° y la VNMG 52° de filo secundario. En un alfil, un anillo de 1,5 mm salió más corto porque el filo cortaba la cara y el canto del anillo vecino. Simulá el material con el filo, no solo con la punta ([[Errores y correcciones]], FS-1).
- **Profundidad de pasada por debajo del mínimo del rompevirutas.** El mínimo cambia con la marca: RP de Kennametal 1,1 mm; RP de Mitsubishi 1,5 mm; CNMG 12 04 08-PR de Sandvik 0,7 mm; VM de Korloy 1,0 mm; M3P de ISCAR 0,5 mm. FP de Kennametal 0,3 mm; FH de Mitsubishi 0,2 mm. Comparalo antes de elegir (HC-3, DB-2, DB-3).
- **Pasada por encima del máximo en el acabado.** Es el error que tenía esta misma guía: decía que la T0303 corta 0,3 mm y recomendaba el FH (máximo 1,0). Medido en los programas, llega a 2 mm por lado (HC-9).
- **El dato está, pero abajo de la página.** La reducción de 20 % de Mitsubishi es una nota al pie, y en Kennametal el avance de ranurado se lee por radio de punta. Leé la página entera, no solo la fila.
- **Medí la pasada en el `.nc`.** No la copies de una nota vieja: el programa cambió de 1 a 1,2 y después a 3 mm por lado (HC-8).
- **Bajada única o por tramos.** Para ranuras profundas, Mitsubishi recomienda varias bajadas para cortar la viruta. El método del curso baja de una sola vez. Se sigue el del curso, porque así lo pidió el profesor; en una máquina real, vigilá la viruta larga.
- **G94 en el ranurado.** La T0505 corta solo bajando en X, con un G94 por bajada; sin líneas de continuación en Z ni avance lateral. Preguntá a qué TP aplica cada cambio: el TP2 conserva el G90 (RG-1, RG-4, RG-10).
- **Ancho real y mango.** El inserto Kennametal mide 3,05 mm y el A4SM 2016 tiene mango 20×16: el 2020K0317 es el de 20×20 (HC-4, HC-5). El GY de Mitsubishi mide 3,00 mm.
- **Stock solo en Japón.** El DVJNR2020K16 (C019) y las calidades marcadas con asterisco no se consiguen en Europa. Usá PVJNR2020K16.
- **Códigos con casilleros vacíos en Korloy.** `KGEHR/L 2020-□-T□□` no está completo y el catálogo no imprime la profundidad máxima. No pidas sin la tabla de pedido: la profundidad tiene que ser 17 mm o más (?).
- **Códigos de ISCAR inferidos.** El PDF no trae portas ni el código completo de plaquitas: DCLNR/L 2020K12, DVJNR/L 2020K16, DGTR/L 2020K-3, CNMG 120408-M3P y VNMG 160404-F3P salen de la familia y están marcados (?).
- **Ranurado Mitsubishi.** Con porta 20×20 bajá el avance 20 % respecto de los gráficos. UGHR/L2020K2A y K3A figuran con profundidad 0 (?): no sirven para ranurar. La lama B limita la profundidad según el diámetro de la pieza; con Ø30 da 18 mm completos.
- **Mano.** Las lamas R van con porta R y las L con porta L. El tipo 90° usa lama de mano contraria ([[GY - Ranurado exterior tipo 90° y 50°]]).
- **Sandvik Manual de Torneado.** No trae códigos de pedido ni Vc por material: sirve para la lógica, no para los números. Para códigos usá CoroKey.
