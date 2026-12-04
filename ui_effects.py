"""
ui_effects.py - Interfaz gráfica (Tkinter) del "Tres en raya".
Equipo: Three Code

Contiene SOLO lo esencial de la interfaz:
  - Paleta de colores y botones.
  - Tablero dibujado en un Canvas con los números guía 1-9 y animación de la línea ganadora.
  - Pantalla de juego: indicador de turno, mensajes, marcador, revancha y chat (solo LAN).
  - Formularios sencillos (los usan server.py y client.py).

Sonido: únicamente widget.bell() de Tkinter.

Criterios UX (Fase 5):
  PERCEPCIÓN: colores distintos por jugador (X cian, O coral) y línea ganadora que parpadea.
  ATENCIÓN:   indicador de turno grande + casillas que se iluminan al pasar el cursor.
  MEMORIA:    números 1-9 visibles en las casillas libres (clic o teclado).
  PREVENCIÓN DE ERRORES: mensajes claros y botón de revancha activo solo al terminar.
Relacionado con: RF-03 (mostrar estado), RF-06/RF-07 (mostrar resultado), RF-08 (revancha).
"""

import tkinter as tk

import game_logic

# --------------------------------------------------------------------------
# Paleta y fuente
# --------------------------------------------------------------------------
BG = "#0F172A"        # fondo de la ventana
CARD = "#1E293B"      # tarjetas y tablero
BORDER = "#334155"    # bordes
CIAN = "#22D3EE"      # Jugador 1 (X)
CORAL = "#FB7185"     # Jugador 2 (O)
VERDE = "#34D399"     # acciones positivas / tu turno
AMBAR = "#FBBF24"     # avisos / empate
TEXTO = "#F1F5F9"
MUTED = "#94A3B8"
FUENTE = "Helvetica"

COLOR_SIMBOLO = {"X": CIAN, "O": CORAL}

LADO = 420            # tamaño del tablero en píxeles
CELDA = LADO // 3     # tamaño de cada casilla (140)


# --------------------------------------------------------------------------
# Utilidades de color y botones
# --------------------------------------------------------------------------
def mezclar(color_a, color_b, t):
    """Mezcla dos colores '#RRGGBB'. t=0 devuelve color_a, t=1 devuelve color_b."""
    r1 = int(color_a[1:3], 16)
    g1 = int(color_a[3:5], 16)
    b1 = int(color_a[5:7], 16)
    r2 = int(color_b[1:3], 16)
    g2 = int(color_b[3:5], 16)
    b2 = int(color_b[5:7], 16)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return "#%02X%02X%02X" % (r, g, b)


def boton(padre, texto, comando, color=CIAN):
    """Crea un botón plano que se ilumina al pasar el cursor."""
    b = tk.Button(padre, text=texto, command=comando, bg=CARD, fg=color,
                  activebackground=mezclar(CARD, color, 0.3), activeforeground=color,
                  disabledforeground=MUTED, relief="flat", bd=0, cursor="hand2",
                  highlightthickness=1, highlightbackground=color,
                  font=(FUENTE, 11, "bold"), padx=14, pady=6)
    b.color = color

    def al_entrar(evento):
        if str(b["state"]) == "normal":
            b.config(bg=mezclar(CARD, color, 0.2))

    def al_salir(evento):
        b.config(bg=CARD)

    b.bind("<Enter>", al_entrar)
    b.bind("<Leave>", al_salir)
    return b


def activar_boton(b, activo):
    """Habilita o deshabilita un botonazo creado con boton()."""
    if activo:
        b.config(state="normal", cursor="hand2", highlightbackground=b.color)
    else:
        b.config(state="disabled", cursor="arrow", highlightbackground=BORDER, bg=CARD)


def campo_texto(padre, etiqueta, valor=""):
    """Etiqueta + caja de texto para los formularios. Devuelve el Entry."""
    tk.Label(padre, text=etiqueta, bg=CARD, fg=MUTED, font=(FUENTE, 10),
             anchor="w").pack(fill="x", pady=(12, 2))
    entrada = tk.Entry(padre, bg=BG, fg=TEXTO, insertbackground=TEXTO, relief="flat",
                       font=(FUENTE, 14), justify="center", highlightthickness=1,
                       highlightbackground=BORDER, highlightcolor=CIAN)
    entrada.insert(0, valor)
    entrada.pack(fill="x", ipady=6)
    return entrada


def crear_formulario(padre, titulo, subtitulo):
    """
    Crea una pantalla con una tarjeta centrada (título + subtítulo).
    Devuelve (frame, caja): 'caja' es donde se agregan los campos y botones.
    """
    frame = tk.Frame(padre, bg=BG)
    frame.pack(fill="both", expand=True)
    caja = tk.Frame(frame, bg=CARD, highlightthickness=2, highlightbackground=BORDER,
                    padx=40, pady=28)
    caja.place(relx=0.5, rely=0.5, anchor="center")
    tk.Label(caja, text=titulo, bg=CARD, fg=TEXTO, font=(FUENTE, 20, "bold")).pack()
    tk.Label(caja, text=subtitulo, bg=CARD, fg=MUTED, font=(FUENTE, 11),
             wraplength=420, width=48).pack(pady=(6, 0))
    return frame, caja


# --------------------------------------------------------------------------
# Tablero en Canvas
# --------------------------------------------------------------------------
class Tablero:
    """Dibuja el tablero 3x3, detecta clics y anima la línea ganadora."""

    def __init__(self, padre, al_pulsar):
        self.al_pulsar = al_pulsar          # función que recibe la casilla (1-9)
        self.tablero = game_logic.crear_tablero()
        self.activo = True                  # True: se puede jugar (ilumina casillas libres)
        self.color_hover = CIAN
        self.animacion = 0                  # número de animación (para cancelar las viejas)

        self.canvas = tk.Canvas(padre, width=LADO, height=LADO, bg=CARD,
                                highlightthickness=0, bd=0)
        self.canvas.bind("<Button-1>", self.clic)
        self.canvas.bind("<Motion>", self.mover)
        self.canvas.bind("<Leave>", self.salir)
        self.dibujar(self.tablero)

    # ---------- geometría ----------
    def indice_en(self, x, y):
        """Convierte un punto del Canvas en índice de la lista (0-8)."""
        columna = min(max(x // CELDA, 0), 2)
        fila = min(max(y // CELDA, 0), 2)
        return fila * 3 + columna

    def centro(self, indice):
        """Centro (x, y) de la casilla con ese índice."""
        columna = indice % 3
        fila = indice // 3
        return columna * CELDA + CELDA // 2, fila * CELDA + CELDA // 2

    # ---------- eventos ----------
    def clic(self, evento):
        indice = self.indice_en(evento.x, evento.y)
        self.al_pulsar(indice + 1)          # casilla = índice + 1

    def mover(self, evento):
        indice = self.indice_en(evento.x, evento.y)
        self.canvas.delete("hover")
        libre = self.tablero[indice] != "X" and self.tablero[indice] != "O"
        if self.activo and libre:
            x0 = (indice % 3) * CELDA
            y0 = (indice // 3) * CELDA
            self.canvas.create_rectangle(x0 + 8, y0 + 8, x0 + CELDA - 8, y0 + CELDA - 8,
                                         fill=mezclar(CARD, self.color_hover, 0.18),
                                         outline="", tags="hover")
            self.canvas.tag_lower("hover")
            self.canvas.config(cursor="hand2")
        else:
            self.canvas.config(cursor="arrow")

    def salir(self, evento):
        self.canvas.delete("hover")

    # ---------- dibujo ----------
    def dibujar(self, tablero):
        """Redibuja todo el tablero a partir de la lista de 9 elementos."""
        self.animacion += 1                 # cancela cualquier animación anterior
        self.tablero = list(tablero)
        c = self.canvas
        c.delete("all")
        for k in (1, 2):                    # líneas de la cuadrícula
            c.create_line(k * CELDA, 16, k * CELDA, LADO - 16, fill=BORDER, width=4,
                          capstyle="round")
            c.create_line(16, k * CELDA, LADO - 16, k * CELDA, fill=BORDER, width=4,
                          capstyle="round")
        for indice in range(9):
            ficha = self.tablero[indice]
            cx, cy = self.centro(indice)
            if ficha == "X":
                self.dibujar_x(cx, cy)
            elif ficha == "O":
                self.dibujar_o(cx, cy)
            else:                           # casilla libre: número guía
                c.create_text(cx, cy, text=ficha, fill=MUTED, font=(FUENTE, 26))

    def dibujar_x(self, cx, cy):
        r = 40
        self.canvas.create_line(cx - r, cy - r, cx + r, cy + r, fill=CIAN, width=14,
                                capstyle="round")
        self.canvas.create_line(cx - r, cy + r, cx + r, cy - r, fill=CIAN, width=14,
                                capstyle="round")

    def dibujar_o(self, cx, cy):
        r = 40
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=CORAL, width=14)

    # ---------- animación de la línea ganadora (RF-06) ----------
    def resaltar_linea(self, linea, color):
        """Pinta las casillas ganadoras y dibuja una línea que crece y luego parpadea."""
        for indice in linea:
            x0 = (indice % 3) * CELDA
            y0 = (indice // 3) * CELDA
            self.canvas.create_rectangle(x0 + 8, y0 + 8, x0 + CELDA - 8, y0 + CELDA - 8,
                                         fill=mezclar(CARD, color, 0.25), outline="",
                                         tags="ganadora")
        self.canvas.tag_lower("ganadora")

        x1, y1 = self.centro(linea[0])
        x2, y2 = self.centro(linea[2])
        extra_x = (x2 - x1) * 0.18          # la línea sobresale un poco de las casillas
        extra_y = (y2 - y1) * 0.18
        self.crecer_linea(self.animacion, x1 - extra_x, y1 - extra_y,
                          x2 + extra_x, y2 + extra_y, color, 0)

    def crecer_linea(self, numero, x1, y1, x2, y2, color, paso):
        """Cada llamada alarga un poco la línea (14 pasos). Al final empieza a parpadear."""
        try:
            if numero != self.animacion:
                return                      # llegó una partida nueva: se cancela
            pasos = 14
            k = paso / pasos
            self.canvas.delete("linea")
            self.canvas.create_line(x1, y1, x1 + (x2 - x1) * k, y1 + (y2 - y1) * k,
                                    fill=color, width=10, capstyle="round", tags="linea")
            if paso < pasos:
                self.canvas.after(25, self.crecer_linea, numero, x1, y1, x2, y2, color,
                                  paso + 1)
            else:
                self.canvas.after(150, self.parpadear, numero, color, 0)
        except tk.TclError:
            pass                            # la ventana ya se cerró

    def parpadear(self, numero, color, vez):
        """Alterna la línea entre blanco y su color 8 veces para llamar la atención."""
        try:
            if numero != self.animacion or vez >= 8:
                return
            if vez % 2 == 0:
                self.canvas.itemconfigure("linea", fill="#FFFFFF")
            else:
                self.canvas.itemconfigure("linea", fill=color)
            self.canvas.after(180, self.parpadear, numero, color, vez + 1)
        except tk.TclError:
            pass


# --------------------------------------------------------------------------
# Pantalla de juego completa
# --------------------------------------------------------------------------
class PantallaJuego:
    """
    Tablero + indicador de turno + marcador + revancha (+ chat en modo LAN).

    modo        : "local" o "lan"
    mi_simbolo  : "X" u "O" (solo en LAN; en local es None)
    al_jugar    : función(casilla)   -> se llama al pulsar una casilla o una tecla 1-9
    al_revancha : función()          -> botón Revancha
    al_menu     : función()          -> botón Menú
    al_chat     : función(texto)     -> solo LAN; None en modo local (sin chat)
    """

    def __init__(self, padre, modo, info, al_jugar, al_revancha, al_menu,
                 mi_simbolo=None, al_chat=None):
        self.modo = modo
        self.mi_simbolo = mi_simbolo
        self.al_jugar = al_jugar
        self.al_revancha = al_revancha
        self.al_menu = al_menu
        self.al_chat = al_chat

        self.tablero = game_logic.crear_tablero()
        self.turno = 1
        self.fin = False
        self.sonido = True
        self.marcador = {"X": 0, "EMPATE": 0, "O": 0}
        self.txt_chat = None
        self.entrada_chat = None

        if modo == "lan" and mi_simbolo == "X":
            nombre_x, nombre_o = "Tú (X)", "Rival (O)"
        elif modo == "lan":
            nombre_x, nombre_o = "Rival (X)", "Tú (O)"
        else:
            nombre_x, nombre_o = "Jugador 1 (X)", "Jugador 2 (O)"
        self.nombres = {"X": nombre_x, "O": nombre_o}

        self.frame = tk.Frame(padre, bg=BG)
        self.frame.pack(fill="both", expand=True)

        # ---- cabecera ----
        cabecera = tk.Frame(self.frame, bg=BG)
        cabecera.pack(fill="x", padx=24, pady=(16, 4))
        tk.Label(cabecera, text="TRES EN RAYA", bg=BG, fg=TEXTO,
                 font=(FUENTE, 20, "bold")).pack(side="left")
        tk.Label(cabecera, text=info, bg=BG, fg=MUTED, font=(FUENTE, 11)).pack(side="right")

        # ---- cuerpo: tablero a la izquierda, panel a la derecha ----
        cuerpo = tk.Frame(self.frame, bg=BG)
        cuerpo.pack(fill="both", expand=True, padx=24, pady=8)

        self.tablero_ui = Tablero(cuerpo, self.clic_casilla)
        self.tablero_ui.canvas.pack(side="left", anchor="n")

        panel = tk.Frame(cuerpo, bg=BG)
        panel.pack(side="left", fill="both", expand=True, padx=(24, 0))

        # indicador de turno + mensajes
        tarjeta = tk.Frame(panel, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        tarjeta.pack(fill="x")
        self.lbl_turno = tk.Label(tarjeta, text="", bg=CARD, fg=TEXTO,
                                  font=(FUENTE, 17, "bold"), pady=10)
        self.lbl_turno.pack(fill="x")
        self.lbl_mensaje = tk.Label(tarjeta, text="", bg=CARD, fg=MUTED, font=(FUENTE, 11),
                                    wraplength=400, height=2)
        self.lbl_mensaje.pack(fill="x", pady=(0, 8))

        # marcador de victorias / empates
        tk.Label(panel, text="MARCADOR", bg=BG, fg=MUTED,
                 font=(FUENTE, 9, "bold")).pack(anchor="w", pady=(12, 2))
        fila = tk.Frame(panel, bg=BG)
        fila.pack(fill="x")
        self.lbl_marcador = {}
        for clave, nombre, color in (("X", nombre_x, CIAN), ("EMPATE", "Empates", AMBAR),
                                     ("O", nombre_o, CORAL)):
            caja = tk.Frame(fila, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
            caja.pack(side="left", fill="x", expand=True, padx=3)
            tk.Label(caja, text=nombre, bg=CARD, fg=color,
                     font=(FUENTE, 10, "bold")).pack(pady=(6, 0))
            etiqueta = tk.Label(caja, text="0", bg=CARD, fg=TEXTO, font=(FUENTE, 22, "bold"))
            etiqueta.pack(pady=(0, 4))
            self.lbl_marcador[clave] = etiqueta

        # botones
        botones = tk.Frame(panel, bg=BG)
        botones.pack(fill="x", pady=12)
        self.btn_revancha = boton(botones, "Revancha", self.al_revancha, VERDE)
        self.btn_revancha.pack(side="left", padx=(0, 8))
        activar_boton(self.btn_revancha, False)      # solo se activa al terminar la partida
        boton(botones, "Menú", self.al_menu, AMBAR).pack(side="left", padx=(0, 8))
        self.btn_sonido = boton(botones, "Sonido: SÍ", self.alternar_sonido, MUTED)
        self.btn_sonido.pack(side="left")

        # chat (solo en modo LAN)
        if al_chat is not None:
            self.construir_chat(panel)

        # atajo de teclado: 1-9 para jugar
        self.raiz = self.frame.winfo_toplevel()
        self.raiz.bind("<Key>", self.tecla)

        self.actualizar(self.tablero, self.turno)

    # ------------------------------------------------------------------
    # Construcción del chat
    # ------------------------------------------------------------------
    def construir_chat(self, panel):
        caja = tk.Frame(panel, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        caja.pack(fill="both", expand=True)
        tk.Label(caja, text="Chat con tu rival", bg=CARD, fg=MUTED,
                 font=(FUENTE, 10, "bold")).pack(anchor="w", padx=10, pady=(6, 0))
        self.txt_chat = tk.Text(caja, height=8, width=40, bg=CARD, fg=TEXTO, bd=0,
                                highlightthickness=0, wrap="word", state="disabled",
                                font=(FUENTE, 10))
        self.txt_chat.pack(fill="both", expand=True, padx=10, pady=4)
        self.txt_chat.tag_config("propio", foreground=CIAN)
        self.txt_chat.tag_config("rival", foreground=CORAL)
        self.txt_chat.tag_config("sistema", foreground=MUTED)

        fila = tk.Frame(caja, bg=CARD)
        fila.pack(fill="x", padx=10, pady=(0, 8))
        self.entrada_chat = tk.Entry(fila, bg=BG, fg=TEXTO, insertbackground=TEXTO,
                                     relief="flat", font=(FUENTE, 11))
        self.entrada_chat.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))
        self.entrada_chat.bind("<Return>", self.enviar_chat)
        boton(fila, "Enviar", self.enviar_chat, CIAN).pack(side="right")

    # ------------------------------------------------------------------
    # Entrada del usuario
    # ------------------------------------------------------------------
    def clic_casilla(self, casilla):
        self.al_jugar(casilla)

    def tecla(self, evento):
        """Teclas 1-9 juegan, salvo que el usuario esté escribiendo en el chat."""
        try:
            foco = self.frame.focus_get()
        except (KeyError, tk.TclError):
            return
        if isinstance(foco, tk.Entry):
            return
        if len(evento.char) == 1 and evento.char in "123456789":
            self.clic_casilla(int(evento.char))

    def enviar_chat(self, evento=None):
        texto = self.entrada_chat.get().strip()
        if texto == "":
            return
        texto = texto.replace("\n", " ")[:200]
        self.entrada_chat.delete(0, "end")
        self.chat("Tú", texto, True)
        self.al_chat(texto)

    def alternar_sonido(self):
        self.sonido = not self.sonido
        if self.sonido:
            self.btn_sonido.config(text="Sonido: SÍ")
        else:
            self.btn_sonido.config(text="Sonido: NO")

    # ------------------------------------------------------------------
    # Actualización de la pantalla (RF-03)
    # ------------------------------------------------------------------
    def es_mi_turno(self):
        if self.modo == "local":
            return True
        return game_logic.simbolo_de_turno(self.turno) == self.mi_simbolo

    def actualizar(self, tablero, turno):
        """Muestra el tablero y de quién es el turno (partida en curso)."""
        self.tablero = list(tablero)
        self.turno = turno
        self.fin = False
        simbolo = game_logic.simbolo_de_turno(turno)

        self.tablero_ui.color_hover = COLOR_SIMBOLO[simbolo]
        self.tablero_ui.activo = self.es_mi_turno()
        self.tablero_ui.dibujar(self.tablero)

        if self.modo == "local":
            self.lbl_turno.config(text="Turno de " + game_logic.nombre_jugador(simbolo),
                                  fg=COLOR_SIMBOLO[simbolo])
        elif self.es_mi_turno():
            self.lbl_turno.config(text="¡Tu turno! Juegas con " + simbolo, fg=VERDE)
        else:
            self.lbl_turno.config(text="Esperando a tu rival (" + simbolo + ")...", fg=AMBAR)
        self.mensaje("Elige una casilla libre: clic o tecla del 1 al 9.", MUTED)

    def terminar(self, tablero, resultado, linea):
        """Fin de partida: resalta la línea ganadora, suma al marcador y activa la revancha."""
        self.tablero = list(tablero)
        self.fin = True
        self.tablero_ui.activo = False
        self.tablero_ui.dibujar(self.tablero)
        if resultado != game_logic.EMPATE and linea is not None:
            self.tablero_ui.resaltar_linea(linea, COLOR_SIMBOLO[resultado])

        self.marcador[resultado] = self.marcador[resultado] + 1
        for clave in self.marcador:
            self.lbl_marcador[clave].config(text=str(self.marcador[clave]))

        if resultado == game_logic.EMPATE:
            color = AMBAR
        elif self.modo == "lan" and resultado != self.mi_simbolo:
            color = CORAL
        else:
            color = VERDE
        self.lbl_turno.config(text="Partida terminada", fg=AMBAR)
        self.mensaje(game_logic.mensaje_resultado(resultado), color)
        activar_boton(self.btn_revancha, True)
        self.pitar()

    def nueva_ronda(self, tablero, turno):
        """Revancha (RF-08): tablero limpio, el marcador se conserva."""
        activar_boton(self.btn_revancha, False)
        self.actualizar(tablero, turno)
        self.sistema("Nueva ronda: empieza el Jugador 1 (X).")

    def mensaje(self, texto, color=MUTED):
        self.lbl_mensaje.config(text=texto, fg=color)

    def error(self, texto):
        """Mensaje de error en rojo + pitido (prevención de errores)."""
        self.mensaje(texto, CORAL)
        self.pitar()

    def pitar(self):
        if self.sonido:
            self.frame.bell()

    def hay_partida_en_curso(self):
        """True si ya se jugó alguna casilla y la partida no terminó."""
        if self.fin:
            return False
        for casilla in self.tablero:
            if casilla == "X" or casilla == "O":
                return True
        return False

    # ------------------------------------------------------------------
    # Chat (solo LAN)
    # ------------------------------------------------------------------
    def escribir_chat(self, texto, etiqueta):
        if self.txt_chat is None:
            return
        self.txt_chat.config(state="normal")
        self.txt_chat.insert("end", texto + "\n", etiqueta)
        self.txt_chat.config(state="disabled")
        self.txt_chat.see("end")

    def chat(self, autor, texto, propio):
        if propio:
            self.escribir_chat(autor + ": " + texto, "propio")
        else:
            self.escribir_chat(autor + ": " + texto, "rival")

    def sistema(self, texto):
        self.escribir_chat("* " + texto, "sistema")
