---
tipo: errores
tags: [errores, cnc, correcciones]
---

# Errores y correcciones

Lista completa de los errores que aparecieron en el trabajo de vaultCNC, agrupados por tema. Sirve para que otra sesión o modelo no los repita. Cada fila lleva fecha, qué pasó, quién o qué lo detectó, la corrección y la regla que queda, con link a la [[Bitácora]].

El procedimiento que usa estas reglas está en [[Procedimiento para IA (STE100)]].

> [!info] Cómo leer las tablas
> **Detectó** dice quién vio el problema: el profesor, el alumno o la alumna, la simulación de WinUnisoft, una revisión o un control del generador. Una regla con «—» no tiene regla propia: la cubre otra fila del mismo tema.

> [!note] Privacidad
> Este repositorio es público. No se escriben nombres de alumnos ni de profesores. Los TP se nombran por número (TP2, TP3, TP4, TP5, TP7.1).

## Índice de temas

- [[#Planos e IRAM 4502]] (23)
- [[#Coordenadas y redondeos]] (6)
- [[#Radio de punta y compensación]] (8)
- [[#Desbaste T0101 y refrentado]] (9)
- [[#Filo secundario]] (6)
- [[#T0303, T0404 y rincones]] (8)
- [[#Ranurado T0505 y G94]] (19)
- [[#Ciclos fijos y roscado]] (14)
- [[#Avances y F]] (6)
- [[#Líneas del programa]] (4)
- [[#Tiempos y simulación en WinUnisoft]] (12)
- [[#Herramientas y catálogo]] (17)
- [[#Capturas e informes]] (17)
- [[#Google Docs]] (8)
- [[#Mails y adjuntos]] (3)
- [[#Pendrive y Drive]] (5)
- [[#Privacidad y git]] (4)
- [[#Entorno y pantalla oculta]] (5)
- [[#Agentes y proceso]] (7)
- [[#Ejercicios DPM III]] (8)

Total: 189 errores y correcciones.

## Planos e IRAM 4502

Plano en FreeCAD/TechDraw, DXF/DWG, rótulo, cotas y ejes.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| PL-1 | 2026-11-24 | FreeCAD 1.1 proyecta las vistas en segundo plano; el script leía el plano antes de que tuvieran geometría. | Generación del plano (pieza sin vistas). | `plano_freecad.py` espera a que haya geometría (`esperar_geometria`). | Después de generar, abrí el PDF y controlá que las tres vistas tengan geometría. | [[Bitácora#2026-11-24 (tarde): TP 7°1 de Peón, Alfil y Torre]] |
| PL-2 | 2026-11-24 | La torre tiene la cara de arriba plana y no hay vértice en el eje; la cadena de cotas no arrancaba. | Generación (torre). | La cadena de cotas arranca de cualquier vértice en Z0. | No supongas un vértice en el eje: la cadena arranca de un vértice en Z0. | [[Bitácora#2026-11-24 (tarde): TP 7°1 de Peón, Alfil y Torre]] |
| PL-3 | 2026-11-24 | Las cotas mostraban 2,99 en vez de 3 (valor medido de la geometría). | Revisión del plano. | Las cotas muestran el valor del JSON. | La cota sale del JSON, nunca de la geometría proyectada. | [[Bitácora#2026-11-24 (tarde): TP 7°1 de Peón, Alfil y Torre]] |
| PL-4 | 2026-11-24 | Las cotas de radios grandes (R25, R40) trazaban la línea desde un centro fuera de la hoja. | Revisión del plano. | Los radios grandes van como texto con una línea corta. | Un radio grande con centro fuera de la hoja lleva texto y línea corta. | [[Bitácora#2026-11-24 (tarde): TP 7°1 de Peón, Alfil y Torre]] |
| PL-5 | 2026-11-24 | Dos arcos seguidos del mismo radio (collarín) llevaban dos cotas. | Revisión del plano. | Una sola cota para los dos arcos. | Dos arcos seguidos del mismo radio llevan una sola cota. | [[Bitácora#2026-11-24 (tarde): TP 7°1 de Peón, Alfil y Torre]] |
| PL-6 | 2026-11-24 | La mitra del alfil tenía dos arcos R6 con una muesca entre ellos. | Revisión del plano. | Se cambió por un solo arco R6 tangente. | Dos arcos iguales seguidos: usá un solo arco tangente. | [[Bitácora#2026-11-24 (tarde): TP 7°1 de Peón, Alfil y Torre]] |
| PL-7 | 2026-11-25 | En la torre, la cadena de cotas pisaba el rótulo. | Revisión del plano. | `distribuir` calcula el lugar con la misma cuenta que la cadena. | Controlá que ninguna cota pise el rótulo. | [[Bitácora#2026-11-25: TP Completacarrera, herramientas en par]] |
| PL-8 | 2026-11-25 | Las cotas encadenadas se pisaban entre sí. | Revisión de los informes contra el PDF del TP original (agente). | `DIM_PASO` pasó de 4,6 a 5,5 (después, 5 con texto de 2,5 mm). | Cotas encadenadas: paso de 5 mm y texto de 2,5 mm. | [[Bitácora#2026-11-25: TP Completacarrera, herramientas en par]] |
| PL-9 | 2026-11-25 | El rótulo y los datos de los informes decían 7°1, pero el TP era de otra alumna, de otro curso. | Revisión (la Bitácora no dice quién). | Se corrigieron el rótulo, los informes, la carpeta de Drive y la nota. | Preguntá el curso y el alumno antes de armar el rótulo. | [[Bitácora#2026-11-25: TP Completacarrera, herramientas en par]] |
| PL-10 | 2026-11-28 | El arco de la mitra (R16,25) sobresalía del Ø19 del collarín; la cuchilla mordía 3,5 mm. | Simulación en WinUnisoft al redondear coordenadas. | La mitra quedó en R17. | Si un arco redondeado sobresale de su vecino, cambiá el radio y dejá la cota redonda. | [[Bitácora#2026-11-28: coordenadas redondeadas (modo par)]] |
| PL-11 | 2026-12-04 | El rótulo mostraba una escala distinta de 1:1 (el dibujo se agranda o achica para entrar en la hoja). | Pedido del alumno. | El rótulo dice siempre 1:1; las cotas llevan la medida real. | El rótulo dice siempre 1:1. | [[Bitácora#2026-12-04: escala 1:1 en el rótulo de todos los planos]] |
| PL-12 | 2026-12-04 | `TechDrawGui.exportPageAsDxf` no generaba nada en modo offscreen. | Prueba al armar el DWG. | Se usa `TechDraw.writeDXFPage` desde FreeCADCmd. | Para el DXF usá `plano_dwg.sh`. | [[Bitácora#2026-12-04: planos en DWG y proyectos de WinUnisoft en Drive]] |
| PL-13 | 2026-12-04 | FreeCAD escribe el DXF en UTF-8 pero el encabezado R14 declara ANSI: la «Ø» salía «Ã˜» en el DWG. | Revisión del DWG. | `rotulo_dxf.py` guarda el DXF en cp1252. | Después de crear un DWG, pasalo a DXF con ODA y dibujalo con `ver_dxf.py`. | [[Bitácora#2026-12-04: planos en DWG y proyectos de WinUnisoft en Drive]] |
| PL-14 | 2026-12-07 | Planos de las reinas: 8 diámetros apilados arriba, números que no entraban entre flechas, textos R encimados y cotas cortas con el número sobre las flechas. | El alumno avisó que salieron mal. | `MAX_ARRIBA` = 6; el número que no entra va a la derecha; textos de radio a 6 mm o más; cotas cada 6 mm abajo. | Comparé cada plano nuevo con los anteriores; ningún número pisa otra cota. | [[Bitácora#2026-12-07: planos de las reinas rehechos]] |
| PL-15 | 2026-12-10 | Cotas y ejes no coincidían con el estilo de los planos originales. | Correcciones del profesor. | Texto de 2,5 mm, paso de cadena de 5 mm, texto centrado en el hueco más ancho; ejes CENTER en DXF/DWG. | Seguí el estilo de los planos originales. | [[Bitácora#2026-12-10: correcciones del profesor (G94, posicionamiento, redondeos, cotas y ejes)]] |
| PL-16 | 2026-12-10 | El modo `offscreen` de FreeCAD se cuelga en 1.1.4; el flatpak no ve `/tmp`. | Falla al generar. | `plano.sh` corre FreeCAD con xcb en `:99`; la salida va dentro del home. | Generá planos con `plano.sh` y una carpeta de salida dentro del home. | [[Bitácora#2026-12-10: correcciones del profesor (G94, posicionamiento, redondeos, cotas y ejes)]] |
| PL-17 | 2026-12-10 | El rey del TP3 llevaba aristas vivas sin redondeo; el profesor pidió R1 y bola R2,5. | Profesor. | `"empalme": true` en el JSON; el plano acota la arista viva y el rótulo dice «Redondeos R1». | Un redondeo que pide el profesor va al JSON, al plano y al rótulo. | [[Bitácora#2026-12-10: correcciones del profesor (G94, posicionamiento, redondeos, cotas y ejes)]] |
| PL-18 | 2026-12-11 | Con FreeCAD 26.3 el `style` de las líneas cosméticas no se aplica: los ejes salían continuos. Los planos viejos tenían trazos iguales `[30 7.5]`. | Revisión del PDF (pedido del alumno). | `linea_eje()` pasa también `lineNumber: 4`. | Controlá que el eje sea de raya larga y punto, no continuo ni de trazos iguales. | [[Bitácora#2026-12-11: rediseño del peón y del alfil del TP2, ejes como línea de ejes]] |
| PL-19 | 2026-12-11 | FreeCAD 26 usa el estándar ASME: eje 6/3/3/3 y contornos de 0,7. No cumplía la IRAM 4502. | Pedido del usuario (norma). | ISO 128-20: eje 04.1 6/0,75/punto/0,75; grupo 0,5 (contornos 0,5; cotas y ejes 0,25); rótulo 0,7 y 0,35; DXF con `IRAM_04_1` y código 370. 13 planos regenerados. | Todos los planos siguen IRAM 4502 (grupo 0,5). Referencia: vaultIRAM. | [[Bitácora#2026-12-11: corrección del ranurado y planos según IRAM 4502]] |
| PL-20 | 2026-12-11 | La vista 2 (frontal) bajaba si las cotas de la vista 1 no dejaban lugar: quedaba a otra altura que la vista 3 (hasta 16 mm). | Pedido del alumno (ejes alineados). | `distribuir` pone la vista 2 y la 3 a la misma altura; si la cadena no entra, va arriba de la vista 3. Control por script con los ejes del DXF. | Los ejes coinciden en las tres vistas: una sola X vertical y una sola Y horizontal. | [[Bitácora#2026-12-11: ejes alineados en las tres vistas del plano]] |
| PL-21 | 2026-12-11 | FreeCAD 26.3 muestra un diálogo de migración de configuración y frena `plano.sh` en la pantalla oculta. | Falla en `plano.sh`. | Se eligió «Copiar configuración». | Si `plano.sh` se cuelga, mirá si hay un diálogo en `:99`. | [[Bitácora#2026-12-11: rediseño del peón y del alfil del TP2, ejes como línea de ejes]] |
| PL-22 | 2026-12-15 | La cota de un radio grande (R80, centro fuera de la hoja) salía sin línea de referencia o espejada. | Revisión del plano del TP5. | La línea cosmética lleva `lineNumber` y se invierte la Y. | Revisá las cotas de radio grande con el PDF. | [[Bitácora#2026-12-15 (6): planos del TP5 (rey, alfil y peón) desde un croquis]] |
| PL-23 | 2026-12-04 | El TP traía las cotas de un dibujo que no cierran. | Medición del plano de la reina. | Se midió en píxeles y se escaló con base Ø26. | Si las cotas no cierran, medí, escalá y avisá al usuario. | [[Bitácora#2026-12-04: TP Completacarrera en par, la torre pasa a ser una reina]] |

## Coordenadas y redondeos

Coordenadas a 0,1 o 0,05 mm, diámetros del G90 y lado seguro.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| CR-1 | 2026-11-28 | La medición de profundidad contaba las caras verticales como pasada (6,8 y 7,3 mm). | Control del generador. | No cuenta la celda que está justo en la pared. | Las caras verticales no cuentan como profundidad de pasada. | [[Bitácora#2026-11-28: TP Completacarrera, Rey, Alfil y Reina]] |
| CR-2 | 2026-11-28 | En la reina, la unión de la bola con la cúpula daba cotas Ø3,18 y Ø3,21. | Revisión del plano. | Bola R2,5; unión en Ø4 y Z-4. | Las cotas del plano tienen que ser números redondos. | [[Bitácora#2026-11-28: TP Completacarrera, Rey, Alfil y Reina]] |
| CR-3 | 2026-11-28 | Con diámetros enteros, el primer G90 (X27) no alcanzaba el sobrante y la pasada terminaba en Z-8 en vez de recorrer toda la pieza. | Control al redondear. | Diámetros del G90 cada 0,5 mm. | Los diámetros del G90 van de a medio milímetro. | [[Bitácora#2026-11-28: coordenadas redondeadas (modo par)]] |
| CR-4 | 2026-11-28 | Redondear al más cercano metía la cuchilla 0,05 mm en la cara de la ranura y en el tronzado. | Control del generador. | Esos valores se redondean hacia afuera (lado seguro). | Redondeá siempre hacia el lado seguro. | [[Bitácora#2026-11-28: coordenadas redondeadas (modo par)]] |
| CR-5 | 2026-11-28 | En pendientes empinadas el redondeo deja hasta 0,07 mm de diferencia con el perfil. | Control. | El informe dice «menor que 0,1 mm». | Documentá el error de forma en el informe. | [[Bitácora#2026-11-28: coordenadas redondeadas (modo par)]] |
| CR-6 | 2026-12-14 | Sin compensación, valores como Z-32,25 o R3,25 quedaban inexactos con 0,1 mm. | Pedido del profesor. | Coordenadas a 0,05 mm. | Usá 0,05 mm si el perfil tiene medidas de 0,25. | [[Bitácora#2026-12-14: radios del plano sin compensación del radio de punta (TP2, TP3 y TP4)]] |

## Radio de punta y compensación

El generador compensa el radio de punta sin G41/G42. Este tema cambió varias veces por pedido del profesor.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| RP-1 | 2026-11-25 | Los radios de punta de T1 y T3 venían de la plantilla (0,2). | Revisión del generador. | Se escriben los de los insertos elegidos: 0,8 (CNMG120408) y 0,4 (VNMG160404). | El radio del `.prj` coincide con el del inserto. | [[Bitácora#2026-11-25: radios de punta y simulación pausada]] |
| RP-2 | 2026-11-28 | El programa no tenía en cuenta el radio de punta: marca en la garganta, otra en la bolita de la reina y material de más en la diagonal de la copa. | El alumno, en WinUnisoft. | Compensación en el programa (`compensar()`), elegida entre 4 métodos. | Compensá el radio de punta o decí cuánto error queda. | [[Bitácora#2026-11-28: TP Completacarrera, Rey, Alfil y Reina]] |
| RP-3 | 2026-11-28 | Al salir de la pasada, la herramienta bajaba en X junto a una ranura y el radio mordía el disco (2,5 mm). | Verificación de la simulación. | Se cambió la salida. | Simulá la salida de cada pasada. | [[Bitácora#2026-11-28: TP Completacarrera, Rey, Alfil y Reina]] |
| RP-4 | 2026-11-28 | Una pasada que empezaba a mitad de la cara mordía la mitra del alfil (0,26 mm). | Control. | Se corrigió el inicio de la pasada. | Controlá el inicio de cada pasada. | [[Bitácora#2026-11-28: TP Completacarrera, Rey, Alfil y Reina]] |
| RP-5 | 2026-11-28 | El verificador no tomaba el ancho de la cuchilla en los G90 de la T0505 que avanzan hacia +Z. | Revisión del verificador. | Se incluyó el ancho. | El verificador usa el ancho real de la cuchilla. | [[Bitácora#2026-11-28: TP Completacarrera, Rey, Alfil y Reina]] |
| RP-6 | 2026-12-13 | El generador agregaba arcos chicos (R0,7 y R0,4) en las esquinas convexas; no se dieron en clase. | Pedido del usuario. | Cada esquina convexa prolonga las dos tangentes con G01. El arco solo queda si el cruce supera 4 veces el desplazamiento. | Usá solo lo que se dio en clase. | [[Bitácora#2026-12-13: esquinas convexas en punta, sin arco de compensación (TP2, TP3 y TP4)]] |
| RP-7 | 2026-12-14 | El profesor pidió programar sin compensación (no se dio en clase). Eso dejó un error de forma de 0,2 mm y mordidas de hasta 2,7 mm por solape; hubo una colisión en la reina del TP2 con poco margen de salida. | Profesor; simulación. | `COMPENSAR_PUNTA = False`; solape máximo 0,8 mm; salidas con G01 corto y margen ±8 mm en Z y +4 mm en Ø; segunda pasada de la T0303. | Cuando el profesor cambia el método, preguntá a qué TP aplica y simulá. | [[Bitácora#2026-12-14: radios del plano sin compensación del radio de punta (TP2, TP3 y TP4)]] |
| RP-8 | 2026-12-14 | Sin compensación, la plaquita real (r 0,4) corría el corte 0,4 mm en Z. En ranuras R3 quedaba una franja plana de casi 1 mm y se veían rayas. | Simulación en WinUnisoft (alumnos). | `COMPENSAR_PUNTA = True` (R3 pasa a R2,6); esquinas vivas con G01; 5 operaciones. | Estado final: compensación activa, esquinas en punta. | [[Bitácora#2026-12-14: radios lisos y bajadas separadas (TP2, TP3 y TP4)]] |

## Desbaste T0101 y refrentado

G90, pasadas, sobremetal y contorno de la T0101.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| DB-1 | 2026-11-24 | Los valles se vaciaban con muchas entradas G01 de la T0505. | Consigna del TP (G90). | La T0505 abre una ranura y vacía el valle con ciclos G90. | En los TP, el desbaste va con G90, no con G71. El G71 y el G72 se usan solo cuando se piden. | [[Bitácora#2026-11-24 (noche): consigna G90 y velocidades verificadas]] |
| DB-2 | 2026-11-25 | El G90 arrancaba en Ø29 (0,5 mm por lado); el rompevirutas RP pide 1,1 a 6,4 mm. | Revisión contra el catálogo. | G90 de 2,4 mm en diámetro (1,2 por lado). | La pasada respeta el rango del rompevirutas. | [[Bitácora#2026-11-25: pasadas y cuchilla según el catálogo]] |
| DB-3 | 2026-11-25 | La T0303 cortaba 0,2 mm; el rompevirutas FP pide 0,3 mm o más. | Revisión contra el catálogo. | El desbaste deja 0,6 mm por lado; T0303 y T0909 cortan 0,3. | El sobremetal deja a la herramienta dentro de su rango. | [[Bitácora#2026-11-25: pasadas y cuchilla según el catálogo]] |
| DB-4 | 2026-11-25 | El contorno de la T0101 tomaba como obstáculo el material que su misma pasada sacaba. | Control del generador. | Se corrigió el cálculo. | — | [[Bitácora#2026-11-25: TP Completacarrera, herramientas en par]] |
| DB-5 | 2026-11-25 | El valle se desbastaba desde una entrada pegada a la pared alta; quedaban 3,8 mm para el acabado. | Medición del espesor por herramienta. | Se entra en el punto más hondo del valle. | Medí el espesor que corta cada herramienta. | [[Bitácora#2026-11-25: TP Completacarrera, herramientas en par]] |
| DB-6 | 2026-11-25 | El arco de la bola, desplazado solo en X, no quedaba paralelo. | Simulación. | Se corrigió el desplazamiento. | — | [[Bitácora#2026-11-25: TP Completacarrera, herramientas en par]] |
| DB-7 | 2026-12-11 | El contorno de la T0101 recortaba cada vuelta el comienzo de los tramos hasta descartarlos: nunca cortaba la cúpula del alfil. | Revisión del generador. | Cada tramo busca el primer punto desde el que puede seguir hasta el final. | — | [[Bitácora#2026-12-11: menos bajadas de la T0505 (TP3 y TP4)]] |
| DB-8 | 2026-12-15 | El refrentado empezaba con la punta teórica en X0; con radio 0,8 quedaba un piquito de Ø1,6 en el centro de la cara. | Profesor (rey del TP4). | El refrentado arranca en X-1.6 (X-2·rn): corta hasta X0. Cambió una línea en los 9 programas. | El refrentado llega a X0. | [[Bitácora#2026-12-15 (5): refrentado hasta el eje y rincones vivos con la T0505]] |
| DB-9 | 2026-12-11 | El generador y el .nc entregado no coincidían línea por línea (unía `G01 X.. / G00 X33` en un `G01 X33`). | Comparación al regenerar. | Los .nc no se regeneraron: se aplicó la función de arreglo. | No regeneres un .nc entregado. Parchealo y compará las trayectorias. | [[Bitácora#2026-12-10: TP2 vuelve al ranurado con G90]] |

## Filo secundario

El filo secundario de la plaquita también corta (T0101 CNMG a 5°; T0303/T0404 VNMG a 52°).

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| FS-1 | 2026-12-15 | En el alfil del TP4 un anillo de 1,5 mm salía más corto que el otro: la T0101 comía 0,71 mm de la cara del anillo y la T0404 0,76 mm del canto del anillo de enfrente. En la base comía 1,02 mm y en el Ø18 de la reina 0,71 mm. | Las alumnas, en la simulación de WinUnisoft (audio). | `ANG_FILO`, `filo1_libre` y `filo4_libre`. Con el simulador de material, los anillos quedan dentro de 0,21 mm. | Después de cambiar el generador, simulá el material con el filo secundario, no solo con la punta. | [[Bitácora#2026-12-15: anillos del alfil del TP4, filo secundario y capturas de la hoja de proceso]] |
| FS-2 | 2026-12-15 | Quedaron rincones internos con sobrante de hasta 0,8 mm. | Simulador de material. | Pasada de rincones de la T0303 (ver T3-1). | — | [[Bitácora#2026-12-15: anillos del alfil del TP4, filo secundario y capturas de la hoja de proceso]] |
| FS-3 | 2026-12-15 | Pendiente: el profesor marcó que el rey del TP4 «no queda a semejanza del plano»; la parte de arriba coincide en la simulación. | Profesor. | Se corrigió la punta (ver T3-2). Queda por confirmar qué marcó. | Pedí al usuario la corrección exacta del profesor. | [[Bitácora#2026-12-15: anillos del alfil del TP4, filo secundario y capturas de la hoja de proceso]] |
| FS-4 | 2026-12-24 | Al empezar una pasada pegada a un anillo, el filo secundario de la T0101 comía el anillo de adelante. Apareció en piezas inventadas, no en los TP. | Banco de pruebas (`entrenar_programa.py`). | El generador recorta el comienzo de la pasada; lo que queda lo toman las otras herramientas. | El filo secundario se controla también donde la pasada empieza. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| FS-5 | 2026-12-24 | Con la compensación de radio, un tramo más corto que el corrimiento quedaba al revés y la herramienta retrocedía. | Banco de pruebas. | Se saca ese tramo y se cruzan los vecinos. | Un escalón más chico que el radio no se compensa tramo por tramo. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| FS-6 | 2026-12-24 | Con una plaquita de 55° la T0404 comía 0,72 mm de un canto. El generador miraba solo 12 mm detrás de la punta; alcanza para la V35 (52°), pero el filo de la D55 (32°) es más acostado y toca más lejos. | Prueba con otra marca (`control_filos.py`). | El largo que se mira depende del ángulo del filo (`alcance_filo`): 24 mm con 32°. | Si cambia la forma de la plaquita, cambian el ángulo y el largo a controlar. Pasá los dos al `.prj` y al control. | [[Bitácora#2026-12-24 (4): trece piezas con herramientas de cuatro marcas]] |
| FS-7 | 2026-12-25 | Al compensar un arco que termina contra una cara, el generador se pasaba de la pared y volvía. Mordía 0,3 mm en Z del collar del peón. | `control_filos.py`. | `sin_rebote()` deja un solo arco, hasta el punto final. Ningún TP aprobado cambia. | Dos arcos seguidos con el mismo X y el mismo R son una señal de rebote. | [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]] |
| FS-8 | 2026-12-25 | En el TP71 la T0909 neutra acababa todo el perfil sin compensar el radio: comía la parte de atrás del collar (2,5 mm por lado en el alfil, 2,1 en el peón) y acortaba la cara del frente de la torre. 0 colisiones. | `control_filos.py` con soporte para la T0909, y la captura. | Se pasó a la pareja T0303 y T0404 (`"estrategia": "par"`). | La neutra no se usa contra caras: tiene filo secundario de los dos lados. | [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]] |

## T0303, T0404 y rincones

Terminación, rincones del fondo de ranura y raya en el fondo.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| T3-1 | 2026-12-15 | En el fondo de la ranura entre los dos anillos quedaba un rincón sin acabar de unos 0,7 mm: la T0303 no entraba con el porta y la T0404 tocaba la pared de enfrente. | Alumna (anillo «mordido»). | Cuando la T0404 se frena, la T0303 termina ese tramo en una pasada nueva (`rinc`) después de la T0404. 6 operaciones en el TP4. | Controlá los rincones del fondo de cada ranura. | [[Bitácora#2026-12-15 (2): rincones del fondo de ranura con la T0303]] |
| T3-2 | 2026-12-15 | En el rey del TP4 quedaba material en la punta: una pestaña de 0,05 mm contra la cara de arriba que ninguna plaquita alcanza. | Profesor. | La última bajada de la T0505 queda al ras de la pared (`za - ancho`); la primera pasa a Z-5.5. | Controlá el cuello de la punta con la simulación. | [[Bitácora#2026-12-15 (3): punta del rey del TP4 y recorrido completo en las capturas]] |
| T3-3 | 2026-12-15 | En la ranura R3 de la base se veía una raya en el medio del fondo: la T0404 y la T0303 bajaban en puntos donde el radio no da un número justo en la grilla de 0,1 mm. | Alumna, en WinUnisoft. | La T0404 termina justo en el fondo y la T0303 baja ahí (por ejemplo X20 en Z-67.1 y en Z-67.9). El contraste de la raya bajó de 15,8 a 4,8. | En una ranura redonda, las bajadas caen en el fondo exacto. | [[Bitácora#2026-12-15 (4): raya en el fondo de las ranuras redondas (TP4)]] |
| T3-4 | 2026-12-15 | Donde un cilindro termina contra una pared que sube, quedaba el radio de 0,4 mm en el rincón. En el rey del TP3 la base de la punta quedaba con un radio que no está en el plano. | Alumno o profesor (pedido). | Antes del tronzado, la T0505 baja apoyada en esa pared (G94 con G00 antes y después). Solo el rey del TP3 (Z-4, Z-8.5, Z-28.6). El R1 del Ø13 está en el plano y no se tocó. | Los rincones vivos los hace la T0505. | [[Bitácora#2026-12-15 (5): refrentado hasta el eje y rincones vivos con la T0505]] |
| T3-5 | 2026-12-11 | Se probó dejar hasta 4 mm en las paredes inclinadas para sacarlo con una pasada previa de la T0303/T0404. Había menos bajadas pero cada pasada de la T0303 cuesta cerca de 2 min. | Tiempos de WinUnisoft. | El límite es 1,7 mm: con el semiacabado da 2,0 mm. | Medí los tiempos antes de cambiar el criterio. | [[Bitácora#2026-12-11: menos bajadas de la T0505 (TP3 y TP4)]] |
| T3-6 | 2026-12-11 | En paredes inclinadas las bajadas dejan escalones; la T0404 de la torre llegaba a 2,54 mm (la FP admite 2,5). | Control del acabado. | Se agrega una bajada si el escalón supera 2,2 mm. Después: 1,8 mm. Acabado máximo 2,25 mm. | El acabado no pasa de 2,5 mm de profundidad (FP). | [[Bitácora#2026-12-11: ranurado de la T0505 solo con bajadas verticales]] |
| T3-7 | 2026-12-11 | `fusionar` unía dos mitades de un semicírculo en un solo arco con cuerda 2R, que no cierra. | Revisión. | No se unen si la cuerda llega a 2R. | — | [[Bitácora#2026-12-11: corrección del ranurado y planos según IRAM 4502]] |
| T3-8 | 2026-12-15 | El sobrante máximo es 0,45 mm en el fondo vivo de la ranura en V de la base (TP5); la plaquita no lo alcanza. | Simulación de material. | Aceptado y documentado. | Documentá lo que no se puede alcanzar. | [[Bitácora#2026-12-15 (7): TP5, programas e informes (rey, alfil y peón)]] |

## Ranurado T0505 y G94

La T0505 corta solo bajando en X. Hay una bajada G94 por cada Z.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| RG-1 | 2026-12-10 | El profesor pidió G94 en el ranurado, con bajadas cada 2,5 mm. | Profesor. | Los G90 de la T0505 pasaron a G94. El G90 queda solo en la T0101. | Preguntá a qué TP aplica cada cambio. | [[Bitácora#2026-12-10: correcciones del profesor (G94, posicionamiento, redondeos, cotas y ejes)]] |
| RG-2 | 2026-12-10 | La T0505 ensanchaba ranuras con G90 de costado. | Pedido del TP2. | El TP2 volvió al G90 (`"ranurado": "g90"`). | El TP2 conserva el ranurado G90 entregado. | [[Bitácora#2026-12-10: TP2 vuelve al ranurado con G90]] |
| RG-3 | 2026-12-10 | El G00 X100 Z100 no se ajustaba a la consigna; faltaban G00 X Z antes y después de cada ciclo. | Profesor. | `posicionar_ciclos()`: `G00 Z100`; antes y después de cada G90 o G94, un `G00 X.. Z..`. | Cada G90 o G94 lleva un G00 X Z antes y después. | [[Bitácora#2026-12-10: correcciones del profesor (G94, posicionamiento, redondeos, cotas y ejes)]] |
| RG-4 | 2026-12-11 | Se aplicó la regla de bajadas verticales al TP2; era solo para el TP3 y el TP4. | El usuario corrigió el alcance. | Con `ranurado: g90` el generador usa el código anterior; sin el campo, bajadas con G94. TP2 regenerado idéntico al entregado. | Antes de cambiar el ranurado, preguntá a qué alumnos aplica. | [[Bitácora#2026-12-11: corrección del ranurado y planos según IRAM 4502]] |
| RG-5 | 2026-12-11 | En paredes inclinadas las bajadas dejan escalones; un primer arreglo agregaba bajadas cada 0,1 mm y se descartó. | Revisión. | Se agrega una bajada solo si el escalón supera el límite y reduce el escalón 0,4 mm o más. | — | [[Bitácora#2026-12-11: ranurado de la T0505 solo con bajadas verticales]] |
| RG-6 | 2026-12-11 | G94 con F0,12 duplicaba los tiempos en WinUnisoft (27 a 41 min): 5 G94 tardaban 1:39 y 5 G01 0:14. | Tiempos de WinUnisoft. | F0,1 en todo el ranurado. TP3 y TP4 bajaron a 10–14 min. | El F de la T0505 es 0,1. | [[Bitácora#2026-12-11: corrección del ranurado y planos según IRAM 4502]] |
| RG-7 | 2026-12-11 | Las bajadas de la T0505 estaban muy repartidas. | Pedido del usuario (menos movimientos). | Programación dinámica: la menor cantidad de bajadas; la ranura R2,5 pasó de 4 a 2. | Elegí la menor cantidad de bajadas. | [[Bitácora#2026-12-11: menos bajadas de la T0505 (TP3 y TP4)]] |
| RG-8 | 2026-12-14 | Había muchas bajadas casi en el mismo lugar (por ejemplo Z-58,8 / -59,6 / -60,4 / -60,9). | Profesor o alumnos. | `PASO_MIN_T5` = 1,5 mm y `RESTO_LIM_T5` = 2,5 mm; quedan Z-59,1 / -60,6 / -62,1. | Las bajadas están separadas al menos 1,5 mm. | [[Bitácora#2026-12-14: radios lisos y bajadas separadas (TP2, TP3 y TP4)]] |
| RG-9 | 2026-12-14 | Se copió la forma de la carpeta del curso: G94 con líneas de continuación. Los tiempos subieron de 10–12 min a 42–61 min. Sin un margen de 0,5 mm en el G00 de aproximación, el alfil del TP3 chocaba. | Tiempos y colisión en WinUnisoft. | Corregido por RG-10 al día siguiente. | — | [[Bitácora#2026-12-14: avance y ranurado como en la carpeta del curso (TP3 y TP4)]] |
| RG-10 | 2026-12-16 | En un G94, las líneas que solo cambian Z mueven la herramienta en Z con avance y arrastran el inserto; la T0505 es una cuchilla de ranurar. | Corrección del profesor. | Un G94 por cada bajada, con su propia Z. Paso en Z de 2,9 mm (inserto de 3,05 mm). Un solo G00 X Z entre dos G94 seguidos. Radio por bajada hasta 13,6 mm (80 % de 17). Tiempos: 61:14 → 38:13 (alfil TP3) y otros. | Un G94 por bajada. Paso en Z de 2,9 mm. Ninguna línea de continuación. | [[Bitácora#2026-12-16: la T0505 corta solo bajando en X (TP3 y TP4)]] |
| RG-11 | 2026-12-04 | Un G00 de salida chocaba contra un anillo de 0,05 mm entre dos valles (el mapa lo daba por cortado). | Simulación. | `salir()` sale siempre con G01 hasta el X seguro. Los TP ya generados no se regeneraron. | Salí con G01 antes del G00. | [[Bitácora#2026-12-04: TP Completacarrera en par, la torre pasa a ser una reina]] |
| RG-12 | 2026-12-16 | Pendiente: el TP2 ensancha ranuras con G90 de costado; el alfil y el peón del TP5 tienen G94 encadenados. | Revisión de alcance. | Sin hacer. Necesitan el mismo arreglo. | Aplicá RG-10 al TP5 antes de entregar. | [[Bitácora#2026-12-16: la T0505 corta solo bajando en X (TP3 y TP4)]] |
| RG-13 | 2026-12-21 | En una ranura de 5 mm entre dos anillos, el generador puso la bajada en Z-34 y la cuchilla de 3,05 mm comió 0,05 mm del anillo. | La sesión que hizo el borrador. | Corregido en el generador el 2026-12-22: la bajada al ras de una pared se escribe sin redondear (`Exacta`). El rey del TP4 ya entregado tiene lo mismo (Z-5.5 en vez de Z-5.55) y no se tocó. | Z de la bajada = pared de arriba menos el ancho real (3,05). | [[Bitácora#2026-12-21 (2): sistema proceso y control, y control del borrador de una pieza]] |
| RG-14 | 2026-12-21 | Las notas decían que el rey del TP5 no tenía G94 encadenados. Los tiene, con líneas que cambian X y Z juntas. | `control_filos.py`. | Notas corregidas. El programa sigue igual (TP5 en espera). | Toda línea que siga un G94 en otra Z es una falla, aunque también cambie X. | [[Bitácora#2026-12-21 (2): sistema proceso y control, y control del borrador de una pieza]] |
| RG-15 | 2026-12-22 | En una punta en forma de cúpula, el generador agregaba una bajada de la T0505 en Z-0.2 que no hacía falta: medía el sobrante solo en radio. | La sesión que hizo el borrador; revisión del generador. | Si en Z quedan 0,6 mm o menos sobre la cúpula, no hay bajada (`RESTO_FRENTE`). | En la punta, medí el sobrante de frente, no solo en radio. | [[Bitácora#2026-12-22: corrección del generador, bajadas al ras de la pared y cúpula de la punta]] |
| RG-16 | 2026-12-24 | Un canal de paredes rectas más angosto que la cuchilla (3,05 mm) no se puede hacer y el generador lo intentaba. | Banco de pruebas. | `alcance.py` avisa y la etapa 2 frena. | Medí el canal antes de elegir la cuchilla. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| RG-17 | 2026-12-24 | Un G94 con una Z distinta de la del G00 anterior arrastra la cuchilla de costado. Los controles de forma no lo ven. | Errores puestos a propósito. | `control_programa.py` compara las dos Z. | La Z del G94 es la del G00 anterior. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| RG-18 | 2026-12-24 | Al repartir parejas las bajadas de la T0505, el generador perdía la que iba junto a una pared. El acabado quedaba con hasta 7,65 mm por lado. | Piezas inventadas y `control_filos.py` (límite de HC-9). | El generador mide su propio programa. Si al acabado le queda una pasada honda, recupera solo las bajadas que faltan. | Si se mueve una bajada, volvé a medir lo que queda para el acabado. | [[Bitácora#2026-12-24 (2): plaquita de ranurar R0,4 y bajadas perdidas]] |
| RG-19 | 2026-12-24 | Las piezas de prueba hechas a partir del TP2 heredaban `"ranurado": "g90"`: la T0505 cilindraba en Z a F0,2, y ninguna plaquita de 2 o 2,5 mm admite ese avance. | Al volver a pasar las reglas del catálogo con el avance del programa. | El banco saca esa clave: bajadas verticales a F0,1. | El G90 con la T0505 es solo del TP2 entregado (RG-2). No lo copies a una pieza nueva. | [[Bitácora#2026-12-24 (4): trece piezas con herramientas de cuatro marcas]] |
| RG-20 | 2026-12-25 | Los ejercicios 1 a 6 del DPM III, el TP71 y el TP5 seguían con G94 encadenados (RG-10). | Pasar los controles a todos los programas del vault. | `separar_g94()` en el generador y `ranura_g94` en los ejercicios. RG-12 y RG-14 quedan resueltos. | Cuando el profesor corrige algo, controlá todos los programas y no solo el que él miró. | [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]] |

## Ciclos fijos y roscado

G71, G72, G70, G75 y G76. Ver [[Ciclos G90 G94 G71 G72 G70 G74]] y [[Roscado G76]].

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| CF-1 | 2026-12-25 | El G71 con un valle en el perfil no desbasta: hace una sola pasada por el contorno y marca 0 colisiones. | Prueba en WinUnisoft, mirando la captura. | `ciclos_fijos.py` arma el contorno ascendente y deja los valles para la T0505. | En G71 y G72 el diámetro no baja nunca hacia la base, ni 0,1 mm por redondeo. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| CF-2 | 2026-12-25 | Con N10 y N20 solos, WinUnisoft dice «No existe el bloque/etiqueta programado» y no simula. | Cartel de WinUnisoft. | Se numera también el bloque que sigue al Q (N30). | Numerá el primero, el último y uno más después del último. P y Q no se repiten. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| CF-3 | 2026-12-25 | El G70 necesita arrancar donde arrancó el desbaste y llevar su avance antes. | Carpeta digital, p. 57. | Control en `ciclos_fijos.py`. | Mismo G00 X Z que el G71/G72, y `G99 F..` antes del G70. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| CF-4 | 2026-12-25 | En la carpeta, P y Q del G75 están explicados al revés. Con `P2 Q500` el canal lleva 21 bajadas en vez de 5. | Prueba: el mismo canal con cuatro formas de escribir P y Q. | `P2000` y Q según el ancho de la cuchilla. | En el G75, P es el picado en X y Q el corrimiento en Z, los dos en micras. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| CF-5 | 2026-12-25 | El G75 de una sola bajada (sin Z, o con la misma Z) no corta nada y marca 0 colisiones. El tronzado quedaba sin hacer. | La captura de una tuerca de prueba. | Bajada suelta con G94; tronzado con G01. | El G75 necesita recorrido en Z. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| CF-6 | 2026-12-25 | «0 colisiones» se tomaba como prueba de que la pieza estaba hecha. | CF-1 y CF-5: programas que no cortan pasan sin avisos. | `silueta_wus.py` mide la pieza en la captura y la compara con el plano. | Después de simular, medí la silueta. 0 colisiones no alcanza. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| CF-7 | 2026-12-25 | El G71 y el G72 de WinUnisoft desbastan los arcos del contorno en línea recta (la cuerda). En un arco largo la cuerda pasa el sobrematerial y achata la pieza: 0,74 mm por lado en la cabeza de un peón. 0 colisiones. | `silueta_wus.py`, al comparar la captura con el plano. | `ciclos_fijos.py` parte los arcos en tramos cortos, y el control despliega la cuerda. | En el contorno P-Q, la cuerda de cada arco se mete 0,3 mm como máximo; si no, se parte el arco. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| CF-8 | 2026-12-25 | Al partir los arcos y redondear a 0,1 mm, el último tramo se pasaba centésimas del punto más alto y volvía: el perfil bajaba de diámetro. | El control CF-1 de `ciclos_fijos.py`, en dos piezas. | El tramo lleva el radio mínimo que no se pasa (R4,9 → R5). | Después de cada arreglo se controlan de nuevo todas las piezas, no solo la que falló. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| RO-1 | 2026-12-25 | La rosca lleva RPM fijas; con G96 el paso no se mantiene. | Carpeta digital, p. 97. | G97 con Vc 100 (60 a 140) m/min. | La rosca va con G97. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| RO-2 | 2026-12-25 | El redondeo a 0,1 mm del programa cambiaba el núcleo de 16,48 a 16,5. | Lectura del programa. | El X del G76 se escribe sin redondear. | P del G76 = (Ø exterior − Ø núcleo) / 2, en micras, con las medidas de la tabla. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| RO-3 | 2026-12-25 | — | Carpeta digital, p. 97. | Control en `ciclos_fijos.py`. | El G76 arranca 2 pasos antes de la rosca. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| RO-4 | 2026-12-25 | La rosca terminaba en pleno material y WinUnisoft marcaba colisión. Se había anotado como límite del simulador (DP-6). | Comparación con un programa de la carpeta que no daba aviso. | El Z final cae dentro de la garganta. Confirmado en los ejercicios 9 y 10. | Garganta de 2 pasos o más, y el Z del G76 en el medio. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| RO-5 | 2026-12-25 | Primera pasada de 0,8 mm en los ejercicios 9 y 10; el catálogo usa 0,22 a 0,27. | Tabla de pasadas de Mitsubishi (G036). | Q mínimo = altura / (pasadas + 1) y primera pasada = 2 × Q. | La primera pasada no supera 0,5 mm. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| RO-6 | 2026-12-25 | — | Carpeta digital, p. 97. | El `.prj` lleva la altura del filete más 0,4 mm o más. | La cuchilla de roscar es más alta que el filete. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |

## Avances y F

Un F por herramienta.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| AV-1 | 2026-12-09 | El F se repetía dentro del mismo comando: los G90 y G94 lo escribían en cada bloque. | El alumno. | Pasada final `un_avance()`: un solo avance por llamada de herramienta; F solo cuando cambia. | Un F por herramienta. | [[Bitácora#2026-12-09: un solo avance por comando en los programas]] |
| AV-2 | 2026-12-09 | En el TP en par, la T0505 alternaba F.1, F.12 y F.2 entre G01 seguidos. | El alumno. | Un solo avance (el menor): F0,1. | El avance de la T0505 es 0,1. | [[Bitácora#2026-12-09: un solo avance por comando en los programas]] |
| AV-3 | 2026-12-09 | Un G90 o G94 que seguía a otro del mismo ciclo repetía el código G. | El alumno. | No se repite el código G. | No repitas G90 ni G94 dentro del mismo ciclo. | [[Bitácora#2026-12-09: un solo avance por comando en los programas]] |
| AV-4 | 2026-12-09 | Los 13 .nc entregados tenían el F repetido. | El alumno. | Se corrigieron con la misma función, sin regenerar. Trayectorias idénticas; simulación sin colisiones. | Parchea el .nc entregado; no lo regeneres. | [[Bitácora#2026-12-09: un solo avance por comando en los programas]] |
| AV-5 | 2026-12-14 | El F se repetía al pasar de G94 a G01. | Revisión contra la carpeta del curso. | F solo en el primer bloque de avance de cada herramienta. | El F no se repite al cambiar de comando. | [[Bitácora#2026-12-14: avance y ranurado como en la carpeta del curso (TP3 y TP4)]] |
| AV-6 | 2026-12-01 | Los DPM repetían la coordenada y el F en cada línea del G90/G94. | Revisión. | Solo va la coordenada que cambia. | Solo la coordenada que cambia. | [[Bitácora#2026-12-01: DPM III, sin G28 y nombres claros]] |

## Líneas del programa

Errores que no cambian la forma final: la pieza sale bien en el simulador y mal en el torno. Los busca `control_programa.py`. Se encontraron con errores puestos a propósito, no en los TP.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| PR-1 | 2026-12-24 | Un avance o una Vc fuera de rango pasaba todos los controles de forma. | Errores puestos a propósito. | Rango de F y de Vc por herramienta. | F y Vc dentro del rango de cada herramienta; la T0505 baja con F0,12 como máximo. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| PR-2 | 2026-12-24 | Un corrector que no es el de la herramienta (T0301) no se detectaba. | Errores puestos a propósito. | Se comparan los dos números. | El corrector lleva el número de la herramienta. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| PR-3 | 2026-12-24 | Un cambio de herramienta sin retirarse no se detectaba. | Errores puestos a propósito. | Se exige `G00 Z100`. | `G00 Z100` antes de cada cambio y al final. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| PR-4 | 2026-12-24 | Un corte sin F, o sin G96 S y M3, no se detectaba. | Errores puestos a propósito. | Se exige antes del primer corte. | Cada herramienta arranca con G96 S, M3 y su F. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |

## Tiempos y simulación en WinUnisoft

Lectura del .LOG, .ERR y control de la simulación.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| SW-1 | 2026-11-25 | `wusctl.py` tomó el `.LOG` con `Ttime=0.00` como final. Con «Cambio Hta.» tildado, la simulación se pausa en el primer cambio y el script daba «sin colisiones» sin haber terminado. | Revisión. | Espera un `Ttime` mayor que 0. Detecta el fin mirando el botón Abortar. | Un `Ttime` de 0 no es un final. Mirá el botón Abortar. | [[Bitácora#2026-11-25: radios de punta y simulación pausada]] |
| SW-2 | 2026-11-25 | Sin gestor de ventanas, Wine ignoraba los clics. | Prueba. | Escritorio virtual de Wine en Xvfb `:99` con XTest. | Usá `winunisoft_oculto.sh`. | [[Bitácora#2026-11-25: radios de punta y simulación pausada]] |
| SW-3 | 2026-11-29 | Un reinicio borró la carpeta temporal y WinUnisoft estaba cerrado. | Falla al simular. | Se abrió de nuevo con `winunisoft_oculto.sh`. | Controlá que WinUnisoft esté abierto y que la carpeta exista. | [[Bitácora#2026-11-29: TP Completacarrera, Rey, Alfil y Reina de otro alumno]] |
| SW-4 | 2026-12-12 | `sim_lote.py` abrió los proyectos pero la simulación no arrancó (tiempo 0:00). | Tiempo 0:00. | Hay que pulsar Marcha después de abrir. | Un tiempo 0:00 es una simulación que no corrió. | [[Bitácora#2026-12-12: TP3, misma base en las tres piezas con chaflán]] |
| SW-5 | 2026-12-14 | El clic de «Cambio Hta.» caía en la casilla «Colisión» (y 1044 → 1057). | Capturas erróneas. | Se corrigió y se rehicieron las capturas de todas las operaciones. | Controlá la casilla antes de capturar. | [[Bitácora#2026-12-14: radios del plano sin compensación del radio de punta (TP2, TP3 y TP4)]] |
| SW-6 | 2026-12-11 | Los scripts usan `~`, que en la otra compu es otro usuario. Wine pide Mono al abrir WinUnisoft. | Falla. | `HOME=/home/chagus` para WinUnisoft; se cancela Mono. | `HOME=/home/chagus` solo para WinUnisoft y `plano_dwg.sh`. | [[Bitácora#2026-12-11: rediseño del peón y del alfil del TP2, ejes como línea de ejes]] |
| SW-7 | 2026-12-10 | Los tiempos de los informes del TP2 quedaron con el valor de otra versión del programa. | Revisión de pendientes. | Se actualizaron al simular. | Después de cambiar un .nc, simulá y actualizá el tiempo en el informe. | [[Bitácora#2026-12-10: TP2 vuelve al ranurado con G90]] |
| SW-8 | 2026-12-13 | Avisos de posible choque del porta, en todos los TP. | Simulador. | Se acepta: el modelo del porta es aproximado. | Anotá los avisos conocidos. | [[Bitácora#2026-12-12: TP3, misma base en las tres piezas con chaflán]] |
| SW-9 | 2026-12-24 | Las capturas por operación salían vacías o una sola. | `esquemas_wus.py` guardaba solo op1. | Xvfb nuevo da un escritorio de 1280x1024 en vez de 1920x1080. El script mira el tamaño y usa las posiciones de esa ventana. | Tienen que salir tantas capturas como operaciones del programa. | [[Bitácora#2026-12-24 (3): informe con otra marca]] |
| SW-10 | 2026-12-25 | `sim_lote.py` decía «OK» con el cartel «Errores en cálculo» abierto: miraba un solo punto de la pantalla, pensado para 1920x1080, y ahora el escritorio es de 1280x1024. | La captura de una pieza que no se había simulado. | Busca la barra azul del cartel en cualquier tamaño. | Un control que nunca falla también se prueba con un caso que tiene que fallar. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| SW-11 | 2026-12-25 | WinUnisoft se trabó en una pieza y se cerró; `sim_lote.py` siguió con 28 más y dijo «OK» en todas, con la pantalla vacía. | Los tiempos de las capturas no se podían leer. | Exige que haya proyecto abierto y un tiempo distinto de 0:00, y se detiene a la segunda falla. Para reabrir hay que cerrar también el `wineserver` de esa pantalla. | «OK» quiere decir que la simulación terminó, no que no hubo aviso. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |
| SW-12 | 2026-12-25 | Con WinUnisoft trabado, un clic cayó en el editor y juntó dos líneas de la copia del programa (`%O2222`). Al repetir la prueba daba 4 colisiones. | La silueta y la comparación con el archivo original. | Se copió de nuevo el original: 0 colisiones. | Se simulan copias, nunca el original. Después de un cuelgue, se copian de nuevo antes de repetir. | [[Bitácora#2026-12-25: ciclos fijos G71, G72, G70, G75 y G76]] |

## Herramientas y catálogo

Elección de herramientas, Vc y rangos del catálogo Kennametal.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| HC-1 | 2026-11-24 | La hoja de proceso decía «Acero Inoxidable (M)» y las Vc eran del grupo M; el rótulo dice SAE 4140 (grupo P). | Orquestador. | Todos los programas pasaron al grupo P: T0101 150 m/min, T0303 y T0909 200, ranurado 120. | SAE 4140 es grupo P. | [[Bitácora#2026-11-24 (noche): capturas del catálogo Kennametal en los informes]] |
| HC-2 | 2026-11-24 | Los insertos de ranurado A4G…GMP son para inoxidable; A70 recomienda GMN para acero. | Revisión del catálogo. | T0505 pasó a A4G…GMN. | Elegí el inserto según el material. | [[Bitácora#2026-11-24 (noche): herramientas elegidas por el orquestador y vista lateral]] |
| HC-3 | 2026-11-25 | El rompevirutas RP pide 1,1 mm o más y el FP 0,3 mm o más; el programa estaba por debajo. | Transcripción del catálogo. | Ver DB-2 y DB-3. | Comparé el programa con el rango antes de elegir. | [[Bitácora#2026-11-25: transcripción del catálogo Kennametal]] |
| HC-4 | 2026-11-25 | El inserto A4G0305 mide 3,05 mm y tiene radio 0,2; el programa calculaba con 3,00 y radio 0. | Catálogo. | Ancho 3,05 y radio 0,2 en el `.prj`. | Usá el ancho real del inserto. | [[Bitácora#2026-11-25: pasadas y cuchilla según el catálogo]] |
| HC-5 | 2026-11-25 | El A4SM 2016K0317 tiene mango 20×16; existe el 2020K0317 de 20×20. | Catálogo. | Se usa el 2020K0317 en el modo par. | Elegí el mango que cabe en la torreta (20×20). | [[Bitácora#2026-11-25: transcripción del catálogo Kennametal]] |
| HC-6 | 2026-11-25 | El catálogo no cambia la velocidad según la dureza ni el rompevirutas. | Verificación. | Se tomó el valor de arranque; el rango sale del gráfico. | Mirá el rango entero antes de elegir un valor. | [[Bitácora#2026-11-24 (noche): consigna G90 y velocidades verificadas]] |
| HC-7 | 2026-11-24 | Preguntas abiertas: modelo real del torno, Wansoft vs WinUnisoft, M03/M04 al revés en la carpeta, 6 mm de más en el tronzado. | Lectura de la carpeta. | Sin cerrar; se adoptó el estándar Fanuc. | Registrá las preguntas abiertas en el informe. | [[Bitácora#2026-11-24: se crea el vault]] |
| HC-8 | 2026-12-21 | La guía de herramientas decía que el desbaste es de 1 mm por lado y descartaba el rompevirutas RP de Mitsubishi. | Revisión contra los `.nc`. | Los programas desbastan 3 mm por lado: el RP sirve. Se corrigieron la guía y la nota de Kennametal. | Medí la pasada en el `.nc` actual, no en una nota. | [[Bitácora#2026-12-21: colores en el vault y corrección de la guía de herramientas]] |
| HC-9 | 2026-12-24 | Se creía que la T0303 cortaba 0,3 mm. Medido en los programas, la T0303 y la T0404 cortan hasta 2,0 mm por lado donde la T0101 no llega. | Medición en los `.nc`. | Quedan afuera los rompevirutas de menos rango (Mitsubishi FH, 1,0; Sandvik PF, 1,5, según la pieza). `control_filos.py` mide la pasada máxima. | Compará el rompevirutas con la pasada máxima, no con la media. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| HC-10 | 2026-12-24 | El avance de ranurado depende del radio de punta. En Kennametal A70, asiento 3: R0,2 hasta 0,075 mm/rev; R0,4 de 0,075 a 0,115. El curso usa F0,1 con R0,2. | Lectura del gráfico. | **Decidido:** los trabajos nuevos usan A4G0305M03U04GMN (R0,4) con F0,1. Los TP aprobados no se tocan. | Leé el gráfico en la zona de tu radio y en la escala de ranurado. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| HC-11 | 2026-12-24 | Se podía elegir una plaquita que no entra en el porta (otra incidencia, otro asiento u otra profundidad). | Casos malos de prueba. | `elegir_herramienta.py` cruza plaquita y porta. | La 2.ª letra de la plaquita es la 4.ª del porta; el asiento y el sistema coinciden. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| HC-12 | 2026-12-24 | Una plaquita correcta por catálogo puede no llegar al perfil: la D 55° deja más de 1 mm en algunos cuellos. | `alcance.py`. | La etapa 2 mide el sobrante mínimo de cada forma. | La forma tiene que dejar 0,45 mm o menos. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| HC-13 | 2026-12-24 | El control de la etapa 4 pedía siempre radio 0,2 en la T0505 del `.prj`, y el informe escribía siempre la plaquita U02. | Al pasar a la U04. | El control compara el `.prj` con la plaquita elegida. El informe lee el radio del `.prj`. | El radio del `.prj`, la plaquita del informe y la de `control.json` son la misma. | [[Bitácora#2026-12-24 (2): plaquita de ranurar R0,4 y bajadas perdidas]] |
| HC-14 | 2026-12-24 | Se tomó la profundidad de la ranuradora Mitsubishi de la lama (20 mm). | Nota *1 de la página F022. | Vale la de la plaquita: 18,5 mm (GS, pág. F014). | Leé las notas al pie de la tabla: la profundidad útil es la menor entre lama y plaquita. | [[Bitácora#2026-12-24 (3): informe con otra marca]] |
| HC-15 | 2026-12-24 | Una plaquita elegida con pasadas supuestas, o con las de otro programa, no cumplía con el programa nuevo: rompevirutas PF hasta 1,5 mm y pasada real de 1,8. | Medir el programa generado. | Después de generar se repiten todas las reglas con las pasadas y los avances reales; si falla, se elige otra vez. Pasó en 12 de 117 pruebas. | Elegir → generar → medir → volver a controlar la plaquita. La primera elección es provisoria. | [[Bitácora#2026-12-24 (4): trece piezas con herramientas de cuatro marcas]] |
| HC-16 | 2026-12-24 | La regla de alcance aceptaba la D55 cuando la cuchilla podía limpiar lo que ella no alcanza, pero el generador no siempre hace esa limpieza: quedaban de 0,46 a 1,6 mm. | `control_filos.py`. | Ninguna en el selector: el control del programa frena esos casos (12 de 117). | Si el alcance «sola» pasa de 0,45 mm, la plaquita queda a prueba hasta que pase `control_filos.py`. En estas piezas conviene la V35. | [[Bitácora#2026-12-24 (4): trece piezas con herramientas de cuatro marcas]] |
| HC-17 | 2026-12-24 | El porta de la cuchilla de 2 mm (15 mm de profundidad) chocaba al tronzar barra Ø30. La regla pedía «medio diámetro», pero el programa baja hasta X-1: son 15,5 mm. | WinUnisoft (colisión del portaherramienta); los demás controles no lo vieron. | El selector pide medio diámetro + 0,5 + 1 mm de luz. | Con barra Ø30, porta y plaquita de 16,5 mm o más para tronzar. Simulá siempre: el mango solo se controla en WinUnisoft. | [[Bitácora#2026-12-24 (4): trece piezas con herramientas de cuatro marcas]] |

## Capturas e informes

Informe Word, capturas de la hoja de proceso, trayectorias.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| CI-1 | 2026-11-24 | Informes en Google Docs: tabla del rótulo de media hoja, trayectoria chica sin epígrafe, tabla de la pieza partida, tiras de avance huérfanas, una captura cortaba una fila y faltaban acentos. | Tres revisores exportando cada Doc a PDF. | Tablas con ancho fijo (dxa), imágenes centradas, salto de página antes de «Características pieza», tiras al 75 %. | Exportá el Doc a PDF y revisalo página por página. | [[Bitácora#2026-11-24 (noche): revisión de los informes en Google Docs]] |
| CI-2 | 2026-11-24 | Google Docs no respeta «mantener con el siguiente» en bloques largos. | Revisión. | Dejar margen de alto. | No confíes en keepNext. | [[Bitácora#2026-11-24 (noche): revisión de los informes en Google Docs]] |
| CI-3 | 2026-11-25 | Faltaban los esquemas de la hoja de proceso y las páginas por herramienta con la ficha de WinUnisoft; el gráfico A70 era chico; se nombraba la T0404 en un alfil que no la usa; los títulos quedaban pegados a las tablas. | Agente que revisó contra el PDF del TP original. | Se agregaron las capturas del simulador (`esquemas_wus.py`) y se corrigió lo demás. | Nombrá solo las herramientas que usa la pieza. | [[Bitácora#2026-11-25: TP Completacarrera, herramientas en par]] |
| CI-4 | 2026-11-25 | El informe mencionaba otros TP y los originales. | El usuario. | Se reescribió: cada TP es independiente. | El informe no menciona otros TP. Buscá «original», «anterior» y «grupo M». | [[Bitácora#2026-11-25: TP Completacarrera, herramientas en par]] |
| CI-5 | 2026-12-04 | La página «Aclaraciones» sobraba. | Pedido del alumno. | Se sacó; las capturas A5 y A71 pasaron a «Características pieza». | El informe no lleva la página Aclaraciones. | [[Bitácora#2026-12-04: informes de los TP sin la página de aclaraciones]] |
| CI-6 | 2026-12-08 | Faltaba el R3,5 de la base de la torre en el resumen. | Revisión contra los programas reales. | Se revisaron todos los radios. | Comparé los radios del resumen con los programas. | [[Bitácora#2026-12-08: resumen del TP de 7°1 para otra persona]] |
| CI-7 | 2026-12-09 | La hoja de proceso no tenía el plano de la pieza. | Pedido del alumno. | Fila nueva con el recorte de la vista lateral, 150 pt de alto (a 75 pt no se leían las cotas). | Cada informe lleva la fila del plano. | [[Bitácora#2026-12-09: plano de referencia en la hoja de proceso]] |
| CI-8 | 2026-12-10 | `simular_nc.py --dibujo` solo escribe SVG; los PNG de trayectoria estaban viejos. | Revisión. | Se redibujaron con `dibujar_png`. | Redibujá las trayectorias después de cambiar el .nc. | [[Bitácora#2026-12-10: correcciones del profesor (G94, posicionamiento, redondeos, cotas y ejes)]] |
| CI-9 | 2026-12-10 | Los títulos y las carátulas de alfil y reina quedaron cruzados. | Revisión. | Se corrigieron en Drive y se copiaron al pendrive. | Controlá que cada Doc tenga la pieza correcta. | [[Bitácora#2026-12-10: base común en el TP de rey, alfil y reina (segundo alumno)]] |
| CI-10 | 2026-12-11 | El script que actualiza los Docs no toca la fila «Largo de la pieza». | Revisión. | Se corrigió a mano. | Controlá el largo de la pieza en cada Doc. | [[Bitácora#2026-12-11: TP2, peón y alfil con la base de la reina]] |
| CI-11 | 2026-12-15 | Las capturas de la hoja de proceso salían cortadas (punta pegada al borde). | Alumnas (audio). | `encuadrar_esquemas.py`: un marco por pieza. | Controlá que la punta no toque el borde. | [[Bitácora#2026-12-15: anillos del alfil del TP4, filo secundario y capturas de la hoja de proceso]] |
| CI-12 | 2026-12-15 | En el TP3 y el TP4 el recorrido rojo salía cortado en las capturas. | Profesor. | Zoom(-) antes de simular; el marco incluye 15 mm a la derecha de la punta. | El recorrido rojo entero tiene que verse. | [[Bitácora#2026-12-15 (3): punta del rey del TP4 y recorrido completo en las capturas]] |
| CI-13 | 2026-12-15 | Las capturas del TP2 tenían el mismo problema. | Pendiente. | Rehechas más tarde (5). | — | [[Bitácora#2026-12-15 (5): refrentado hasta el eje y rincones vivos con la T0505]] |
| CI-14 | 2026-12-15 | En la reina, el fondo de una ranura en V dejaba una sola columna sin gris y el marco salía chico. | Prueba. | El tronzado debe ser un hueco de 3 columnas o más. | — | [[Bitácora#2026-12-15 (3): punta del rey del TP4 y recorrido completo en las capturas]] |
| CI-15 | 2026-12-08 | El script del PDF de resumen se perdió con un reinicio. | Reinicio. | Hay que rehacerlo. | Guardá los scripts útiles en `herramientas/`. | [[Bitácora#2026-12-08: resumen del TP de 7°1 para otra persona]] |
| CI-16 | 2026-12-24 | Había capturas con el texto buscado pero sin servir: otra fila, el gráfico cortado o el recuadro corrido. | Revisión de las imágenes. | `capturas_manual.py` marca la fila y comprueba los números y la familia. | Una captura por dato, con la fila marcada y la página escrita. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| CI-17 | 2026-12-24 | El mismo número aparece en la tabla de otro material: la Vc de la VP20RT para acero se marcaba en la fila de fundición. | Revisión de las imágenes. | Si hay otra fila igual, el resultado es REVISAR hasta que alguien la mira y lo anota. | Mirá de qué material es la fila marcada. | [[Bitácora#2026-12-24: entrenamiento de herramientas, programas y capturas]] |
| CI-18 | 2026-12-25 | La ficha de la T0505 en el informe mostraba radio 0,2 y el programa usa el inserto de 0,4: era la captura de un TP viejo. | Leer las páginas del informe rehecho. | Fichas nuevas, sacadas del mismo proyecto. | La ficha sale del `.prj` de esa pieza. No reutilices capturas de otro TP. | [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]] |

## Google Docs

Los Docs de Drive los editan los alumnos.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| GD-1 | 2026-12-04 | Siete informes de Drive ya los habían corregido sus dueños; uno estaba compartido para edición. | Revisión antes de reemplazar. | No se reemplazaron: el archivo nuevo no tendría el permiso. | No reemplaces un Doc editado. Editá en el mismo documento. | [[Bitácora#2026-12-04: informes de los TP sin la página de aclaraciones]] |
| GD-2 | 2026-12-07 | Los informes de otras dos reinas no se reemplazaron porque los dueños los habían editado. | Revisión. | Quedó el plano anterior. | Avisá antes de reemplazar. | [[Bitácora#2026-12-07: planos de las reinas rehechos]] |
| GD-3 | 2026-12-10 | Había cambios del alumno del mismo día (fecha de la carátula, títulos). | Revisión. | Se editó el mismo documento (mismo link). | No pises lo que cambió el alumno. | [[Bitácora#2026-12-10: base común en el TP de rey, alfil y reina (segundo alumno)]] |
| GD-4 | 2026-12-10 | El TP3 y la reina y el rey del TP4 necesitaban una tercera columna para el programa. | Control. | Se agregó la columna en la tabla. | El programa está en una tabla de 3 columnas. | [[Bitácora#2026-12-10: correcciones del profesor (G94, posicionamiento, redondeos, cotas y ejes)]] |
| GD-5 | 2026-12-16 | Un borrado no puede cruzar de una celda a otra de la tabla. | Prueba. | Se reemplaza celda por celda; solo programa, tiempo y capturas. | Reemplazá el texto celda por celda. | [[Bitácora#2026-12-16: la T0505 corta solo bajando en X (TP3 y TP4)]] |
| GD-6 | 2026-12-10 | Las imágenes nuevas había que subirlas. | Método. | Docs temporales y `contentUri`; luego a la papelera. | Subí solo las imágenes que cambiaron. | [[Bitácora#2026-12-10: base común en el TP de rey, alfil y reina (segundo alumno)]] |
| GD-7 | 2026-12-09 | Comprobar que el programa del Doc es idéntico al .nc. | Verificación. | Se exportó a PDF y se comparó. | Verificá el programa de cada Doc contra su .nc. | [[Bitácora#2026-12-09: un solo avance por comando en los programas]] |
| GD-8 | 2026-11-24 | (Dato del orquestador, sin entrada en la Bitácora) Editar con `writeControl.requiredRevisionId` de una lectura reciente. | — | — | Leé el Doc justo antes de editar. | [[Bitácora#2026-11-24 (noche): revisión de los informes en Google Docs]] |

## Mails y adjuntos

Los mails se envían solo con permiso.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| ML-1 | — | (Dato del orquestador, sin entrada en la Bitácora) Los adjuntos de Gmail tienen que estar en la carpeta scratchpad; los archivos de `~/.claude/projects/.../tool-results` no se adjuntan. | Falla al adjuntar. | Copiar a la carpeta scratchpad. | Copiá los adjuntos al scratchpad. | [[Bitácora#2026-12-09: TP en pendrive y catálogo compartido]] |
| ML-2 | 2026-12-11 | Se enviaron mails a los alumnos con informes, zips y planos. | Entrega. | — | Preguntá siempre al usuario antes de enviar un mail. | [[Bitácora#2026-12-11: corrección del ranurado y planos según IRAM 4502]] |
| ML-3 | 2026-12-21 | El mail de un borrador decía «sin compensación» y el programa tiene compensación de radio de punta (el generador la trae activa). | Control de la sesión principal. | Hay que avisarle al alumno en el próximo mail. | Compará cada dato del mail con el programa y con `control.json`. | [[Bitácora#2026-12-21 (2): sistema proceso y control, y control del borrador de una pieza]] |

## Pendrive y Drive

Copias, nombres de versión y papelera.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| PD-1 | 2026-12-09 | El conector de Drive no deja compartir archivos que no subió él («OAuth scopes do not allow sharing»). | Error del conector. | Se hizo desde el navegador de la app. | Compartí desde el navegador. | [[Bitácora#2026-12-09: TP en pendrive y catálogo compartido]] |
| PD-2 | 2026-12-09 | Los informes del pendrive tenían que llevar las correcciones hechas a mano. | Método. | Word y PDF exportados desde Drive; `cmp`. | Copiá al pendrive los informes exportados de Drive. | [[Bitácora#2026-12-09: TP en pendrive y catálogo compartido]] |
| PD-3 | 2026-12-11 | El pendrive no estaba actualizado. | Revisión de pendientes. | Actualizado el 2026-12-16. | Después de cada cambio, actualizá el pendrive. | [[Bitácora#2026-12-11: corrección del ranurado y planos según IRAM 4502]] |
| PD-4 | 2026-12-04 | Había 12 versiones viejas de informes. | Pedido del alumno. | Con permiso, a la papelera. Las nuevas dejan la vieja como «(versión anterior)». | Papelera solo con permiso. | [[Bitácora#2026-11-25: TP Completacarrera, herramientas en par]] |
| PD-5 | 2026-11-24 | El instalador de WinUnisoft y la carpeta Crack no se ejecutan. | Regla. | Lo instala el alumno. | No ejecutes instaladores de origen desconocido. | [[Bitácora#2026-11-24 (noche): herramientas elegidas por el orquestador y vista lateral]] |

## Privacidad y git

El repositorio vaultColegio es público.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| PG-1 | 2026-11-24 | Decisión: publicar sin nombres. | Usuario. | «el alumno», «el profe». | Sin nombres, mails ni teléfonos. | [[Bitácora#2026-11-24: se crea el vault]] |
| PG-2 | 2026-11-25 | El catálogo Kennametal es material de terceros. | Decisión. | `Kennametal/` queda solo local, excluido en `.gitignore`. | Quedan locales `Piezas/*.json`, `Planos/`, `Informes/`, `Kennametal/`, `Manuales_PDF/`, `Catálogos/*/`. | [[Bitácora#2026-11-25: transcripción del catálogo Kennametal]] |
| PG-3 | — | (Dato del orquestador) Flujo de commit: fetch, worktree desde origin/main, copiar, commit, push a main, quitar worktree. Solo la sesión principal commitea. | — | — | No commitees archivos de otros vaults que cambió el usuario. | [[Bitácora#2026-11-24: se crea el vault]] |
| PG-4 | 2026-12-15 | Las piezas se muestran al usuario con el nombre del dueño. | Pedido del usuario. | El nombre va solo en imágenes locales. | Nunca en el repositorio. | [[Bitácora#2026-12-15: anillos del alfil del TP4, filo secundario y capturas de la hoja de proceso]] |

## Entorno y pantalla oculta

FreeCAD, ODA y WinUnisoft corren en `DISPLAY=:99`.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| EN-1 | 2026-12-11 | El shell trae `DISPLAY=:0`; `plano_dwg.sh` usaba `${DISPLAY:-:99}` y ODA se abrió en la pantalla del usuario. | El usuario. | Variable `PLANO_DISPLAY` (por defecto `:99`). | Todo programa gráfico corre con `DISPLAY=:99`. | [[Bitácora#2026-12-11: ejes alineados en las tres vistas del plano]] |
| EN-2 | 2026-12-11 | `plano_dwg.sh` sin `HOME=/home/chagus` no encuentra ODA y deja el DWG viejo sin avisar. | Revisión. | Correr con `HOME=/home/chagus`. | Comprobá la fecha del DWG. | [[Bitácora#2026-12-11: TP2, peón y alfil con la base de la reina]] |
| EN-3 | 2026-12-11 | `plano.sh` con `HOME=/home/chagus` falla sin avisar. | Revisión. | Correr `plano.sh` sin esa variable. | Comprobá la fecha del PDF. | [[Bitácora#2026-12-11: ejes alineados en las tres vistas del plano]] |
| EN-4 | 2026-12-14 | Un reinicio borró los scripts temporales a mitad de la carga en Drive. | Reinicio. | Se rehicieron el rey del TP4 y la verificación. | Un reinicio borra el scratchpad: guardá los scripts útiles. | [[Bitácora#2026-12-14: radios del plano sin compensación del radio de punta (TP2, TP3 y TP4)]] |
| EN-5 | 2026-12-21 | Dos sesiones usaron la pantalla `:99` a la vez: los clics de una pudieron caer en la ventana de la otra (era una copia de prueba). | La otra sesión. | Esa sesión pasó a `:98`. | Una pantalla oculta por sesión; antes de usar un número, mirá si está ocupado. | [[Bitácora#2026-12-21 (2): sistema proceso y control, y control del borrador de una pieza]] |

## Agentes y proceso

Trabajo con subagentes.

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| AG-1 | 2026-11-24 | Un agente se cortó por el límite de uso de Sonnet a mitad de la tarea. | Aviso. | El orquestador revisó lo que dejó. | Revisá el resultado parcial de un agente cortado. | [[Bitácora#2026-11-24 (noche): herramientas elegidas por el orquestador y vista lateral]] |
| AG-2 | 2026-11-25 | Los 9 agentes del catálogo, lanzados juntos, fallaron sin dar el motivo; de a 3 o 4 anduvieron. Dos se cortaron por el límite de 5 horas. | Fallas. | Lanzar de a 3 o 4. | Lanzá como máximo 4 agentes a la vez. | [[Bitácora#2026-11-25: transcripción del catálogo Kennametal]] |
| AG-3 | 2026-11-25 | El texto extraído del PDF desarma las tablas. | Método. | Se compara con la imagen y se marca `(?)`. | Compará cada tabla con la imagen de la página. | [[Bitácora#2026-11-25: transcripción del catálogo Kennametal]] |
| AG-4 | 2026-12-16 | Se lanzaron 11 agentes juntos, contra la regla de AG-2, y el límite de uso cortó a 6. | Aviso de error. | Se retomaron desde donde estaban. | Lanzá como máximo 4 agentes a la vez. | [[Bitácora#2026-12-21: colores en el vault y corrección de la guía de herramientas]] |
| AG-5 | 2026-12-21 | Un borrador con medidas supuestas llegó a TP completo de 14 páginas y se envió. No había una etapa que lo frenara. | El usuario. | Sistema de etapas con control (`control_tp.py`). | Un borrador se frena después de WinUnisoft, hasta tener los datos. | [[Bitácora#2026-12-21 (2): sistema proceso y control, y control del borrador de una pieza]] |
| AG-6 | 2026-12-21 | El arreglo a mano del `.nc` no volvió al generador ni se informó: al regenerar, el error vuelve. | Control de la sesión principal. | El control compara el `.nc` con el generador y pide declarar la diferencia. | Todo arreglo a mano se declara y se informa. | [[Bitácora#2026-12-21 (2): sistema proceso y control, y control del borrador de una pieza]] |
| AG-7 | 2026-12-21 | La sesión de trabajo no mandó el informe a la principal y el trabajo no quedó en el vault. | Control de la sesión principal. | Se documentó acá. | Cada etapa termina con su informe. | [[Bitácora#2026-12-21 (2): sistema proceso y control, y control del borrador de una pieza]] |

## Ejercicios DPM III

Cuadernillos de ejercicios (no piezas de ajedrez).

| ID | Fecha | Qué pasó | Detectó | Corrección | Regla que queda | Bitácora |
|---|---|---|---|---|---|---|
| DP-1 | 2026-11-28 | Los G00 en diagonal cruzaban la pieza y daban colisión. | WinUnisoft. | Subir a un X seguro, mover en Z y bajar. | Sin G00 en diagonal. | [[Bitácora#2026-11-28: DPM III, continuidad pedagógica y ejercicios de programación]] |
| DP-2 | 2026-11-28 | La línea del `.ERR` está desfasada en +2. | Lectura equivocada. | Se descuenta. | El `.ERR` informa dos líneas antes. | [[Bitácora#2026-11-28: DPM III, continuidad pedagógica y ejercicios de programación]] |
| DP-3 | 2026-11-28 | WinUnisoft rechaza S mayor que 4000. | Error. | S4000. | S máximo 4000. | [[Bitácora#2026-11-28: DPM III, continuidad pedagógica y ejercicios de programación]] |
| DP-4 | 2026-11-28 | Los ciclos fijos necesitan los bloques numerados. | Error. | Numerar. | Alcanza con el primero, el último y uno más (CF-2). | [[Bitácora#2026-11-28: DPM III, continuidad pedagógica y ejercicios de programación]] |
| DP-5 | 2026-11-28 | La terminación del ejercicio 5 entraba 1 mm en el sobrematerial de la cara Z−118. | Simulación. | Para en Z−117. | — | [[Bitácora#2026-11-28: DPM III, continuidad pedagógica y ejercicios de programación]] |
| DP-6 | 2026-11-28 | El G76 de paso grande (4,233 y 4 mm) da aviso de colisión. | WinUnisoft. | **La causa era otra** (2026-12-25): la rosca terminaba en pleno material. Con el Z final dentro de la garganta da 0. | Ver RO-4. Un aviso no se anota como límite del simulador sin encontrar la causa. | [[Bitácora#2026-11-28: DPM III, continuidad pedagógica y ejercicios de programación]] |
| DP-7 | 2026-11-30 | El agujero del ejercicio 1 salía como ranura en el costado del cono: la broca corría un diámetro en X. | El usuario, en el 3D. | `_DesgR = -D` en la herramienta. | Controlá el agujero en el 3D. | [[Bitácora#2026-11-30: DPM III, broca descentrada]] |
| DP-8 | 2026-12-01 | El G28 se puso por una lectura equivocada de las colisiones. | Revisión. | `G00 X150 Z100`. | El cambio de herramienta usa `G00 X150 Z100`. | [[Bitácora#2026-12-01: DPM III, sin G28 y nombres claros]] |
| DP-9 | 2026-12-25 | Ejercicios 1 y 2: faltaba el R3 cóncavo donde el Ø63 llega a la cara del Ø95 (Z-113). | Comparar cada programa con un perfil leído del plano. | R3 agregado. | Leé el plano otra vez, sin mirar el programa, y compará. | [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]] |
| DP-10 | 2026-12-25 | Ejercicios 3 y 4: el Ø70 (Z-59) tenía un redondeo R3; el plano pide un chaflán de 3x45°. La silueta vieja daba 1,15 mm de diferencia. | Perfil del plano y `silueta_wus.py`. | Chaflán. | Un redondeo y un chaflán del mismo tamaño se confunden: mirá si la línea es recta. | [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]] |
| DP-11 | 2026-12-25 | Ejercicio 9: el agujero roscado se perforaba 30 mm y la cota `W5/8x11x35` dice 35. La rosca exterior terminaba en Z-33, en pleno material, y la primera pasada era de 0,8 mm. | Cota del plano; RO-4. | Perforado de 35 mm, rosca hasta Z-45 (en la garganta), primera pasada de 0,38 mm. | El último número de la cota de rosca es la profundidad. | [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]] |
| DP-12 | 2026-12-25 | Ejercicio 10: el R4 del Ø84 es cóncavo y estaba convexo, y la cara de la brida estaba en Z-105 en vez de Z-106. La silueta vieja daba 5,10 mm de diferencia. | Perfil del plano y `silueta_wus.py`. | Contorno rehecho; la rosca termina en Z-72. | Antes de elegir G02 o G03, mirá de qué lado está el centro del arco. | [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]] |
| DP-13 | 2026-12-25 | Al pasar a un G94 por bajada, el chaflán del ejercicio 5 quedó mal (2,25 mm): contaba con que el ciclo anterior volviera a Z-118. | `silueta_wus.py`; WinUnisoft marcaba 0 colisiones. | Se posiciona la herramienta antes del chaflán. | Si cambiás un ciclo, revisá desde dónde arranca la línea siguiente. | [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]] |
| DP-14 | 2026-12-25 | `control_programa.py` no servía para el DPM III: rechazaba la broca y la rosca (G97), los bloques numerados y el F0,13 a F0,15 que pide la consigna. Por eso nunca se había pasado. | Al pasarlo a los diez ejercicios. | Reconoce G97 y los bloques numerados; `--f-ranurado 0.15` para el avance de la consigna. | Si un control no entiende un programa, arreglá el control. No lo saltees. | [[Bitácora#2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5]] |
