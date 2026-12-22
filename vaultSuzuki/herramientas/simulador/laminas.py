"""Saca del visor dos láminas por conjunto (armado y en despiece) y las deja en 3D/simulador/laminas/.
Necesita el servidor local (puerto 8795). Uso: python3 laminas.py   (después: python3 datos_publicos.py)"""
import os
import re
import sys
import time
import unicodedata
from navegador import Nav

SAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '3D', 'simulador', 'laminas')
SOLO_ARMADO = ('sensores_y_actuadores', 'iluminacion', 'ruedas', 'modulos_de_control', 'airbag_y_cinturones', 'accesorios_electricos', 'electrico')      # el despiece no agrega nada


def clave(c):
    return re.sub(r'[^a-z0-9]+', '_', unicodedata.normalize('NFD', c.lower()).encode('ascii', 'ignore').decode()).strip('_')


if __name__ == '__main__':
    os.makedirs(SAL, exist_ok=True)
    n = Nav(1200, 800, puerto=9350)
    try:
        n.espera('document.documentElement.dataset.listo==="1"')
        n.js("return Promise.all(sim.E.manifiesto.map(c=>sim.V.cargarCapa(c.id))).then(()=>1)")
        n.js("document.documentElement.dataset.tema='claro'; sim.V.tema(); var s=document.createElement('style'); s.textContent='.app>*:not(.escena),.escena>*:not(canvas){display:none!important}.app{display:block!important}.escena{position:fixed!important;inset:0!important}'; document.head.append(s); dispatchEvent(new Event('resize')); 1")
        time.sleep(.6)
        for c in n.js('Object.keys(sim.D.conjuntos)'):
            if len(sys.argv) > 1 and clave(c) not in sys.argv[1:]:
                continue
            for i, k in ((1, 0), (2, 1)):
                if i == 2 and clave(c) in SOLO_ARMADO:
                    continue
                n.js(f"""return (async()=>{{const {{E,V}}=sim, ps=Object.keys(E.info).filter(p=>E.info[p].conjunto==={c!r}); E.elegida=null; E.rayosX=false; E.foco=null;
                    E.aislada=new Set(ps); V.explotar({k}*.75); V.refrescar(); await V.encuadrar(ps, {'[-1,.42,-.85]' if clave(c) in ('interior', 'transmision', 'caja_por_dentro') else '[1,.42,.85]'}, 0.74, .05); await new Promise(r=>setTimeout(r,450)); return 1}})()""")
                n.foto(os.path.join(SAL, f'{clave(c)}_{i}.jpg'), 82)
        print(n.errores() or 'sin errores')
    finally:
        n.fin()
