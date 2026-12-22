"""Maneja un Chromium oculto con la GPU real, sin instalar nada (solo biblioteca estándar). Lo usan laminas.py y las pruebas.
Necesita el servidor local en el puerto 8795."""
import base64, json, os, socket, struct, subprocess, time, urllib.request
S = os.path.expanduser('~/.cache/swift_simulador/navegador')
os.makedirs(S, exist_ok=True)
URL = 'http://localhost:8795/vaultSuzuki/3D/simulador/index.html?debug'
class Nav:
    def __init__(s, w=1920, h=1080, puerto=9333, url=URL, extra=(), touch=False):
        ch = os.path.expanduser('~/.cache/ms-playwright/chromium-1148/chrome-linux/chrome')
        s.p = subprocess.Popen([ch, '--headless=new', f'--remote-debugging-port={puerto}', f'--user-data-dir={S}/perfil{puerto}', '--no-first-run', '--use-angle=gl-egl', '--ignore-gpu-blocklist', '--enable-gpu', f'--window-size={w},{h}', '--hide-scrollbars', *extra, 'about:blank'], stdout=subprocess.DEVNULL, stderr=open(f'{S}/chrome.log', 'w'))
        for _ in range(60):
            try:
                t = [x for x in json.load(urllib.request.urlopen(f'http://127.0.0.1:{puerto}/json')) if x['type'] == 'page'][0]; break
            except Exception: time.sleep(.2)
        u = t['webSocketDebuggerUrl'].split('/', 3)
        host, port = u[2].split(':')
        s.k = socket.create_connection((host, int(port))); s.k.settimeout(90)
        s.k.sendall((f'GET /{u[3]} HTTP/1.1\r\nHost: {u[2]}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        b = b''
        while b'\r\n\r\n' not in b: b += s.k.recv(1)
        s.n = 0; s.ev = []; s.buf = b''
        for d in ('Page', 'Runtime', 'Log', 'Network'): s.cmd(d + '.enable')
        s.cmd('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=touch)
        s.cmd('Network.setCacheDisabled', cacheDisabled=True)
        s.cmd('Page.navigate', url=url)
    def _rx(s, n):
        while len(s.buf) < n:
            d = s.k.recv(1 << 20)
            if not d: raise EOFError
            s.buf += d
        r, s.buf = s.buf[:n], s.buf[n:]; return r
    def _msg(s):
        out = b''
        while True:
            a, b = s._rx(2); n = b & 127
            if n == 126: n = struct.unpack('>H', s._rx(2))[0]
            elif n == 127: n = struct.unpack('>Q', s._rx(8))[0]
            d = s._rx(n); out += d
            if a & 15 == 8: raise EOFError
            if a & 128: return json.loads(out)
    def cmd(s, m, **p):
        s.n += 1; d = json.dumps(dict(id=s.n, method=m, params=p)).encode(); k = os.urandom(4); L = len(d)
        h = b'\x81' + (bytes([128 | L]) if L < 126 else bytes([254]) + struct.pack('>H', L) if L < 65536 else bytes([255]) + struct.pack('>Q', L))
        s.k.sendall(h + k + bytes(c ^ k[i & 3] for i, c in enumerate(d)))
        while True:
            r = s._msg()
            if r.get('id') == s.n:
                if 'error' in r: raise RuntimeError(r['error'])
                return r['result']
            s.ev.append(r)
    def js(s, e):
        r = s.cmd('Runtime.evaluate', expression=f'(async()=>{{{e}}})()' if 'return' in e and not e.startswith('(()') else e, awaitPromise=True, returnByValue=True)
        if 'exceptionDetails' in r: raise RuntimeError(json.dumps(r['exceptionDetails'].get('exception', {}).get('description', r['exceptionDetails']))[:600])
        return r['result'].get('value')
    def foto(s, f, q=88):
        open(f if '/' in f else f'{S}/{f}', 'wb').write(base64.b64decode(s.cmd('Page.captureScreenshot', format='jpeg', quality=q)['data']))
    def clic(s, x, y):
        s.cmd('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y)
        for t in ('mousePressed', 'mouseReleased'): s.cmd('Input.dispatchMouseEvent', type=t, x=x, y=y, button='left', clickCount=1)
    def tocar(s, sel, i=0):
        """Clic real en el centro de un elemento."""
        r = s.js(f'''(()=>{{const e=[...document.querySelectorAll({json.dumps(sel)})][{i}]; if(!e) return null; e.scrollIntoView({{block:"nearest"}}); const r=e.getBoundingClientRect(); const x=r.x+r.width/2,y=r.y+r.height/2,t=document.elementFromPoint(x,y); return [x,y,!!t&&(t===e||e.contains(t)||t.contains(e))]}})()''')
        if not r: raise RuntimeError('no está ' + sel)
        if not r[2]: raise RuntimeError('tapado ' + sel)
        s.clic(r[0], r[1])
    def tecla(s, k, code=None, vk=0, mod=0):
        for t in ('keyDown', 'keyUp'): s.cmd('Input.dispatchKeyEvent', type=t, key=k, code=code or k, windowsVirtualKeyCode=vk, modifiers=mod)
    def texto(s, t): s.cmd('Input.insertText', text=t)
    def espera(s, c, seg=30):
        t = time.time()
        while time.time() - t < seg:
            if s.js(c): return True
            time.sleep(.15)
        raise RuntimeError('no llegó: ' + c)
    def errores(s):
        o = []
        for e in s.ev:
            m, p = e.get('method'), e.get('params', {})
            if m == 'Runtime.exceptionThrown': o.append('EXC ' + str(p['exceptionDetails'].get('exception', {}).get('description', p['exceptionDetails'].get('text')))[:300])
            if m == 'Runtime.consoleAPICalled' and p['type'] in ('error', 'warning'): o.append(p['type'] + ' ' + str([a.get('value') for a in p['args']])[:300])
            if m == 'Log.entryAdded' and p['entry']['level'] in ('error', 'warning'): o.append('LOG ' + p['entry']['text'][:160] + ' ' + p['entry'].get('url', '')[-80:])
        return list(dict.fromkeys(o))
    def fin(s):
        s.p.terminate(); s.p.wait(10)
