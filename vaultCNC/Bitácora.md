---
tipo: bitácora
tags: [bitacora]
---

# Bitácora

## 2026-11-24: se crea el vault

**Qué se hizo.** Se creó vaultCNC a partir de la carpeta de Drive "CNC" (carpeta digital de la materia, catálogo Kennametal, TP Peón y TP Alfil) y de los proyectos originales de WinUnisoft.

**Agentes (Sonnet) y qué hizo cada uno**
El orquestador (Opus) repartió el trabajo en 7 agentes Sonnet. Los encargos y los informes de vuelta se escribieron en **ASD-STE100** (inglés técnico simplificado); las notas, en castellano.
- Lector 1: carpeta digital + catálogo Kennametal → `CNC-fuentes/resumenes/carpeta_digital.md`.
- Lector 2: TP Peón (hoja de proceso, plano, rótulo) → `tp_peon.md`.
- Lector 3: TP Alfil (hoja de proceso, plano, informe .docx) → `tp_alfil.md`.
- Programador 1: `herramientas/simular_nc.py` (validador y dibujo de trayectorias). Los dos programas originales pasan sin errores.
- Programador 2: `herramientas/generar_winunisoft.py` (JSON de pieza → proyecto WinUnisoft).
- Programador 3: `herramientas/plano_freecad.py` + plantilla del rótulo (JSON de pieza → plano PDF en FreeCAD).
- Documentador: las notas de este vault.
El orquestador bajó del Drive los .zip de WinUnisoft, confirmó que son texto plano (se pueden generar directo) y definió el formato común de pieza (`Piezas/FORMATO.md`).

**Decisiones del usuario**
- Se publica **sin nombres**: el repositorio es público, así que se escribe "el alumno" y "el profe".
- El desbaste se hace con **G90**, como en los TP, y no con G71.
- Cada TP nuevo lleva **informe completo** (ver [[01 Método de trabajo]]).

**Preguntas abiertas**
1. **Material.** Los rótulos dicen SAE 4140 (grupo P), pero la hoja de proceso dice "Acero Inoxidable (M)" y las velocidades se tomaron del grupo M. En el Alfil parece texto heredado del Peón. Falta confirmar con el profe.
2. **Modelo del torno real.** No figura en ninguna fuente. Ver [[Torno y control]].
3. **Wansoft vs WinUnisoft.** La carpeta usa Wansoft con FANUC 0iT; los proyectos usan WinUnisoft con Fanuc 16iTA. No sabemos si la escuela usa los dos.
4. **M03 / M04.** La carpeta los describe al revés en una tabla. Se adoptó el estándar Fanuc (ver [[Códigos M]]).
5. **Las 6 unidades de más en el tronzado** (Z-80 con largo 74; Z-99 con largo 93): se interpretan como el ancho del inserto.
6. **Páginas finales de la carpeta.** La lectura cortó en la página 80; faltan el seteo de herramienta y los parámetros del simulador.

**Pendiente**
- ~~Terminar `plano_freecad.py` y `generar_winunisoft.py`~~: hecho (ver [[00 Inicio]]).

## 2026-11-24 (tarde): TP 7°1 de Peón, Alfil y Torre
- El alumno pasó un dibujo con tres piezas y medidas aproximadas. Se armó un JSON por pieza (`Piezas/tp71_*.json`, solo local) y se generaron el plano, el proyecto WinUnisoft y el informe de cada una. Ver [[TP 7°1 - Peón, Alfil y Torre]].
- **Errores corregidos en `plano_freecad.py`:**
  - FreeCAD 1.1 proyecta las vistas en segundo plano, así que el script ahora espera a que tengan geometría (`esperar_geometria`).
  - La torre tiene la cara de arriba plana y no hay vértice en el eje: la cadena de cotas arranca de cualquier vértice en Z0.
  - Las cotas muestran el valor del JSON (antes salía 2,99 en vez de 3).
  - Los radios grandes (R25, R40) van como texto con una línea corta, porque la cota de radio trazaba la línea desde un centro que caía fuera de la hoja.
  - Dos arcos seguidos del mismo radio (collarín) llevan una sola cota.
- La mitra del alfil primero tenía dos arcos R6 con una muesca entre ellos. Se cambió por un solo arco R6 tangente.

## 2026-11-24 (noche): capturas del catálogo Kennametal en los informes
- Agentes (Sonnet, encargos en ASD-STE100):
  - Un analista estudió el TP original. Las herramientas se marcan con resaltador amarillo sobre el código, con una página por herramienta (portaherramienta arriba, inserto abajo), más las tiras de velocidad A5 y A71 y el gráfico A70.
  - Un extractor ubicó cada herramienta en el catálogo (página PDF = etiqueta + 6) y armó las capturas resaltadas.
  - Un verificador independiente revisó cada captura y cada dato contra el catálogo: todo correcto.
  - Un programador las integró a `informe_tp.py` (`--capturas`).
- **Decisión de coherencia:** el SAE 4140 es acero aleado, grupo P. Los programas pasaron a usar las Vc del grupo P: T0101 150 m/min (KU30T, el grado del CNMG-RP), T0303, T0909 y T1010 200 m/min (KU10T) y ranurado 120 m/min (A71). Los TP anteriores usaban el grupo M (180 y 105). Las Vc van en el JSON (`"vc"`) y `generar_winunisoft.py` las lee.
- **Nota abierta:** los insertos de ranurado A4G…GMP son para inoxidable; A70 recomienda GMN para acero. Se mantuvo GMP porque era la selección aprobada en el TP anterior. Consultar con el profe.
- Los informes se subieron a Drive como Google Docs, en la carpeta CNC/TP 7°1, junto con los PDF de los planos. Las capturas del catálogo quedan solo locales, porque son material de Kennametal.

## 2026-11-24 (noche): revisión de los informes en Google Docs
- Tres revisores (Sonnet, uno por informe) exportaron cada Google Doc a PDF y lo revisaron página por página. El plano, el programa y los datos estaban bien. Encontraron problemas de maquetación:
  - la tabla del rótulo ocupaba media hoja;
  - la trayectoria salía chica y sin epígrafe;
  - la tabla de la pieza se partía;
  - había tiras de avance huérfanas;
  - una captura cortaba una fila de la tabla;
  - faltaban acentos.
- Un programador corrigió `informe_tp.py` y volvió a recortar las capturas:
  - tablas con ancho fijo en dxa y celdas combinadas;
  - imágenes ajustadas al área útil y centradas;
  - salto de página antes de "Características pieza";
  - las tiras quedan al 75 % del ancho.
- Aprendido: Google Docs no respeta "mantener con el siguiente" en bloques largos. Hay que dejar margen de alto en lugar de confiar en keepNext.

## 2026-11-24 (noche): herramientas elegidas por el orquestador y vista lateral
- El alumno pidió que las herramientas las elija la IA. Cambios:
  - T0909 pasa a ser el portaherramienta neutro DVVNN 2020K16KC04 (código de forma 8) y termina el perfil en los dos sentidos.
  - T0505 usa el inserto A4G…GMN, el de acero, y también tronza (3 mm).
  - Se dejan de usar T1010 y T1111.
- Un agente hizo las capturas nuevas (A28 DVVNN, A73 GMN, A70 GMN). El agente del generador se cortó por el límite de uso de Sonnet a mitad de la tarea. El orquestador revisó lo que dejó, que andaba, y le agregó la salida en dos pasos de los rápidos diagonales.
- Informe: la carátula muestra un recorte de la vista lateral del plano (`recorte_vista_lateral`).
- WinUnisoft en Linux: hay Wine 10 instalado. El instalador está en un pendrive, junto a una carpeta "Crack". El orquestador no ejecuta instaladores de origen desconocido ni cracks: lo instala el alumno con la licencia de la escuela.

## 2026-11-24 (noche): consigna G90 y velocidades verificadas
- **Consigna del TP:** la mayor parte del desbaste va con el ciclo **G90**. G01 queda solo donde hace falta o para entrar y salir del bruto. Antes, los valles (cuellos detrás de los collarines) se vaciaban con muchas entradas G01 de la T0505. Ahora la T0505 abre una ranura con G01 junto a la pared y desde ahí vacía el valle con **ciclos G90** hacia −Z. El inserto A4 sirve para ranurar y para tornear (página A75).
- Pasadas de desbaste con G90: Peón 15, Alfil 14, Torre 8 (T0101 + T0505). Los G01 que quedan son el refrentado y las entradas y salidas de las ranuras.
- **Velocidades verificadas** en el catálogo, herramienta por herramienta (grupo P):

| Herramienta | Inserto | Grado | Vc | Página |
|---|---|---|---|---|
| T0101 | CNMG-RP | KU30T | 150 m/min (500 sfm) | A5 |
| T0303 y T0909 | VNMG-FP | KU10T | 200 m/min (650 sfm) | A5 |
| T0505 | A4G-GMN | KU30T | 120 m/min (400 sfm) | A71 |

  El catálogo no cambia la velocidad según la dureza, el desbaste o el rompevirutas. Solo imprime el valor de arranque; el rango sale de la barra del gráfico.
- WinUnisoft: los 3 proyectos se simulan sin colisiones ni errores. `wusctl.py` ahora cierra sola la ventana de bienvenida.

## 2026-11-25: radios de punta y simulación pausada
- Los radios de punta de T1 y T3 venían de la plantilla (0,2). `generar_winunisoft.py` ahora escribe los de los insertos elegidos: **0,8** (CNMG120408) y **0,4** (VNMG160404). Los `.nc` no cambian porque no hay compensación de radio.
- **Error encontrado en `wusctl.py`:** al arrancar, WinUnisoft escribe un `.LOG` con `Ttime=0.00`, y el script lo tomaba como final. Si en "Control parada" está tildado **Cambio Hta.**, la simulación se pausa en el primer cambio de herramienta y el script daba "sin colisiones" sin haber terminado. Ahora espera un `Ttime` mayor que 0 y, si no llega, avisa que la simulación quedó pausada.
- **Pantalla oculta (Xvfb).** El alumno instaló xvfb. WinUnisoft corre en Xvfb :99 dentro del escritorio virtual de Wine, así las simulaciones no aparecen en el escritorio. Sin gestor de ventanas Wine ignoraba los clics, y dentro del escritorio virtual sí funcionan con XTest. Lanzador: `herramientas/winunisoft_oculto.sh`. `wusctl.py` detecta el fin de la simulación mirando el botón Abortar, porque el `.LOG` queda en `Ttime=0.00`.
- Los 3 TP, con los radios nuevos, se simularon en la pantalla oculta: llegan a M30 sin colisiones y con la forma correcta.

## 2026-11-25: transcripción del catálogo Kennametal
- **Pedido del alumno:** transcribir el catálogo completo al vault, con imágenes donde hagan falta, y clasificar cada herramienta por comando: T0101 desbaste, T0303 definición, T0505 ranurado, y un sector aparte para el resto. También filtrar las más útiles para las piezas de ajedrez.
- **Agentes:** 9 agentes Sonnet, uno por sección, con los encargos en ASD-STE100 y un formato común (`Kennametal/_FORMATO agentes.md`):
  - insertos de torneado
  - portaherramientas exteriores
  - barras de mandrilar
  - Top Notch
  - A4/A2
  - roscado
  - brocas
  - fresado
  - sistemas de sujeción

  Lanzados los 9 juntos, fallaron sin dar el motivo. De a 3 o 4 anduvieron. Dos se cortaron por el límite de 5 horas de Sonnet y se retomaron después.
- **Método:** el texto extraído del PDF desarma las tablas, así que cada tabla se comparó con la imagen de la página. Los datos que no se leían bien quedaron marcados con `(?)`. Los textos explicativos se resumieron; las tablas se transcribieron completas.
- **Resultado:** más de 110 notas y unas 85 imágenes en `Kennametal/`. La carpeta queda **solo local**, excluida en `.gitignore`, porque es material de Kennametal. El índice por comando se arma con `herramientas/indice_kennametal.py`. Las elegidas para ajedrez están en la nota "Herramientas para piezas de ajedrez".
- **Hallazgos para el TP:**
  - El rompevirutas RP pide pasadas de 1,1 mm o más por lado, y el programa desbasta con 1 mm.
  - El rompevirutas FP pide 0,3 mm o más, y el semiacabado corta 0,2 mm.
  - El inserto A4G0305 mide 3,05 mm de ancho y tiene radio 0,2.
  - El portaherramientas A4SM 2016K0317 tiene mango de 20×16. Existe el 2020K0317, de 20×20.

  Todavía no se cambió nada en el programa.

## 2026-11-25: pasadas y cuchilla según el catálogo
- **Desbaste:** el G90 pasó a 2,4 mm en diámetro (1,2 por lado) desde la primera pasada. Antes arrancaba en Ø29, o sea 0,5 por lado, y RP pide de 1,1 a 6,4 mm.
- **Sobremetal:** el desbaste deja 0,6 mm por lado. La T0303 corta 0,3 y la T0909 0,3, ambas dentro del rango de 0,3 a 2,5 mm de FP.
- **T0505:** el ancho pasó a 3,05 mm, con radio 0,2 en el `.prj` (A73).
- **Simulación en la pantalla oculta:** los 3 programas llegan a M30 sin colisiones. Los tiempos bajaron: Peón 25:35, Alfil 29:32 y Torre 18:23.
- **Informes:** se regeneraron con una aclaración sobre las profundidades de pasada y se subieron a Drive como Google Docs nuevos. Los anteriores quedaron renombrados "(versión anterior)".

## 2026-11-25: TP Completacarrera, herramientas en par
- **Pedido del alumno:**
  - Pasó dos croquis (peón y alfil) para ponerles medidas y corregir la simetría.
  - Pidió que la IA inventara una torre.
  - Pidió usar las herramientas invertidas (T0202, T0404…) donde el catálogo lo permita, con solo los códigos de los TP originales.
  - Pidió minimizar pasadas y tiempo.
- **Decisiones del orquestador:**
  - La base es Ø26 y el resto se escala en proporción.
  - El collarín del alfil tiene una cara socavada en el croquis: se hizo radial porque ninguna herramienta del catálogo la alcanza.
  - Herramientas: T0101 (DCLN R), T0505 (A4SM 2020K0317, de 20×20), T0303 (DVJN R) y T0404 (DVJN L). No se usan T0202 ni T0606. Ver [[TP Completacarrera - herramientas en par]].
- **Generador (`generar_par`):**
  - G90 de 6 mm en diámetro con F0,4, seguido de una pasada de contorno.
  - En los valles, la T0505 entra en el punto más hondo y hace G90 en los dos sentidos.
  - Las ranuras se cortan a medida.
  - Hay una medición del espesor que corta cada herramienta.
- **Errores corregidos en el camino:**
  - El contorno de la T0101 tomaba como obstáculo material que su misma pasada ya sacaba.
  - El valle se desbastaba desde una entrada pegada a la pared alta, y quedaban 3,8 mm para el acabado.
  - El arco de la bola, desplazado solo en X, no quedaba paralelo.
  - En el plano, la cadena de cotas de la torre pisaba el rótulo (`distribuir` ahora calcula el lugar con la misma cuenta que la cadena).
- **Resultado:** los 3 programas se simulan sin colisiones y tardan unos 10–11 minutos, contra 18–30 del TP anterior.
- **Drive:** los informes están en la carpeta "TP Completacarrera - Peón, Alfil y Torre (herramientas en par)".
- **Papelera:** a pedido del alumno se mandaron a la papelera las 12 versiones anteriores de los informes del primer TP.
- **Revisión de los informes contra el PDF del TP original** (agente Sonnet): faltaban los esquemas de la hoja de proceso y las páginas por herramienta con la ficha de WinUnisoft. Se agregaron con capturas del simulador en la pantalla oculta (`esquemas_wus.py` y Gestor → Herramientas). También se corrigieron estas cosas:
  - el gráfico A70 era chico;
  - la T0404 se nombraba en el alfil, que no la usa;
  - los títulos quedaban pegados a las tablas;
  - las cotas encadenadas se pisaban (`DIM_PASO` pasó de 4,6 a 5,5).
- El TP es de otra alumna, del curso **Completacarrera**, no de 7°1. Se corrigieron el rótulo de los planos y los datos de los informes, y se renombraron la carpeta de Drive y esta nota.

## 2026-11-28: TP Completacarrera, Rey, Alfil y Reina
- **Pedido del alumno:** un croquis a mano con tres piezas, para otro alumno del mismo curso. Se pidió que FreeCAD también corra en segundo plano: ya lo hacía (`QT_QPA_PLATFORM=offscreen`).
- **Medidas:** base Ø26 y lo demás en proporción. Las piezas miden 73 a 88 mm. Ver [[TP Completacarrera - Rey, Alfil y Reina]].
- **El generador tuvo que cambiar para piezas largas:**
  - El G90 termina contra las paredes.
  - La T0505 frena a 0,05 mm de la pared.
  - El acabado hace una pasada previa si le quedan más de 2,4 mm.
  - El control de choque del contorno se recalcula con los tramos que de verdad recorre.
  - El corte de arcos ya no falla cuando el ápice cae en un extremo.
- **Errores encontrados y corregidos:**
  - La medición de profundidad contaba como pasada las caras verticales (daba 6,8 mm y 7,3 mm). Ahora no cuenta la celda que está justo en la pared.
  - En la reina, la unión de la bola con la cúpula daba cotas de Ø3,18 y 3,21. La bola pasó a R2,5 y la unión quedó en Ø4 y Z−4.
- **Resultado:** las tres simulan sin colisiones, en 20 a 23 minutos. Los informes están en Drive, en la carpeta "TP Completacarrera - Rey, Alfil y Reina (herramientas en par)".
- **Compensación del radio de punta (28/11):**
  - El alumno vio en WinUnisoft una marca en la garganta y otra en la bolita de la reina, y material de más en la diagonal de la copa.
  - **Causa:** el programa no tenía en cuenta el radio de punta del inserto.
  - Se le presentaron cuatro métodos y eligió compensar en el programa (`compensar()` y `sin_gubias()`). Ver [[TP Completacarrera - Rey, Alfil y Reina]].
  - **Errores corregidos en el camino:**
    - Al salir de la pasada, la herramienta bajaba en X al lado de una ranura, y el radio mordía el disco (sobrecorte de 2,5 mm).
    - Una pasada que empezaba a mitad de la cara mordía la mitra del alfil (0,26 mm).
    - El verificador no tomaba el ancho de la cuchilla en los G90 de la T0505 que avanzan hacia +Z.
  - Las tres piezas simulan lisas y sin colisiones. Los informes nuevos explican la compensación.

## 2026-11-28: coordenadas redondeadas (modo par)
- A pedido del alumno, los programas tienen números más redondos para que se entiendan mejor. Todas las coordenadas quedan a 0,1 mm y los diámetros del G90 de desbaste cada 0,5 mm.
- Los finales de pasada, las entradas de ranura y el tronzado se redondean siempre hacia el lado seguro.
- **Errores en el camino:**
  - Con diámetros enteros, el primer G90 (X27) no alcanzaba el sobrante, y la pasada terminaba en Z−8 en vez de recorrer toda la pieza. Se pasó a medios milímetros.
  - Redondear al más cercano metía la cuchilla 0,05 mm en la cara de la ranura y en el tronzado. Esos valores ahora se redondean hacia afuera.
- Se regeneraron el Rey, el Alfil y la Reina: sin colisiones en WinUnisoft, y los informes se volvieron a subir. El TP del peón, alfil y torre en par todavía no se regeneró.
- **Ampliación del mismo día: todos los TP redondeados.** El redondeo a 0,1 mm también se aplica en el modo normal (`generar`), con el mismo criterio de lado seguro en el G90, en las ranuras, en la base G94 y en el tronzado. Se regeneraron los 9 programas y todos simulan sin colisiones.
  - **Planos con cotas redondas:**
    - peón en par: Ø6,71 → Ø7,2 en Z−7,2;
    - alfil de 7°1: corona en Z−14 / −15,5 / −17;
    - alfil del rey/reina: mitra R16,25 → R17.
  - Con R16 el arco de la mitra sobresalía del Ø19 y la cuchilla mordía el collarín, con 3,5 mm de exceso. Por eso quedó R17.
  - El TP en par del peón, alfil y torre ahora también tiene compensación del radio de punta. Al regenerarlo se incorporó, y los tiempos pasaron a 13:38, 13:35 y 10:33.
  - En pendientes empinadas, el redondeo deja hasta 0,07 mm de diferencia. El informe dice "menor que 0,1 mm".

## 2026-11-28: DPM III, continuidad pedagógica y ejercicios de programación
- Un alumno de 7°1 pidió completar los dos cuadernillos: 20 ejercicios, 16 de ellos con programa. Ver [[DPM III - Continuidad pedagógica y ejercicios de programación]].
- **Herramientas nuevas:** `ejercicios_dpm3.py`, `proyecto_wus.py` e `informe_dpm3.py`.
- **Errores y correcciones:**
  - **G00 en diagonal:** cruzaban la pieza y daban colisión. Se pasó a subir a un X seguro, mover en Z y bajar.
  - **Lectura del .ERR:** la línea que informa está desfasada en +2.
  - **rpm:** WinUnisoft rechaza S mayores a 4000, así que se programa S4000.
  - **Ciclos fijos:** necesitan todos los bloques numerados.
  - **Ejercicio 5:** la terminación entraba 1 mm en el sobrematerial de la cara Z−118. Ahora para en Z−117.
- **Resultado:**
  - 14 de los 16 programas simulan sin colisiones.
  - En el 9 y el 10, el G76 de paso grande (4,233 y 4 mm) da aviso de colisión dentro del ciclo. Se probaron variantes y es un comportamiento de WinUnisoft con pasos de 4 mm o más.
  - Los dos informes están en Drive, en la carpeta de DPM III del alumno.

## 2026-11-29: TP Completacarrera, Rey, Alfil y Reina de otro alumno
- **Croquis:** era un rey, una reina y un alfil a mano. El rey trae cotas y se escaló ×0,65 a la barra de Ø30 (base Ø26). La reina y el alfil se midieron en el croquis. Ver [[TP Completacarrera - Rey, Alfil y Reina (2)]].
- **Generación:** salieron con `generar_winunisoft.py` en modo par sin cambios en el generador. Hubo 0 errores y el verificador da menos de 0,1 mm de exceso.
- **WinUnisoft:** las tres simulan sin colisiones: 17:04, 24:32 y 22:47.
- **Drive:** los planos y los informes están en la carpeta del alumno.
- **Aviso:** la carpeta temporal del ejercicio anterior se había borrado y WinUnisoft estaba cerrado (reinicio). Se volvió a abrir con `winunisoft_oculto.sh`.

## 2026-11-30: DPM III, broca descentrada
- **Qué vio el usuario:** en el 3D de WinUnisoft, el agujero del ejercicio 1 era una ranura en el costado del cono.
- **Causa:** WinUnisoft (torno) corre la broca un diámetro en X. Se confirmó con brocas de Ø6 y Ø11.
- **Corrección:** `_DesgR = -D` en la herramienta. Los 10 ejercicios se volvieron a simular con los agujeros centrados. Los tiempos y las colisiones no cambiaron (en el 9 y el 10 sigue el aviso del G76).
- **Informes:** el listado del programa ahora va en bloques de 40 líneas por columna que no se parten entre páginas. Se exportaron los dos TP a PDF.

## 2026-12-01: DPM III, sin G28 y nombres claros
- **Cambio de herramienta:** volvió a `G00 X150 Z100`. El G28 se había puesto por una lectura equivocada de las colisiones (el .ERR informa dos líneas antes) y la consigna no lo usa.
- **Programas más limpios:** en G90/G94 solo va la coordenada que cambia, y F solo cuando cambia.
- **Archivos renombrados:** `cpNN`/`ejNN` pasaron a `Ejercicio NN`, cada uno en la carpeta de su cuadernillo.
- **Herramienta nueva:** `sim_lote.py`, porque los reinicios borran la carpeta temporal.
- **Resultado:** los 16 simulan sin colisiones, salvo el aviso conocido del G76 en el 9 y el 10. Se probó también la penetración radial, una primera pasada menor, una cuchilla simétrica y otro portaherramienta, y el aviso sigue. Se volvieron a subir los informes y los PDF.

## 2026-12-04: TP Completacarrera en par, la torre pasa a ser una reina
- La alumna pasó el plano de una reina para reemplazar la torre. Las cotas del dibujo no cierran: se midió en píxeles y se escaló con base Ø26 (largo 61). Ver [[TP Completacarrera - herramientas en par]].
- **Error encontrado:** G00 de salida contra un anillo de 0,05 mm entre dos valles (el mapa lo daba por cortado). `salir()` ahora sale siempre con G01 hasta el X seguro. Los TP ya generados no se regeneraron.
- **Resultado:** sin colisiones en WinUnisoft (19:25 min). El plano tiene el formato de los demás y el informe se subió a Drive; la carpeta ahora se llama "Peón, Alfil y Reina". Los archivos de la torre quedaron renombrados "(reemplazada por la reina)".

## 2026-12-04: informes de los TP sin la página de aclaraciones
- A pedido del alumno se sacó la página "Aclaraciones" de `informe_tp.py`. Las capturas del catálogo con las velocidades (A5 y A71) pasaron a la página "Características pieza".
- Se regeneraron los 12 informes locales. En Drive, siete ya los habían corregido a mano sus dueños ese mismo día: se dejaron como estaban para no pisar esos cambios. Se reemplazaron los que seguían con la página (los del primer TP de 7°1 y la reina del TP en par).
- Uno de los informes está compartido para edición con un alumno: no se reemplazó, porque el archivo nuevo no tendría ese permiso.

## 2026-12-04: escala 1:1 en el rótulo de todos los planos
- A pedido del alumno, el rótulo de los planos dice siempre **1:1**. Las cotas ya llevaban la medida real de la pieza; el dibujo se sigue agrandando (2:1) o achicando para entrar en la hoja, pero eso no figura en el rótulo.
- Cambiaron 4 planos (los 3 del primer TP de 7°1 y el peón del TP en par); los demás ya decían 1:1. Se subieron a Drive junto con los informes del TP de 7°1. El informe del peón del TP en par no se reemplazó, porque la alumna lo había editado a mano.

## 2026-12-04: planos en DWG y proyectos de WinUnisoft en Drive
- A pedido del alumno se subieron a la carpeta de Drive de cada alumno el plano de cada pieza en **DWG** y un .zip con los proyectos de WinUnisoft (.prj, .nc, .txt y .wmf, una carpeta por pieza). En DPM III van los 16 ejercicios.
- **DWG:** FreeCAD no escribe DWG sin un conversor externo. Se descargó **ODA File Converter** (AppImage, en `~/Aplicaciones/ODA`, con permiso del alumno). Nuevo `herramientas/plano_dwg.sh <carpeta del plano>`:
  1. `plano_dxf_fc.py` (FreeCADCmd) exporta la hoja a DXF con `TechDraw.writeDXFPage` y guarda los textos del rótulo;
  2. `rotulo_dxf.py` agrega el marco y el rótulo de la plantilla SVG, que FreeCAD no exporta (capa "Rotulo");
  3. ODA lo pasa a DWG de AutoCAD 2018. Necesita pantalla X: usa la oculta :99.
- **Errores en el camino:**
  - `TechDrawGui.exportPageAsDxf` no generaba nada en modo offscreen; `TechDraw.writeDXFPage` desde FreeCADCmd sí funciona.
  - FreeCAD escribe el DXF en UTF-8 pero el encabezado R14 declara página de códigos ANSI, y en el DWG la "Ø" salía "Ã˜". `rotulo_dxf.py` guarda el DXF en cp1252.
- **Control:** los 12 DWG se volvieron a pasar a DXF con ODA y se dibujaron: vistas, cotas, marco y rótulo completos, sin caracteres rotos.

## 2026-12-07: planos de las reinas rehechos
- El alumno avisó que los planos de la reina salieron mal. **Comparados con los anteriores**, las fallas eran:
  - en la reina del TP en par, 8 diámetros apilados arriba (los demás planos tienen hasta 5): en Ø6,5, Ø5 y Ø3,5 el número no entraba entre las flechas y se pisaba con las cotas vecinas;
  - en la cadena de largos, las cotas cortas de la punta (2,5, 4 y 5,5) tenían el número encima de las flechas;
  - en la reina del TP3, los textos R2,5 y R6 encimados y el Ø4 sin lugar.
- **Arreglos en `plano_freecad.py`:**
  - arriba van como máximo 6 diámetros (`MAX_ARRIBA`), los más cercanos a la punta; el resto abajo;
  - si el número no entra, va a la derecha, afuera de todas las líneas de referencia de la pila;
  - en la cadena, las cotas cortas llevan el número a la derecha de la punta;
  - abajo las cotas van cada 6 mm, como arriba;
  - los textos de radio quedan al menos 6 mm uno de otro.
- Se rehicieron los planos (PDF y DWG) de las tres reinas y se subieron a Drive. El programa de la reina del TP en par no cambió (mismo .nc que se simuló sin colisiones). Su informe se regeneró con el plano nuevo, respetando el curso que había corregido la alumna.
- Los informes de las otras dos reinas no se reemplazaron porque sus dueños los editaron a mano: el plano de adentro sigue siendo el anterior.
- Nuevo `herramientas/ver_dxf.py`: dibuja un DXF en PNG para revisar los DWG sin CAD.


## 2026-12-08: resumen del TP de 7°1 para otra persona
- A pedido del alumno, la carpeta de Drive del primer TP de 7°1 se compartió en modo lectura con otra persona, junto con un **resumen en PDF** (3 páginas): datos de partida, cómo está armado el programa, qué hace cada código (G00, G01, G02, G03, G90, G96, M3, M30, T, F, X/Z, R), el programa del peón por partes, por qué se eligió cada herramienta (T0101, T0303, T0909, T0505, con la página del catálogo) y qué cambia entre las tres piezas.
- El PDF quedó en `Informes/TP71 RESUMEN/` (local, no se sube). El script que lo generó (reportlab) estaba en la carpeta temporal y se perdió con un reinicio: si hace falta otro resumen, hay que rehacerlo.
- Antes de armarlo se revisaron los radios contra los programas reales (faltaba el R3,5 de la base de la torre).

## 2026-12-09: TP en pendrive y catálogo compartido
- Se copiaron a un pendrive los TP de tres alumnos (TP en par, TP3 y TP4), en la carpeta "TP CNC - Piezas de ajedrez", una carpeta por alumno con:
  - `Informes/`: Word y PDF exportados **desde Drive**, para llevar las correcciones que hicieron los alumnos a mano;
  - `Planos/`: PDF y DWG;
  - `WinUnisoft/<PIEZA>/`: .nc, .prj, .txt y .wmf.
- **Control:** los 9 PDF abren, los 9 Word están sanos y los planos y programas son idénticos a los locales (`cmp`).
- El catálogo Kennametal se compartió en modo lectura con una alumna. El conector de Drive no deja compartir archivos que no subió él ("OAuth scopes do not allow sharing"), así que se hizo desde el navegador de la app.

## 2026-12-09: un solo avance por comando en los programas
- El alumno marcó que en los programas el avance F se repetía dentro del mismo comando. Lo correcto, como en los TP originales, es un F por comando: `G90 ... F`, y después solo `X..`; el F se vuelve a escribir solo cuando cambia.
- **Qué pasaba:**
  - los G90 y G94 escribían el F a mano en cada bloque, aunque fuera el mismo;
  - cuando un valle se vaciaba hacia −Z y después hacia +Z, el segundo bloque repetía `G90` y `F`;
  - en el ranurado del TP en par, la T0505 alternaba F.1, F.12 y F.2 entre G01 seguidos (entrada, ranura y salida).
- **Arreglo en `generar_winunisoft.py`:** nueva pasada final `un_avance()`:
  - cada llamada de herramienta usa un solo avance para G01, G02 y G03: el menor que tenía. En la T0505 queda F0,1, el valor de A70 para el inserto de tamaño 3;
  - el F solo se escribe cuando cambia;
  - un G90 o G94 que sigue a otro del mismo ciclo no repite el código G.
  No cambia ninguna coordenada.
- **Programas existentes:** se corrigieron los 13 .nc con la misma función, sin regenerarlos, para no cambiar las trayectorias ya entregadas. Se comprobó que las trayectorias son idénticas y se simularon los 13 en WinUnisoft: sin colisiones ni errores. Ya no queda ningún F repetido.
- La reina del TP en par sale del generador igual al .nc corregido.
- **Entregas actualizadas con el avance corregido:**
  - los 13 informes Word locales: se reemplazó el programa línea por línea y la tabla de avances ("0,1 / 0,2");
  - los 13 informes en Drive se editaron en el mismo documento (mismo link), sin pisar los cambios de los alumnos. Se verificó que el programa de cada uno es idéntico a su .nc y conserva la fuente;
  - el PDF de resumen y los 4 zips se subieron de nuevo a Drive. Las versiones viejas quedaron renombradas como "(versión anterior)";
  - en el pendrive se reemplazaron los 9 .nc y los 9 informes (Word y PDF, exportados de Drive después de la edición). Se comprobó con `cmp` y buscando "0,12".

## 2026-12-09: plano de referencia en la hoja de proceso
- A pedido del alumno, la tabla de la hoja de proceso tiene una fila nueva entre "DISEÑO Y PROCESAMIENTO MECÁNICO" y "MATERIAL SAE 4140", con el plano acotado de la pieza.
- Se reusa la misma imagen de la carátula (recorte de la vista lateral del plano de FreeCAD), así cada informe muestra su propia pieza.
- **Tamaño:** 150 pt de alto (5,29 cm), centrado. Se probó achicarlo para que la hoja de proceso entrara en una página, pero a 75 pt la operación 5 igual se pasaba y las cotas no se leían. El alumno eligió 150 pt: las operaciones 4 y 5 pasan a la página siguiente.
- **Dónde se aplicó:**
  - los 12 informes en Drive, en el mismo documento. La fila nueva copia la combinación de 4 columnas; la imagen se toma del `contentUri` de la carátula del mismo documento, así no hay que subir nada aparte;
  - los 13 Word locales (`Informes/`), con un script que copia la fila de DPM y le pone la imagen `rIdImg1`;
  - `informe_tp.py`: los informes nuevos ya salen con la fila (`fila_plano`).
- **Control:** se exportaron los 12 PDF del Drive y en todos el plano corresponde a la pieza del TEMA. Los 13 Word tienen la fila con la imagen y abren sin errores.

## 2026-12-10: base común en el TP de rey, alfil y reina (segundo alumno)
- El alumno pidió que las tres piezas del segundo TP Completacarrera tengan la misma base, como en un croquis a mano.
- **Base común** (la del rey): disco Ø26 × 3,5, garganta R3 (6 mm, fondo Ø20) y disco Ø26 × 3,5.
  - Alfil: la ranura recta de 3,5 mm se cambió por la garganta R3. Largo 74 (antes 76,5).
  - Reina: la base Ø20 con anillo R3 se cambió por la base común, con empalme R8 desde el vástago Ø10. El vástago termina en Z-54, como el del alfil. Largo 75 (antes 78).
  - Rey: sin cambios.
- Se regeneraron con el generador actual (salida de pasada con G01 y un avance por comando) los programas, los planos (PDF y DWG), las capturas por operación y los informes de alfil y reina. WinUnisoft: sin colisiones; alfil 28:18, reina 22:48.
- **Drive:** los dos informes se editaron en el mismo documento (mismo link), sin pisar lo que cambió el alumno hoy (fecha de la carátula, títulos). Se cambiaron el programa, la hoja de proceso, el tiempo y las 10 imágenes que dependen de la pieza. Para las imágenes se subieron dos Docs temporales y se usó su `contentUri`. Los planos y el zip viejos quedaron como "(versión anterior)".
- **Pendrive:** se reemplazaron los planos, los programas y los informes exportados del Drive.
- Después se corrigieron en Drive los títulos y las carátulas de los dos informes, que habían quedado cruzados (el documento con el alfil se llamaba "REINA" y al revés). Se volvieron a copiar al pendrive. Se mandaron a la papelera los dos Docs temporales y los cinco archivos "(versión anterior)", con permiso del alumno.

## 2026-12-10: correcciones del profesor (G94, posicionamiento, redondeos, cotas y ejes)
- **G94 en el ranurado:** todos los G90 de la T0505 pasaron a G94, con plunges cada 2,5 mm. Se quita el mismo material (diferencia 0,000 mm). El G90 queda solo en el desbaste de la T0101.
- **Posicionamiento:** nueva pasada `posicionar_ciclos()` en `generar_winunisoft.py`:
  - `G00 X100 Z100` pasa a `G00 Z100`;
  - cada bloque G90 o G94 tiene antes y después un `G00 X.. Z..` al punto de inicio del ciclo. Si ya había un G00 al lado, se completa la coordenada que faltaba.
  Se aplicó a los 13 .nc sin regenerarlos, para no cambiar las trayectorias. Solo el rey del TP3 se regeneró, porque cambió el perfil.
- **Redondeos (solo el rey del TP3):** R1 en las aristas vivas exteriores y bola R2,5 en la punta. En el JSON, los arcos chicos llevan `"empalme": true`. El plano acota la arista viva (intersección virtual), no pone cota R a los empalmes y el rótulo dice "Redondeos R1".
- **Cotas:** texto de 2,5 mm (`ALTO_COTA`), paso de cadena de 5 mm (`DIM_PASO`). Cada texto de cadena va centrado en el hueco más ancho entre las líneas de referencia anteriores, como en los planos originales.
- **Ejes:** en el DXF y el DWG los ejes de las tres vistas usan el tipo de línea CENTER (trazo y punto), en `rotulo_dxf.py`.
- **FreeCAD en segundo plano:** `plano.sh` corre FreeCAD con xcb en el display virtual `:99` (Xvfb), así no aparece en la pantalla. El modo `offscreen` se cuelga en FreeCAD 1.1.4. La carpeta de salida tiene que estar dentro del home, porque el flatpak no ve `/tmp`.
- **Trayectorias:** `simular_nc.py --dibujo` solo escribe SVG, así que los PNG estaban viejos. Se volvieron a dibujar los 13 con `dibujar_png` del generador.
- **Tiempos nuevos (WinUnisoft, sin colisiones):**
  - TP en par: peón 8:16, alfil 8:59, reina 13:03, torre 7:33;
  - TP3: alfil 17:27, reina 17:41, rey 19:28;
  - TP4: alfil 18:30, reina 17:00, rey 14:24;
  - TP7.1: alfil 2:59, peón 2:42, torre 2:16.
- **Entregas:**
  - 13 planos (PDF y DWG) y 13 informes Word locales regenerados;
  - 12 informes de Drive editados en el mismo documento (mismo link): programa, hoja de proceso, tiempo, nota del avance de la T0505 e imágenes que dependen del programa o del plano. El TP3 y la reina y el rey del TP4 necesitaban una tercera columna para el programa; se agregó en la tabla. Se verificó que el programa de cada Doc es idéntico a su .nc;
  - 4 zips nuevos en Drive; los viejos quedaron como "(versión anterior)";
  - pendrive: 9 .nc, 9 planos y 9 informes (Word y PDF exportados de Drive), verificados con `cmp`.

## 2026-12-10: TP2 vuelve al ranurado con G90
- **Pedido:** el TP2 (el del peón, el alfil, la reina y la torre en par) no tiene que llevar G94. Se volvió al G90 de la T0505 en los 4 programas.
- **Cómo:** se tomaron los .nc de antes del cambio a G94 y se les aplicó solo `posicionar_ciclos()`. Así siguen los otros cambios del profesor (`G00 Z100` y un `G00 X.. Z..` antes y después de cada ciclo). Contra la versión con G94, solo cambian los bloques de ranurado y el F que se vuelve a escribir después del G90 F.2.
- **Generador:** nuevo campo opcional `"ranurado": "g90"` en la pieza (documentado en `Piezas/FORMATO.md`); las 4 piezas del TP2 lo tienen. Ojo: el generador actual no reproduce línea por línea los .nc commiteados (algunas salidas `G01 X.. / G00 X33` las une en un `G01 X33`), por eso los programas no se regeneraron.
- **Trayectorias:** redibujadas con `dibujar_png` para los 4 programas.
- **Drive:** los 3 informes del TP2 se editaron en el mismo documento: programa, CICLO G90-G01, avance 0,1 / 0,2 de la T0505 (hoja de proceso, características y nota) e imagen de la trayectoria. Se verificó que el programa de cada Doc es idéntico a su .nc. Zip nuevo de WinUnisoft; el anterior quedó como "(versión anterior)".
- **Pendiente:** el tiempo de mecanizado de los 3 informes sigue con el valor de la versión con G94 (peón 8:16, alfil 8:59, reina 13:03). Para simular en WinUnisoft en la pantalla oculta falta instalar Xvfb en esta compu. Los informes Word locales del TP2 tampoco se regeneraron.

## 2026-12-11: rediseño del peón y del alfil del TP2, ejes como línea de ejes
- **Pedido:** base del peón con un radio justo después (mismo Ø26 que el resto del juego) y un alfil más abstracto con radios y diagonales. Revisar los ejes de simetría de los planos.
- **Peón:** la base ya era Ø26; se veía más grande porque el plano del peón se dibuja a mayor escala (el rótulo dice siempre 1:1). Se cambió el tramo diagonal de la base por un radio cóncavo R10 (G02) que sale de Ø8,5 y llega a la base Ø26. Largo 36 sin cambios.
- **Alfil:** mitra en punta, bola R4 (G03), cuello Ø10, collar con diagonales a Ø17 y radio cóncavo R12 (G02) hasta la base Ø26. Largo 47 → 45. Ahora necesita la T0404 (paredes que bajan hacia la base): 5 operaciones en vez de 4.
- **Programas:** regenerados con el generador (ranurado G90). Sobrante máximo 0,10 mm, exceso 0,07 mm, `simular_nc.py` sin errores.
- **Ejes (error encontrado):** con FreeCAD 26.3 (esta compu) el `'style'` de las líneas cosméticas no se aplica y los ejes del PDF salían continuos. Ahora `linea_eje()` también pasa `'lineNumber': 4` (lista de líneas de FreeCAD) y el PDF sale con trazo largo y trazo corto. Los planos viejos tenían trazos iguales (`[30 7.5]`), que no es la línea de ejes. En el DXF/DWG los 4 ejes de cada plano siguen con tipo CENTER. Se rehicieron los 4 planos del TP2; los del TP3, TP4 y TP7.1 todavía tienen trazos iguales.
- **FreeCAD 26.3 la primera vez** muestra un diálogo para migrar la configuración y frena `plano.sh` en la pantalla oculta: se eligió "Copiar configuración". Wine actualizado pide instalar Mono al abrir WinUnisoft: se cancela, no hace falta.
- **WinUnisoft en esta compu:** los scripts usan `~`, que ahora es otro usuario. Se corren con `HOME=/home/chagus` (prefijo de Wine y carpeta de proyectos).
- **Tiempos (WinUnisoft, ranurado G90, sin colisiones):** peón 13:22, alfil 15:04, reina 19:31. Capturas por operación nuevas para peón y alfil.
- **Drive:** informes de peón y alfil editados en el mismo documento: hoja de proceso, programa, características, tiempo e imágenes (carátula, operaciones, trayectoria, simulación, plano). En el alfil se agregó la fila de la operación 4 (T0404), la fila "Velocidad T0404", la sección de la herramienta T0404 y el nombre de la rómbica ultrafina (T0303, T0404). La reina solo cambió el tiempo. Planos nuevos (PDF y DWG) del peón, alfil y reina, y zip nuevo; los anteriores quedaron como "(versión anterior)". Programas de los Docs verificados contra los .nc en el PDF exportado.
- **Informes Word locales:** peón y alfil regenerados.

## 2026-12-11: ranurado de la T0505 solo con bajadas verticales
- **Pedido:** al ranurar, la T0505 solo come en vertical (en X), nunca en Z. Cada bajada usa hasta el 80 % del largo útil de la herramienta sin bajar de más, con la menor cantidad de pasadas.
- **Generador (`generar_par`):** se sacaron los G90 de la T0505, que torneaban los valles hacia −Z y +Z. Ahora cada valle y cada ranura recta se hace con bajadas:
  - largo útil: 17 mm (A4SM ..K0317), o sea 13,6 mm de radio por bajada; si hace falta más, se divide en varias;
  - separación máxima de 2,9 mm (ancho 3,05 menos 0,15 de solape), repartida pareja, con una bajada en el punto más hondo;
  - cada bajada llega a la profundidad del perfil bajo la cuchilla más el sobremetal del acabado.
  - Con `"ranurado": "g90"` (TP2) las bajadas son `G01`; sin ese campo son `G94` con la misma Z de partida.
- **Error encontrado:** en las paredes inclinadas las bajadas dejan escalones. En la torre la T0404 llegaba a 2,54 mm, más de lo que admite la FP (2,5). Un primer arreglo agregaba bajadas cada 0,1 mm, y se descartó. Quedó así: se agrega una bajada solo si el escalón supera 2,2 mm, a 1 mm o más de las otras. Resultado: el acabado corta como máximo 2,08 mm y el sobrante y el exceso son iguales a los de antes.
- **TP2 regenerado** (peón, alfil, reina, torre).
  - WinUnisoft, sin colisiones: peón 7:54 (antes 13:22), alfil 9:30 (15:04), reina 10:03 (19:31).
  - Desaparecieron los avisos de "G00 baja X con Z<0".
- **Pendiente:**
  - informes Word, Docs de Drive, zip y pendrive del TP2 todavía tienen la versión con G90;
  - TP3/TP4 (con G94) y TP7.1 (otra estrategia) no se regeneraron.

## 2026-12-11: corrección del ranurado y planos según IRAM 4502
- **Corrección del pedido:** las bajadas verticales de la T0505 son solo para el TP3 y el TP4. El TP2 vuelve al ranurado con G90, igual a la versión ya entregada.
  - El generador elige con el campo `ranurado`: con `g90` usa el código anterior sin cambios; sin el campo hace las bajadas con G94.
  - Los .nc del TP2 se regeneraron y son idénticos a los de la versión entregada.
- **TP3 y TP4 con bajadas verticales:**
  - el refinado agrega una bajada solo si el escalón para el acabado supera 1,8 mm, a 0,4 mm o más de las otras y si reduce el escalón en 0,4 mm o más;
  - los bordes del valle se estiran hasta donde el escalón baja de 0,8 mm, y se redondean hacia afuera;
  - acabado máximo medido: 2,25 mm (T0303, rey TP3); queda una franja de 0,25 mm de ancho a 2,65 mm en la cara del collar del rey, aceptada.
- **Error encontrado: G94 con F0,12 muy lento en WinUnisoft.** Con F0,12 los tiempos se duplicaban (27 a 41 min). Con pruebas aisladas, 5 G94 tardaban 1:39 y 5 G01 0:14. Con F0,1 (también la regla de un avance por herramienta) los tiempos quedaron así, sin colisiones:

  | Pieza | Antes (G90) | Ahora |
  |---|---|---|
  | TP3 alfil | 17:27 | 13:41 |
  | TP3 reina | 17:41 | 10:34 |
  | TP3 rey | 19:28 | 12:01 |
  | TP4 alfil | 18:30 | 13:48 |
  | TP4 reina | 17:00 | 13:29 |
  | TP4 rey | 14:24 | 11:14 |

- **Error encontrado en `fusionar`:** dos mitades de un semicírculo se unían en un solo arco con cuerda 2R, que no cierra. Ahora no se unen si la cuerda llega a 2R.
- **Planos según IRAM 4502** (referencia en `vaultIRAM`):
  - FreeCAD 26 usaba el estándar de líneas ASME y el eje salía 6/3/3/3. Se pasó al estándar ISO 128-20: eje 04.1 de raya larga y punto (6 / 0,75 / punto / 0,75 mm);
  - grupo de líneas 0,5: contornos 0,5, cotas y ejes 0,25 (antes contornos 0,7);
  - rótulo: recuadro y contorno 0,7, líneas internas 0,35;
  - DXF/DWG: tipo de línea `IRAM_04_1` en los ejes y espesores con el código 370;
  - se regeneraron los 13 planos (TP2, TP3, TP4 y TP7.1).
- **Entregado:** informes Word, Docs de Drive, zips y planos en Drive, y mails a los tres alumnos.
- **Pendiente:** la estrategia genérica del TP7.1 no tiene todavía la regla de bajadas verticales; el pendrive no está actualizado.

## 2026-12-11: TP2, peón y alfil con la base de la reina
- **Pedido:** las tres piezas del TP2 llevan la misma base que la reina.
- **Base de la reina** (desde el cuello hacia el plato): Ø16,5 → escalón a Ø19 de 1,5 mm → cono hasta Ø26 en 4 mm → ranura en V hasta Ø23 (1,5 + 1,5 mm) → Ø26 de 2,5 mm. Largo de la base: 11 mm.
- **Peón y alfil:** se conservó la parte de arriba hasta el cuello. El arco que bajaba hasta Ø26 se cambió por un cuarto de círculo G02 desde el cuello hasta Ø16,5 (peón R4, alfil R3,25), y desde ahí sigue la base de la reina.
  - Largos: peón 36 → 36,5 mm; alfil 45 → 43,25 mm.
- **Resultado en WinUnisoft, sin colisiones:** peón 13:22 → 15:09, alfil 15:04 → 16:13. Tardan más porque la base tiene más detalle que el arco anterior.
- **Planos:** regenerados con IRAM 4502. `plano_dwg.sh` necesita `HOME=/home/chagus` para encontrar el ODA File Converter; sin eso deja el DWG viejo sin avisar.
- **Entregado:** informes Word, Docs de Drive (proceso, programa, tiempo, imágenes y largo de la pieza), zip y planos en Drive.
- **Error encontrado:** el script que actualiza los Docs no toca la fila "Largo de la pieza"; se corrigió a mano.

## 2026-12-11: ejes alineados en las tres vistas del plano
- **Pedido:** los ejes de simetría tienen que coincidir en las tres vistas. El eje vertical de la vista parada sigue en la frontal, y el eje horizontal de la frontal sigue en la recostada.
- **Error encontrado:** la vista 1 (parada) y la 2 (frontal) ya compartían la X, pero la 2 se bajaba si las cotas de abajo de la vista 1 no dejaban lugar, y quedaba a otra altura que la 3 (recostada). Pasaba en el peón y la reina del TP2 y en el rey del TP3 (hasta 16 mm de diferencia).
- **Generador (`distribuir` en `plano_freecad.py`):** la vista 2 y la 3 van siempre a la misma altura.
  - Primero prueba con la cadena de largos debajo de la vista 3.
  - Si no entra, pone la cadena arriba de la vista 3 (lado libre de la hoja), para no achicar la escala. Así quedaron la reina del TP2 y el rey del TP3, a 1:1.
- **Control:** un script lee los ejes (tipo `IRAM_04_1`) del DXF y compara las coordenadas. Los 13 planos dan una sola X vertical y una sola Y horizontal.
- **Error encontrado: ventanas en la pantalla del usuario.** El shell trae `DISPLAY=:0` y `plano_dwg.sh` usaba `${DISPLAY:-:99}`, así que el ODA File Converter se abría en la pantalla real. Ahora usa `PLANO_DISPLAY` (por defecto `:99`). Además, `plano.sh` falla sin avisar si se corre con `HOME=/home/chagus`.
- **Entregado:** informes y Docs del peón y la reina (TP2) y del rey (TP3), planos en Drive y mails a los tres alumnos. Los otros 6 planos ya cumplían la regla y no cambiaron.

## 2026-12-11: TP3, alfil y rey con la base de la reina
- **Pedido:** las piezas del TP3 tienen que tener la misma base que la reina del mismo TP.
- **Base de la reina:** cono que abre desde el cuello hasta Ø26, 6 mm a Ø26, ranura R2,5 y 6,5 mm a Ø26 hasta el final.
- **Cómo se aplicó:** se dejó la parte de arriba de cada pieza hasta el cuello y se reemplazó el resto por esa base. El cono mantiene la misma pendiente que en la reina (radio que crece 0,5 mm por cada mm de largo), así que su largo depende del Ø del cuello.
  - Alfil (cuello Ø14): largo 83 mm (antes 73 mm). Tiempo 13:20 (antes 13:41).
  - Rey (cuello Ø13): largo 84 mm (antes 88 mm). Tiempo 11:12 (antes 12:01).
- **Control:** el generador dio 0 errores y 0 avisos. En WinUnisoft no hubo colisiones. Los planos quedaron a escala 1:1 con los ejes alineados en las tres vistas. Se volvieron a capturar los esquemas de proceso.
- **Entregado:** informes y Docs actualizados (tabla de operaciones, programa, imágenes, tiempo y largo), planos y proyecto de WinUnisoft en Drive y mail al alumno.

## 2026-12-11: menos bajadas de la T0505 (TP3 y TP4)
- **Pedido:** aprovechar mejor las herramientas para hacer menos movimientos, sobre todo las bajadas de la T0505 (cúpula y anillo del alfil, base, ranura R2,5).
- **Error encontrado en el contorno de la T0101:** el cálculo se repetía con todos los obstáculos juntos, y en cada vuelta recortaba un poco más el comienzo de los tramos hasta descartarlos enteros. Por eso la T0101 nunca cortaba la cúpula del alfil y la dejaba para la T0505. Ahora cada tramo busca el primer punto desde el que puede seguir hasta el final, también justo después de cada escalón del G90.
- **Bajadas de la T0505 (modo G94):** antes se repartían a lo largo de cada valle y después se agregaban bajadas de a una cada 0,4 mm donde quedaba un escalón. Ahora:
  - cada bajada posible (cada 0,1 mm) arregla las celdas de su ancho que deja con 1,7 mm o menos para el acabado;
  - se elige la menor cantidad de bajadas con programación dinámica, y a igual cantidad, las más parejas;
  - después se separan lo más posible sin perder lo que arreglan, y se cierran las rendijas de menos de 0,3 mm.
  - Ejemplo: la ranura R2,5 de la base pasó de 4 bajadas a 2.
- **Error de criterio que se corrigió:** se probó dejar hasta 4 mm en las paredes inclinadas para que la T0303/T0404 lo sacara con una pasada previa. Había menos bajadas, pero en WinUnisoft tardaba más: cada pasada de la T0303 sobre el perfil cuesta cerca de 2 minutos (reina del TP3: T0505 2:43 → 1:56, pero T0303 2:16 → 4:14). Por eso el límite es 1,7 mm: con el semiacabado da 2,0 mm, una sola pasada de la FP.
- **TP2 sin cambios:** con las cajas G90, el contorno nuevo de la T0101 sumaba tiempo (alfil 16:13 → 17:22), porque las cajas pasan igual por esas paredes. En modo G90 el generador hace lo mismo que antes, y los tres programas salen idénticos a los entregados.
- **Resultado en WinUnisoft, sin colisiones:**

  | Pieza | Líneas T0505 antes | Ahora | Tiempo antes | Ahora |
  |---|---|---|---|---|
  | TP3 alfil | 110 | 74 | 13:20 | 11:11 |
  | TP3 reina | 95 | 77 | 10:34 | 9:55 |
  | TP3 rey | 95 | 86 | 11:12 | 10:01 |
  | TP4 alfil | 131 | 89 | 13:48 | 11:37 |
  | TP4 reina | 116 | 80 | 13:29 | 12:08 |
  | TP4 rey | 101 | 77 | 11:14 | 9:24 |

- **Control:** el generador da 0 errores y 0 avisos en las 6 piezas; la terminación nunca pasa 1,9 mm de profundidad.
- **Entregado:** informes Word regenerados; Docs de Drive editados en el mismo documento (tabla de operaciones, programa, imágenes de operaciones, trayectoria y simulación, tiempo). El programa de cada Doc se verificó contra su .nc. Zips nuevos de WinUnisoft del TP3 y del TP4; los anteriores quedaron como "(versión anterior)". Los planos no cambian. Mails a los dos alumnos con el zip de WinUnisoft y planos y los informes en Word y PDF.

## 2026-12-12: TP3, misma base en las tres piezas con chaflán
- **Pedido:** las tres piezas del TP3 tienen que tener exactamente la misma base, con algún radio o diagonal más.
- **Diferencia que había:** el alfil tenía el cuello Ø14 y la reina y el rey Ø13, así que el cono del alfil salía 1 mm más corto.
- **Base común** (desde el cuello hacia el plato): cuello Ø13 → cono hasta Ø26 en 13 mm → 6 mm a Ø26 → ranura R2,5 → 5 mm a Ø26 → chaflán nuevo de 1,5 × 45° (Ø26 a Ø23). Largo de la base: 30,5 mm.
- **Alfil:** el arco debajo del anillo pasó de R3 (a Ø14) a R3,5 (a Ø13). Largo 83 → 84 mm. Reina (77,5 mm) y rey (84 mm) no cambian de largo.
- **Resultado en WinUnisoft, sin colisiones:** alfil 11:11 → 11:44, reina 9:55 → 10:18, rey 10:01 → 10:24. El chaflán agrega una pasada de semiacabado corta de la T0303 sobre la ranura y el chaflán.
- **Control:** el generador da 0 errores y 0 avisos; los avisos de posible choque del porta son los mismos que antes (modelo aproximado). El programa de cada Doc se verificó contra su .nc.
- **Error encontrado:** `sim_lote.py` abrió los proyectos pero la simulación no arrancó (tiempo 0:00); hubo que pulsar Marcha otra vez después de abrir.
- **Entregado:** informes Word, Docs de Drive editados en el mismo documento, zip de WinUnisoft y planos nuevos en Drive (los anteriores quedaron como "versión anterior") y mail al alumno.

## 2026-12-13: TP3, la ranura de la base pasa a ser una panza hacia afuera
- **Pedido:** en la base de las tres piezas, en vez del radio hacia adentro (un hueco), hacer el radio hacia afuera, como una panza.
- **Cambio:** el arco de la base pasó de R2,5 G02 (cóncavo, ranura) a R3 G03 (convexo) entre los mismos puntos a Ø26. El diámetro máximo queda en 28,7 mm (flecha 1,34 mm), dentro de la barra de Ø30. El resto de la base común no cambia.
- **Desbaste:** como la pieza ahora llega a Ø28,7, la primera pasada G90 baja a X29,9 en todo el largo y las siguientes siguen como antes.
- **Resultado en WinUnisoft, sin colisiones:** alfil 11:44 → 12:05, reina 10:18 → 10:52, rey 10:24 → 10:55.
- **Control:** el generador da 0 errores y 0 avisos; el plano acota R3 a escala 1:1; el programa de cada Doc se verificó contra su .nc (23 imágenes por Doc).
- **Entregado:** informes Word, Docs de Drive editados en el mismo documento, zip de WinUnisoft y planos nuevos en Drive (los anteriores quedaron como "versión anterior").

## 2026-12-13: esquinas convexas en punta, sin arco de compensación (TP2, TP3 y TP4)
- **Pedido:** sacar los arcos chicos (R0,7 en semiterminación, R0,4 en terminación) que el generador agregaba alrededor de las esquinas vivas convexas. No se dieron en clase, así que el programa no debe usarlos.
- **Cambio en `generar_winunisoft.py`:** en `compensar()`, cada esquina convexa ahora se arma prolongando las dos tangentes hasta que se cruzan (método convencional, todo con G01). El arco solo queda para esquinas muy agudas, donde el cruce queda a más de 4 veces el desplazamiento; en estas 9 piezas no aparece ninguno.
- **Sin cambios:** la geometría de las piezas y los planos. Los radios propios de cada pieza siguen en el programa con el desplazamiento de la punta (por ejemplo R4 → R4,4 en semiterminación).
- **Control:** el sobrante y el exceso quedan iguales en TP2 y TP3, y mejoran en TP4 (exceso del alfil 0,20 → 0,05 mm).
- **Resultado en WinUnisoft, 0 colisiones:**
  - TP2: peón 15:09 → 15:15, alfil 16:13 → 16:16, reina 19:31 → 19:34.
  - TP3: alfil 12:05 → 12:07, reina 10:52 → 10:53, rey 10:55 → 10:56.
  - TP4: alfil 11:37 → 11:45, reina 12:08 → 12:11, rey 9:24 → 9:27.
- **Entregado:** informes Word y Docs de Drive (programa, trayectoria y tiempo, verificados contra cada .nc). Zip de WinUnisoft nuevo en Drive; el anterior quedó como "versión anterior".

## 2026-12-14: radios del plano sin compensación del radio de punta (TP2, TP3 y TP4)
- **Pedido:** programar los radios tal como están en el plano, con la punta teórica sobre el contorno y sin compensación del radio de la plaquita, porque no se dio en clase. Se hizo aunque deja un error de forma de unos 0,2 mm en las paredes inclinadas y los radios (propio del método).
- **Cambios en `generar_winunisoft.py`** (`COMPENSAR_PUNTA = False`):
  - los radios salen iguales al plano (R4, R4,5, R3,25, R17, etc.) y las coordenadas se redondean a 0,05 mm para que valores como Z-32,25 o R3,25 queden exactos;
  - la T0101 no sigue las bajadas de más de 50° y deja sobrante extra en ellas;
  - las pasadas de la T0303 se solapan como máximo 0,8 mm con los tramos vecinos (con más solape había mordidas de hasta 2,7 mm);
  - lo que la T0303 no alcanza antes de la T0404 se termina con una segunda pasada de la T0303 después de la T0404, por eso hay una operación más (6 en total; el rey del TP4 sigue con 5);
  - las salidas hacen un G01 corto y después G00, con margen de ±8 mm en Z y +4 mm en Ø (con menos margen hubo una colisión en la reina del TP2).
- **`esquemas_wus.py`:** el clic de "Cambio Hta." estaba en la casilla de "Colisión" (y 1044 → 1057). Se volvieron a capturar los esquemas de todas las operaciones.
- **Control:** exceso radial ≤ 0,05 mm en las 9 piezas; ningún ciclo G90/G94 sin el G00 X Z antes y después; 0 colisiones en WinUnisoft.
- **Tiempos en WinUnisoft:**
  - TP2: peón 15:15 → 15:41, alfil 16:16 → 18:49, reina 19:34 → 24:44.
  - TP3: alfil 12:07 → 12:51, reina 10:53 → 12:33, rey 10:56 → 11:46.
  - TP4: alfil 11:45 → 11:59, reina 12:11 → 11:49, rey 9:27 → 9:02.
- **Error de proceso:** un reinicio de la PC borró los scripts temporales a mitad de la carga en Drive. El rey del TP4 y la verificación se rehicieron con scripts nuevos.
- **Entregado:** informes Word regenerados; los 9 Docs de Drive editados en el mismo documento (fila nueva de la operación 5, programa, imágenes de operaciones, trayectoria y simulación, tiempo), con programa, tabla y tiempo verificados contra cada Word y cada .nc. Zips nuevos de WinUnisoft en Drive; los anteriores y los Docs temporales de imágenes se mandaron a la papelera. Mails a los tres alumnos.

## 2026-12-14: radios lisos y bajadas separadas (TP2, TP3 y TP4)
- **Pedido:** había muchas bajadas casi en el mismo lugar, y una parte del radio no salía lisa. Se podía volver a la compensación de la punta que hacía el generador (sin G41/G42).
- **Causa del radio no liso:** sin compensación, la plaquita real (r 0,4) corre el corte 0,4 mm en Z. En las ranuras semicirculares del TP4 (R3), la T0303 y la T0404 terminan cada una media ranura, y en el fondo quedaba una franja plana de casi 1 mm. En WinUnisoft se veían como rayas en la ranura.
- **Cambios en `generar_winunisoft.py`:**
  - `COMPENSAR_PUNTA = True`: la punta vuelve a ir corrida el radio de la plaquita (por ejemplo, R3 de una ranura → R2,6). Las esquinas vivas siguen en punta con G01, sin arcos chicos. Ya no hace falta la segunda pasada de la T0303: quedan 5 operaciones.
  - T0505: las bajadas a menos de 1,5 mm entre sí (`PASO_MIN_T5`) se vuelven a elegir. Quedan las menos posibles, separadas al menos 1,5 mm, y el acabado recibe como máximo 2,5 mm de radio (`RESTO_LIM_T5`, el máximo de la plaquita FP). Ejemplo: en el R7 del alfil del TP4, Z-58,8 / -59,6 / -60,4 / -60,9 pasan a Z-59,1 / -60,6 / -62,1.
- **Resultado:** el TP2, la reina y el rey del TP3 vuelven a tener el mismo programa que el 2026-12-13. Cambian el alfil del TP3 y las tres piezas del TP4. Exceso radial ≤ 0,07 mm. 0 colisiones en WinUnisoft.
- **Tiempos en WinUnisoft:**
  - TP2: peón 15:41 → 15:15, alfil 18:49 → 16:16, reina 24:44 → 19:34.
  - TP3: alfil 12:51 → 12:31, reina 12:33 → 10:53, rey 11:46 → 10:56.
  - TP4: alfil 11:59 → 12:47, reina 11:49 → 12:06, rey 9:02 → 9:22.
- **Pendiente:** informes Word, Docs de Drive, zips y mails todavía tienen la versión sin compensación.

## 2026-12-14: avance y ranurado como en la carpeta del curso (TP3 y TP4)

Se revisaron los programas de la carpeta digital del curso (G90, G94 y ranurado con la T0505) y se copió su forma de programar.

- **Avance (F):** va una sola vez por herramienta, en el primer bloque de avance (sea G01, G90 o G94). No se repite al cambiar de G94 a G01; se vuelve a escribir solo con otra herramienta o con otro valor de avance.
- **Ranurado T0505:** las bajadas seguidas van en un solo G94: la primera línea con `G94 X.. Z.. F.1` y las demás solo con la coordenada que cambia (`Z-38.6`, o `X13.6 Z-56.5`). Hay un G00 con X y Z antes y después de cada tanda, no entre bajadas.
- Cada línea del G94 vuelve en Z hasta la Z de partida. Por eso una bajada entra en la tanda solo si ese retorno no corta debajo del perfil (deja el sobremetal del acabado) y no come de costado más de 1 mm de radio (`LAT_MAX_T5`). Si no, se abre otra tanda.
- El G00 de aproximación de cada tanda baja hasta 1 mm por encima del material en una zona 0,5 mm más ancha que la tanda. Sin ese margen, el TP3 alfil daba una colisión en WinUnisoft.
- TP2 no cambia: su ranurado es con G90 y ya tenía el avance una vez por herramienta.

**Verificación:** las 9 piezas sin errores en el autocontrol y sin colisiones en WinUnisoft. Las medidas siguen iguales contra el plano (sobrante máximo 0,29 mm en esquinas internas por el radio de punta).

**Tiempos de WinUnisoft:** suben mucho, porque cada línea del G94 vuelve en Z con avance F0,1 y porque WinUnisoft alarga los ciclos G94 con F.

| Pieza | Antes | Ahora |
|---|---|---|
| TP3 alfil | 12:31 | 1:01:13 |
| TP3 reina | 10:53 | 54:05 |
| TP3 rey | 10:56 | 57:33 |
| TP4 alfil | 12:47 | 56:15 |
| TP4 reina | 12:06 | 50:49 |
| TP4 rey | 9:22 | 42:22 |

## 2026-12-15: anillos del alfil del TP4, filo secundario y capturas de la hoja de proceso
- **Pedido (audio de las alumnas):** en el alfil del TP4 los dos anillos tienen 1,5 mm en el plano, pero en la simulación uno sale visiblemente más corto. En los informes, las capturas de la hoja de proceso salían cortadas.
- **Causa de los anillos:** el modelo del generador miraba solo la punta de la plaquita, no el filo secundario.
  - T0101 (CNMG, filo secundario a 5° de Z): al final del contorno baja en X (`G01 Z-19.9` y `G01 X22.4`) y el filo secundario come la cara del anillo de arriba (Ø24, Z-16,5 a -18): 0,71 mm.
  - T0404 (VNMG, filo a 52° hacia -Z): al prolongar el acabado dentro del tramo de la T0303, el filo achaflana el canto del anillo de enfrente (Ø24, Z-23 a -24,5): 0,76 mm.
  - El mismo efecto de la T0404 comía 1,02 mm del anillo de la base de las tres piezas del TP4, después de la ranura R3, y 0,71 mm del anillo Ø18 de la reina.
- **Cambios en `generar_winunisoft.py`** (`ANG_FILO = {1: 5, 3: 52, 4: 52}`):
  - `filo1_libre`: al final del contorno de la T0101 se recortan o se sacan los tramos que bajan en X si el filo secundario toca el perfil terminado (12 mm hacia +Z).
  - `filo4_libre`: la prolongación de la T0404 dentro del tramo de la T0303 se acorta de a 0,05 mm hasta que el filo (desde el radio de punta, 12 mm hacia -Z) queda libre. Si queda un rincón sin terminar, sale un aviso.
- **Resultado:** el TP2 y el TP3 no cambian (mismo .nc). En las tres piezas del TP4, con el simulador de material con filos secundarios, los anillos quedan dentro de 0,21 mm. Antes tenían entre 0,7 y 1 mm de menos. Quedan rincones internos con sobrante de hasta 0,8 mm, sin acabar, en el fondo de las ranuras.
- **Tiempos en WinUnisoft, 0 colisiones:** TP4 alfil 56:15 → 56:20, reina 50:49 → 50:31, rey 42:22 → 42:18.
- **Capturas:** `esquemas_wus.py` guarda la vista entera. El recorte fijo de `informe_tp.py` dejaba la punta pegada al borde. Nueva herramienta `encuadrar_esquemas.py`, que usa `informe_tp.py`: un marco por pieza, sacado de la última captura (desde el tronzado hasta la punta, más 10 mm de barra y un margen), igual para todas las operaciones y en la proporción del cuadro del informe.
- **Rey del TP4:** la parte de arriba (disco Ø7, cuello Ø4, disco Ø8) coincide con el plano en la simulación. Queda por confirmar qué marcó el profe ("no queda a semejanza del plano").
- **Hoja de estudio:** nueva herramienta `hoja_defensa.py`. Arma un PDF para estudiar y defender las piezas del TP2: conceptos y defensa, programa del peón por partes y preguntas probables.
- **Entregado:** 9 informes Word regenerados; los 9 Docs editados en el mismo documento (capturas, y en el TP4 también el programa, la tabla de operaciones y el tiempo, verificados contra el Word); zip nuevo de WinUnisoft del TP4 en Drive (el anterior quedó como "versión anterior"); los Docs temporales de imágenes van a la papelera; mails a los tres alumnos.

## 2026-12-15 (2): rincones del fondo de ranura con la T0303
- **Pedido:** en el alfil del TP4 el anillo seguía viéndose "mordido". Era el rincón que había quedado sin acabar en el fondo de la ranura entre los dos anillos (unos 0,7 mm de sobrante): la T0303 no entra con el porta y la T0404 no lo puede terminar sin que su filo secundario toque la pared de enfrente.
- **Cambio en `generar_winunisoft.py`:** cuando la T0404 se frena antes de cubrir el tramo, ese pedazo (`rinc`) lo termina la T0303 en una pasada nueva, después de la T0404, cuando ya no queda material del otro lado. Si el porta tampoco entra, sigue saliendo el aviso.
- **`informe_tp.py`:** la segunda T0303 se llama "TERMINACIÓN: RINCONES DEL FONDO DE LAS RANURAS".
- **Resultado:** el TP2 y el TP3 no cambian. Las tres piezas del TP4 tienen 6 operaciones (la 5 es la nueva) y ya no salen avisos de rincones. Con el simulador de material, los anillos quedan dentro de 0,21 mm y los rincones terminados.
- **Tiempos en WinUnisoft, 0 colisiones:** alfil 56:20 → 59:02, reina 50:31 → 53:48, rey 42:18 → 43:43.
- **Entregado:** informes del TP4 regenerados; Docs editados en el mismo documento (fila nueva en la tabla de operaciones, una columna más en el programa de la reina y del rey, capturas y tiempo, verificados contra el Word); zip nuevo en Drive (el anterior quedó como "versión anterior 2"); mail a la alumna del TP4.

## 2026-12-15 (3): punta del rey del TP4 y recorrido completo en las capturas
- **Pedido (correcciones del profe):** en el rey del TP4 quedaba un poco de material en la punta, donde el inserto no llegaba a cortar. En el TP3 y el TP4, el recorrido rojo de las herramientas se veía cortado en las capturas de la hoja de proceso.
- **Punta del rey (`generar_winunisoft.py`):** en el cuello de abajo de la punta, la primera bajada de la T0505 quedaba en Z-5.6. La grilla redondea a 0,1 mm y la cuchilla mide 3,05 mm, así que quedaba una pestaña de 0,05 mm contra la cara de arriba que ninguna plaquita de acabado alcanza en una ranura angosta. La última bajada ahora queda al ras de la pared de arriba (`za - ancho`), y la primera bajada pasa a Z-5.5. Solo cambia el rey del TP4 (4 líneas). WinUnisoft: 43:43 y 0 colisiones, igual que antes.
- **Capturas (`esquemas_wus.py`):** antes de simular se hace clic en la vista y se aplica Zoom(-), porque WinUnisoft pega la punta al borde derecho y el recorrido se cortaba.
- **Encuadre (`encuadrar_esquemas.py`):** la columna de la barra se detecta (antes era fija). El marco incluye el recorrido rojo hasta 15 mm a la derecha de la punta y se apoya abajo, así deja el alto libre para las líneas rojas. El tronzado ahora tiene que ser un hueco de 3 columnas o más: en la reina, el fondo de una ranura en V dejaba una sola columna sin gris y el marco salía chico.
- **Entregado:** 6 informes regenerados, con las imágenes cambiadas en los Docs en el mismo documento y el programa del rey corregido y verificado contra el Word. Zip de WinUnisoft nuevo en Drive (el anterior quedó como "versión anterior 3"). Mails a los alumnos del TP3 y del TP4 con los informes y una imagen de capturas por pieza.
- **Pendiente:** las capturas del TP2 tienen el mismo problema y no se rehicieron.

## 2026-12-15 (4): raya en el fondo de las ranuras redondas (TP4)
- **Pedido:** en el alfil del TP4, en la ranura R3 de la base, se veía una línea en el medio del fondo en vez de una superficie lisa.
- **Causa:** la T0404 terminaba la mitad de la ranura y seguía 0,5 mm más allá del fondo; la T0303 (pasada de rincones) arrancaba 0,3 mm antes de ese punto con una bajada recta. Las dos bajadas caían en lugares donde el radio no da un número justo en la grilla de 0,1 mm (por ejemplo X20.1 en vez de X20.034). Cada plaquita dejaba su marca y en WinUnisoft se veía una raya.
- **Cambio en `generar_winunisoft.py`:** cuando la pasada de rincones de la T0303 empieza en el fondo de una ranura redonda (tangente axial), la T0404 termina justo en el fondo y la T0303 baja justo ahí. Con radio de punta 0,4 las dos bajadas quedan exactas (por ejemplo X20 en Z-67.1 y en Z-67.9 para la R3 de la base del alfil).
- **Resultado:** el TP2 y el TP3 no cambian. En las tres piezas del TP4 cambian las bajadas de la T0404 y de la segunda T0303 en las ranuras R3 de la base y en las ranuras redondas de arriba. En WinUnisoft (zoom máximo), el contraste de la raya baja de 15,8 a 4,8, al nivel del sombreado normal de la ranura. Simulación de material: lo máximo que falta sigue siendo 0,14 mm en cantos de anillos.
- **Tiempos en WinUnisoft, 0 colisiones:** alfil 59:02 → 59:00, reina 53:48 → 53:47, rey 43:43 → 43:42.
- **Entregado:** capturas de la hoja de proceso rehechas; informes del TP4 regenerados; Docs editados en el mismo documento (capturas, trayectoria, programa, rango de la operación 4 y tiempo, verificados contra el Word); zip nuevo en Drive (el anterior quedó como "versión anterior 4").

## 2026-12-15 (5): refrentado hasta el eje y rincones vivos con la T0505
- **Pedido:** en el rey del TP4 quedaba un piquito en el centro de la cara de la punta: el refrentado tenía que llegar a X0. En el rey del TP3, la base de la punta quedaba con un radio que no está en el plano.
- **Refrentado (`generar_winunisoft.py`):** la T0101 arrancaba con la punta teórica en X0. Con radio de punta 0,8 el filo no llegaba al eje y quedaba un piquito de Ø1,6. Ahora arranca en X-1.6 (X-2·rn): el filo corta hasta X0. Cambia una línea en los 9 programas.
- **Rincones (`generar_winunisoft.py`):** donde un cilindro termina contra una pared que sube, la T0303/T0404 dejaba su radio de 0,4 en el rincón. Antes del tronzado, la T0505 baja una vez apoyada en esa pared, hasta el cilindro (G94 con G00 X Z antes y después), si en todo su ancho no toca el perfil y si no hay ya una bajada justa ahí. Queda solo el radio 0,2 de la cuchilla. Solo aparece en el rey del TP3 (Z-4, Z-8.5 y Z-28.6). El R1 del borde del Ø13 sí está en el plano ("Redondeos R1") y no se tocó.
- **Resultado:** simulación de material: los rincones del rey del TP3 quedan exactos y la cara de la punta del rey del TP4 queda limpia hasta el eje. WinUnisoft, 0 colisiones en las 6 piezas: rey del TP3 57:33 → 58:56; alfil del TP3 61:13 → 61:14, reina del TP3 54:05 → 54:06; TP4 sin cambios (59:00, 53:47, 43:42).
- **Entregado:** capturas de la hoja de proceso rehechas; 6 informes regenerados; Docs del TP3 y del TP4 editados en el mismo documento (imágenes, línea del refrentado, tiempo y, en el rey del TP3, la operación de tronzado y el programa); zips nuevos en Drive (los anteriores quedaron como "versión anterior").
- **TP2 (después):** el mismo arreglo del refrentado (X-1.6) en el peón, el alfil y la reina. No hay rincones para limpiar. WinUnisoft, 0 colisiones y tiempos sin cambios (15:15, 16:16, 19:34). Capturas rehechas (ahora con el recorrido rojo completo), 3 informes regenerados, Docs editados en el mismo documento y zip nuevo en Drive (el anterior quedó como "versión anterior").

## 2026-12-15 (6): planos del TP5 (rey, alfil y peón) desde un croquis
- **Pedido:** planos de tres piezas de un croquis a mano, para otro alumno, con las reglas de los TP anteriores. Solo los planos; todavía no van programas ni informes.
- **Medidas:** la base mide 208 px en las tres piezas y se tomó como Ø26 (8 px por mm). El resto se midió fila por fila en el croquis y se comparó dibujando el perfil encima. Largos: rey 83,5, alfil 72,5 y peón 65,5 mm. El diámetro máximo es el borde de la corona del rey (Ø28,5), dentro de la barra de Ø30.
- **Base común** (desde el cuello): Ø19 × 1,5, Ø21 × 1, disco Ø26 con dos R1,5 (4,5 mm), ranura en V hasta Ø23 (chaflán de 1,5 mm) y Ø26 × 3,5. Largo de la base: 12 mm.
- **Piezas:** rey con punta en cono desde Ø1, cúpula R17, corona en punta, copa y cuello cóncavo R80; alfil con bola R2,5, mitra, anillo, collar con diagonales y cuello Ø8,5; peón con botón Ø4, bola R11, collar R1,5, cuello Ø12 y empalme R4. Las piezas se nombraron por la forma (la de la bola grande arriba es el peón).
- **Control:** `generar_winunisoft.py` da 0 errores en las tres (solo avisos de G00 cerca de la pieza, como en los otros TP).
- **Error encontrado en `plano_freecad.py`:** la cota de un radio grande (R80, centro fuera de la hoja) salía sin línea de referencia. En FreeCAD 26.x la línea cosmética necesita `lineNumber` y toma la Y invertida; sin eso no se veía o salía espejada lejos del arco. Los planos anteriores no tienen radios tan grandes y no cambian.
- **Entregado:** planos en PDF y DWG (escala 1:1 en el rótulo, IRAM 4502, ejes alineados), por mail al alumno.

## 2026-12-15 (7): TP5, programas e informes (rey, alfil y peón)
- **Programas:** `generar_winunisoft.py` en modo par, con las reglas de los TP3 y TP4: bajadas verticales G94 de la T0505 con F0,1, G00 X Z antes y después de cada ciclo, un avance por herramienta, refrentado desde X-1.6 y rincones vivos con la T0505. Las tres piezas tienen 5 operaciones (T0101, T0505, T0303, T0404 y tronzado). 0 errores.
- **Simulación de material:** lo que falta marcado cae justo en las paredes (efecto del simulador) o es hasta 0,08 mm en la cúpula del rey y la bola del peón. El sobrante máximo es 0,45 mm en el fondo vivo de la ranura en V de la base, que el radio de la plaquita no alcanza.
- **WinUnisoft, 0 colisiones:** rey 49:02, alfil 43:37, peón 48:20. Capturas de la hoja de proceso en `sc_esq/TP5_*`.
- **Entregado:** 3 informes Word (14 páginas, con las fichas de las herramientas), carpeta propia en Drive con los Docs, los planos y el zip de WinUnisoft, y mail al alumno con los informes en Word y PDF, el zip y las capturas.


## 2026-12-16: la T0505 corta solo bajando en X (TP3 y TP4)
- **Pedido (corrección):** la T0505 es una cuchilla de ranurar: corta cuando baja en X. En los programas, los G94 encadenados (líneas que solo cambian Z) hacían volver la herramienta en Z con avance, arrastrando el inserto. Consigna: bajar de una hasta la X final aprovechando todo el largo útil, subir, correrse un poco en Z y volver a bajar, con la menor cantidad de pasadas.
- **Decisiones:** paso en Z entre bajadas de 2,9 mm (solape de 0,15 mm con el inserto de 3,05); en fondos inclinados cada bajada va hasta el perfil; entre dos G94 seguidos va un solo G00 X Z, que sirve de "después" de uno y "antes" del otro; alcance: TP3 y TP4.
- **Cambio en `generar_winunisoft.py`:** cada bajada es un G94 propio que arranca en su misma Z (así el ciclo no vuelve en Z a avance). Con largo útil de 13,6 mm de radio (80 % de 17), todas las bajadas llegan al fondo en una sola pasada. Si entre dos bajadas el salto supera 2,9 mm, se reparten parejas entre la primera y la última, cada una a la X más honda que permite el perfil. El G94 de la base también dejó de encadenar líneas de Z.
- **Control:** 0 errores en las 6 piezas; cada G94 tiene antes un G00 con la misma Z; no quedan líneas de continuación. Bajadas de la T0505: TP3 alfil 20, reina 21, rey 27; TP4 alfil 20, reina 19, rey 18.
- **WinUnisoft, 0 colisiones (antes → ahora):** TP3 alfil 61:14 → 38:13, reina 54:06 → 35:56, rey 58:56 → 41:23; TP4 alfil 59:00 → 46:32, reina 53:47 → 44:50, rey 43:42 → 31:38.
- **Docs:** el programa está en una tabla de tres columnas; un borrado no puede cruzar de una celda a otra, así que se reemplaza celda por celda. Se cambiaron solo el programa, el tiempo y las capturas/trayectoria; el resto del Doc (fechas y textos editados por los alumnos) no se tocó.
- **Entregado:** capturas, informes y Docs actualizados en el mismo documento; zips nuevos en Drive (los anteriores quedaron como "versión anterior"); programas e informes (Word y PDF exportados de los Docs) en el pendrive.
- **Pendiente:** el TP2 todavía ensancha ranuras con un G90 de costado y el alfil y el peón del TP5 tienen G94 encadenados; necesitan el mismo arreglo.

## 2026-12-16 (2): TP2, TP3 y TP4 aprobados; documentación para otras sesiones y catálogos de varias marcas
- **Aprobados:** el profesor aprobó el TP2, el TP3 y el TP4. El TP5 sigue en espera. Estado de cada uno en [[00 Trabajos]].
- **Documentación nueva:**
  - [[Errores y correcciones]]: 139 errores, agrupados por tema. Cada uno dice qué pasó, quién lo vio, cómo se corrigió y qué regla queda.
  - [[Procedimiento para IA (STE100)]]: los pasos a seguir al pie de la letra, en ASD-STE100. Cada regla apunta al error que evita.
  - Una nota por TP en `Trabajos/`, sin nombres.
  - [[Sesiones y equipo de agentes]]: cómo se reparte el trabajo entre sesiones y agentes.
- **Decisión: sin sesiones por alumno por ahora.** Los tres TP aprobados ya no tienen trabajo pendiente, y el TP5 está en espera. Se abre una sesión por alumno cuando haya trabajo real. Esa sesión arranca con el texto de [[Sesiones y equipo de agentes]], lee el vault y manda informes; solo la sesión principal cambia el vault.
- **Catálogos:** los manuales salieron del backup "ESCUELA" (pendrive viejo). Los PDF quedaron en `Manuales_PDF/` y las fichas en `Catálogos/<manual>/`, siguiendo [[_FORMATO agentes]]. Las dos carpetas son solo locales, porque es material con copyright.
  - Manuales: Mitsubishi C006S (2014, 1352 páginas), Sandvik Manual de Torneado, Sandvik CoroKey 2007, Korloy, ISCAR Torneado 2017 y Kennametal Innovations 2021.
  - El Kennametal Universal ya estaba fichado en `Kennametal/`. El backup trae una segunda copia, con distinto contenido binario.
- **Correcciones al procedimiento:** el borrador decía "plane" donde va "drawing" (plano). También permitía líneas de continuación del G94 que cambian Z, que es justo el error de la T0505.
- **Tropiezo:** a mitad del fichado se agotó el límite de uso. Seis agentes de catálogos se cortaron y se retomaron desde donde estaban.
- **Fichado terminado:** quedaron 176 notas en `Catálogos/`, de 9 agentes. El índice general es [[00 Catálogos]]. La guía [[Elegir herramienta desde el plano]] trae un procedimiento en STE100, una tabla de dónde está cada dato, equivalencias entre marcas para la T0101, la T0303 y la T0505, y un ejemplo resuelto con Mitsubishi.
  - Lo no confirmado queda con (?): códigos de ISCAR, profundidad del KGEHR de Korloy y ángulo de copiado del PVJN de Mitsubishi.
- **Trampa nueva:** el rompevirutas RP de Mitsubishi pide ap de 1,5 mm como mínimo; el RP de Kennametal, 1,1 mm. Los programas actuales desbastan 3 mm por lado, así que el RP sirve (corregido el 2026-12-21).
- **Sesión "Nuevo CNC.":** escribió un "Estado actual" en [[00 Inicio]] con datos del 2026-12-09. Se actualizó al 2026-12-16 y se le avisó que solo mande informes.

## 2026-12-21: colores en el vault y corrección de la guía de herramientas
- **Colores:** el fragmento `.obsidian/snippets/colores-cnc.css` da un color a cada carpeta, a las notas principales, a los títulos, a las tablas y a las etiquetas. Funciona en tema claro y oscuro, sin plugins. El grafo usa los mismos colores por carpeta. Se apaga en Ajustes > Apariencia > Fragmentos CSS.
  - Azul: inicio, método y programación. Turquesa: torno y bitácora. Violeta: TPs. Verde: trabajos y procedimiento. Naranja: catálogos. Dorado: Kennametal. Rosa: piezas, planos, informes y WinUnisoft. Rojo: errores. Gris: archivos de apoyo.
  - Se probó en una copia del vault, con capturas en los dos temas.
- **Corrección:** la guía [[Elegir herramienta desde el plano]] decía que el desbaste es de 1 mm por lado. En los `.nc` es de 3 mm (el TP2 también usa 1,6), así que el RP de Mitsubishi entra en rango. Ver HC-8 en [[Errores y correcciones]].
- **Diferencia con el catálogo:** Mitsubishi recomienda ranurar por tramos para cortar la viruta; el curso baja de una sola vez. Quedó anotado en la guía. No se cambia ningún programa.
- **Agentes:** se anotó AG-4: 11 agentes juntos agotaron el límite de uso.

## 2026-12-21 (2): sistema proceso y control, y control del borrador de una pieza
- **Pedido:** saber si el borrador de la [[Pieza llave]] siguió todas las indicaciones, y trabajar con el método proceso → control, proceso → control.
- **Resultado del control:** el programa, el plano y las herramientas cumplen. Fallaron el proceso y un dato del mail: se armó el TP completo con medidas supuestas (AG-5), un arreglo a mano no volvió al generador (AG-6, RG-13), no hubo informe a la sesión principal (AG-7) y el mail decía «sin compensación» (ML-3).
- **Sistema nuevo:** nueve etapas, cada una con su control, en la sección 0 de [[Procedimiento para IA (STE100)]]. `herramientas/control_tp.py` no deja controlar una etapa si la anterior no pasó. Guarda la huella de los archivos: si uno cambia, vencen esa etapa y las siguientes. Un trabajo con datos supuestos se frena después de WinUnisoft.
- **Control de filos:** `herramientas/control_filos.py` simula el material con el radio y el filo secundario de cada plaquita. Los controles anteriores se hacían con scripts temporales que no se habían guardado.
- **Pruebas:** detectó cuatro errores puestos a propósito en copias de la pieza (bajada de más, arco corrido, ranura corta y G00 en el material). Los seis programas del TP3 y del TP4 pasan el control de filos. El rey del TP4 pasó las nueve etapas; en esa prueba, el zip y las evidencias eran de ensayo. En el TP5 marcó G94 encadenados en las tres piezas; las notas decían que el rey no tenía (RG-14).
- **Límites:** no controla el portaherramienta ni el aspecto del plano y del informe. Eso se mira y se anota.
- **Pantallas:** una pantalla oculta por sesión (EN-5).

## 2026-12-22: corrección del generador, bajadas al ras de la pared y cúpula de la punta
- **Pedido:** que el generador no vuelva a comer el anillo de la [[Pieza llave]] (RG-13).
- **Causa 1:** la bajada de la T0505 pegada a una pared se calculaba bien (Z-34.05) y después se redondeaba a 0,1 mm (Z-34). La cuchilla mide 3,05 mm, así que comía 0,05 mm del anillo. Ahora esa cota se escribe sin redondear (`Exacta`).
- **Causa 2 (RG-15):** en una punta con forma de cúpula agregaba una bajada en Z-0.2 que no hacía falta, porque medía el sobrante solo en radio. Ahora mira también cuánto queda de frente (`RESTO_FRENTE`, 0,6 mm).
- **Descartado:** la primera versión de la regla de la punta también sacaba la bajada de Z-3.9 en el rey del TP3, que tiene un escalón. Se limitó a puntas sin escalones.
- **Pruebas:** se generaron las 16 piezas de `Piezas/` y la llave antes y después. Quince salen idénticas. Cambian la llave y el rey del TP4 (Z-5.5 pasa a Z-5.55, el mismo error). En WinUnisoft: llave 27:19 y rey 31:38, las dos con 0 colisiones. Pasan el control de filos; la llave pasa la etapa 5 sin arreglos a mano.
- **No se tocó** ningún programa entregado. El rey del TP4 está aprobado: queda con los 0,05 mm.
- **`winunisoft_oculto.sh`** acepta `WUS_PANT=:96` para que cada sesión use su pantalla (EN-5).
- **Límite:** `control_filos.py` no tiene la T0909 del TP7.1; avisa y no controla esa pieza.

## 2026-12-24: entrenamiento de herramientas, programas y capturas
- **Pedido:** entrenar cuatro cosas con proceso → control → aprobación o reintento: elegir porta y plaquita según la pieza, buscar errores de programación, un formato más atractivo y elegir bien las capturas del manual.
- **Resultados y números:** [[Entrenamiento 2026-12-24]].
- **Herramientas nuevas:** `alcance.py`, `elegir_herramienta.py`, `capturas_manual.py`, `ficha_herramientas.py`, `control_programa.py` y `entrenar_programa.py`. `control_tp.py` las usa en las etapas 2, 4 y 5.
- **Generador:** corregidos el comienzo de pasada junto a un anillo (FS-4) y el tramo corto al compensar (FS-5). Con los cambios, un programa regenerado puede no ser igual al entregado: no se regeneró ninguno.
- **Guía corregida:** [[Elegir herramienta desde el plano]] decía que el acabado corta 0,3 mm; llega a 2,0 (HC-9). También cambió el dato del avance de ranurado (HC-10).
- **Para decidir:** los TP aprobados ranuran a F0,1 (el TP2, a F0,2 en los G90) con plaquita de R0,2, por encima de lo que pide el catálogo (0,075). Decidido en la entrada siguiente.
- **Agentes:** cinco, para el examen a ciegas. No editaron el vault.
- **Vault:** portada nueva, dos esquemas propios y más estilos en `colores-cnc.css`.
- **WinUnisoft:** la reina del TP2 y la del TP3, regeneradas con el generador nuevo (copias de prueba), terminan con 0 colisiones y 0 errores.

## 2026-12-24 (2): plaquita de ranurar R0,4 y bajadas perdidas
- **Pedido:** elegir la plaquita de ranurar para los trabajos nuevos.
- **Decisión:** A4G0305M03U04GMN (R0,4) con F0,1. En el gráfico de A70, tamaño 3, F0,1 cae en la zona de R0,4. La R0,2 pedía bajar a F0,07 y alargaba el ranurado. Los TP aprobados siguen con la suya (HC-10).
- **Cambios:** el generador escribe radio 0,4 en el `.prj`; `control_tp.py` compara ese radio con la plaquita elegida; `informe_tp.py` toma la plaquita del radio del `.prj`; `control_filos.py` redondea las puntas de la cuchilla (HC-13).
- **Error encontrado al probar (RG-18):** en algunas piezas el generador perdía la bajada junto a una pared y dejaba hasta 7,65 mm para el acabado. Venía de antes. Ahora mide su programa y, si hace falta, recupera las bajadas que faltan (de una a tres en los tres casos contados).
- **Descartado:** la primera versión de la corrección agregaba hasta un 50 % más de bajadas en piezas que ya pasaban.
- **Pruebas:** las 10 piezas del TP2, TP3 y TP4 dan el mismo programa que antes de esta corrección y pasan con R0,4. El rey del TP5, regenerado en una copia, ahora pasa el control de filos. Piezas inventadas: [[Entrenamiento 2026-12-24]].
- **WinUnisoft:** el rey del TP4 con R0,4 (copia) termina en 31:38 y una pieza inventada en 32:02, las dos con 0 colisiones y 0 errores.
- **No se tocó** ningún programa entregado. El TP5 sigue en espera.

## 2026-12-24 (3): informe con otra marca
- **Pedido:** ver un informe con el formato de siempre y un catálogo que no sea Kennametal.
- **Hecho:** informe de ejemplo de un rey con Mitsubishi C006S. Es una prueba local; los TP aprobados no cambiaron.
- **Herramientas:** T0101 DCLNR2020K12 + CNMG120408-RP (180 m/min); T0303 PVJNR2020K16 y T0404 PVJNL2020K16 + VNMG160404-LP (210 m/min); T0505 GYHR2020K00-M25R con lama GYM25RA-F20 + GY2M0300F020N-GS (120 m/min, F0,1 y F0,08).
- **Cambios en los scripts:**
  - `generar_winunisoft.py`: la clave `herramientas_prj` de la pieza pone el nombre, el ancho y el largo útil de otra marca.
  - `control_filos.py` lee el ancho de la T0505 del `.prj`; `control_tp.py` lo compara con el de la pieza.
  - `informe_tp.py --catalogo datos.json` cambia herramientas, páginas, velocidades y gráfico de avance.
  - `esquemas_wus.py` se adapta al tamaño de la ventana.
- **Control:** `control_filos.py` y `control_programa.py` PASA. WinUnisoft: 31:22, 0 colisiones. Los 16 programas anteriores salen idénticos y 3 informes de Kennametal también.
- **Límite:** los mangos se simularon con las separaciones de los Kennametal equivalentes (20x20, mismo ángulo), no con las medidas de Mitsubishi.
- **Errores:** SW-9 y HC-14 en [[Errores y correcciones]].

## 2026-12-24 (4): trece piezas con herramientas de cuatro marcas
- **Pedido:** seguir probando piezas con distintos portas e insertos de distintos manuales.
- **Hecho:** 13 piezas × 9 juegos de herramientas (Mitsubishi, Sandvik, Kennametal y Korloy completado con otra marca), en copias. Pasan 69 de 117; las otras las frenan los controles. WinUnisoft: 69 de 69 con 0 colisiones y 0 errores. Tabla completa: [[Pruebas con varias marcas]].
- **Conclusión:** la V35 sirve para todas las piezas; la D55 solo para dos.
- **Errores encontrados:** FS-6 (el generador comía un canto con plaquita de 55°), RG-19 (G90 heredado), HC-15 (elegir con pasadas supuestas), HC-16 (alcance con ayuda de la cuchilla) y HC-17 (porta corto para tronzar; lo encontró WinUnisoft), en [[Errores y correcciones]].
- **Cambios en los scripts:**
  - `probar_marcas.py` (nuevo): elige, genera, controla, mide y vuelve a elegir.
  - `generar_winunisoft.py`: `herramientas_prj` acepta radio, ángulo de plaquita, filo secundario y forma del mango.
  - `control_filos.py`: lee el radio y el filo de cada plaquita del `.prj`, y tarda un tercio.
  - `alcance.py` y `elegir_herramienta.py`: el tronzado pide medio diámetro de la barra + 1,5 mm (16,5 con Ø30).
  - `informe_tp.py`: el catálogo puede decir «tabla» en vez de «gráfico».
- **Informe de ejemplo:** una torre con Sandvik CoroKey 2007 (local). Porta SVJBR/L2020K16 + VBMT160404-PF. WinUnisoft: 23:12, 0 colisiones.
- **Sin cambios en lo entregado:** los 16 programas anteriores salen idénticos.

## 2026-12-25: ciclos fijos G71, G72, G70, G75 y G76

**Pedido.** Practicar con G71, G72 y G70 en distintos trabajos, e inventar piezas con ranurado (G75) y roscado (G76) a partir de la carpeta digital.

**De dónde salió.** El resumen que teníamos de la carpeta cortaba en la página 79. Se leyó completa (125 páginas): G75 en la 90, G76 en la 94, tablas métrica y Whitworth en la 95 y 96, y una evaluación de roscado en la 119.

**Qué se hizo**
- `ciclos_fijos.py`: de la pieza al programa con G71 o G72, G70, G75 y G76. Despliega los ciclos y les pasa los controles de siempre.
- `silueta_wus.py`: mide la pieza en la captura de WinUnisoft y la compara con el plano.
- 26 programas de los TP (13 piezas, con G71 y con G72) y 17 de piezas roscadas. Resultados en [[Práctica con ciclos fijos y roscas]]. Los entregados no se tocaron.
- Notas: [[Roscado G76]] (nueva), [[Ciclos G90 G94 G71 G72 G70 G74]], [[Códigos G]] y [[Procedimiento para IA (STE100)]] (sección 6b).

**Errores encontrados**
- El G71 con un valle en el perfil y el G75 de una sola bajada **no cortan y marcan 0 colisiones** (CF-1, CF-5). De ahí sale el control de silueta (CF-6).
- El G71 y el G72 desbastan los arcos por la cuerda: nueve de las trece piezas tenían un arco demasiado largo y dos salían achatadas a simple vista. Se parten los arcos y se simuló todo de nuevo (CF-7).
- P y Q del G75 están explicados al revés en la carpeta (CF-4).
- El aviso del G76 en los ejercicios 9 y 10 del DPM III no era un límite de WinUnisoft: la rosca terminaba en pleno material (RO-4, corrige DP-6).
- `sim_lote.py` podía decir «OK» con un cartel de error abierto (SW-10) o con el programa cerrado (SW-11). Por eso se repitieron las 69 simulaciones del 24 de diciembre: 69 de 69 con 0 colisiones (SW-12: una copia se había dañado en un cuelgue).

**Resultado.** Los 56 programas dan 0 colisiones y la silueta coincide con el plano. Con ciclos, los programas tienen 16 % menos de renglones; el tiempo de corte es casi igual. No se probó en el torno.

## 2026-12-25 (2): tandas de corrección de DPM III, TP71 y TP5

**Pedido.** Corregir todo lo que se vea, en varias tandas.

**Cómo se buscó.** Se leyó de nuevo el perfil de cada plano, sin mirar el programa, y se comparó con la silueta de WinUnisoft. Además se pasaron los dos controles a todos los programas del vault. Ninguno de estos errores daba colisión.

**Tandas**
1. DPM III: faltaba un R3 (ejercicios 1 y 2), un redondeo era chaflán (3 y 4), y el 9 y el 10 tenían mal las roscas, el agujero y un arco (DP-9 a DP-12).
2. G94 encadenados: ejercicios 1 a 6, TP71 y TP5 (RG-20).
3. TP71: la T0909 comía los collares. Se rehizo en par (FS-8).
4. Errores que metió la propia corrección o el generador: el chaflán del ejercicio 5 (DP-13) y el rebote de un arco contra una cara (FS-7).
5. Informes rehechos: 27 páginas del DPM III y seis de 14 páginas. Salió una ficha con el radio equivocado (CI-18).

**Cambios en los scripts:** `generar_winunisoft.py` (`separar_g94`, `sin_rebote`), `ejercicios_dpm3.py`, `informe_dpm3.py`, `control_filos.py` (T0909), `control_programa.py` (ejercicios del DPM III, DP-14) y `silueta_wus.py` (clave `"tronzado": false`; una sola columna blanca no cuenta como falla).

**Resultado.** Los 16 programas corregidos dan 0 colisiones y la silueta queda a 0,40 mm del plano o menos (cerca de 1 píxel). Queda un sobrante de 0,50 mm por lado en un rincón del peón del TP71. Los TP2, TP3 y TP4 aprobados no se tocaron. No se probó en el torno.

**Pendiente.** Lo entregado en Drive sigue siendo la versión vieja. Las copias anteriores quedaron guardadas en la compu.
