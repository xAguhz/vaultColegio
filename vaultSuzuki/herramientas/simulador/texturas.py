"""Mapas de normales repetibles (512 × 512) para los materiales. Se corre con python3 o desde Blender."""
import os
import numpy as np

N = 512


def ruido(sigma, semilla, ani=(1, 1)):
    """Ruido gaussiano repetible, filtrado por FFT; sigma en píxeles."""
    r = np.random.default_rng(semilla).standard_normal((N, N))
    fx, fy = np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N))
    H = np.exp(-2 * (np.pi * sigma) ** 2 * ((fx * ani[0]) ** 2 + (fy * ani[1]) ** 2))
    a = np.fft.ifft2(np.fft.fft2(r) * H).real
    return (a - a.mean()) / a.std()


def normales(h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).round().astype(np.uint8)


def grano():
    """Grano de cuero o plástico: celdas irregulares separadas por surcos (Worley repetible)."""
    rng = np.random.default_rng(3)
    m = 22
    gx, gy = np.meshgrid(np.arange(m), np.arange(m))
    p = (np.stack([gx, gy], -1) + rng.random((m, m, 2))) * N / m
    yy, xx = np.mgrid[0:N, 0:N]
    w = ruido(9, 8) * 4
    xx, yy = xx + w, yy + np.roll(w, 77, 0)
    d = np.full((2, N, N), 1e9)
    for q in p.reshape(-1, 2):
        dx = np.abs(xx - q[0]) % N
        dy = np.abs(yy - q[1]) % N
        r = np.hypot(np.minimum(dx, N - dx), np.minimum(dy, N - dy))
        d[1] = np.where(r < d[0], d[0], np.minimum(d[1], r))
        d[0] = np.minimum(d[0], r)
    s = np.clip((d[1] - d[0]) / 7, 0, 1)
    return normales(s * s * (3 - 2 * s) * 3 + ruido(1.5, 5) * 0.12, 0.55)


def tela():
    x, y = np.meshgrid(np.arange(N), np.arange(N))
    k = 32
    a = np.abs(np.sin(np.pi * x * k / N))
    b = np.abs(np.sin(np.pi * y * k / N))
    t = ((x * k // N) + (y * k // N)) % 2
    h = np.where(t == 0, a ** 0.6 * (0.6 + 0.4 * b), b ** 0.6 * (0.6 + 0.4 * a))
    return normales(h * 3 + ruido(1.2, 2) * 0.25, 0.8)


def alfombra():
    return normales(ruido(1.6, 4) * 1.0 + ruido(5, 6) * 0.8, 0.8)


def fundicion():
    return normales(ruido(2.2, 7) * 0.8 + ruido(6, 9) * 1.3, 0.42)


def cepillado():
    return normales(ruido(1.0, 10, (14, 0.6)) * 0.8, 0.45)


def aletas():
    x, y = np.meshgrid(np.arange(N), np.arange(N))
    h = np.abs(((x * 8 / N + 0.5 * np.abs(((y * 4 / N) % 1) * 2 - 1)) % 1) * 2 - 1)
    return normales(h * 14, 0.5)


def generar(dest):
    from PIL import Image
    os.makedirs(dest, exist_ok=True)
    for f in (grano, tela, alfombra, fundicion, cepillado, aletas):
        Image.fromarray(f()).save(os.path.join(dest, f.__name__ + '.png'), optimize=True)
        print(f.__name__, os.path.getsize(os.path.join(dest, f.__name__ + '.png')) // 1024, 'KB')


if __name__ == '__main__':
    generar(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), '3D', 'simulador', 'texturas'))
