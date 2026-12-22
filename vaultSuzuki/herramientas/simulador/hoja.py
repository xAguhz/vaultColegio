"""Junta varias fotos en una hoja: python3 hoja.py salida.png foto1 foto2 ... (2 columnas)."""
import sys
from PIL import Image
f = [Image.open(x).convert('RGB') for x in sys.argv[2:]]
n = 1 if len(f) == 1 else 2
w = 1800 // n
f = [i.resize((w, int(i.height * w / i.width)), Image.LANCZOS) for i in f]
h = max(i.height for i in f)
c = Image.new('RGB', (w * n, h * ((len(f) + n - 1) // n)), 'white')
for k, i in enumerate(f):
    c.paste(i, ((k % n) * w, (k // n) * h))
c.save(sys.argv[1])
