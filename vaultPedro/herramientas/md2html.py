"""Convierte una nota de Obsidian (subconjunto simple de Markdown) en el HTML que entiende html2docx.py.
Uso: python3 md2html.py nota.md salida.html [--caratula "Título|Subtítulo|Alumno|Curso|Escuela|Fecha"]
Soporta: encabezados, párrafos, listas (- y 1.), tablas, citas (>), **negrita**, *cursiva*, `código` y [[wikilinks]].
"""
import html
import re
import sys

src, dst = sys.argv[1], sys.argv[2]
car = sys.argv[sys.argv.index('--caratula') + 1].split('|') if '--caratula' in sys.argv else None
lines = open(src, encoding='utf-8').read().split('\n')
if lines and lines[0].strip() == '---':  # frontmatter
    lines = lines[lines.index('---', 1) + 1:]


def inline(t):
    t = re.sub(r'\s*Volver a \[\[[^\]]+\]\]\.?', '', t).replace(' Cada tema enlaza a su nota completa.', '')
    t = html.escape(t, quote=False)
    t = re.sub(r'\[\[([^\]|]+)\|([^\]]+)\]\]', r'\2', t)
    t = re.sub(r'\[\[([^\]]+)\]\]', r'\1', t)
    t = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'<a href="\2">\1</a>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)', r'<i>\1</i>', t)
    t = re.sub(r'`([^`]+)`', r'\1', t)
    return t


out = []
if car:
    titulo, sub, alumno, curso, escuela, fecha = (car + [''] * 6)[:6]
    out += ['<p style="text-align:center"> </p>'] * 4
    out.append(f'<p style="text-align:center"><b><span style="font-size:14pt;color:#2E5C82">TALLER DE METROLOGÍA</span></b></p>')
    out.append(f'<p style="text-align:center"><b><span style="font-size:26pt;color:#1F3B57">{html.escape(titulo)}</span></b></p>')
    if sub:
        out.append(f'<p style="text-align:center"><b><span style="font-size:16pt;color:#1F3B57">{html.escape(sub)}</span></b></p>')
    out += ['<p style="text-align:center"> </p>'] * 3
    out.append('<table align="center" style="width:300pt">')
    for k, v in (('Alumno', alumno), ('Curso', curso), ('Escuela', escuela), ('Fecha', fecha)):
        if v:
            out.append(f'<tr><th style="width:110pt">{k}</th><td style="width:190pt">{html.escape(v)}</td></tr>')
    out.append('</table>')
first_h = bool(car)
i = 0
while i < len(lines):
    ln = lines[i].rstrip()
    s = ln.strip()
    if not s or s == '---':
        i += 1
        continue
    m = re.match(r'(#{1,6})\s+(.*)', s)
    if m:
        lvl = min(len(m.group(1)), 3)
        brk = ' style="page-break-before:always"' if first_h else ''
        first_h = False
        out.append(f'<h{lvl}{brk}>{inline(m.group(2))}</h{lvl}>')
        i += 1
        continue
    if s.startswith('|'):
        rows = []
        while i < len(lines) and lines[i].strip().startswith('|'):
            r = [c.strip() for c in lines[i].strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-+:?', c) for c in r):
                rows.append(r)
            i += 1
        n = max(len(r) for r in rows)
        w = 468 // n
        out.append('<table style="width:468pt">')
        for k, r in enumerate(rows):
            tag = 'th' if k == 0 else 'td'
            out.append('<tr>' + ''.join(f'<{tag} style="width:{w}pt">{inline(c)}</{tag}>' for c in r + [''] * (n - len(r))) + '</tr>')
        out.append('</table>')
        continue
    if re.match(r'(\s*)([-*]|\d+\.)\s', ln):
        ordered = bool(re.match(r'\d+\.', s))
        items = []
        while i < len(lines) and re.match(r'\s*([-*]|\d+\.)\s', lines[i]):
            items.append(re.sub(r'^\s*([-*]|\d+\.)\s+', '', lines[i]))
            i += 1
        tag = 'ol' if ordered else 'ul'
        out.append(f'<{tag}>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + f'</{tag}>')
        continue
    if s.startswith('>'):
        buf = []
        while i < len(lines) and lines[i].strip().startswith('>'):
            buf.append(lines[i].strip().lstrip('>').strip())
            i += 1
        out.append(f'<p class="chico">{inline(" ".join(buf))}</p>')
        continue
    buf = [s]
    i += 1
    while i < len(lines) and lines[i].strip() and not re.match(r'\s*(#|\||>|[-*]\s|\d+\.\s)', lines[i]):
        buf.append(lines[i].strip())
        i += 1
    out.append(f'<p>{inline(" ".join(buf))}</p>')

open(dst, 'w', encoding='utf-8').write('<!doctype html><html><head><meta charset="utf-8"></head><body>\n' + '\n'.join(out) + '\n</body></html>')
print('OK', dst, len(out), 'bloques')
