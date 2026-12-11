"""Interfaz arcade en Tkinter. Los dibujos se generan a partir de matrices de píxeles."""

import math
import random
import time
import tkinter as tk
from tkinter import font as tkfont

import game_logic

def _a_rgb(color):
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)

def mezclar(color1, color2, t):
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = _a_rgb(color1)
    r2, g2, b2 = _a_rgb(color2)
    return "#%02X%02X%02X" % (round(r1 + (r2 - r1) * t),
                              round(g1 + (g2 - g1) * t),
                              round(b1 + (b2 - b1) * t))

def _es_claro(color):
    r, g, b = _a_rgb(color)
    return (0.299 * r + 0.587 * g + 0.114 * b) > 150

BG = "#16152B"
BG2 = "#1E1B3A"
LADRILLO = "#26224A"
BG_MENU = "#1A1530"
LADRILLO_MENU = "#282147"
MORADO = "#6A00FF"
DORADO = "#FFD700"
NARANJA = "#FF9800"
CIAN = "#00E5FF"
CORAL = "#FF3366"
GRIS = "#5E578C"
GRIS_OSC = "#46406E"
NEGRO = "#0B0A1A"
TEXTO = "#FFFFFF"
MUTED = "#B9B2E6"
AZUL_BTN = "#00A8E8"
VERDE_BTN = "#2ECC71"
MAGENTA_BTN = "#E91E63"
ROJO_BTN = "#E53935"

MARCO = mezclar(MORADO, MUTED, 0.45)
BARRA = mezclar(BG, GRIS_OSC, 0.35)

CARD = BG2
BORDER = GRIS_OSC
VERDE = DORADO
AMBAR = CORAL
FUENTE = "Courier New"

MAX_NOMBRE = 12

def iniciar_fuente(root):
    global FUENTE
    try:
        familias = set(tkfont.families(root))
    except tk.TclError:
        return
    for nombre in ("Consolas", "Courier New", "Fixedsys", "DejaVu Sans Mono", "Liberation Mono"):
        if nombre in familias:
            FUENTE = nombre
            return

_fuentes = {}

def fuente(tam):
    tam = max(7, int(tam))
    clave = (FUENTE, tam)
    if clave not in _fuentes:
        _fuentes[clave] = tkfont.Font(family=FUENTE, size=-tam, weight="bold")
    return _fuentes[clave]

def normalizar_nombre(texto, defecto="PLAYER"):
    try:
        limpio = "".join(ch for ch in str(texto) if ch.isprintable() and ch not in "|\"'")
        limpio = " ".join(limpio.split()).upper()[:MAX_NOMBRE].strip()
    except (TypeError, ValueError):
        limpio = ""
    if limpio == "":
        return defecto
    return limpio

def dibujar_matriz_pixel(canvas, matriz, paleta, x, y, escala, tag="", atenuar=0.0):
    if isinstance(matriz, str):
        matriz = matriz.split("\n")
    for r, fila in enumerate(matriz):
        i = 0
        n = len(fila)
        while i < n:
            ch = fila[i]
            if ch in paleta:
                j = i
                while j + 1 < n and fila[j + 1] == ch:
                    j += 1
                color = paleta[ch]
                if atenuar:
                    color = mezclar(color, BG, atenuar)
                canvas.create_rectangle(x + i * escala, y + r * escala,
                                        x + (j + 1) * escala, y + (r + 1) * escala,
                                        fill=color, outline="", tags=tag)
                i = j + 1
            else:
                i += 1

def con_contorno(matriz, car="K"):
    alto = len(matriz)
    ancho = max(len(f) for f in matriz)
    lleno = set()
    for r, fila in enumerate(matriz):
        for c, ch in enumerate(fila):
            if ch not in ". ":
                lleno.add((r, c))
    salida = []
    for r in range(-1, alto + 1):
        fila = ""
        for c in range(-1, ancho + 1):
            if (r, c) in lleno:
                fila += matriz[r][c]
            elif any((r + dr, c + dc) in lleno for dr in (-1, 0, 1) for dc in (-1, 0, 1)):
                fila += car
            else:
                fila += "."
        salida.append(fila)
    return salida

def _tinta(filas, letras):
    salida = []
    for r, fila in enumerate(filas):
        letra = letras[min(r, len(letras) - 1)]
        salida.append(fila.replace("#", letra))
    return salida

GLIFOS = {
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": [".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "#...#", ".###."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
}

def _filas_palabra(texto):
    filas = [""] * 7
    for n, letra in enumerate(texto):
        glifo = GLIFOS[letra]
        for r in range(7):
            filas[r] += glifo[r] + ("." if n < len(texto) - 1 else "")
    return filas

def _filas_x(n=9):
    filas = []
    for r in range(n):
        filas.append("".join("#" if (abs(r - c) <= 1 or abs(r + c - (n - 1)) <= 1) else "."
                             for c in range(n)))
    return filas

def _filas_o(n=9):
    centro = (n - 1) / 2.0
    filas = []
    for r in range(n):
        filas.append("".join("#" if 2.3 <= math.hypot(r - centro, c - centro) <= 4.55 else "."
                             for c in range(n)))
    return filas

FILAS_X = _filas_x()
FILAS_O = _filas_o()

PAL_LOGO = {"A": DORADO, "B": "#FFB300", "C": NARANJA, "K": "#2A1A00",
            "x": "#8FF6FF", "X": CIAN, "o": "#FF7A99", "O": CORAL}
_GRADIENTE = ["A", "A", "A", "B", "B", "C", "C"]
LOGO_TRES = con_contorno(_tinta(_filas_palabra("TRES"), _GRADIENTE))
LOGO_EN = con_contorno(_tinta(_filas_palabra("EN"), _GRADIENTE))
LOGO_RAYA = con_contorno(_tinta(_filas_palabra("RAYA"), _GRADIENTE))
LOGO_X = con_contorno(_tinta(FILAS_X, ["x", "x", "x", "x", "X", "X", "X", "X", "X"]))
LOGO_O = con_contorno(_tinta(FILAS_O, ["o", "o", "o", "o", "O", "O", "O", "O", "O"]))

ICONOS = {
    "joystick": ([
        '....RRRR....', '...RrRRRR...', '...RrRRRR...', '....RRRR....',
        '.....GG.....', '.....GG.....', '.....GG.....', '..BBBBBBBB..',
        '.BBBBBBBBBD.', '.BBBBBBBBBD.', '..DDDDDDDD..',
    ],
        {"R": "#FF4D4D", "r": "#FFB3B3", "G": "#D8D8F0", "B": "#F2F2FF", "D": "#9A94C8"}),
    "red": ([
        '...WWWWWW...', '...WddddW...', '...WddddW...', '...WWWWWW...',
        '.....WW.....', 'WWWWWWWWWWWW', 'W....WW....W', 'W....WW....W',
        'WWW.WWWW.WWW', 'WdW.WddW.WdW', 'WWW.WWWW.WWW',
    ],
        {"W": "#FFFFFF", "d": "#9AD8F0"}),
    "puerta": ([
        '.WWWWWWWW.', '.W......W.', '.W......W.', '.W....W.W.',
        '.W......W.', '.W......W.', '.W......W.', '.W......W.',
        '.W......W.', 'WWWWWWWWWW',
    ],
        {"W": "#FFFFFF"}),
}

MASCOTA_A = [
    '.....KKKKKK.....', '...KKPPPPPPKK...', '..KPPPPPPPPPPK..', '.KPPPPPPPPPPPPK.',
    '.KrrrrrrrrrrrrK.', '.KSSSSSSSSSSSSK.', '.KSSDDSSSSDDSSK.', '.KSSDDSSSSDDSSK.',
    '.KSSSSSSSSSSSSK.', '.KSSSSDDDDSSSSK.', '..KKSSSSSSSSKK..', '...KKWWWWWWKK...',
    '..KDWWWWWWWWDK..', '.KGGGGGGGGGGGGK.', '.KGBGGGGGGGGRGK.', '..KKDDDDDDDDKK..',
    '...KDDKKKKDDK...', '...KKK....KKK...',
]
PAL_A = {"K": "#14101F", "P": "#FF7FB2", "r": "#D94F8A", "S": "#FFD6B0", "D": "#222233",
         "W": "#F5F5FF", "G": "#9A94C8", "B": "#2E9BFF", "R": "#FF4D4D"}

MASCOTA_B = [
    '.....KKKKKK.....', '...KKRRRRRRKK...', '..KRRRRKKRRRRK..', '.KRRRRRKKRRRRRK.',
    '.KRRRRRKKRRRRRK.', '.KRKWWWKKWWWKRK.', '.KRKWWWRRWWWKRK.', '.KRRKKKRRKKKRRK.',
    '.KRRRRRKKRRRRRK.', '.KRRRRRKKRRRRRK.', '..KKRRRRRRRRKK..', '...KKBBBBBBKK...',
    '..KRBBBBBBBBRK..', '.KGGGGGGGGGGGGK.', '.KGyGGGGGGGGgGK.', '..KKBBBBBBBBKK..',
    '...KRRKKKKRRK...', '...KKK....KKK...',
]
PAL_B = {"K": "#14101F", "R": "#E53935", "W": "#FFFFFF", "B": "#2E5BFF", "G": "#9A94C8",
         "y": "#FFD700", "g": "#00E5FF"}

CORAZON = [
    '.KK.KK.', 'KRRKRRK', 'KRWRRRK', 'KRRRRRK',
    '.KRRRK.', '..KRK..', '...K...',
]
PAL_CORAZON = {"K": "#14101F", "R": CORAL, "W": "#FFC2D1"}

FANTASMA = [
    '..KKKKKK..', '.KGGGGGGK.', 'KGGGGGGGGK', 'KGWWGGWWGK',
    'KGWKGGWKGK', 'KGGGGGGGGK', 'KGGGGGGGGK', 'KGKGKKGKGK',
    '.K.K..K.K.',
]

INVASOR = [
    '..K.....K..', '...K...K...', '..KKKKKKK..', '.KK.KKK.KK.',
    'KKKKKKKKKKK', 'K.KKKKKKK.K', 'K.K.....K.K', '...KK.KK...',
]

PAL_EMO = {"K": "#2A1700", "Y": "#FFD93B", "L": "#FFF1A0", "E": "#3A2200", "W": "#FFFFFF",
           "R": "#FF5A4D", "P": "#FF8F70", "B": "#4FC3FF", "O": "#FF7A00", "T": "#FF6F7E",
           "S": "#FFC83D", "s": "#D88F1A", "U": "#3A7BFF"}

EMOTICONES = [
    [
        '.....KKKKKK.....', '...KKYYYYYYKK...', '..KYYLLYYYYYYK..', '.KYYYYYYYYYYYYK.',
        '.KYYEEYYYYEEYYK.', 'KYYYEEYYYYEEYYYK', 'KYYYEEYYYYEEYYYK', 'KYYYYYYYYYYYYYYK',
        'KYYYYYYYYYYYYYYK', 'KYYEYYYYYYYYEYYK', 'KYYYEYYYYYYEYYYK', '.KYYYEEEEEEYYYK.',
        '.KYYYYYYYYYYYYK.', '..KYYYYYYYYYYK..', '...KKYYYYYYKK...', '.....KKKKKK.....',
    ],
    [
        '.....KKKKKK.....', '...KKRRRRRRKK...', '..KRRRRRRRRRRK..', '.KREERRRRRREERK.',
        '.KRREERRRREERRK.', 'KRRRREERREERRRRK', 'KRRRRRRRRRRRRRRK', 'KRRRREERREERRRRK',
        'KRRRREERREERRRRK', 'KRRRRRRRRRRRRRRK', 'KRRRREEEEEERRRRK', '.KRRERRRRRRERRK.',
        '.KRRRRRRRRRRRRK.', '..KRRRRRRRRRRK..', '...KKRRRRRRKK...', '.....KKKKKK.....',
    ],
    [
        '.....KKKKKK.....', '...KKYYYYYYKK...', '..KYYYYYYYYBYK..', '.KYYYYYYYYYBBYK.',
        '.KYYYYYYYYYYYYK.', 'KYYYEEYYYYEEYYYK', 'KYYEYYEYYEYYEYYK', 'KYBYYYYYYYYYYBYK',
        'KYBYYYYYYYYYYBYK', 'KYBYEEEEEEEEYBYK', 'KYYYEWWWWWWEYYYK', '.KYYETTTTTTEYYK.',
        '.KYYYEEEEEEYYYK.', '..KYYYYYYYYYYK..', '...KKYYYYYYKK...', '.....KKKKKK.....',
    ],
    [
        '.....KKKKKK.....', '...KKYYYYYYKK...', '..KYYYYYYYYYYK..', '.KYYYYYYYYYYYYK.',
        '.KYYOYYYYYYOYYK.', 'KYYOOOYYYYOOOYYK', 'KYOOOOOYYOOOOOYK', 'KYYOOOYYYYOOOYYK',
        'KYYOYOYYYYOYOYYK', 'KYYYYYYYYYYYYYYK', 'KYYYEEEEEEEEYYYK', '.KYYYEEEEEEYYYK.',
        '.KYYYYETTEYYYYK.', '..KYYYYYYYYYYK..', '...KKYYYYYYKK...', '.....KKKKKK.....',
    ],
    [
        '................', '.......KK.......', '......KSSK......', '......KSSK......',
        '......KSSK......', '......KSSK......', '....KKKSSKKKKKKK', 'KKKKKSSSSSSSSSSK',
        'KUUUKSSSSSSSSSSK', 'KUUUKSSSSssssssK', 'KUUUKSSSSSSSSSSK', 'KUUUKSSSSssssssK',
        'KUUUKSSSSSSSSSSK', 'KUUUKSSSSssssssK', 'KUUUKSSSSSSSSSSK', 'KKKKKKKKKKKKKKKK',
    ],
    [
        '.....KKKKKK.....', '...KKYYYYYYKK...', '..KYYYYYYYYYYK..', '.KYYYYYYYYYYYYK.',
        '.KYYEEYYYYEEYYK.', 'KYYEYYEYYEYYEYYK', 'KYYYYYYYYYYYYYYK', 'KYPPYYYYYYYYPPYK',
        'KYPPYYYYYYYYPPYK', 'KYYYEEEEEEEEYYYK', 'KYYYEWWWWWWEYYYK', '.KYYYEWWWWEYYYK.',
        '.KYYYYEEEEYYYYK.', '..KYYYYYYYYYYK..', '...KKYYYYYYKK...', '.....KKKKKK.....',
    ],
]

def dibujar_icono(c, nombre, x, y, p, tag=""):
    matriz, paleta = ICONOS[nombre]
    dibujar_matriz_pixel(c, matriz, paleta, x, y, p, tag)

def poligono_chaflan(x0, y0, x1, y1, ch):
    return [x0 + ch, y0, x1 - ch, y0, x1, y0 + ch, x1, y1 - ch,
            x1 - ch, y1, x0 + ch, y1, x0, y1 - ch, x0, y0 + ch]

def biselado(c, x0, y0, x1, y1, relleno, borde=NEGRO, ch=4, grosor=2, tag=""):
    c.create_polygon(poligono_chaflan(x0, y0, x1, y1, ch), fill=borde, outline="", tags=tag)
    c.create_polygon(poligono_chaflan(x0 + grosor, y0 + grosor, x1 - grosor, y1 - grosor,
                                      max(1, ch - 1)),
                     fill=relleno, outline="", tags=tag)
    luz = mezclar(relleno, "#FFFFFF", 0.28)
    sombra = mezclar(relleno, "#000000", 0.35)
    bw = max(2, int(min(x1 - x0, y1 - y0) * 0.05))
    a, b = x0 + grosor, y0 + grosor
    d, e = x1 - grosor, y1 - grosor
    c.create_rectangle(a + ch, b, d - ch, b + bw, fill=luz, outline="", tags=tag)
    c.create_rectangle(a, b + ch, a + bw, e - ch, fill=luz, outline="", tags=tag)
    c.create_rectangle(a + ch, e - bw, d - ch, e, fill=sombra, outline="", tags=tag)
    c.create_rectangle(d - bw, b + ch, d, e - ch, fill=sombra, outline="", tags=tag)

def remache(c, x, y, r, color, tag=""):
    c.create_rectangle(x - r - 1, y - r - 1, x + r + 1, y + r + 1, fill=NEGRO, outline="", tags=tag)
    c.create_rectangle(x - r, y - r, x + r, y + r, fill=color, outline="", tags=tag)
    c.create_rectangle(x - r, y - r, x, y, fill=mezclar(color, "#FFFFFF", 0.55), outline="", tags=tag)

def chispa(c, x, y, r, color, tag=""):
    u = max(1, r // 3)
    c.create_rectangle(x - u, y - r, x + u, y + r, fill=color, outline="", tags=tag)
    c.create_rectangle(x - r, y - u, x + r, y + u, fill=color, outline="", tags=tag)
    c.create_rectangle(x - u, y - u, x + u, y + u, fill="#FFFFFF", outline="", tags=tag)

def dibujar_pixeles(c, filas, x, y, p, color, contorno=None, sombra=None, tag=""):
    corridas = []
    for r, fila in enumerate(filas):
        i = 0
        while i < len(fila):
            if fila[i] == "#":
                inicio = i
                while i < len(fila) and fila[i] == "#":
                    i += 1
                corridas.append((r, inicio, i))
            else:
                i += 1
    o = max(1, p // 3)
    if sombra is not None:
        d, color_s = sombra
        for r, a, b in corridas:
            c.create_rectangle(x + a * p + d - o, y + r * p + d - o,
                               x + b * p + d + o, y + (r + 1) * p + d + o,
                               fill=color_s, outline="", tags=tag)
    if contorno is not None:
        for r, a, b in corridas:
            c.create_rectangle(x + a * p - o, y + r * p - o, x + b * p + o, y + (r + 1) * p + o,
                               fill=contorno, outline="", tags=tag)
    for r, a, b in corridas:
        c.create_rectangle(x + a * p, y + r * p, x + b * p, y + (r + 1) * p,
                           fill=color, outline="", tags=tag)

def texto_sombra(c, x, y, texto, tam, color, anchor="center", dx=2, tag=""):
    f = fuente(tam)
    c.create_text(x + dx, y + dx, text=texto, font=f, fill=NEGRO, anchor=anchor, tags=tag)
    c.create_text(x, y, text=texto, font=f, fill=color, anchor=anchor, tags=tag)

def texto_segmentos(c, cx, cy, segmentos, tam, ancho_max, tag="", dx=2):
    tam = int(tam)
    while tam > 8:
        if sum(fuente(tam).measure(t) for t, _ in segmentos) <= ancho_max:
            break
        tam -= 1
    f = fuente(tam)
    x = cx - sum(f.measure(t) for t, _ in segmentos) / 2.0
    for texto, color in segmentos:
        c.create_text(x + dx, cy + dx, text=texto, font=f, fill=NEGRO, anchor="w", tags=tag)
        c.create_text(x, cy, text=texto, font=f, fill=color, anchor="w", tags=tag)
        x += f.measure(texto)

class LienzoArcade(tk.Canvas):

    COLOR_ARRIBA = BG
    COLOR_LADRILLO = LADRILLO

    def __init__(self, padre, **opciones):
        tk.Canvas.__init__(self, padre, bg=self.COLOR_ARRIBA, highlightthickness=0, bd=0, **opciones)
        self.ancho = 960
        self.alto = 660
        self.k = 1.0
        self._vivo = True
        self._listo = False
        self._pend = set()
        self._id_redib = None
        self.bind("<Configure>", self._al_cambiar)

    def _despues(self, ms, funcion, *args):
        ident = [None]

        def ejecutar():
            self._pend.discard(ident[0])
            if self._vivo:
                try:
                    funcion(*args)
                except tk.TclError:
                    pass
        ident[0] = self.after(ms, ejecutar)
        self._pend.add(ident[0])
        return ident[0]

    def _cancelar(self, ident):
        if ident is None:
            return
        try:
            self.after_cancel(ident)
        except tk.TclError:
            pass
        self._pend.discard(ident)

    def destroy(self):
        self._vivo = False
        for ident in list(self._pend):
            try:
                self.after_cancel(ident)
            except tk.TclError:
                pass
        self._pend.clear()
        tk.Canvas.destroy(self)

    def _al_cambiar(self, evento):
        if evento.width < 50 or evento.height < 50:
            return
        self.ancho = evento.width
        self.alto = evento.height
        self._cancelar(self._id_redib)
        self._id_redib = self._despues(40, self._reconstruir)

    def _reconstruir(self):
        self._id_redib = None
        self.k = min(self.ancho / 960.0, self.alto / 660.0)
        self.delete("all")
        self.dibujar_fondo()
        self.dibujar_contenido()
        self._listo = True

    def dibujar_contenido(self):
        pass

    def dibujar_fondo(self):
        w, h, k = self.ancho, self.alto, self.k
        bandas = 28
        for i in range(bandas):
            t = i / float(bandas - 1)
            self.create_rectangle(0, h * i / bandas, w, h * (i + 1) / bandas + 1,
                                  fill=mezclar(self.COLOR_ARRIBA, "#4A1A9C", (t ** 1.6) * 0.75),
                                  outline="", tags="fondo")
        bh = max(18, int(30 * k))
        bw = bh * 2
        x_ini, x_fin = w * 0.035, w * 0.965
        fila = 0
        y = 0
        while y < h:
            x = x_ini - ((bw // 2) if fila % 2 else 0)
            t = (y / float(h)) ** 1.6 * 0.75
            color = mezclar(self.COLOR_LADRILLO, mezclar(self.COLOR_ARRIBA, "#4A1A9C", t), 0.4)
            while x < x_fin:
                xa, xb = max(x, x_ini), min(x + bw, x_fin)
                if xb - xa > 3:
                    self.create_rectangle(xa + 1, y + 1, xb - 1, y + bh - 1, fill=color,
                                          outline=mezclar(color, self.COLOR_ARRIBA, 0.5),
                                          width=2, tags="fondo")
                x += bw
            y += bh
            fila += 1
        lado = w * 0.035
        for x0, x1 in ((0, lado), (w - lado, w)):
            self.create_rectangle(x0, 0, x1, h, fill=GRIS_OSC, outline="", tags="fondo")
            self.create_rectangle(x0 + lado * 0.28, 0, x1 - lado * 0.28, h,
                                  fill=mezclar(GRIS_OSC, NEGRO, 0.4), outline="", tags="fondo")
            for fy in (0.03, 0.34, 0.66, 0.97):
                remache(self, (x0 + x1) / 2, h * fy, max(3, int(5 * k)), DORADO, "fondo")
        for fx, fy, r, color in ((0.10, 0.25, 12, DORADO), (0.90, 0.33, 12, DORADO),
                                 (0.075, 0.62, 7, "#FFE97A"), (0.93, 0.70, 7, "#FFE97A"),
                                 (0.17, 0.12, 5, "#FFE97A"), (0.84, 0.10, 5, "#FFE97A")):
            chispa(self, w * fx, h * fy, max(3, int(r * k)), color, "fondo")
        azar = random.Random(7)
        for _ in range(26):
            x = azar.uniform(w * 0.05, w * 0.95)
            y = azar.uniform(h * 0.1, h * 0.95)
            lado_c = max(2, int(azar.choice((3, 4, 5)) * k))
            self.create_rectangle(x, y, x + lado_c, y + lado_c, outline="", tags="fondo",
                                  fill=azar.choice((DORADO, CIAN, CORAL, "#FFFFFF")))

class BotonArcade(tk.Canvas):

    def __init__(self, padre, texto, comando, color, ancho=300, alto=46,
                 icono=None, tam_fuente=16, fondo=None, numero=None):
        if color is None or color.upper() == TEXTO:
            color = GRIS
        if fondo is None:
            try:
                fondo = padre.cget("bg")
            except tk.TclError:
                fondo = BG2
        tk.Canvas.__init__(self, padre, width=int(ancho), height=int(alto), bg=fondo,
                           highlightthickness=0, bd=0, cursor="hand2")
        self.texto = texto
        self.comando = comando
        self.color = color
        self.icono = icono
        self.numero = numero
        self.tam_fuente = tam_fuente
        self.ancho_b = int(ancho)
        self.alto_b = int(alto)
        self.activo = True
        self._hover = False
        self._pres = False
        self.bind("<Enter>", self._entrar)
        self.bind("<Leave>", self._salir)
        self.bind("<ButtonPress-1>", self._pulsar)
        self.bind("<ButtonRelease-1>", self._soltar)
        self.dibujar()

    def redimensionar(self, ancho, alto, tam_fuente):
        self.ancho_b, self.alto_b, self.tam_fuente = int(ancho), int(alto), int(tam_fuente)
        self.config(width=self.ancho_b, height=self.alto_b)
        self.dibujar()

    def activar(self, activo):
        self.activo = bool(activo)
        self.config(cursor="hand2" if self.activo else "")
        self.dibujar()

    def _entrar(self, evento):
        self._hover = True
        self.dibujar()

    def _salir(self, evento):
        self._hover = False
        self._pres = False
        self.dibujar()

    def _pulsar(self, evento):
        if self.activo:
            self._pres = True
            self.dibujar()

    def _soltar(self, evento):
        era = self._pres
        self._pres = False
        self.dibujar()
        dentro = 0 <= evento.x < self.ancho_b and 0 <= evento.y < self.alto_b
        if era and self.activo and dentro and self.comando is not None:
            self.comando()                  # puede destruir este widget: nada después

    def dibujar(self):
        self.delete("all")
        w, h = self.ancho_b, self.alto_b
        prof = max(4, int(h * 0.11))
        if not self.activo:
            cara = mezclar(self.color, BG, 0.6)
        elif self._pres:
            cara = mezclar(self.color, "#000000", 0.14)
        elif self._hover:
            cara = mezclar(self.color, "#FFFFFF", 0.2)
        else:
            cara = self.color
        d = 3 if self._pres else 0
        self.create_polygon(poligono_chaflan(0, prof, w, h, 5),
                            fill=mezclar(self.color, NEGRO, 0.6), outline="")
        biselado(self, 0, d, w, h - prof + d, cara, borde=NEGRO, ch=5, grosor=2)
        cy = (d + h - prof + d) / 2.0
        alto_util = h - prof
        claro = _es_claro(self.color)
        tinta = BG2 if claro else TEXTO
        if not self.activo:
            tinta = MUTED
        x = 14
        if self.numero is not None:
            lado = alto_util * 0.74
            biselado(self, x, cy - lado / 2, x + lado, cy + lado / 2,
                     mezclar(cara, NEGRO, 0.5), borde=NEGRO, ch=3, grosor=2)
            texto_sombra(self, x + lado / 2, cy, str(self.numero),
                         int(self.tam_fuente * 1.15), DORADO, dx=2)
            x += lado + 12
        if self.icono is not None:
            matriz, paleta = ICONOS[self.icono]
            p = max(2, int(alto_util * 0.62 / len(matriz)))
            dibujar_matriz_pixel(self, matriz, paleta, x, cy - len(matriz) * p / 2.0, p)
            x += len(matriz[0]) * p + 12
        if self.numero is not None or self.icono is not None:
            if claro:
                self.create_text(x, cy, text=self.texto, font=fuente(self.tam_fuente),
                                 fill=tinta, anchor="w")
            else:
                texto_sombra(self, x, cy, self.texto, self.tam_fuente, tinta, anchor="w")
        elif claro:
            self.create_text(w / 2.0, cy, text=self.texto, font=fuente(self.tam_fuente), fill=tinta)
        else:
            texto_sombra(self, w / 2.0, cy, self.texto, self.tam_fuente, tinta)

def boton(padre, texto, comando, color=GRIS, ancho=300, alto=46):
    return BotonArcade(padre, texto, comando, color, ancho=ancho, alto=alto)

def activar_boton(btn, activo=True):
    if hasattr(btn, "activar"):
        btn.activar(activo)
        return
    try:
        btn.config(state="normal" if activo else "disabled")
    except tk.TclError:
        pass

class _LienzoFormulario(LienzoArcade):
    def __init__(self, padre):
        LienzoArcade.__init__(self, padre)
        self.ventana = None

    def dibujar_contenido(self):
        if self.ventana is not None:
            self.create_window(self.ancho / 2.0, self.alto / 2.0, window=self.ventana,
                               anchor="center", tags="ventana")

def crear_formulario(padre, titulo, subtitulo=""):
    marco = tk.Frame(padre, bg=BG)
    marco.pack(fill="both", expand=True)
    lienzo = _LienzoFormulario(marco)
    lienzo.pack(fill="both", expand=True)

    exterior = tk.Frame(lienzo, bg=NEGRO, padx=3, pady=3)
    medio = tk.Frame(exterior, bg=MORADO, padx=4, pady=4)
    medio.pack()
    caja = tk.Frame(medio, bg=CARD, padx=34, pady=24)
    caja.pack()
    tk.Frame(caja, width=420, height=1, bg=CARD).pack()

    tk.Label(caja, text=titulo, bg=CARD, fg=DORADO, font=(FUENTE, 24, "bold")).pack()
    if subtitulo:
        tk.Label(caja, text=subtitulo, bg=CARD, fg=MUTED,
                 font=(FUENTE, 12, "bold"), wraplength=400).pack(pady=(4, 6))
    lienzo.ventana = exterior
    return marco, caja

def campo_texto(padre, etiqueta, valor="", nombre=False, acento=MARCO):
    fondo = padre.cget("bg")
    tk.Label(padre, text=etiqueta, bg=fondo, fg=MUTED, font=(FUENTE, 10, "bold"),
             anchor="w").pack(fill="x", pady=(12, 3))
    variable = tk.StringVar(value=valor)
    entrada = tk.Entry(padre, textvariable=variable, bg=NEGRO, fg=DORADO, insertbackground=DORADO,
                       relief="flat", bd=4, justify="center", font=(FUENTE, 17, "bold"),
                       highlightthickness=3, highlightbackground=acento, highlightcolor=DORADO)
    if nombre:
        def filtrar(*_):
            actual = variable.get()
            limpio = "".join(ch for ch in actual if ch.isprintable() and ch not in "|\"'")
            limpio = limpio.upper()[:MAX_NOMBRE]
            if limpio != actual:
                variable.set(limpio)
        variable.trace_add("write", filtrar)
    entrada.variable = variable              # evita que Python borre la variable
    entrada.pack(fill="x")
    return entrada

def formulario_nombres_local(padre, al_jugar, al_volver):
    marco, caja = crear_formulario(padre, "MODO LOCAL", "Escribe los nombres (máx. %d letras)" % MAX_NOMBRE)
    ent_x = campo_texto(caja, "NOMBRE JUGADOR (X):", "", nombre=True, acento=CIAN)
    ent_o = campo_texto(caja, "NOMBRE JUGADOR (O):", "", nombre=True, acento=CORAL)

    def jugar():
        try:
            nombre_x = normalizar_nombre(ent_x.get(), "PLAYER X")
            nombre_o = normalizar_nombre(ent_o.get(), "PLAYER O")
        except (tk.TclError, ValueError):
            nombre_x, nombre_o = "PLAYER X", "PLAYER O"
        al_jugar(nombre_x, nombre_o)

    ent_x.bind("<Return>", lambda evento: ent_o.focus_set())
    ent_o.bind("<Return>", lambda evento: jugar())
    ent_x.focus_set()
    boton(caja, "¡A JUGAR!", jugar, DORADO).pack(pady=(20, 6))
    boton(caja, "VOLVER", al_volver, GRIS).pack()
    return marco

class PantallaMenu(LienzoArcade):

    COLOR_ARRIBA = BG_MENU
    COLOR_LADRILLO = LADRILLO_MENU

    def __init__(self, padre, al_local, al_servidor, al_cliente, al_salir):
        LienzoArcade.__init__(self, padre)
        self.pack(fill="both", expand=True)
        fondo = "#241D40"
        self.b_local = BotonArcade(self, "MODO LOCAL", al_local, AZUL_BTN, 420, 62,
                                   icono="joystick", tam_fuente=22, fondo=fondo, numero=1)
        self.b_crear = BotonArcade(self, "CREAR PARTIDA LAN", al_servidor, VERDE_BTN, 420, 62,
                                   icono="red", tam_fuente=22, fondo=fondo, numero=2)
        self.b_unirse = BotonArcade(self, "UNIRSE A PARTIDA LAN", al_cliente, MAGENTA_BTN, 420, 62,
                                    icono="red", tam_fuente=22, fondo=fondo, numero=3)
        self.b_salir = BotonArcade(self, "SALIR", al_salir, ROJO_BTN, 200, 50,
                                   icono="puerta", tam_fuente=20, fondo=fondo)

    def dibujar_contenido(self):
        w, h, k = self.ancho, self.alto, self.k
        barra = h * 0.03
        lado = w * 0.035
        for y0, y1 in ((0, barra), (h - barra, h)):
            self.create_rectangle(0, y0, w, y1, fill=GRIS_OSC, outline=NEGRO, width=2, tags="menu")
            for fx in (0.06, 0.2, 0.35, 0.5, 0.65, 0.8, 0.94):
                remache(self, w * fx, (y0 + y1) / 2.0, max(2, int(3 * k)), DORADO, "menu")
        self.create_rectangle(lado, barra, w - lado, h - barra, outline="#8A6A00", width=3, tags="menu")

        cx = w / 2.0
        pt = max(3, int(5 * k))
        pe = max(2, int(4 * k))
        px = max(4, int(9 * k))
        y = h * 0.055
        dibujar_matriz_pixel(self, LOGO_TRES, PAL_LOGO, cx - len(LOGO_TRES[0]) * pt / 2.0, y, pt, "menu")
        y_en = y + 8 * pt
        dibujar_matriz_pixel(self, LOGO_EN, PAL_LOGO, cx - len(LOGO_EN[0]) * pe / 2.0, y_en, pe, "menu")
        y_raya = y_en + 8 * pe
        dibujar_matriz_pixel(self, LOGO_RAYA, PAL_LOGO, cx - len(LOGO_RAYA[0]) * pt / 2.0, y_raya, pt, "menu")
        alto_logo = (y_raya + len(LOGO_RAYA) * pt) - y
        y_mid = y + alto_logo / 2.0
        ancho_texto = len(LOGO_TRES[0]) * pt
        dibujar_matriz_pixel(self, LOGO_X, PAL_LOGO, cx - ancho_texto / 2.0 - 22 * k - len(LOGO_X[0]) * px,
                             y_mid - len(LOGO_X) * px / 2.0, px, "menu")
        dibujar_matriz_pixel(self, LOGO_O, PAL_LOGO, cx + ancho_texto / 2.0 + 22 * k,
                             y_mid - len(LOGO_O) * px / 2.0, px, "menu")
        chispa(self, cx - ancho_texto / 2.0 - 8 * k, y + 6 * k, max(3, int(6 * k)), DORADO, "menu")
        chispa(self, cx + ancho_texto / 2.0 + 10 * k, y + alto_logo - 4 * k, max(3, int(6 * k)),
               "#FFE97A", "menu")
        y_logo_fin = y + alto_logo

        ps = max(4, int(8 * k))
        yo = h * 0.43
        xa = w * 0.075
        xb = xa + 16 * ps + 36 * k
        dibujar_matriz_pixel(self, MASCOTA_A, PAL_A, xa, yo, ps, "menu")
        dibujar_matriz_pixel(self, MASCOTA_B, PAL_B, xb, yo, ps, "menu")
        pc = max(3, int(5 * k))
        for hx, hy in ((xa + 12 * ps, yo - 16 * pc), (xb + 3 * ps, yo - 11 * pc),
                       ((xa + xb) / 2.0 + 8 * ps, yo - 18 * pc)):
            dibujar_matriz_pixel(self, CORAZON, PAL_CORAZON, hx, hy, pc, "menu")
        pf = max(3, int(5 * k))
        for fx, fy, col in ((0.40, 0.36, CIAN), (0.06, 0.37, CORAL), (0.43, 0.76, "#B266FF")):
            dibujar_matriz_pixel(self, FANTASMA, {"K": "#14101F", "G": col, "W": "#FFFFFF"},
                                 w * fx, h * fy, pf, "menu")
        for fx, fy in ((0.045, 0.30), (0.46, 0.30), (0.05, 0.82), (0.47, 0.60)):
            chispa(self, w * fx, h * fy, max(3, int(6 * k)), DORADO, "menu")

        bx = w * 0.715
        bh = int(62 * k)
        sep = int(16 * k)
        yb = max(y_logo_fin + 30 * k, h * 0.37)
        self.delete("ventana")
        for b in (self.b_local, self.b_crear, self.b_unirse):
            b.redimensionar(420 * k, bh, int(22 * k))
            self.create_window(bx, yb, window=b, anchor="n", tags="ventana")
            yb += bh + sep
        self.b_salir.redimensionar(200 * k, 50 * k, int(20 * k))
        self.create_window(bx, yb + 12 * k, window=self.b_salir, anchor="n", tags="ventana")

        pi = max(3, int(6 * k))
        dibujar_matriz_pixel(self, INVASOR, {"K": DORADO}, w - lado - 24 * k - 11 * pi,
                             h - barra - 24 * k - 8 * pi, pi, "menu")

        texto_sombra(self, w * 0.075, h * 0.925, "THREE CODE • UIDE", int(15 * k), DORADO,
                     anchor="w", tag="menu")
        texto_sombra(self, w * 0.075, h * 0.955, "ATAJOS: 1 · 2 · 3 ELIGEN MODO · ESC SALE",
                     int(12 * k), MUTED, anchor="w", dx=1, tag="menu")

TAG_BANNER = "banner_resultado"     # tag propio en el Canvas: se borra todo de una vez
RETRASO_BANNER = 650                # ms: primero se ve destellar la línea ganadora

_decisor_banner = None

def configurar_banner(funcion):
    global _decisor_banner
    _decisor_banner = funcion

def limpiar_banner_resultado(canvas):
    try:
        canvas.delete(TAG_BANNER)
    except tk.TclError:
        pass                         # el Canvas ya no existe

def _texto_banner_grande(c, cx, cy, texto, tam, color, acento, ancho_max, k, tag):
    tam = int(tam)
    while tam > 12 and fuente(tam).measure(texto) > ancho_max:     # se achica si no cabe
        tam -= 1
    f = fuente(tam)
    d = max(3, int(5 * k))                       # desplazamiento de la sombra sólida
    o = max(2, int(2.5 * k))                     # grosor del contorno
    for paso in range(1, d + 1):                 # sombra "maciza" en diagonal (efecto 8-bit)
        c.create_text(cx + paso, cy + paso, text=texto, font=f, fill=NEGRO, tags=tag)
    contorno = mezclar(acento, NEGRO, 0.7)
    for dx, dy in ((-o, 0), (o, 0), (0, -o), (0, o), (-o, -o), (o, -o), (-o, o), (o, o)):
        c.create_text(cx + dx, cy + dy, text=texto, font=f, fill=contorno, tags=tag)
    c.create_text(cx, cy, text=texto, font=f, fill=color, tags=tag)

def dibujar_banner_resultado(c, rect, titulo, color, acento, subtitulo, k, tag=TAG_BANNER):
    limpiar_banner_resultado(c)
    x0, y0, x1, y1 = rect
    ancho, alto = x1 - x0, y1 - y0
    ch = max(6, int(12 * k))
    cx = (x0 + x1) / 2.0

    c.create_polygon(poligono_chaflan(x0 + 7 * k, y0 + 8 * k, x1 + 7 * k, y1 + 8 * k, ch),
                     fill=NEGRO, outline="", tags=tag)
    biselado(c, x0, y0, x1, y1, mezclar(acento, NEGRO, 0.55), borde=NEGRO, ch=ch,
             grosor=max(2, int(3 * k)), tag=tag)
    m = max(5, int(8 * k))                                    # grosor del marco
    biselado(c, x0 + m, y0 + m, x1 - m, y1 - m, mezclar(BG, NEGRO, 0.45), borde=acento,
             ch=max(4, ch - m // 2), grosor=max(2, int(3 * k)), tag=tag)

    paso = max(4, int(6 * k))
    y = y0 + m + 4
    linea = mezclar(BG, NEGRO, 0.25)
    while y < y1 - m - 4:
        c.create_rectangle(x0 + m + 4, y, x1 - m - 4, y + max(1, paso // 3),
                           fill=linea, outline="", tags=tag)
        y += paso

    bloque = max(6, int(12 * k))
    for fy in (y0 + m + 6 * k, y1 - m - 6 * k - bloque * 0.5):
        x = x0 + m + 10 * k
        i = 0
        while x + bloque < x1 - m - 10 * k:
            col = acento if i % 2 == 0 else mezclar(acento, NEGRO, 0.5)
            c.create_rectangle(x, fy, x + bloque, fy + bloque * 0.5, fill=col, outline="", tags=tag)
            x += bloque + 2
            i += 1

    r = max(2, int(4 * k))
    for rx, ry in ((x0 + m / 2.0 + 2, y0 + m / 2.0 + 2), (x1 - m / 2.0 - 2, y0 + m / 2.0 + 2),
                   (x0 + m / 2.0 + 2, y1 - m / 2.0 - 2), (x1 - m / 2.0 - 2, y1 - m / 2.0 - 2)):
        remache(c, rx, ry, r, DORADO, tag)

    cy_tit = y0 + alto * 0.43
    _texto_banner_grande(c, cx, cy_tit, titulo, 50 * k, color, acento, ancho * 0.80, k, tag)
    for lado in (-1, 1):
        chispa(c, cx + lado * ancho * 0.44, cy_tit - alto * 0.12, max(3, int(6 * k)), DORADO, tag)
        chispa(c, cx + lado * ancho * 0.41, cy_tit + alto * 0.10, max(2, int(4 * k)), "#FFFFFF", tag)

    if isinstance(subtitulo, str):
        subtitulo = [(subtitulo, TEXTO)]
    if subtitulo:
        texto_segmentos(c, cx, y0 + alto * 0.68, subtitulo, 17 * k, ancho * 0.84, tag=tag, dx=2)
    texto_segmentos(c, cx, y0 + alto * 0.81, [("CLIC EN EL CARTEL PARA VER EL TABLERO", MUTED)],
                    11 * k, ancho * 0.84, tag=tag, dx=1)

_MAPA_ERRORES = {
    game_logic.MSG_CASILLA_OCUPADA: "CASILLA OCUPADA • ELIGE OTRA [1-9]",
    game_logic.MSG_NO_ES_TU_TURNO: "ESPERA EL TURNO DE TU RIVAL",
    game_logic.MSG_PARTIDA_TERMINADA: "LA RONDA YA TERMINÓ • PULSA REVANCHA",
    game_logic.MSG_FORMATO_INVALIDO: "JUGADA INVÁLIDA • ELIGE UNA CASILLA [1-9]",
}
_ESCALAS = (0.45, 0.7, 1.0, 1.3, 1.15, 1.0, 1.1, 1.0)     # "pop" del emoticón
_SALTOS = (10, 6, 0, -8, -4, 0, -3, 0)                     # salto vertical

class _BotonLienzo:

    def __init__(self, pantalla, nombre, texto, activo, accion):
        self.pantalla = pantalla
        self.nombre = nombre
        self.texto = texto
        self.activo = activo
        self.accion = accion

    def activar(self, activo):
        self.activo = bool(activo)
        self.pantalla._redibujar(("btn", self.nombre))

class PantallaJuego(LienzoArcade):

    def __init__(self, padre, modo, nombre_x, nombre_o, al_jugar, al_revancha, al_menu,
                 mi_simbolo=None, al_emoticono=None):
        LienzoArcade.__init__(self, padre)
        self.pack(fill="both", expand=True)
        self.modo = modo
        self.nombres = {1: normalizar_nombre(nombre_x, "PLAYER X"),
                        2: normalizar_nombre(nombre_o, "PLAYER O")}
        self.al_jugar = al_jugar
        self.al_revancha = al_revancha
        self.al_menu = al_menu
        self.mi_simbolo = mi_simbolo
        self.al_emoticono = al_emoticono
        if mi_simbolo == game_logic.JUGADOR_1:
            self.jugador_propio = 1
        elif mi_simbolo == game_logic.JUGADOR_2:
            self.jugador_propio = 2
        else:
            self.jugador_propio = None

        if modo == "local":
            self.titulo_barra = "TRES EN RAYA • MODO LOCAL"
        elif mi_simbolo == game_logic.JUGADOR_1:
            self.titulo_barra = "TRES EN RAYA • MODO LAN (HOST)"
        else:
            self.titulo_barra = "TRES EN RAYA • MODO LAN (CLIENTE)"

        self.tablero = game_logic.crear_tablero()
        self.turno = 1
        self.fin = False
        self.resultado = game_logic.EN_CURSO
        self.linea = None
        self.puntos = [0, 0, 0]                 # P1, empates, P2
        self.desconectado = False

        self.hover = None
        self.presionado = None
        self.zonas = {}
        self.emo = {1: None, 2: None}
        self._ids_emo = {1: None, 2: None}
        self._ultimo_emo = 0.0
        self._msg_temp = None
        self._id_temp = None
        self._destello = False
        self._pasos_dest = 0
        self._id_dest = None

        self.banner = None              # dict con titulo/color/acento/subtitulo, o None
        self._banner_visible = False    # True cuando el cartel está dibujado sobre el tablero
        self._id_banner = None          # temporizador que lo hace aparecer
        self.r_banner = None            # rectángulo del cartel (se calcula en _calcular)

        self.botones = {
            "revancha": _BotonLienzo(self, "revancha", "REVANCHA", False, al_revancha),
            "menu_l": _BotonLienzo(self, "menu_l", "MENÚ", True, al_menu),
            "menu_r": _BotonLienzo(self, "menu_r", "MENÚ", True, al_menu),
        }
        self.btn_revancha = self.botones["revancha"]       # client.py lo desactiva con activar_boton

        self.bind("<Motion>", self._mover)
        self.bind("<Leave>", self._salir_lienzo)
        self.bind("<Button-1>", self._clic)
        self.winfo_toplevel().bind("<Key>", self._tecla)

    def destroy(self):
        try:
            self.winfo_toplevel().unbind("<Key>")
        except tk.TclError:
            pass
        LienzoArcade.destroy(self)

    def es_mi_turno(self):
        if self.mi_simbolo is None:
            return True
        return self.turno == self.jugador_propio

    def hay_partida_en_curso(self):
        if self.fin or self.desconectado:
            return False
        return self._fichas() > 0

    def poner_nombres(self, nombre_x, nombre_o):
        self.nombres = {1: normalizar_nombre(nombre_x, "PLAYER X"),
                        2: normalizar_nombre(nombre_o, "PLAYER O")}
        if self._listo:
            self._reconstruir()

    def actualizar(self, tablero, turno):
        self.tablero = list(tablero)
        self.turno = turno
        self._redibujar_tablero()
        self._dib_estado()

    def terminar(self, tablero, resultado, linea):
        if self.fin:
            return
        self.tablero = list(tablero)
        self.resultado = resultado
        self.linea = linea
        self.fin = True
        if resultado == game_logic.JUGADOR_1:
            self.puntos[0] += 1
        elif resultado == game_logic.JUGADOR_2:
            self.puntos[2] += 1
        else:
            self.puntos[1] += 1
        self._cancelar(self._id_temp)
        self._id_temp = None
        self._msg_temp = None
        self.botones["revancha"].activar(True)
        if linea is not None:
            self._destello = True
            self._pasos_dest = 0
            self._cancelar(self._id_dest)
            self._id_dest = self._despues(150, self._ciclo_destello)
        self._redibujar_tablero()
        self._dib_marcador()
        self._dib_estado()
        self._preparar_banner(resultado)          # [BANNER] cartel de fin de ronda

    def nueva_ronda(self, tablero, turno):
        self.ocultar_banner()                     # [BANNER] la ronda nueva empieza sin cartel
        self._detener_destello()
        self.tablero = list(tablero)
        self.turno = turno
        self.fin = False
        self.resultado = game_logic.EN_CURSO
        self.linea = None
        self._cancelar(self._id_temp)
        self._id_temp = None
        self._msg_temp = None
        self.botones["revancha"].activar(False)
        self._redibujar_tablero()
        self._dib_estado()

    def mensaje(self, texto, color=None):
        self._temporal([(texto.upper(), color or TEXTO)], 4500)

    def sistema(self, texto):
        self._temporal([(texto.upper(), DORADO)], 3800)

    def error(self, texto):
        self._temporal([(_MAPA_ERRORES.get(texto, texto.upper()), CORAL)], 2400)

    def rival_desconectado(self):
        self.desconectado = True
        self.ocultar_banner()                     # [BANNER] el aviso de desconexión manda
        self._detener_destello()
        self._cancelar(self._id_temp)
        self._id_temp = None
        self._msg_temp = None
        self.botones["revancha"].activar(False)
        self._redibujar_tablero()
        self._dib_estado()

    def mostrar_banner(self, titulo, color, subtitulo="", acento=None, retraso=RETRASO_BANNER):
        self._cancelar(self._id_banner)
        self._id_banner = None
        self.banner = {"titulo": str(titulo), "color": color,
                       "acento": acento or color, "subtitulo": subtitulo}
        self._banner_visible = False
        limpiar_banner_resultado(self)
        if retraso and retraso > 0:
            self._id_banner = self._despues(retraso, self._banner_aparece)
        else:
            self._banner_aparece()

    def ocultar_banner(self):
        self._cancelar(self._id_banner)
        self._id_banner = None
        self.banner = None
        self._banner_visible = False
        limpiar_banner_resultado(self)

    def _preparar_banner(self, resultado):
        if _decisor_banner is None:
            return                                  # sin decisor registrado: sin cartel
        try:
            datos = _decisor_banner(resultado, self.mi_simbolo, self.nombres[1], self.nombres[2])
        except (TypeError, ValueError, KeyError) as error:
            print("No se pudo preparar el cartel de resultado:", error)
            return
        if not datos:
            return
        self.mostrar_banner(datos.get("titulo", ""), datos.get("color", DORADO),
                            datos.get("subtitulo", ""), datos.get("acento"))

    def _banner_aparece(self):
        self._id_banner = None
        if self.banner is None or not self.fin or self.desconectado:
            return
        self._banner_visible = True
        self._dib_banner()

    def _dib_banner(self):
        if not self._listo or not self._banner_visible or self.banner is None or self.r_banner is None:
            return
        b = self.banner
        dibujar_banner_resultado(self, self.r_banner, b["titulo"], b["color"], b["acento"],
                                 b["subtitulo"], self.k)
        self.tag_raise(TAG_BANNER)

    def _subir_banner(self):
        if self._banner_visible and self.find_withtag(TAG_BANNER):
            self.tag_raise(TAG_BANNER)

    def mostrar_emoticono(self, j, idx):
        if not 0 <= idx < len(EMOTICONES):
            return
        self.emo[j] = {"idx": idx, "paso": 0}
        self._cancelar(self._ids_emo[j])
        self._ids_emo[j] = None
        self._animar_emo(j)

    def recibir_emoticono(self, idx):
        if self.jugador_propio is None:
            return
        self.mostrar_emoticono(2 if self.jugador_propio == 1 else 1, idx)

    def _nom(self, j):
        return "%s (%s)" % (self.nombres[j], "X" if j == 1 else "O")

    def _fichas(self):
        n = 0
        for casilla in self.tablero:
            if casilla == game_logic.JUGADOR_1 or casilla == game_logic.JUGADOR_2:
                n += 1
        return n

    def _ocupada(self, i):
        return self.tablero[i] == game_logic.JUGADOR_1 or self.tablero[i] == game_logic.JUGADOR_2

    def _temporal(self, segmentos, ms):
        self._cancelar(self._id_temp)
        self._msg_temp = segmentos
        self._dib_estado()
        self._id_temp = self._despues(ms, self._fin_temporal)

    def _fin_temporal(self):
        self._id_temp = None
        self._msg_temp = None
        self._dib_estado()

    def _segmentos_base(self):
        if self.desconectado:
            return [("RIVAL DESCONECTADO • VUELVE AL MENÚ", CORAL)]
        if self.fin:
            if self.resultado == game_logic.JUGADOR_1:
                return [("¡VICTORIA DE ", TEXTO), (self._nom(1), CIAN), ("! • PULSA REVANCHA", TEXTO)]
            if self.resultado == game_logic.JUGADOR_2:
                return [("¡VICTORIA DE ", TEXTO), (self._nom(2), CORAL), ("! • PULSA REVANCHA", TEXTO)]
            return [("¡EMPATE! • PULSA REVANCHA", DORADO)]
        j = self.turno
        color = CIAN if j == 1 else CORAL
        if self.modo != "local" and not self.es_mi_turno():
            return [("TURNO DE ", TEXTO), (self._nom(j), color), (" • ESPERA A TU RIVAL", TEXTO)]
        return [("TURNO DE ", TEXTO), (self._nom(j), color), (" • PRESIONA CASILLA [1-9]", TEXTO)]

    def _ciclo_destello(self):
        self._id_dest = None
        if not self.fin or self.linea is None:
            return
        self._pasos_dest += 1
        if self._pasos_dest >= 12:
            self._destello = False
        else:
            self._destello = not self._destello
            self._id_dest = self._despues(150, self._ciclo_destello)
        for i in self.linea:
            self._redibujar(("cas", i))

    def _detener_destello(self):
        self._cancelar(self._id_dest)
        self._id_dest = None
        self._destello = False

    def _animar_emo(self, j):
        self._ids_emo[j] = None
        info = self.emo[j]
        if info is None:
            return
        paso = info["paso"]
        ultimo = len(_ESCALAS) - 1
        self._dib_visor(j, _ESCALAS[min(paso, ultimo)], _SALTOS[min(paso, ultimo)], paso < ultimo)
        if paso < ultimo:
            info["paso"] = paso + 1
            self._ids_emo[j] = self._despues(55, self._animar_emo, j)

    def _zona_en(self, x, y):
        for clave, (x0, y0, x1, y1) in self.zonas.items():
            if x0 <= x <= x1 and y0 <= y <= y1:
                return clave
        return None

    def _zona_activa(self, zona):
        tipo, arg = zona
        if tipo == "cas":
            return (not self.fin and not self.desconectado and not self._ocupada(arg)
                    and self.es_mi_turno())
        if tipo == "emo":
            if self.desconectado:
                return False
            if self.modo == "lan":
                return arg[0] == self.jugador_propio
            return True
        return self.botones[arg].activo

    def _mover(self, evento):
        zona = self._zona_en(evento.x, evento.y)
        if zona != self.hover:
            viejo = self.hover
            self.hover = zona
            if viejo is not None:
                self._redibujar(viejo)
            if zona is not None:
                self._redibujar(zona)
            self.config(cursor="hand2" if (zona is not None and self._zona_activa(zona)) else "")

    def _salir_lienzo(self, evento):
        viejo = self.hover
        self.hover = None
        if viejo is not None:
            self._redibujar(viejo)
        self.config(cursor="")

    def _clic(self, evento):
        if self._banner_visible and self.r_banner is not None:
            x0, y0, x1, y1 = self.r_banner
            if x0 <= evento.x <= x1 and y0 <= evento.y <= y1:
                self._banner_visible = False
                limpiar_banner_resultado(self)
                self._temporal([("PULSA REVANCHA PARA JUGAR OTRA RONDA", DORADO)], 2600)
                return
        zona = self._zona_en(evento.x, evento.y)
        if zona is None:
            return
        tipo, arg = zona
        if tipo == "cas":
            self._intentar_jugada(arg + 1)
        elif tipo == "emo":
            self._enviar_emoticono(arg[0], arg[1])
        else:
            b = self.botones[arg]
            self.presionado = zona
            self._redibujar(zona)
            self._despues(110, self._soltar, zona)
            if arg == "revancha" and not b.activo:
                self._temporal([("LA REVANCHA SE ACTIVA AL TERMINAR LA RONDA", MUTED)], 2400)
                return
            b.accion()                       # puede cerrar esta pantalla: nada después

    def _soltar(self, zona):
        self.presionado = None
        self._redibujar(zona)

    def _tecla(self, evento):
        ch = evento.char
        if ch and len(ch) == 1 and ch in "123456789":
            self._intentar_jugada(int(ch))

    def _intentar_jugada(self, casilla):
        if self.desconectado:
            return
        if self.fin:
            self.error(game_logic.MSG_PARTIDA_TERMINADA)
            return
        if not self.es_mi_turno():
            self.error(game_logic.MSG_NO_ES_TU_TURNO)
            return
        if self._ocupada(casilla - 1):
            self.error(game_logic.MSG_CASILLA_OCUPADA)
            return
        self.al_jugar(casilla)

    def _enviar_emoticono(self, j, idx):
        if self.desconectado:
            return
        if self.modo == "lan" and j != self.jugador_propio:
            return
        ahora = time.time()
        if ahora - self._ultimo_emo < 0.35:          # evita saturar la red
            return
        self._ultimo_emo = ahora
        self.mostrar_emoticono(j, idx)
        if self.modo == "lan" and self.al_emoticono is not None:
            self.al_emoticono(idx)

    def _calcular(self):
        w, h = self.ancho, self.alto
        self.r_tit = (w * 0.235, h * 0.012, w * 0.765, h * 0.108)
        self.r_marc = (w * 0.235, h * 0.125, w * 0.765, h * 0.187)
        self.r_tag = (w * 0.405, h * 0.187, w * 0.595, h * 0.228)
        self.r_est = (w * 0.215, h * 0.905, w * 0.785, h * 0.975)
        self.zonas = {}

        lado = min(w * 0.42, h * 0.66)
        gap = lado * 0.035
        cel = (lado - 2 * gap) / 3.0
        bx = w / 2.0 - lado / 2.0
        by = h * 0.565 - lado / 2.0
        for i in range(9):
            f, cl = divmod(i, 3)
            x0 = bx + cl * (cel + gap)
            y0 = by + f * (cel + gap)
            self.zonas[("cas", i)] = (x0, y0, x0 + cel, y0 + cel)

        pw, ph, py = w * 0.225, h * 0.415, h * 0.30
        self.panel = {1: (w * 0.04, py, w * 0.04 + pw, py + ph),
                      2: (w * 0.96 - pw, py, w * 0.96, py + ph)}
        self.visor = {}
        for j in (1, 2):
            x0, y0, x1, y1 = self.panel[j]
            self.visor[j] = (x0 + pw * 0.07, y0 + ph * 0.14, x1 - pw * 0.07, y0 + ph * 0.51)
            lado_b = ph * 0.165
            sep = ph * 0.03
            gx = (x0 + x1) / 2.0 - (3 * lado_b + 2 * sep) / 2.0
            for idx in range(6):
                f, cl = divmod(idx, 3)
                ex = gx + cl * (lado_b + sep)
                ey = y0 + ph * 0.61 + f * (lado_b + sep)
                self.zonas[("emo", (j, idx))] = (ex, ey, ex + lado_b, ey + lado_b)

        bh = h * 0.058
        y_a, y_b = h * 0.75, h * 0.82
        xl0, xl1 = self.panel[1][0], self.panel[1][2]
        xr0, xr1 = self.panel[2][0], self.panel[2][2]
        y_c = (y_a + y_b + bh) / 2.0 - bh / 2.0            # MENÚ derecho centrado
        self.zonas[("btn", "revancha")] = (xl0, y_a, xl1, y_a + bh)
        self.zonas[("btn", "menu_l")] = (xl0, y_b, xl1, y_b + bh)
        self.zonas[("btn", "menu_r")] = (xr0, y_c, xr1, y_c + bh)
        self.y_placa = (y_a - h * 0.016, y_b + bh + h * 0.014)

        margen = w * 0.01
        bx0 = max(bx - lado * 0.05, self.panel[1][2] + margen)
        bx1 = min(bx + lado * 1.05, self.panel[2][0] - margen)
        cy_tab = by + lado / 2.0
        self.r_banner = (bx0, cy_tab - lado * 0.29, bx1, cy_tab + lado * 0.29)

    def dibujar_contenido(self):
        self._calcular()
        self._dib_estatico()
        for i in range(9):
            self._dib_casilla(i)
        for j in (1, 2):
            self._dib_visor(j)
            for idx in range(6):
                self._dib_emo_btn(j, idx)
        for nombre in self.botones:
            self._dib_boton(nombre)
        self._dib_marcador()
        self._dib_estado()
        self._dib_banner()                        # [BANNER] tras cambiar el tamaño de la ventana

    def _redibujar(self, zona):
        if not self._listo or zona not in self.zonas:
            return
        tipo, arg = zona
        if tipo == "cas":
            self._dib_casilla(arg)
        elif tipo == "emo":
            self._dib_emo_btn(arg[0], arg[1])
        else:
            self._dib_boton(arg)

    def _redibujar_tablero(self):
        if not self._listo:
            return
        for i in range(9):
            self._dib_casilla(i)

    def _flechas(self, rect, k):
        x0, y0, x1, y1 = rect
        cy = (y0 + y1) / 2.0
        a = (y1 - y0) * 0.36
        largo = 36 * k
        oscuro = mezclar(DORADO, NEGRO, 0.6)
        for tip, base in ((x0 - largo, x0 - 3), (x1 + largo, x1 + 3)):
            self.create_polygon(tip, cy, base, cy - a, base, cy + a, fill=DORADO,
                                outline=oscuro, width=2, tags="est")
            mx = (tip + base) / 2.0
            lado = max(2, a * 0.22)
            self.create_polygon(mx - lado, cy, mx, cy - lado, mx + lado, cy, mx, cy + lado,
                                fill=mezclar(DORADO, NEGRO, 0.45), outline="", tags="est")

    def _dib_estatico(self):
        w, h, k = self.ancho, self.alto, self.k
        tag = "est"
        for x0, x1 in ((w * 0.035, w * 0.215), (w * 0.785, w * 0.965)):
            self.create_rectangle(x0, 0, x1, h * 0.055, fill=GRIS_OSC, outline=NEGRO, width=2, tags=tag)
        self._flechas(self.r_tit, k)
        x0, y0, x1, y1 = self.r_tit
        biselado(self, x0, y0, x1, y1, BARRA, borde=MARCO, ch=int(10 * k), grosor=3, tag=tag)
        texto_segmentos(self, (x0 + x1) / 2.0, (y0 + y1) / 2.0, [(self.titulo_barra, DORADO)],
                        30 * k, (x1 - x0) * 0.92, tag=tag, dx=3)
        self._flechas(self.r_marc, k)
        x0, y0, x1, y1 = self.r_marc
        biselado(self, x0, y0, x1, y1, mezclar(BG, NEGRO, 0.3), borde=MARCO, ch=int(8 * k),
                 grosor=3, tag=tag)
        x0, y0, x1, y1 = self.r_tag
        biselado(self, x0, y0, x1, y1, BARRA, borde=MARCO, ch=int(6 * k), grosor=2, tag=tag)
        texto_sombra(self, (x0 + x1) / 2.0, (y0 + y1) / 2.0, "THREE CODE • UIDE", int(14 * k),
                     TEXTO, dx=1, tag=tag)
        for j in (1, 2):
            color = CIAN if j == 1 else CORAL
            x0, y0, x1, y1 = self.panel[j]
            ph = y1 - y0
            biselado(self, x0, y0, x1, y1, GRIS_OSC, borde=color, ch=int(8 * k), grosor=3, tag=tag)
            hh = ph * 0.11
            self.create_rectangle(x0 + 3, y0 + 3, x1 - 3, y0 + 3 + hh,
                                  fill=mezclar(color, NEGRO, 0.45), outline="", tags=tag)
            texto_segmentos(self, (x0 + x1) / 2.0, y0 + 3 + hh / 2.0,
                            [(self._nom(j), mezclar(color, "#FFFFFF", 0.25))],
                            17 * k, (x1 - x0) * 0.92, tag=tag)
            texto_sombra(self, (x0 + x1) / 2.0, y0 + ph * 0.56, "MANDAR EMOTICÓN", int(13 * k),
                         TEXTO, dx=1, tag=tag)
            gx0, gy0 = self.zonas[("emo", (j, 0))][:2]
            gx1, gy1 = self.zonas[("emo", (j, 5))][2:]
            self.create_rectangle(gx0 - 6, gy0 - 6, gx1 + 6, gy1 + 6,
                                  fill=mezclar(GRIS_OSC, NEGRO, 0.45), outline=NEGRO, width=2, tags=tag)
            cx = (x0 + x1) / 2.0
            self.create_rectangle(cx - 8 * k, y1, cx + 8 * k, h * 0.75, fill=GRIS_OSC,
                                  outline=NEGRO, width=2, tags=tag)
        py0, py1 = self.y_placa
        for px0, px1 in ((w * 0.012, self.panel[1][2] + w * 0.015),
                         (self.panel[2][0] - w * 0.015, w * 0.988)):
            biselado(self, px0, py0, px1, py1, GRIS_OSC, borde=NEGRO, ch=int(8 * k), grosor=2, tag=tag)
            for rx, ry in ((px0 + 10 * k, py0 + 10 * k), (px1 - 10 * k, py0 + 10 * k),
                           (px0 + 10 * k, py1 - 10 * k), (px1 - 10 * k, py1 - 10 * k)):
                remache(self, rx, ry, max(2, int(3 * k)), mezclar(GRIS_OSC, "#FFFFFF", 0.5), tag)
        x0, y0, x1, y1 = self.r_est
        biselado(self, x0, y0, x1, y1, mezclar(BG, NEGRO, 0.45), borde=MARCO, ch=int(8 * k),
                 grosor=3, tag=tag)

    def _dib_marcador(self):
        if not self._listo:
            return
        self.delete("marc")
        x0, y0, x1, y1 = self.r_marc
        segs = [("%s: %02d" % (self._nom(1), self.puntos[0]), CIAN), ("  |  ", MUTED),
                ("EMPATES: %02d" % self.puntos[1], DORADO), ("  |  ", MUTED),
                ("%s: %02d" % (self._nom(2), self.puntos[2]), CORAL)]
        texto_segmentos(self, (x0 + x1) / 2.0, (y0 + y1) / 2.0, segs, 23 * self.k,
                        (x1 - x0) * 0.94, tag="marc", dx=2)

    def _dib_estado(self):
        if not self._listo:
            return
        self.delete("estado")
        x0, y0, x1, y1 = self.r_est
        segs = self._msg_temp if (self._msg_temp and not self.desconectado) else self._segmentos_base()
        texto_segmentos(self, (x0 + x1) / 2.0, (y0 + y1) / 2.0, segs, 17 * self.k,
                        (x1 - x0) * 0.94, tag="estado", dx=2)

    def _dib_casilla(self, i):
        tag = "z_cas_%d" % i
        self.delete(tag)
        zona = ("cas", i)
        x0, y0, x1, y1 = self.zonas[zona]
        cel = x1 - x0
        s = self.tablero[i]
        color_ficha = {game_logic.JUGADOR_1: CIAN, game_logic.JUGADOR_2: CORAL}.get(s)
        relleno = color_ficha or GRIS
        en_linea = self.fin and self.linea is not None and i in self.linea
        if en_linea and self._destello:
            relleno = mezclar(relleno, DORADO, 0.6)
        iluminada = en_linea or (self.hover == zona and self._zona_activa(zona))
        if iluminada:
            self.create_polygon(poligono_chaflan(x0 - 4, y0 - 4, x1 + 4, y1 + 4, 9),
                                fill=mezclar(DORADO, BG, 0.62), outline="", tags=tag)
        biselado(self, x0, y0, x1, y1, relleno, borde=DORADO if iluminada else NEGRO,
                 ch=max(3, int(cel * 0.07)), grosor=max(2, int(cel * 0.03)), tag=tag)
        off = cel * 0.1
        r = max(2, int(cel * 0.025))
        for rx, ry in ((x0 + off, y0 + off), (x1 - off, y0 + off),
                       (x0 + off, y1 - off), (x1 - off, y1 - off)):
            remache(self, rx, ry, r, mezclar(relleno, "#FFFFFF", 0.45), tag)
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        if color_ficha:
            filas = FILAS_X if s == game_logic.JUGADOR_1 else FILAS_O
            brillo = 0.5 if s == game_logic.JUGADOR_1 else 0.45
            p = max(3, int(cel * 0.085))
            dibujar_pixeles(self, filas, cx - 4.5 * p, cy - 4.5 * p, p,
                            mezclar(color_ficha, "#FFFFFF", brillo), mezclar(color_ficha, NEGRO, 0.78),
                            (max(2, p // 2), mezclar(color_ficha, NEGRO, 0.5)), tag)
        else:
            p = max(3, int(cel * 0.075))
            dibujar_pixeles(self, GLIFOS[str(i + 1)], cx - 2.5 * p, cy - 3.5 * p, p, DORADO,
                            NEGRO, (max(2, p // 2), NEGRO), tag)
        self._subir_banner()                      # [BANNER] el cartel siempre queda encima

    def _dib_visor(self, j, escala=1.0, salto=0, destellos=False):
        if not self._listo:
            return
        tag = "visor%d" % j
        self.delete(tag)
        x0, y0, x1, y1 = self.visor[j]
        color = CIAN if j == 1 else CORAL
        self.create_rectangle(x0, y0, x1, y1, fill=mezclar(BG2, GRIS_OSC, 0.25),
                              outline=mezclar(color, BG, 0.5), width=3, tags=tag)
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        info = self.emo[j]
        if info is None:
            texto_sombra(self, cx, cy, "?", int(40 * self.k), mezclar(MUTED, BG, 0.4), tag=tag)
            return
        alto = y1 - y0
        p = max(2, min(int(round(alto * 0.9 / 16.0 * escala)), int(alto / 16.5)))
        dibujar_matriz_pixel(self, EMOTICONES[info["idx"]], PAL_EMO, cx - 8 * p,
                             cy - 8 * p + salto * self.k, p, tag)
        if destellos:
            lado = alto * 0.42
            for dx, dy, col in ((-1, -1, DORADO), (1, -1, "#FFFFFF"), (-1, 1, "#FFFFFF"), (1, 1, DORADO)):
                chispa(self, cx + dx * lado * 1.15, cy + dy * lado, max(2, int(4 * self.k)), col, tag)

    def _dib_emo_btn(self, j, idx):
        tag = "z_emo_%d_%d" % (j, idx)
        self.delete(tag)
        zona = ("emo", (j, idx))
        x0, y0, x1, y1 = self.zonas[zona]
        activo = self._zona_activa(zona)
        hover = self.hover == zona and activo
        biselado(self, x0, y0, x1, y1, mezclar(GRIS_OSC, NEGRO, 0.2),
                 borde=DORADO if hover else NEGRO, ch=3, grosor=2, tag=tag)
        p = max(2, int((x1 - x0) * 0.8 / 16.0))
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        dibujar_matriz_pixel(self, EMOTICONES[idx], PAL_EMO, cx - 8 * p, cy - 8 * p, p, tag,
                             atenuar=0.0 if activo else 0.62)

    def _dib_boton(self, nombre):
        tag = "z_btn_" + nombre
        self.delete(tag)
        zona = ("btn", nombre)
        x0, y0, x1, y1 = self.zonas[zona]
        b = self.botones[nombre]
        hover = self.hover == zona and b.activo
        d = 3 if self.presionado == zona else 0
        if not b.activo:
            cara = mezclar(GRIS, BG, 0.55)
        elif hover:
            cara = mezclar(GRIS, "#FFFFFF", 0.14)
        else:
            cara = GRIS
        ch = max(3, int(self.k * 5))
        self.create_polygon(poligono_chaflan(x0, y0 + 5, x1, y1 + 2, ch), fill=NEGRO,
                            outline="", tags=tag)
        biselado(self, x0, y0 + d, x1, y1 - 2 + d, cara, borde=DORADO if hover else NEGRO,
                 ch=ch, grosor=2, tag=tag)
        texto_sombra(self, (x0 + x1) / 2.0, (y0 + y1 - 2) / 2.0 + d, b.texto, int(18 * self.k),
                     TEXTO if b.activo else MUTED, tag=tag)

if __name__ == "__main__":
    raiz = tk.Tk()
    iniciar_fuente(raiz)
    raiz.geometry("960x660")
    raiz.configure(bg=BG)
    pantalla = PantallaJuego(raiz, "local", "ANA", "LUIS", lambda casilla: None, lambda: None,
                             raiz.destroy)
    pantalla.actualizar(["X", "2", "3", "4", "O", "6", "7", "8", "9"], 1)
    raiz.mainloop()
