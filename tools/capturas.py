"""Genera las imágenes y GIFs de docs/ (las que muestra el README) a partir de la app real.

Corre en una carpeta de usuario temporal (no lee ni escribe tu ~/.wavemascot), sin sonido y sin mostrar
nada en pantalla: las ventanas se dibujan fuera de pantalla y los avisos se pintan en una imagen.

    python tools/capturas.py            # todo
    python tools/capturas.py --solo-gif # solo los GIF de la mascota (no necesita Qt)
    python tools/capturas.py --solo=isla,ajustes --idioma=es   # una parte, en un idioma (para probar)

La isla y Uso leen transcripts de Claude Code: no se usan los tuyos, sino medio año de sesiones
inventadas que escribe tools/datos_ejemplo.py en la carpeta temporal.
"""

import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs"
casa = Path(tempfile.mkdtemp(prefix="wave-capturas-"))
os.environ["USERPROFILE"] = os.environ["HOME"] = str(casa)
os.environ["USERNAME"] = os.environ["USER"] = "wave-capturas"  # otro canal: no le habla a tus ajustes abiertos
for variable in ("CLAUDE_CONFIG_DIR", "CODEX_HOME"):  # los transcripts de ejemplo, nunca los tuyos
    os.environ.pop(variable, None)
(casa / ".wavemascot").mkdir()
(casa / ".wavemascot" / "config.json").write_text(json.dumps({"sonido": False, "volumen": 0}))
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tools"))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import datos_ejemplo  # noqa: E402
import sprites  # noqa: E402

PROYECTOS = casa / ".claude" / "projects"
ARGS = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
SOLO = set(ARGS["solo"].split(",")) if "solo" in ARGS else None  # avisos, ajustes, isla, semana


def toca(parte: str) -> bool:
    return SOLO is None or parte in SOLO

IDIOMAS = ("en", "es", "pt")
ESTADOS = ("listo", "permiso")  # los avisos de la mascota que se muestran
FONDO = (0x1E, 0x1B, 0x22)  # "escritorio" oscuro: se ve bien con el tema claro y el oscuro de GitHub
# Un aspecto lindo por estilo, para las galerías
ASPECTOS = {
    "clasico": {"estilo": "clasico", "cabeza": "chispa"},
    "sakura": {"estilo": "sakura"},
    "ninja": {"estilo": "ninja"},
    "robot": {"estilo": "robot"},
    "hamburguesa": {"estilo": "hamburguesa"},
}


def guardar_gif(cuadros, ms, ruta: Path) -> None:
    """Cuadros RGB opacos -> GIF liviano con paleta común."""
    paleta = cuadros[0].quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    planos = [c.quantize(palette=paleta, dither=Image.Dither.NONE) for c in cuadros]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    planos[0].save(ruta, save_all=True, append_images=planos[1:], duration=ms, loop=0, optimize=True)
    print("  ", ruta.relative_to(RAIZ), f"{ruta.stat().st_size // 1024} KB")


def cuadros_de(aspecto, estado):
    cuadros, ms = sprites.ESTADOS[estado](sprites.normalizar(aspecto))
    return [c.convert("RGBA") for c in cuadros], ms


def sobre_fondo(cuadro, escala, lado=None):
    lado = lado or sprites.LADO
    lienzo = Image.new("RGBA", (lado, lado), (*FONDO, 255))
    lienzo.alpha_composite(cuadro, ((lado - cuadro.width) // 2, (lado - cuadro.height) // 2))
    return lienzo.convert("RGB").resize((lado * escala, lado * escala), Image.NEAREST)


def mezclar_tiempos(listas):
    """Varias animaciones en una grilla: avanzan juntas a 10 cuadros por segundo durante 4 s."""
    paso, total = 100, 4000
    salida = []
    for t in range(0, total, paso):
        fila = []
        for cuadros, ms in listas:
            ms = ms if isinstance(ms, int) else ms[0]
            fila.append(cuadros[(t // max(ms, 1)) % len(cuadros)])
        salida.append(fila)
    return salida, paso


def grilla_gif(listas, columnas, escala, ruta, recorte=(0, 2, 56, 56)):
    tiempos, paso = mezclar_tiempos(listas)
    x0, y0, x1, y1 = recorte
    w, h = (x1 - x0) * escala, (y1 - y0) * escala
    filas = (len(listas) + columnas - 1) // columnas
    cuadros = []
    for fila in tiempos:
        hoja = Image.new("RGB", (w * columnas, h * filas), FONDO)
        for i, c in enumerate(fila):
            img = sobre_fondo(c, escala).crop((x0 * escala, y0 * escala, x1 * escala, y1 * escala))
            hoja.paste(img, ((i % columnas) * w, (i // columnas) * h))
        cuadros.append(hoja)
    guardar_gif(cuadros, paso, ruta)


def gifs_mascota():
    print("GIFs de la mascota")
    # Los estilos festejando
    grilla_gif([cuadros_de(a, "listo") for a in ASPECTOS.values()], len(ASPECTOS), 4, DOCS / "estilos.gif")
    # Vestuario: varias combinaciones quietas en una tira
    combinaciones = [
        {"cabeza": "luna", "ropa": "bufanda", "accesorio": "anteojos", "color": "celeste"},
        {"cabeza": "orejas", "ropa": "mono", "accesorio": "auriculares"},
        {"cabeza": "hoja", "ropa": "corbata", "accesorio": "lentes"},
        {"estilo": "sakura", "ropa": "remera"},
        {"estilo": "ninja", "piel": "oscura", "accesorio": "auriculares"},
        {"estilo": "robot", "ropa": "bufanda"},
    ]
    grilla_gif([cuadros_de(a, "idle") for a in combinaciones], 6, 3, DOCS / "vestuario.gif")


def qimagen_a_pil(img, alfa=False):
    img = img.convertToFormat(img.Format.Format_ARGB32 if alfa else img.Format.Format_RGB32)
    datos = bytes(img.constBits().asstring(img.sizeInBytes()))
    foto = Image.frombytes("RGBA", (img.width(), img.height()), datos, "raw", "BGRA")
    return foto if alfa else foto.convert("RGB")


def pil_a_qimagen(foto):
    from PyQt6.QtGui import QImage
    foto = foto.convert("RGBA")
    return QImage(foto.tobytes("raw", "RGBA"), foto.width, foto.height, foto.width * 4,
                  QImage.Format.Format_RGBA8888).copy()


# --- el "escritorio" detrás del vidrio ------------------------------------------------------------------------

def escritorio(ancho, alto, editor=False, liso=False):
    """Un fondo de pantalla oscuro con manchas de color suaves (y, si se pide, una ventana de código encima):
    algo que se note desenfocado detrás del vidrio. Inventado, no es una captura. liso: sin las manchas (en un GIF
    de 256 colores el degradé se vería a escalones)."""
    lado = max(ancho, alto)
    chico = Image.new("RGB", (max(2, ancho // 16), max(2, alto // 16)), (24, 21, 33))
    d = ImageDraw.Draw(chico)
    for fx, fy, fr, color in () if liso else ((0.12, 0.10, 0.30, (204, 104, 74)), (0.88, 0.18, 0.28, (104, 84, 214)),
                              (0.62, 1.00, 0.40, (34, 128, 150)), (0.30, 0.80, 0.22, (170, 64, 116))):
        cx, cy, r = fx * chico.width, fy * chico.height, fr * lado / 16
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    chico = chico.filter(ImageFilter.GaussianBlur(lado / 16 * 0.16))
    fondo = chico.resize((ancho, alto), Image.BICUBIC).convert("RGBA")
    if editor:  # una ventana de editor de código, con renglones de colores (sin texto de verdad)
        e = ancho / 760
        capa = Image.new("RGBA", (ancho, alto))
        d = ImageDraw.Draw(capa)
        x0, y0, x1, y1 = int(70 * e), int(26 * e), int(690 * e), alto + int(40 * e)
        d.rounded_rectangle((x0, y0, x1, y1), radius=int(10 * e), fill=(22, 24, 30, 240))
        d.rectangle((x0, y0 + int(10 * e), x1, y0 + int(30 * e)), fill=(30, 32, 40, 255))
        d.rounded_rectangle((x0, y0, x1, y0 + int(30 * e)), radius=int(10 * e), fill=(30, 32, 40, 255))
        for i, c in enumerate(((237, 106, 94), (245, 191, 79), (98, 197, 84))):
            cx, cy = x0 + int((18 + 16 * i) * e), y0 + int(15 * e)
            d.ellipse((cx - 5 * e, cy - 5 * e, cx + 5 * e, cy + 5 * e), fill=c)
        colores = [(198, 120, 221), (97, 175, 239), (229, 192, 123), (152, 195, 121), (171, 178, 191),
                   (224, 108, 117), (86, 182, 194)]
        import random
        azar = random.Random(5)
        y = y0 + int(46 * e)
        while y < alto:
            x = x0 + int((44 + 18 * azar.choice((0, 0, 1, 1, 2, 3))) * e)
            for _ in range(azar.randint(1, 5)):
                largo = int(azar.randint(18, 90) * e)
                if x + largo > x1 - 30 * e:
                    break
                d.rounded_rectangle((x, y, x + largo, y + int(7 * e)), radius=int(3 * e),
                                    fill=(*azar.choice(colores), 230))
                x += largo + int(9 * e)
            y += int(19 * e)
        fondo.alpha_composite(capa)
    return fondo


def desenfocar(foto, escala):
    return foto.filter(ImageFilter.GaussianBlur(22 * escala))


def ventana_con_sombra(foto, escala, radio=22):  # (el de marco.RADIO)
    """La ventana de ajustes de vidrio como se ve en el escritorio: el fondo desenfocado detrás, las esquinas
    redondeadas y una sombra suave, sobre transparente (queda bien en el tema claro y el oscuro de GitHub)."""
    w, h = foto.size
    margen = 36 * escala
    lienzo = Image.new("RGBA", (w + 2 * margen, h + 2 * margen), (0, 0, 0, 0))
    mascara = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, w - 1, h - 1), radius=radio * escala, fill=255)
    sombra = Image.new("L", lienzo.size, 0)
    sombra.paste(Image.new("L", (w, h), 120), (margen, margen + 10 * escala), mascara)
    sombra = sombra.filter(ImageFilter.GaussianBlur(16 * escala))
    lienzo.paste(Image.new("RGBA", lienzo.size, (0, 0, 0, 255)), (0, 0), sombra)
    detras = desenfocar(escritorio(w, h), escala)
    detras.alpha_composite(foto)
    # un filo claro de un píxel, como el borde de las ventanas
    borde = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(borde).rounded_rectangle((0, 0, w - 1, h - 1), radius=radio * escala,
                                            outline=(255, 255, 255, 34), width=max(1, escala // 2))
    detras.alpha_composite(borde)
    lienzo.paste(detras, (margen, margen), mascara)
    return lienzo


def guardar_png(foto, ruta):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    foto.save(ruta, optimize=True)
    print("  ", ruta.relative_to(RAIZ), f"{ruta.stat().st_size // 1024} KB")


def logo():
    """El logo del README: el mismo del ícono de la app."""
    ruta = DOCS / "logo.png"
    sprites.icono_bandeja(escala=26).save(ruta, optimize=True)
    print("  ", ruta.relative_to(RAIZ))


def aviso_gif(m, estado, mensaje, resumen, meta, botones, ruta):
    """Un aviso animado: la mascota real arriba y el cartel real abajo, con la barra de tiempo vaciándose."""
    from PyQt6.QtGui import QColor, QImage, QPainter

    cartel = m.Cartel()
    cartel.tema = "oscuro"
    cartel.medir(mensaje, resumen, meta, botones)
    esc = 2
    w, h = int(cartel.ancho + 24), int(cartel.alto + 26)  # con lugar para la sombra del vidrio
    cuadros, ms = cuadros_de(ASPECTOS["clasico"], estado)
    ms = ms if isinstance(ms, int) else ms[0]
    n = max(len(cuadros), int(3000 / max(ms, 1)))
    mascota_esc = 3 * esc  # tamaño por defecto (3 px por pixel de arte) a 2x
    recorte = (0, 8, 56, 56)
    mw = (recorte[2] - recorte[0]) * mascota_esc
    mh = (recorte[3] - recorte[1]) * mascota_esc
    ancho = max(w * esc, mw) + 40
    alto = mh + h * esc + 24
    salida = []
    for i in range(n):
        fr = QImage(w * esc, h * esc, QImage.Format.Format_RGB32)
        fr.fill(QColor(*FONDO))
        p = QPainter(fr)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.scale(esc, esc)
        cartel.pintar(p, w / 2, 9, QColor(m.ESTADOS[estado]["acento"]), 1 - i / n)
        p.end()
        tarjeta = qimagen_a_pil(fr)
        hoja = Image.new("RGB", (ancho, alto), FONDO)
        pm = sobre_fondo(cuadros[i % len(cuadros)], mascota_esc).crop(tuple(v * mascota_esc for v in recorte))
        hoja.paste(pm, ((ancho - mw) // 2, 12))
        hoja.paste(tarjeta, ((ancho - tarjeta.width) // 2, 12 + mh))
        salida.append(hoja)
    guardar_gif(salida, ms, ruta)
    return salida


def sin_red():
    import actualizacion
    actualizacion.buscar = lambda forzar=False: None


class SinVentanaDeVidrio:
    """Hace de ventana de desenfoque de la isla: la isla pinta su vidrio como si Windows desenfocara detrás, y
    el desenfoque lo pone después la captura (sobre el escritorio de mentira)."""
    activo = True
    def seguir(self, *a, **k): pass
    def isVisible(self): return True
    def show(self): pass
    def hide(self): pass
    def deleteLater(self): pass
    def prender(self, *a): return True


def guardar_gif_color(cuadros, ms, ruta: Path, ancho=None):
    """Como guardar_gif, pero con la paleta sacada de varios cuadros (el vidrio tiene muchos tonos)."""
    if ancho:
        cuadros = [c.resize((ancho, round(c.height * ancho / c.width)), Image.LANCZOS) for c in cuadros]
    elegidos = [cuadros[round(i * (len(cuadros) - 1) / 11)] for i in range(12)]  # el brillo pasa por varios
    muestra = Image.new("RGB", (cuadros[0].width, cuadros[0].height * len(elegidos)))
    for i, cuadro in enumerate(elegidos):
        muestra.paste(cuadro, (0, i * cuadros[0].height))
    paleta = muestra.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    planos = [c.quantize(palette=paleta, dither=Image.Dither.NONE) for c in cuadros]
    ruta.parent.mkdir(parents=True, exist_ok=True)
    planos[0].save(ruta, save_all=True, append_images=planos[1:], duration=ms, loop=0, optimize=True)
    print("  ", ruta.relative_to(RAIZ), f"{ruta.stat().st_size // 1024} KB")


def isla(app, idioma, carpeta, esperar):
    """La Dynamic Island: chica, abierta, pidiendo permiso, avisando, hecha rayita y un GIF con la historia. Los cuadros
    se avanzan a mano (resortes, ojos, brillo), así el GIF sale parejo aunque la compu esté ocupada."""
    import ajustes as ajustes_isla
    import animacion
    import barra as b
    from idiomas import t as t_isla
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QPainter

    datos_ejemplo.sesiones_de_ahora(PROYECTOS, time.time(), idioma)  # los títulos en este idioma
    datos_ejemplo.otros_agentes(casa, time.time(), idioma)
    reloj = animacion._reloj()

    class Quieto:  # el reloj de los resortes no corre solo: avanza cuando se saca cada cuadro
        def start(self, *a): pass
        def stop(self): pass

    reloj.timer.stop()
    timer_original, reloj.timer = reloj.timer, Quieto()
    barra = b.Barra(desenfocar=False)
    barra.vidrio = SinVentanaDeVidrio()
    barra.hay_pantalla_completa = lambda: False
    barra.revisar_encima = lambda: None
    barra.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    barra.mostrar()
    if not esperar(lambda: barra.lector.uso is not None and len(barra.sesiones) == 4 and len(barra.eta) == 2, 90):
        raise SystemExit(f"la isla no leyó las 4 sesiones de ejemplo (leyó {len(barra.sesiones)}): no se guarda nada")
    for timer in (barra.timer_cuadro, barra.timer_tic, barra.timer_pantalla):
        timer.stop()
    barra.lector.parar.set()

    escala = 2
    ancho_escena = 640
    alto_escena = int(b.ARRIBA + b.CABECERA + 4 * b.FILA + b.PIE + b.USO + 34)
    dx = ancho_escena / 2 - barra.width() / 2  # la isla va arriba al centro
    fondo = escritorio(ancho_escena * escala, alto_escena * escala, editor=True)
    nitido, borroso = pil_a_qimagen(fondo), pil_a_qimagen(desenfocar(fondo, escala))
    for img in (nitido, borroso):
        img.setDevicePixelRatio(escala)
    virtual = [time.monotonic()]
    barra.mirada.reloj = virtual[0]
    barra.mirada.proximo_destino = virtual[0] + 0.6
    barra.mirada.proximo_parpadeo = virtual[0] + 2.2  # que la foto de la pastilla no salga parpadeando
    inicio_real, inicio_virtual = time.time(), virtual[0]

    class Hora:  # la hora que ve la isla avanza con los cuadros: la cuenta regresiva baja de verdad en el GIF
        monotonic = staticmethod(time.monotonic)
        sleep = staticmethod(time.sleep)

        @staticmethod
        def time():
            return inicio_real + virtual[0] - inicio_virtual

    b.time = Hora

    def paso(dt):
        virtual[0] += dt
        for resorte in list(reloj.activos):
            resorte.avanzar(dt)
        barra.trabajando = any(s["trabajando"] for s in barra.sesiones)
        barra.mirada.animo = "despierta" if barra.trabajando else "tranquila"
        barra.mirada.avanzar(virtual[0])
        barra.suavizar(dt)
        barra.medir()

    def foto():
        barra.arranque = time.monotonic() - (virtual[0] - inicio_virtual + 3.0)  # el latido y el brillo avanzan
        captura = barra.grab()
        escena = nitido.copy()
        escena.setDevicePixelRatio(escala)
        p = QPainter(escena)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(QPointF(dx, 0))
        p.setClipPath(barra.forma())
        p.translate(QPointF(-dx, 0))
        p.drawImage(0, 0, borroso)
        p.setClipping(False)
        p.drawPixmap(QPointF(dx, 0), captura)
        p.end()
        return qimagen_a_pil(escena)

    def quieto(segundos):
        for _ in range(int(segundos / 0.02)):
            paso(0.02)

    quieto(1.5)
    guardar_png(foto().crop((0, 0, ancho_escena * escala, 96 * escala)), carpeta / "isla-chica.png")

    # La lisa, en todos sus colores: los del tema oscuro a la izquierda y los del claro a la derecha.
    import mascota
    antes, isla_antes = barra.config["tema"], dict(barra.config["barra"])
    muestras = pil_a_qimagen(escritorio(ancho_escena * escala, 270 * escala))
    p = QPainter(muestras)
    p.scale(escala, escala)
    for columna, (tema, colores) in enumerate(mascota.COLORES_LISOS.items()):
        for fila, color in enumerate(colores):
            barra.config["tema"] = tema
            barra.config["barra"].update({"estilo": "liso", f"color_{tema}": color})
            barra.clave_quieto = None
            cuerpo = barra.rect_cuerpo()
            p.drawPixmap(QPointF(ancho_escena * (1 + 2 * columna) / 4 - cuerpo.center().x(),
                                 39 + 48 * fila - cuerpo.center().y()), barra.grab())
    p.end()
    guardar_png(qimagen_a_pil(muestras), carpeta / "isla-lisa.png")
    barra.config["tema"] = antes
    barra.config["barra"].update(isla_antes)
    barra.clave_quieto = None
    if SOLO == {"lisa"}:
        return
    barra.encima = True
    barra.r_brillo.ir_a(1.0)
    barra.abrir(True)
    quieto(2.0)
    guardar_png(foto(), carpeta / "isla-abierta.png")

    barra.abrir(False)
    barra.encima = False
    barra.r_brillo.ir_a(0.0)
    quieto(2.0)

    proyecto, chat = t_isla("mi-proyecto"), t_isla("Título del chat")

    def pedir():  # un pedido de permiso inventado, como el que deja el hook
        barra.mostrar_pedido({"clave": "demo", "pid": 1, "etiqueta": "npm install", "herramienta": "Bash",
                              "detalle": "npm install --save-dev vitest && npm test", "proyecto": proyecto,
                              "chat": chat, "sonido": ""})
        barra.r_pedido.ir_a(1.0)

    def contestar():  # como decidir(), sin escribirle a ningún hook
        barra.pedido = None
        texto = t_isla("Permitido")
        barra.hecho_desde = time.monotonic() - 5
        barra.hecho, barra.mostrado = (texto, time.monotonic() + 600, "allow"), ("hecho", (texto, "allow"))
        barra.detalle_abierto = False

    def soltar():
        barra.pedido = barra.hecho = None
        barra.r_pedido.ir_a(0.0)

    def avisar():
        barra.mostrar_aviso({"estado": "listo", "mensaje": t_isla(ajustes_isla.AUTOMATICO["listo"]),
                             "titulo": chat, "detalle": "2 min 05 s · " + proyecto, "sesion": "demo",
                             "sonido": "", "ventana": 1, "segundos": 600})
        barra.aviso["_ancho"] = math.ceil(barra.ancho_aviso() / 2) * 2
        barra.r_aviso.ir_a(1.0)

    def callar():
        barra.aviso = None
        barra.r_aviso.ir_a(0.0)

    def recorte(alto):  # solo la parte de arriba del escritorio: sin un vacío enorme abajo
        return foto().crop((0, 0, ancho_escena * escala, int(alto * escala)))

    pedir()
    quieto(2.0)
    guardar_png(recorte(96), carpeta / "isla-permiso.png")
    barra.detalle_abierto = True
    quieto(2.0)
    guardar_png(recorte(170), carpeta / "isla-comando.png")
    soltar()
    quieto(2.0)
    avisar()
    quieto(2.0)
    guardar_png(recorte(96), carpeta / "isla-aviso.png")
    callar()
    quieto(2.0)
    barra.raya = True
    barra.r_raya.ir_a(1.0)
    quieto(2.0)
    guardar_png(recorte(96), carpeta / "isla-raya.png")
    barra.raya = False
    barra.r_raya.ir_a(0.0)
    quieto(2.0)

    # El GIF cuenta la historia: se estira con el mouse, pide permiso, se lo aprueba y avisa que terminó.
    fondo = escritorio(ancho_escena * escala, alto_escena * escala, editor=True, liso=True)
    nitido, borroso = pil_a_qimagen(fondo), pil_a_qimagen(desenfocar(fondo, escala))
    for img in (nitido, borroso):
        img.setDevicePixelRatio(escala)

    def mouse(encima):
        barra.encima = encima
        barra.r_brillo.ir_a(1.0 if encima else 0.0)

    def puntero(cuadro):  # el mouse (dibujado) sobre el botón Permitir
        zona = barra.zonas_pedido["allow"]
        x, y = (zona.center().x() + dx) * escala, zona.center().y() * escala
        forma = ((0, 0), (0, 17), (4, 13), (7, 20), (10, 19), (7, 12), (12, 12))
        ImageDraw.Draw(cuadro).polygon([(x + a * escala, y + c * escala) for a, c in forma],
                                       fill=(255, 255, 255), outline=(0, 0, 0))
        return cuadro

    cuadros, dt = [], 0.05  # 20 cuadros por segundo: alcanza para el resorte y el GIF pesa menos
    guion = [(1.0, None), (0.1, lambda: mouse(True)), (2.6, lambda: barra.abrir(True)),
             (0.3, lambda: mouse(False)), (0.9, lambda: barra.abrir(False)), (1.4, pedir), (0.7, "tocar"),
             (1.2, contestar), (0.8, soltar), (2.6, avisar), (1.2, callar)]
    for duracion, accion in guion:
        if callable(accion):
            accion()
        for _ in range(round(duracion / dt)):
            paso(dt)
            cuadro = foto()
            cuadros.append(puntero(cuadro) if accion == "tocar" else cuadro)
    guardar_gif_color(cuadros, int(dt * 1000), carpeta / "isla.gif", ancho=960)
    barra.apagar()
    b.time = time
    reloj.activos.clear()
    reloj.timer = timer_original  # los ajustes vuelven a animarse solos
    barra.deleteLater()
    app.processEvents()


def semana(app, idioma, carpeta):
    """Tu semana con Claude: el GIF con las ocho historias, la pantalla de compartir y la imagen que sale de ahí. La
    cuenta la Dynamic Island, como viene de fábrica. El tiempo se avanza a mano, igual que en isla()."""
    import animacion
    import mascota as m
    import wrapped
    from PyQt6.QtCore import Qt

    reloj = animacion._reloj()
    virtual = [1000.0]

    class Quieto:
        def start(self, *a): pass
        def stop(self): pass
        def interval(self): return 0
        def setInterval(self, *a): pass

    class Hora:
        monotonic = staticmethod(lambda: virtual[0])

    reloj.timer.stop()
    timer_original, reloj.timer = reloj.timer, Quieto()
    tiempo_original, wrapped.time = wrapped.time, Hora
    ventana = wrapped.Ventana({**m.cargar_config(), "mascota": False})
    ventana.timer.stop()
    ventana.timer, ventana.quieta = Quieto(), False
    ventana.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    ventana.resize(900, 740)
    ventana.show()
    ventana.mostrar(datos_ejemplo.semana(idioma))

    def correr(segundos, dt, cuadros=None):
        for _ in range(round(segundos / dt)):
            virtual[0] += dt
            for resorte in list(reloj.activos):
                resorte.avanzar(dt)
            if cuadros is not None:
                cuadros.append(qimagen_a_pil(ventana.grab().toImage()))

    cuadros, dt = [], 0.06
    correr(0.6, dt)  # que el GIF no arranque con la hoja vacía
    for i in range(len(ventana.h.lista)):
        ventana.ir_a(i)
        correr(3.0 if ventana.h.lista[i] == "resumen" else 2.1, dt, cuadros)
    guardar_gif_color(cuadros, int(dt * 1000), carpeta / "semana.gif", ancho=760)
    ventana.h.isla.viva.proximo_parpadeo = 1e9  # que la foto no salga parpadeando
    correr(2, dt)
    guardar_png(qimagen_a_pil(ventana.grab().toImage()), carpeta / "semana-compartir.png")
    foto = qimagen_a_pil(ventana.h.imagen())
    guardar_png(foto.resize((720, 900), Image.LANCZOS), carpeta / "semana-imagen.png")
    ventana.close()
    ventana.deleteLater()
    app.processEvents()
    wrapped.time = tiempo_original
    reloj.activos.clear()
    reloj.timer = timer_original


def qt_capturas():
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication

    app = QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    sin_red()
    import ajustes
    import idiomas
    import instalador
    import mascota as m
    import paneles
    from idiomas import t

    m.Sonidos.tocar = lambda self, *a, **k: None  # las capturas muestran el sonido prendido, pero nunca suena

    def esperar(condicion, segundos):
        fin = time.time() + segundos
        while time.time() < fin and not condicion():
            app.processEvents()
            time.sleep(0.02)
        for _ in range(30):  # que terminen los resortes
            app.processEvents()
            time.sleep(0.02)
        listo = bool(condicion())
        if not listo and segundos >= 5:  # las de 1 s son solo una pausa, no esperan nada
            print(f"   ¡ojo! pasaron {segundos} s y no estuvo listo: la captura puede salir incompleta")
        return listo

    def abrir(config, tema="oscuro", estilo="clasico"):
        # como queda recién instalada: la mascota apagada y los avisos en la isla
        base = {"mascota": False, "avisos_en": "isla", "sonido": True, "volumen": 70, "aspecto": {"estilo": "clasico", "cabeza": "chispa"}}
        base.update(config)
        (casa / ".wavemascot" / "config.json").write_text(json.dumps(base))
        # La ventana de vidrio: fuera de pantalla Windows no da el desenfoque, así que se pinta como si lo
        # diera y el desenfoque lo pone ventana_con_sombra (con el escritorio de mentira detrás).
        paneles.VIDRIO = True
        ajustes.aplicar_tema(tema, estilo)
        win = ajustes.Ajustes()
        paneles.VIDRIO = True
        ajustes.aplicar_tema(tema, estilo)
        win.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        win.resize(1080, 760)
        win.show()
        esperar(lambda: False, 0.4)
        return win

    def cerrar(win):
        win.timer_guardar.stop()  # nunca guardar, ni siquiera en la carpeta temporal
        win.close()
        win.deleteLater()
        app.processEvents()

    def guardar(win, ruta):
        guardar_png(ventana_con_sombra(qimagen_a_pil(win.grab().toImage(), alfa=True), 2), ruta)

    nombres = list(ajustes.PAGINAS)  # avisos, isla, uso, proyectos, mascota, general
    # "Abrir al iniciar Windows" como queda después de instalar (prendido), sin mirar tu carpeta de Inicio
    import bandeja
    bandeja.ACCESO_INICIO = casa / "Inicio" / "WaveMascot.lnk"
    bandeja.ACCESO_INICIO.parent.mkdir(parents=True, exist_ok=True)
    bandeja.ACCESO_INICIO.touch()
    # Y los tres programas conectados, como quedan después de instalar
    import agentes
    copia = instalador.esta_instalacion()
    for carpeta in (".claude", ".codex", ".cursor"):
        (casa / carpeta).mkdir(exist_ok=True)
    instalador.escribir_json(casa / ".claude" / "settings.json", instalador.agregar_hooks({}, *copia)[0])
    instalador.conectar_codex(*copia)
    for agente in ("codex", "cursor"):
        agentes.marcar_visto(agente)
    datos_ejemplo.historia(PROYECTOS, time.time())
    datos_ejemplo.limites(casa, time.time())
    for idioma in [ARGS["idioma"]] if "idioma" in ARGS else IDIOMAS:
        print("Idioma", idioma)
        idiomas.usar(idioma)
        carpeta = DOCS / "capturas" / idioma
        carpeta.mkdir(parents=True, exist_ok=True)

        if toca("isla") or toca("lisa"):
            (casa / ".wavemascot" / "config.json").write_text(json.dumps(
                {"sonido": False, "volumen": 0, "idioma": idioma, "aspecto": {"estilo": "clasico"}}))
            isla(app, idioma, carpeta, esperar)

        if toca("semana"):
            (casa / ".wavemascot" / "config.json").write_text(json.dumps({"sonido": False, "volumen": 0, "idioma": idioma}))
            semana(app, idioma, carpeta)

        if toca("avisos"):
            botones = {"listo": ["enfocar"], "permiso": ["permitir", "denegar", "enfocar"]}
            for estado in ESTADOS:
                mensaje = ajustes.AUTOMATICO[estado]
                mensaje = t(mensaje, herramienta="Bash") if "{" in mensaje else t(mensaje)
                meta = " · ".join(x for x in ["2 min 05 s" if estado == "listo" else "", t("mi-proyecto"),
                                               t("Título del chat")] if x)
                aviso_gif(m, estado, mensaje, t(ajustes.RESUMEN_EJEMPLO[estado]), meta, botones[estado],
                          carpeta / f"aviso-{estado}.gif")

        if not toca("ajustes"):
            continue
        datos_ejemplo.sesiones_de_ahora(PROYECTOS, time.time(), idioma)  # lo de hoy, para Uso
        # --- la ventana de ajustes, una captura por sección --------------------------------------
        win = abrir({"idioma": idioma, "uso": {"lapso": "7d"}})
        win.revisor.pedir = lambda *a, **k: False  # Proyectos: repositorios inventados, no se lee ninguno
        for i, nombre in enumerate(nombres):
            if nombre == "mascota":  # con la mascota prendida, abajo
                continue
            win.ir_a(i, animar=False)
            if nombre == "proyectos":
                win.proyectos.mostrar(datos_ejemplo.proyectos(time.time()))
            if nombre not in ajustes.SIN_VISTA:
                win.ver_estado("listo")
            if nombre in ajustes.DE_DATOS:
                esperar(lambda: win.uso.informe is not None and not any(r.moviendose for r in (
                    win.uso.curva.morfo, win.uso.curva.fundido, win.uso.curva.cuenta, win.uso.dona.corre,
                    win.uso.sesiones.corre, win.uso.trabajo.corre, win.uso.cache.corre,
                    win.uso.proyectos.corre)), 90)
            else:
                esperar(lambda: False, 1.2)  # deja que la vista previa entre y muestre el cartel
            guardar(win, carpeta / f"ajustes-{nombre}.png")
        cerrar(win)

        win = abrir({"idioma": idioma, "mascota": True, "avisos_en": "las_dos"})
        win.ir_a(nombres.index("mascota"), animar=False)
        win.ver_estado("listo")
        esperar(lambda: False, 1.2)
        guardar(win, carpeta / "ajustes-mascota.png")
        cerrar(win)

        # --- el tema claro ---------------------------------------------------------------------------
        win = abrir({"idioma": idioma, "tema": "claro"}, "claro")
        win.ir_a(nombres.index("isla"), animar=False)
        esperar(lambda: False, 1.2)
        guardar(win, carpeta / "ajustes-claro.png")
        cerrar(win)


if __name__ == "__main__":
    os.environ.setdefault("QT_SCALE_FACTOR", "2")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # nada en pantalla
    if os.name == "nt":  # sin pantalla, Qt no encuentra solo las fuentes de Windows
        os.environ.setdefault("QT_QPA_FONTDIR", os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"))
    if (SOLO is None and "idioma" not in ARGS) or (SOLO and "gif" in SOLO) or "--solo-gif" in sys.argv:
        gifs_mascota()
        logo()
    if "--solo-gif" not in sys.argv and (SOLO is None or SOLO - {"gif"}):
        if "idioma" in ARGS:
            qt_capturas()
        else:  # un proceso por idioma: Qt arranca limpio cada vez
            import subprocess
            partes = [f"--solo={','.join(sorted(SOLO - {'gif'}))}"] if SOLO else []
            for idioma in IDIOMAS:
                subprocess.run([sys.executable, "-u", __file__, f"--idioma={idioma}", *partes], check=True)
    print("listo. carpeta temporal:", casa, flush=True)
    os._exit(0)  # sin esperar a que Python desarme Qt al salir (a veces se cae ahí, ya con todo guardado)
