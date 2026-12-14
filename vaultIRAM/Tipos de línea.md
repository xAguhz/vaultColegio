# Tipos de línea (IRAM 4502-24:2008)

La IRAM 4502-20 define 15 tipos básicos (01 a 15). En dibujo mecánico se usan cuatro (01, 02, 04 y 05), en dos anchos: **.1 = fina** y **.2 = gruesa**. Ver [[Espesores]].

| N.º | Línea | Ancho | Se usa para |
|---|---|---|---|
| **01.1** | Continua | fina | Líneas de cota y auxiliares de cota, líneas de referencia, **rayado**, contorno de secciones abatidas, **ejes cortos de centro**, fondo de rosca, diagonales de caras planas, líneas de doblado, recuadro de detalle, líneas de proyección, intersecciones imaginarias |
| 01.1 a mano alzada / en zigzag | Continua | fina | Límite de vistas o cortes parciales e interrumpidos (rotura), cuando el límite no es un eje. A mano alzada a pulso, zigzag en CAD; **un solo tipo por plano** |
| **01.2** | Continua | gruesa | **Aristas y contornos visibles**, cresta de rosca, fin de rosca útil, flechas de indicación de corte |
| **02.1** | De trazos | fina | **Aristas y contornos ocultos** |
| 02.2 | De trazos | gruesa | Indicación de zonas con tratamiento superficial |
| **04.1** | Raya larga y punto | fina | **Ejes, ejes de simetría**, circunferencias primitivas de engranajes, circunferencia de centros de agujeros |
| 04.2 | Raya larga y punto | gruesa | Zonas limitadas de tratamiento superficial; **traza del plano de corte** |
| **05.1** | Raya larga y doble punto | fina | Piezas adyacentes, posiciones extremas de piezas móviles, líneas baricéntricas, contorno antes del conformado, partes delante del plano de corte, pieza terminada dentro del material en bruto |

## Para piezas torneadas (las del CNC)
- Contorno de la pieza: **01.2**.
- Eje de simetría de la pieza (en todas las vistas) y cruz de centro en la vista circular: **04.1**.
- Cotas, auxiliares, flechas de radio: **01.1**.
- Si se dibuja un medio corte: el límite entre vista y corte es el **eje 04.1**, no una línea de rotura.

Ver también [[Trazos y proporciones]] y [[Reglas de uso]].
