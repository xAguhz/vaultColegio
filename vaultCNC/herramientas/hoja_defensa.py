"""Hoja de estudio y defensa del TP en par (peon, alfil y reina) en PDF.

Uso: hoja_defensa.py "<alumno>" <salida.pdf>
Los datos de las piezas salen de los .nc y de las fichas de WinUnisoft/TP2 *; los textos estan aca.
"""
import os
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

AQUI = os.path.dirname(os.path.abspath(__file__))
WUS = os.path.join(AQUI, "..", "WinUnisoft")

pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/TTF/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB")

AZUL = colors.HexColor("#1F4E79")
CLARO = colors.HexColor("#DCE6F1")
VERDE = colors.HexColor("#E8F3E8")
st = {
    "t": ParagraphStyle("t", fontName="DVB", fontSize=16, leading=20, alignment=TA_CENTER, textColor=AZUL),
    "st": ParagraphStyle("st", fontName="DV", fontSize=9.5, leading=13, alignment=TA_CENTER),
    "h": ParagraphStyle("h", fontName="DVB", fontSize=12.5, leading=16, textColor=AZUL, spaceBefore=8, spaceAfter=4, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="DVB", fontSize=10.5, leading=13, spaceBefore=5, spaceAfter=2),
    "p": ParagraphStyle("p", fontName="DV", fontSize=9, leading=12, spaceAfter=3),
    "c": ParagraphStyle("c", fontName="DV", fontSize=8.3, leading=10.5),
    "cb": ParagraphStyle("cb", fontName="DVB", fontSize=8.3, leading=10.5),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=8, leading=9.8),
}


def P(t, s="p"):
    return Paragraph(t, st[s])


def tabla(filas, anchos, cab=True):
    datos = [[c if not isinstance(c, str) else P(c, "cb" if (cab and i == 0) else "c") for c in f]
             for i, f in enumerate(filas)]
    t = Table(datos, colWidths=[a * mm for a in anchos], repeatRows=1 if cab else 0)
    estilo = [("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    if cab:
        estilo.append(("BACKGROUND", (0, 0), (-1, 0), CLARO))
    t.setStyle(TableStyle(estilo))
    return t


def concepto(titulo, que_es, defensa):
    """Bloque: explicacion del concepto + como defenderlo."""
    t = Table([[P(f"<b>{titulo}</b>", "c")],
               [P("<b>Qué es:</b> " + que_es, "c")],
               [P("<b>Defensa:</b> " + defensa, "c")]], colWidths=[180 * mm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, AZUL), ("BACKGROUND", (0, 0), (-1, 0), CLARO),
                           ("BACKGROUND", (0, 2), (-1, 2), VERDE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
    return KeepTogether([t, Spacer(1, 3 * mm)])


def pregunta(q, a):
    return KeepTogether([P(f"<b>¿{q}?</b>", "c"), P(a, "c"), Spacer(1, 2 * mm)])


def leer_nc(nombre):
    with open(os.path.join(WUS, f"TP2 {nombre.upper()}", f"{nombre} TP.nc")) as f:
        return [l.strip() for l in f if l.strip()]


def main(alumno, salida):
    E = []
    E += [P("Hoja de estudio y defensa: Peón, Alfil y Reina", "t"),
          P(f"Torno CNC · Alumna: {alumno} · Taller de Diseño y Procesamiento Mecánico (CNC) · EEST N°3", "st"),
          Spacer(1, 4 * mm),
          P("Cómo usar esta hoja: cada concepto tiene <b>qué es</b> (para entenderlo) y <b>defensa</b> "
            "(qué responder si el profe pregunta por qué se hizo así). Al final hay preguntas probables "
            "con su respuesta. Todos los números salen de tus programas y de tus informes.")]

    # 1. Datos de partida
    E += [P("1. Datos de partida", "h"),
          tabla([["Dato", "Valor", "Por qué"],
                 ["Material", "SAE 4140 (acero aleado al cromo-molibdeno)",
                  "En el catálogo Kennametal es <b>grupo P</b> (aceros). Con eso se eligen grado del inserto, "
                  "velocidad y avance."],
                 ["Bruto", "Barra Ø30 × 130 mm",
                  "La pieza más gruesa mide Ø26: con Ø30 sobran 2 mm por lado, pocas pasadas de desbaste."],
                 ["Agarre", "30 mm en el plato",
                  "Sujeción firme. Queda en voladizo solo lo que se mecaniza más el ancho del tronzado."],
                 ["Torno / control", "Apolo, Fanuc 16i-TA, simulado en WinUnisoft",
                  "Es el control que usamos en el taller; el programa es código ISO (G y M)."],
                 ["Cero pieza", "G54 en la cara de la punta",
                  "Z0 es la punta de la pieza y Z es negativo hacia la base. X se programa en <b>diámetro</b>."],
                 ["Catálogo", "Kennametal Universal",
                  "De ahí salen insertos, portaherramientas y datos de corte, con número de página."],
                 ["Piezas", "Peón 36,5 mm · Alfil 43,25 mm · Reina 61 mm", "Largo terminado de cada pieza."],
                 ["Tiempo simulado", "Peón 15:15 · Alfil 16:16 · Reina 19:34 min",
                  "Medido en la simulación de WinUnisoft, sin colisiones."]],
                [28, 55, 97])]

    # 2. Proceso
    E += [P("2. El proceso: 5 operaciones", "h"),
          P("Las tres piezas siguen el mismo orden. Primero se saca mucho material con herramientas fuertes y "
            "después se termina con herramientas finas. Así la terminación corta poco y deja buena superficie."),
          tabla([["N°", "Operación", "Herramienta", "Qué hace"],
                 ["1", "Desbaste exterior", "T0101 (CNMG, KU30T)",
                  "Refrenta la cara (de X0 a X33), desbasta con G90 y hace una pasada que copia el perfil "
                  "dejando sobremetal."],
                 ["2", "Ranurado y desbaste de valles", "T0505 (cuchilla de 3 mm)",
                  "Entra en las gargantas (cuellos) a donde la T0101 no llega y las vacía con G90."],
                 ["3", "Terminación lado derecho", "T0303 (VNMG, KU10T)",
                  "Copia el perfil de la punta hacia la base (corta hacia -Z) a la medida del plano."],
                 ["4", "Terminación lado izquierdo", "T0404 (VNMG, misma porta invertida)",
                  "Termina las paredes que bajan de diámetro hacia la base (corta hacia +Z), donde la T0303 "
                  "no entra."],
                 ["5", "Tronzado", "T0505", "Corta la pieza pasando 1 mm del eje (X-1)."]],
                [9, 40, 42, 89]),
          Spacer(1, 2 * mm),
          concepto("Desbaste y terminación separados",
                   "El desbaste saca la mayor parte del material con pasadas grandes. La terminación hace una "
                   "pasada fina a la medida final.",
                   "Si una sola herramienta hiciera todo, o se gasta y deja mala superficie, o tarda mucho. "
                   "La de desbaste (CNMG 80°) es robusta; la de terminación (VNMG 35°) es angosta y entra en los "
                   "detalles. El desbaste deja 0,6 mm en diámetro (0,3 por lado), que es lo mínimo que pide el "
                   "rompevirutas FP de la terminación (0,3 a 2,5 mm, pág. A7).")]

    # 3. Herramientas
    E += [P("3. Las herramientas y por qué cada una", "h"),
          tabla([["T", "Portaherramienta + inserto", "Vc / avance", "Código de forma"],
                 ["T0101", "DCLN R/L 2020K12KC04 (pág. A22)<br/>CNMG120408RP, grado KU30T (pág. A10)",
                  "150 m/min · 0,3 / 0,4 mm/v", "3"],
                 ["T0505", "A4SM R/L 2020K0317 (pág. A75)<br/>A4G0305M03U02GMN, KU30T (pág. A73)",
                  "120 m/min · 0,1 / 0,2 mm/v (tronzado 0,08)", "3"],
                 ["T0303", "DVJN R/L 2020K16KC04 (pág. A27)<br/>VNMG160404FP, KU10T (pág. A14)",
                  "200 m/min · 0,2 mm/v", "3"],
                 ["T0404", "DVJN (misma porta, invertida)<br/>VNMG160404FP, KU10T",
                  "200 m/min · 0,2 mm/v", "4"]],
                [16, 88, 46, 30]),
          Spacer(1, 2 * mm),
          concepto("T0101: desbaste con inserto CNMG",
                   "Inserto rómbico de 80° (C), sin ángulo de incidencia (N), de 12 mm de filo, 4,76 mm de "
                   "espesor y radio de punta 0,8 mm (08). El rompevirutas RP es para desbaste.",
                   "El rombo de 80° tiene mucho material detrás del filo: aguanta pasadas fuertes. RP admite "
                   "1,1 a 6,4 mm por lado y avance 0,2 a 0,6 (pág. A7); el programa usa 3 mm por lado y "
                   "F0,4. KU30T es un grado tenaz, el recomendado para desbastar acero."),
          concepto("T0505: cuchilla de ranurar y tronzar de 3 mm",
                   "Cuchilla A4 de 3,05 mm de ancho, geometría GMN para acero. La porta permite entrar hasta "
                   "17 mm de profundidad.",
                   "Hace dos trabajos (ranuras y tronzado), así se ahorra una herramienta. 3 mm alcanza para "
                   "piezas de hasta Ø26 y desperdicia menos material que una de 6 mm al tronzar. GMN es para "
                   "acero; GMP sería para inoxidable (pág. A70). Puede también tornear de costado (G90) con "
                   "pasadas de 1,6 mm por lado, según el gráfico de la pág. A70."),
          concepto("T0303: terminación con inserto VNMG",
                   "Inserto rómbico de 35° (V), 16 mm de filo, radio de punta 0,4 mm (04). Rompevirutas FP "
                   "para pasadas finas; grado KU10T, más duro, para terminación.",
                   "La punta angosta de 35° entra en los cuellos y copia los radios del plano. El radio de 0,4 "
                   "deja mejor terminación en detalles chicos que uno de 0,8. FP corta bien de 0,3 a 2,5 mm "
                   "con avance 0,1 a 0,3 (pág. A7): se usa F0,2."),
          concepto("T0404: la misma herramienta invertida",
                   "Es la misma porta DVJN con el mismo inserto, montada para cortar hacia +Z (hacia la "
                   "punta). En WinUnisoft lleva código de forma 4 en vez de 3.",
                   "Algunas paredes bajan de diámetro mirando hacia la base (debajo del collarín y de la "
                   "cabeza). Una herramienta que corta hacia -Z no puede seguirlas sin chocar con el porta. "
                   "Con la T0404 se terminan desde el otro lado. Es lo mismo que la pareja derecha/izquierda "
                   "de los TP de la materia.")]

    # 4. Parametros de corte
    E += [P("4. Parámetros de corte", "h"),
          concepto("Velocidad de corte (Vc) y G96",
                   "Vc es la velocidad, en m/min, a la que el material pasa por el filo. Con <b>G96 S150</b> el "
                   "control mantiene Vc = 150 m/min y ajusta las rpm según el diámetro: "
                   "n = 1000 · Vc / (π · D). En Ø30: 1000 · 150 / (3,14 · 30) = 1592 rpm.",
                   "Las Vc salen de las tablas del catálogo para el grupo P: 150 m/min para desbaste (pág. A5, "
                   "KU30T), 200 para terminación (pág. A5, KU10T) y 120 para ranurado y tronzado (pág. A71). "
                   "La terminación va más rápido porque la pasada es fina y la superficie queda mejor. Con G96 "
                   "el filo trabaja siempre a la Vc correcta aunque el diámetro cambie."),
          concepto("Avance (F) y modalidad",
                   "F es el avance en mm por vuelta: F.2 = 0,2 mm/v. Es <b>modal</b>: queda activo hasta que "
                   "se escribe otro valor.",
                   "Por eso el F se escribe una sola vez por herramienta, en la primera línea que corta, y se "
                   "repite solo si cambia el valor (como en la carpeta del curso). Valores: refrentado 0,3, "
                   "G90 de desbaste 0,4, entrada de la T0505 0,1, G90 de la T0505 0,2, terminación 0,2 y "
                   "tronzado 0,08 (más lento para que no vibre al llegar al centro)."),
          concepto("Profundidad de pasada",
                   "Lo que se saca en cada pasada, medido por lado (en el programa, en diámetro se ve el doble).",
                   "Desbaste G90: 6 mm en diámetro (3 por lado), dentro del rango RP. T0505 en valles: 3,2 mm "
                   "en diámetro (1,6 por lado), según el gráfico A70. Terminación: 0,3 por lado, el mínimo de FP.")]

    # 5. Codigos
    E += [P("5. Qué significa cada código", "h"),
          tabla([["Código", "Significado", "Ejemplo"],
                 ["% · O2222", "Inicio del archivo y número de programa.", "O2222"],
                 ["G54", "Activa el cero pieza (la cara de la punta).", "G54"],
                 ["T0101", "Herramienta 1 con corrector 1 (posición en la torreta + corrector).", "T0303"],
                 ["G96 S… M3", "Vc constante en m/min y husillo en sentido horario.", "G96 S200 M3"],
                 ["G00", "Rápido, sin cortar: acercarse y alejarse.", "G00 X33 Z5"],
                 ["G01", "Avance lineal cortando, con el F.", "G01 Z0 F.3"],
                 ["G02", "Arco horario: curvas cóncavas (cuellos).", "G02 X15.7 Z-25.5 R3.6"],
                 ["G03", "Arco antihorario: curvas convexas (cabeza, mitra).", "G03 X7.3 Z-7.6 R4.9"],
                 ["R", "Radio del arco, en mm.", "R4.9"],
                 ["G90", "Ciclo de cilindrado: entra, corta en Z, sale y vuelve. Las líneas siguientes "
                         "solo traen lo que cambia.", "G90 X27.5 Z-39.6 F.4<br/>X21.5 Z-27.7"],
                 ["X / Z", "X en diámetro; Z negativo hacia la base.", "X12.3 Z-8.4"],
                 ["Z100", "Punto seguro para el cambio de herramienta.", "G00 Z100"],
                 ["M30 · %", "Fin de programa y fin de archivo.", "M30"]],
                [24, 104, 52]),
          Spacer(1, 2 * mm),
          concepto("Rápidos antes y después de cada ciclo",
                   "Antes de cada G90 hay un <b>G00 X Z</b> al punto de partida del ciclo, y después otro "
                   "G00 X Z para salir.",
                   "Es la regla que pide el profe: el ciclo arranca y termina en un punto conocido y seguro, "
                   "fuera del material. Los rápidos salen primero en X (o a Z5) para no cruzar la pieza en "
                   "diagonal."),
          concepto("Compensación de la punta de la herramienta",
                   "El inserto no termina en punta: tiene un radio de 0,4 mm. Las coordenadas del programa "
                   "son las de la punta teórica, corridas para que el filo redondeado pase justo por el "
                   "contorno del plano.",
                   "Por eso los radios del programa no son los del plano: en una curva convexa se suma 0,4 y "
                   "en una cóncava se resta. Ejemplo del peón: la cabeza R4,5 se programa R4,9 y el cuello "
                   "R4 se programa R3,6. No se usa G41/G42: la compensación ya está calculada en las "
                   "coordenadas, y todas van redondeadas a 0,1 mm."),
          concepto("Semiterminación y terminación",
                   "La T0303 pasa dos veces por cada tramo: la primera deja 0,3 mm y la segunda llega a la "
                   "medida.",
                   "Con dos pasadas la última corta parejo y fino, el inserto trabaja menos forzado y la "
                   "medida final es más precisa.")]

    # 6. Programa del peon por partes
    nc = leer_nc("Peon")

    def bloque(a, b, desde=0):
        i = nc.index(a, desde)
        j = nc.index(b, i)
        return "<br/>".join(nc[i:j + 1])

    E += [P("6. Ejemplo: el programa del peón, por partes", "h"),
          tabla([["Parte", "Bloques", "Explicación"],
                 ["Inicio y refrentado", P(bloque("G54", "G01 X33"), "code"),
                  "Cero pieza, herramienta 1 a 150 m/min, se acerca y refrenta la cara de X0 a X33."],
                 ["Desbaste G90", P(bloque("G00 X33 Z5", "X9.5 Z-2.7", nc.index("G01 X33")), "code"),
                  "Rápido al punto de partida y cuatro pasadas de cilindrado: cada una baja 6 mm de "
                  "diámetro y es más corta, porque la cabeza queda arriba."],
                 ["Ranura del cuello", P("G00 Z-19.1<br/>G01 X16.5 F.1<br/>G01 X9.1<br/>G01 X16.5<br/>"
                                         "G00 X16.5 Z-19.1<br/>G90 X12.3 Z-24.7 F.2<br/>X9.1 Z-21.5<br/>"
                                         "X12.3 Z-18.2<br/>G00 X33 Z-19.1", "code"),
                  "La T0505 entra hasta el fondo del cuello y sale. Después vacía los costados con G90, con "
                  "un G00 X Z antes y después del ciclo."],
                 ["Cabeza", P("G01 Z0<br/>G03 X7.3 Z-7.6 R4.9", "code"),
                  "Curva convexa: G03. R4,9 = R4,5 del plano + 0,4 del radio de punta."],
                 ["Cuello", P("G01 Z-21.9<br/>G02 X15.7 Z-25.5 R3.6", "code"),
                  "Curva cóncava: G02. R3,6 = R4 del plano - 0,4."],
                 ["Base", P("G01 X26.3 Z-31.4<br/>G01 X23.3 Z-32.9<br/>G01 X26 Z-34.2<br/>G01 Z-36.9",
                            "code"),
                  "Cono hasta Ø26, la ranura en V (Ø23) y el cilindro final."],
                 ["Tronzado", P("G00 X33 Z-39.6<br/>G01 X-1 F.08<br/>G01 X33<br/>G00 Z100<br/>M30", "code"),
                  "Se para en Z-39,6 (36,5 de pieza + 3,05 de cuchilla) y corta pasando 1 mm del eje para "
                  "asegurar que la pieza se suelta."]],
                [26, 58, 96])]

    # 7. Las tres piezas
    E += [P("7. Las tres piezas", "h"),
          P("Las tres tienen <b>la misma base</b> (escalón Ø19, cono hasta Ø26, ranura en V de Ø23 y "
            "cilindro Ø26 de 2,5 mm), así el juego queda parejo. Cambia la parte de arriba:"),
          tabla([["Pieza", "Largo / tiempo", "Detalles"],
                 ["Peón", "36,5 mm · 15:15 min",
                  "Cabeza redonda R4,5 (G03), cono hasta Ø14, collarín que baja a Ø8,5, cuello Ø8,5 y "
                  "curva cóncava R4 (G02) hacia la base."],
                 ["Alfil", "43,25 mm · 16:16 min",
                  "Punta cónica hasta Ø10, mitra R4 (G03) hasta Ø14, cuello Ø10, collar Ø17 y cuello Ø10 "
                  "que abre con un radio cóncavo R3,25 (G02)."],
                 ["Reina", "61 mm · 19:34 min",
                  "Corona escalonada arriba (Ø3,5, Ø6,5, Ø5, Ø16, Ø19), cono hasta Ø12, collar Ø18 y cuerpo "
                  "cónico que baja a Ø7 y abre hasta Ø16,5. Es la más larga y la que más tarda."]],
                [20, 34, 126])]
    fotos = []
    for nombre in ("Peon", "Alfil", "Reina"):
        f = os.path.join(WUS, f"TP2 {nombre.upper()}", f"{nombre} TP trayectoria.png")
        if os.path.exists(f):
            im = Image(f)
            esc = 58 * mm / im.imageWidth
            im.drawWidth, im.drawHeight = im.imageWidth * esc, im.imageHeight * esc
            fotos.append([im, P(nombre if nombre != "Peon" else "Peón", "c")])
    if fotos:
        t = Table([[f[0] for f in fotos], [f[1] for f in fotos]], colWidths=[60 * mm] * len(fotos))
        t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
        E += [Spacer(1, 2 * mm), t, P("Trayectorias (cada color es una herramienta; punteado = G00).", "c")]

    # 8. Preguntas
    E += [PageBreak(), P("8. Preguntas probables y cómo responderlas", "h")]
    qa = [
        ("Por qué X se programa en diámetro",
         "Porque en el torno lo que se mide es el diámetro. Si el plano dice Ø26, en el programa va X26."),
        ("Por qué el cero está en la punta y no en el plato",
         "Porque la punta es la cara que se refrenta primero: queda una referencia limpia y todas las cotas "
         "del plano se miden desde ahí."),
        ("Por qué G90 y no G71",
         "G90 es el ciclo que vemos en la materia y se controla pasada por pasada: cada línea es una "
         "pasada y se ve qué diámetro y largo corta."),
        ("Por qué refrentás con F.3 y desbastás con F.4",
         "El refrentado llega al centro, donde la velocidad baja a cero y conviene ir más suave. En el G90 "
         "el corte es parejo y se aprovecha el rango del RP (0,2 a 0,6)."),
        ("Por qué la T0505 entra primero con G01 y después hace G90",
         "La entrada recta abre la ranura hasta el fondo; después el G90 ensancha de costado en pasadas de "
         "1,6 mm por lado. Así la cuchilla nunca corta con todo el ancho y de costado a la vez."),
        ("Cuánto puede entrar la T0505",
         "La porta A4SM ..0317 tiene 17 mm de profundidad útil. Las ranuras de estas piezas son mucho "
         "menos profundas, así que la cuchilla trabaja con margen."),
        ("Por qué la terminación tiene dos pasadas",
         "La primera (semiterminación) deja 0,3 mm parejos y la segunda corta exactamente a medida. Así el "
         "último corte es fino y uniforme."),
        ("Por qué los radios del programa no son iguales a los del plano",
         "Por la compensación de la punta (radio 0,4): convexo se suma 0,4, cóncavo se resta. Con eso la "
         "pieza queda con los radios del plano."),
        ("Por qué el tronzado va a X-1 y con F.08",
         "X-1 asegura cortar todo el centro aunque haya un poco de error. F0,08 es más lento para que la "
         "cuchilla no vibre ni se clave cuando el diámetro es chico."),
        ("Por qué cambiás de herramienta en Z100",
         "Es un punto lejos de la pieza: la torreta gira sin chocar."),
        ("Qué pasa con las rpm cuando la herramienta llega al centro con G96",
         "Las rpm suben, porque el diámetro se achica. El control las limita a la máxima del torno. En una "
         "máquina real se puede poner un tope con G50 S… antes del G96."),
        ("Cómo sabés que no hay choques",
         "Se simuló el programa completo en WinUnisoft con las herramientas cargadas: la pieza terminada sale "
         "sin colisiones. La trayectoria también muestra que los rápidos pasan por fuera del material."),
        ("Por qué el F aparece una sola vez por herramienta",
         "Porque F es modal: sigue activo en las líneas siguientes. Se vuelve a escribir solo si cambia el "
         "valor o la herramienta, como en la carpeta del curso."),
        ("De dónde salen las velocidades",
         "Del catálogo Kennametal, grupo P: pág. A5 para torneado (KU30T 150, KU10T 200 m/min) y pág. A71 "
         "para ranurado (120 m/min)."),
    ]
    E += [pregunta(q, a) for q, a in qa]

    def pie(c, d):
        c.saveState()
        c.setFont("DV", 7.5)
        c.drawString(15 * mm, 10 * mm, f"Hoja de estudio · Peón, Alfil y Reina · {alumno}")
        c.drawRightString(195 * mm, 10 * mm, f"Página {d.page}")
        c.restoreState()

    SimpleDocTemplate(salida, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm,
                      bottomMargin=16 * mm, title="Hoja de estudio y defensa").build(E, onFirstPage=pie,
                                                                                     onLaterPages=pie)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
