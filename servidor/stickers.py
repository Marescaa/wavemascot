#!/usr/bin/env python3
"""Genera los stickers animados de Wave para los avisos de Telegram (necesita ffmpeg con libvpx-vp9).

    python servidor/stickers.py            # todos
    python servidor/stickers.py --hoja     # además, una hoja PNG para mirarlos de un vistazo

Wave lisa, como el logo (sprites._logo), sin fondo: un sticker de video de Telegram (WEBM VP9 con
transparencia, 512x512, 3 s, 30 cuadros por segundo, menos de 256 KB, sin sonido). Uno por color y por
estado; quedan en servidor/publico/stickers/<color>-<estado>.webm y se publican con el Worker, que los
sube a Telegram una vez y después reusa el file_id. La app nunca necesita ffmpeg.

  listo   contenta: rebota y titilan dos chispas
  error   triste: tiembla un poco y le cae una gotita
  limite  dormida: respira despacio y le salen zetas
"""

from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parent))
import sprites  # noqa: E402

SALIDA = RAIZ / "publico" / "stickers"
ESTADOS = ("listo", "error", "limite")
LADO, S = 512, 2                     # se dibuja al doble y se achica: bordes suaves
L = LADO * S
CUADROS, FPS = 72, 24                # 3 s
MAX_BYTES = 256 * 1024
TINTA, LUZ, CHISPA, BLANCO = (62, 28, 22), (255, 246, 233), (255, 205, 92), (255, 255, 255)
GOTA = (140, 200, 240)
VACIO = (0, 0, 0, 0)


def mezcla(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def p(*v):
    return tuple(round(x * S) for x in v)


def curva(d, puntos, ancho, relleno):
    for i in range(121):
        t = i / 120
        coef = ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3)
        x, y = (sum(c * v for c, v in zip(coef, eje)) for eje in zip(*puntos))
        d.ellipse((x - ancho / 2, y - ancho / 2, x + ancho / 2, y + ancho / 2), fill=relleno)


def estrella(d, cx, cy, r, color=CHISPA):
    """La chispa del logo: cuatro puntas con los lados hundidos."""
    if r <= 0:
        return
    punta = lambda v: abs(v) ** 3 * (1 if v >= 0 else -1)
    d.polygon([(cx + r * punta(math.cos(a)), cy + r * punta(math.sin(a)))
               for a in (i / 80 * 2 * math.pi for i in range(80))], fill=color)


def fuente(tam):
    for nombre in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            pass
    return ImageFont.load_default()


def wave(color: str, estado: str) -> Image.Image:
    """Wave quieta (cuerpo, contorno blanco de sticker y cara) en un lienzo de L x L, centrada abajo."""
    _, cuerpo, sombra, brillo = sprites.COLORES.get(color, sprites.COLORES["terracota"])
    oscuro = sum(cuerpo) < 250
    tinta = (8, 8, 10) if oscuro else TINTA  # como en el logo: sobre el cuerpo oscuro la cara va negra
    caja = (96, 170, 416, 452)
    mascara = Image.new("L", (L, L))
    ImageDraw.Draw(mascara).ellipse(p(*caja), fill=255)
    tira = Image.new("RGBA", (1, L))
    arriba, abajo = mezcla(cuerpo, brillo, 0.35), mezcla(cuerpo, sombra, 0.7)
    tira.putdata([mezcla(arriba, abajo, y / (L - 1)) + (255,) for y in range(L)])
    capa = Image.new("RGBA", (L, L), VACIO)
    capa.paste(tira.resize((L, L)), (0, 0), mascara)

    d = ImageDraw.Draw(capa)
    ojos = (208, 304)
    if estado == "listo":  # ojos cerrados de contenta y boca abierta
        for x in ojos:
            curva(d, (p(x - 24, 302), p(x - 11, 280), p(x + 11, 280), p(x + 24, 302)), 14 * S, tinta)
        d.chord(p(224, 330, 288, 384), 0, 180, fill=tinta)
        d.chord(p(241, 355, 271, 384), 0, 180, fill=(232, 112, 112))
    elif estado == "error":  # triste
        for x in ojos:
            d.ellipse(p(x - 17, 286, x + 17, 326), fill=tinta)
            d.ellipse(p(x - 4, 292, x + 9, 307), fill=LUZ)
        curva(d, (p(234, 368), p(245, 351), p(267, 351), p(278, 368)), 12 * S, tinta)
    else:  # limite: dormida
        for x in ojos:
            curva(d, (p(x - 22, 302), p(x - 9, 315), p(x + 9, 315), p(x + 22, 302)), 12 * S, tinta)
        d.ellipse(p(247, 344, 265, 359), fill=tinta)
    for x in (170, 342):  # mejillas
        d.ellipse(p(x - 19, 330, x + 19, 347), fill=mezcla(cuerpo, (240, 120, 130), 0.5))

    img = Image.new("RGBA", (L, L), VACIO)
    borde = Image.new("L", (L, L))
    ImageDraw.Draw(borde).ellipse(p(caja[0] - 11, caja[1] - 11, caja[2] + 11, caja[3] + 11), fill=255)
    img.paste(BLANCO + (255,), (0, 0), borde)
    img.alpha_composite(Image.composite(capa, Image.new("RGBA", (L, L), VACIO), mascara))
    return img


def aplastar(base: Image.Image, ancho: float, alto: float, dx: float = 0, dy: float = 0) -> Image.Image:
    """La base estirada (apoyada en el piso, x 256 / y 463) y corrida."""
    w, h = max(1, round(L * ancho)), max(1, round(L * alto))
    chica = base.resize((w, h), Image.BICUBIC)
    lienzo = Image.new("RGBA", (L, L), VACIO)
    piso = 463 * S
    lienzo.alpha_composite(chica, (round(L / 2 - w / 2 + dx * S), round(piso - piso * alto + dy * S)))
    return lienzo


def cuadro(base: Image.Image, estado: str, i: int) -> Image.Image:
    t = i / CUADROS                       # 0..1, la vuelta entera
    onda = math.sin(2 * math.pi * t)
    if estado == "listo":
        # dos saltitos por vuelta: se aplasta al tocar el piso y se estira al subir
        fase = (2 * t) % 1
        alto_salto = max(0.0, math.sin(math.pi * fase)) * 34
        aplaste = math.exp(-((fase - 0.0) ** 2) / 0.004) + math.exp(-((fase - 1.0) ** 2) / 0.004)
        img = aplastar(base, 1 + 0.07 * aplaste - 0.03 * (alto_salto / 34), 1 - 0.08 * aplaste + 0.04 * (alto_salto / 34),
                       dy=-alto_salto)
        d = ImageDraw.Draw(img)
        estrella(d, *p(418, 112), 44 * S * (0.75 + 0.25 * math.sin(2 * math.pi * t * 2)))
        estrella(d, *p(104, 150), 25 * S * (0.75 + 0.25 * math.sin(2 * math.pi * t * 2 + math.pi)))
        estrella(d, *p(440, 250), 13 * S * max(0.0, math.sin(2 * math.pi * t * 3)))
    elif estado == "error":
        # un temblor corto al principio de la vuelta y una gotita que cae por el costado
        temblor = math.sin(2 * math.pi * t * 12) * 5 * max(0.0, 1 - t / 0.25) if t < 0.25 else 0.0
        img = aplastar(base, 1 + 0.015 * onda, 1 - 0.015 * onda, dx=temblor)
        d = ImageDraw.Draw(img)
        caida = (t * 1.25) % 1
        y, alfa = 236 + caida * 90, max(0.0, 1 - max(0.0, caida - 0.7) / 0.3)
        if alfa > 0.05:
            gota = Image.new("RGBA", (L, L), VACIO)
            dg = ImageDraw.Draw(gota)
            dg.ellipse(p(354, y, 376, y + 28), fill=GOTA + (255,))
            dg.polygon([p(356, y + 7), p(365, y - 14), p(374, y + 7)], fill=GOTA + (255,))
            gota.putalpha(gota.getchannel("A").point(lambda v: round(v * alfa)))
            img.alpha_composite(gota)
    else:  # limite
        img = aplastar(base, 1 + 0.025 * onda, 1 - 0.035 * onda)
        letra = fuente(60 * S)
        for k in range(3):  # tres zetas que suben y se desvanecen, desfasadas
            f = (t + k / 3) % 1
            capa = Image.new("RGBA", (L, L), VACIO)
            tam = 0.55 + 0.6 * f
            texto = Image.new("RGBA", (80 * S, 80 * S), VACIO)
            ImageDraw.Draw(texto).text((10 * S, 0), "z", fill=BLANCO + (255,), font=letra)
            texto = texto.resize((max(1, round(texto.width * tam)), max(1, round(texto.height * tam))), Image.BICUBIC)
            alfa = math.sin(math.pi * f)
            texto.putalpha(texto.getchannel("A").point(lambda v: round(v * alfa)))
            capa.alpha_composite(texto, p(352 + 70 * f, 170 - 130 * f))
            img.alpha_composite(capa)
    return img.resize((LADO, LADO), Image.LANCZOS)


def codificar(cuadros_png: Path, ruta: Path) -> None:
    """WEBM VP9 con transparencia, apuntando a quedar bajo 256 KB (si no entra, sube la compresión)."""
    for crf in (34, 40, 46, 52, 58):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                        "-i", str(cuadros_png / "%03d.png"), "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
                        "-auto-alt-ref", "0", "-b:v", "0", "-crf", str(crf), "-an", "-row-mt", "1",
                        str(ruta)], check=True)
        if ruta.stat().st_size <= MAX_BYTES:
            return
    raise SystemExit(f"{ruta.name} no entra en 256 KB")


def generar(color: str, estado: str, hoja: list | None = None) -> Path:
    base = wave(color, estado)
    ruta = SALIDA / f"{color}-{estado}.webm"
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp)
        for i in range(CUADROS):
            img = cuadro(base, estado, i)
            img.save(carpeta / f"{i:03d}.png")
            if hoja is not None and i == 0:
                hoja.append(img)
        codificar(carpeta, ruta)
    return ruta


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--hoja", action="store_true", help="también guarda stickers-hoja.png (primer cuadro de cada uno)")
    a.add_argument("--colores", default="", help="solo estos colores, separados por coma")
    args = a.parse_args()
    if not shutil.which("ffmpeg"):
        raise SystemExit("hace falta ffmpeg (con libvpx-vp9) en el PATH")
    SALIDA.mkdir(parents=True, exist_ok=True)
    colores = [c for c in args.colores.split(",") if c] or list(sprites.COLORES)
    hoja: list | None = [] if args.hoja else None
    for color in colores:
        for estado in ESTADOS:
            ruta = generar(color, estado, hoja)
            print(f"{ruta.name}: {ruta.stat().st_size // 1024} KB")
    if hoja:
        lado = 160
        lamina = Image.new("RGBA", (len(ESTADOS) * lado, len(colores) * lado), (30, 33, 40, 255))
        for k, img in enumerate(hoja):
            lamina.alpha_composite(img.resize((lado, lado), Image.LANCZOS),
                                   ((k % len(ESTADOS)) * lado, (k // len(ESTADOS)) * lado))
        lamina.save(RAIZ / "stickers-hoja.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
