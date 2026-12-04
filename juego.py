"""
juego.py - Archivo principal del "Tres en raya" (Tkinter).
Equipo: Three Code

Ejecutar:   python juego.py

Este archivo es el PUNTO DE ENTRADA. Solo hace tres cosas:
  1. Crear la ventana y mostrar el MENÚ con los 3 modos.
  2. Jugar el MODO LOCAL usando game_logic.py (la lógica) y ui_effects.py (la pantalla).
  3. Abrir las sesiones LAN: server.py (Jugador 1 / X) y client.py (Jugador 2 / O).

Archivos necesarios en la misma carpeta:
  game_logic.py, ui_effects.py, server.py, client.py, juego.py

Relación con los requisitos (Fase 1) y los diagramas RAPTOR (Fase 2):
  RF-01 modo local ............ iniciar_local() / jugada_local()
  RF-02 multijugador .......... iniciar_servidor() / iniciar_cliente()
  RF-03 mostrar tablero ....... pantalla.actualizar() / pantalla.terminar()
  RF-04 alternar turnos ....... game_logic.jugar() cambia el turno
  RF-05 validar jugada ........ game_logic.jugar() (DF2)
  RF-06 detectar ganador ...... game_logic.jugar() (DF3)
  RF-07 detectar empate ....... game_logic.jugar() (DF3)
  RF-08 reiniciar (revancha) .. revancha_local()
  DF1 = menú / flujo general   DF2 = validación de jugada   DF3 = ganador / empate

Criterios UX (Fase 5):
  PERCEPCIÓN: colores del juego (X cian, O coral) y tarjetas que se iluminan.
  ATENCIÓN:   la tarjeta bajo el cursor cambia de color.
  MEMORIA:    cada modo tiene un número (1, 2, 3) que también es su tecla de atajo.
  PREVENCIÓN DE ERRORES: se pide confirmación antes de abandonar una partida en curso.
"""

import tkinter as tk
from tkinter import messagebox

import client
import game_logic
import server
import ui_effects

ANCHO = 960
ALTO = 660


class Aplicacion:
    """
    Ventana principal. Guarda en qué pantalla estamos:
      self.pantalla -> PantallaJuego del modo local (None si no estamos en modo local)
      self.partida  -> diccionario de estado del modo local (game_logic.crear_partida())
      self.sesion   -> SesionServidor o SesionCliente cuando se juega por LAN
    """

    def __init__(self, root):
        self.root = root
        self.pantalla = None
        self.partida = None
        self.sesion = None
        self.saliendo = False

        root.title("Tres en raya · Three Code")
        root.configure(bg=ui_effects.BG)
        root.minsize(900, 600)

        # Ventana centrada en la pantalla
        ancho = ANCHO
        alto = min(ALTO, root.winfo_screenheight() - 80)
        x = (root.winfo_screenwidth() - ancho) // 2
        y = max(0, (root.winfo_screenheight() - alto) // 2 - 20)
        root.geometry("%dx%d+%d+%d" % (ancho, alto, x, y))

        # Al pulsar la X de la ventana se pide confirmación si hay partida en curso
        root.protocol("WM_DELETE_WINDOW", self.cerrar_app)

        # Todas las pantallas (menú, modo local, formularios LAN) se dibujan aquí dentro
        self.contenedor = tk.Frame(root, bg=ui_effects.BG)
        self.contenedor.pack(fill="both", expand=True)

        self.mostrar_inicio()

    # ======================================================================
    # Navegación entre pantallas (DF1: flujo general)
    # ======================================================================
    def limpiar_contenedor(self):
        """Quita los atajos de teclado y borra lo que hubiera en pantalla."""
        for tecla in ("<Key>", "<Key-1>", "<Key-2>", "<Key-3>", "<Escape>"):
            self.root.unbind(tecla)
        for widget in self.contenedor.winfo_children():
            widget.destroy()

    def mostrar_inicio(self):
        """Muestra el menú principal con los tres modos (DF1)."""
        if self.saliendo:
            return
        self.limpiar_contenedor()
        self.pantalla = None
        self.partida = None
        self.sesion = None
        self.construir_inicio()
        # Atajos de teclado: ayudan a la memoria y aceleran el uso
        self.root.bind("<Key-1>", lambda evento: self.iniciar_local())
        self.root.bind("<Key-2>", lambda evento: self.iniciar_servidor())
        self.root.bind("<Key-3>", lambda evento: self.iniciar_cliente())
        self.root.bind("<Escape>", lambda evento: self.cerrar_app())

    def volver_menu(self):
        """
        Server y client llaman a esta función cuando terminan (desconexión, botón Menú...).
        Se usa root.after(0, ...) para que el menú se dibuje DESPUÉS de que termine
        la función que nos llamó (no se destruyen widgets en medio de un evento).
        """
        if not self.saliendo:
            self.root.after(0, self.mostrar_inicio)

    def cerrar_app(self):
        """Cierra el programa. Si hay una partida en curso, pregunta primero."""
        en_curso = False
        if self.sesion is not None and self.sesion.pantalla is not None:
            en_curso = self.sesion.pantalla.hay_partida_en_curso()
        elif self.pantalla is not None:
            en_curso = self.pantalla.hay_partida_en_curso()

        if en_curso:
            quiere_salir = messagebox.askyesno(
                "Salir del juego",
                "Hay una partida en curso.\n¿Seguro que quieres salir?",
                parent=self.root)
            if not quiere_salir:
                return

        self.saliendo = True
        if self.sesion is not None:
            self.sesion.cerrar()          # cierra los sockets de la sesión LAN
        self.root.destroy()

    # ======================================================================
    # Menú principal
    # ======================================================================
    def construir_inicio(self):
        """Dibuja el título, las tres tarjetas de modo y el botón Salir."""
        fondo = tk.Frame(self.contenedor, bg=ui_effects.BG)
        fondo.pack(fill="both", expand=True)

        centro = tk.Frame(fondo, bg=ui_effects.BG)
        centro.place(relx=0.5, rely=0.47, anchor="center")

        # Título: X en cian, O en coral (los mismos colores de las fichas)
        titulo = tk.Frame(centro, bg=ui_effects.BG)
        titulo.pack()
        tk.Label(titulo, text="X", bg=ui_effects.BG, fg=ui_effects.CIAN,
                 font=(ui_effects.FUENTE, 44, "bold")).pack(side="left")
        tk.Label(titulo, text="  TRES EN RAYA  ", bg=ui_effects.BG, fg=ui_effects.TEXTO,
                 font=(ui_effects.FUENTE, 44, "bold")).pack(side="left")
        tk.Label(titulo, text="O", bg=ui_effects.BG, fg=ui_effects.CORAL,
                 font=(ui_effects.FUENTE, 44, "bold")).pack(side="left")
        tk.Label(centro, text="Three Code  ·  Elige cómo quieres jugar", bg=ui_effects.BG,
                 fg=ui_effects.MUTED, font=(ui_effects.FUENTE, 13)).pack(pady=(4, 24))

        # Una tarjeta por modo (RF-01 y RF-02)
        self.crear_tarjeta(centro, "1", "Modo Local",
                           "2 jugadores en esta misma computadora",
                           ui_effects.CIAN, self.iniciar_local)
        self.crear_tarjeta(centro, "2", "Crear Partida LAN",
                           "Servidor · Jugador 1 (X)",
                           ui_effects.VERDE, self.iniciar_servidor)
        self.crear_tarjeta(centro, "3", "Unirse a Partida LAN",
                           "Cliente · Jugador 2 (O)",
                           ui_effects.CORAL, self.iniciar_cliente)

        ui_effects.boton(centro, "Salir", self.cerrar_app, ui_effects.AMBAR).pack(pady=(22, 0))

        tk.Label(fondo, text="Atajos:  1 · 2 · 3  para elegir modo   ·   Esc para salir",
                 bg=ui_effects.BG, fg=ui_effects.MUTED,
                 font=(ui_effects.FUENTE, 10)).pack(side="bottom", pady=14)

    def crear_tarjeta(self, padre, numero, titulo, detalle, color, comando):
        """
        Crea una tarjeta clicable. Al pasar el cursor se ilumina con el color del modo
        (ATENCIÓN: el usuario ve qué opción va a elegir).
        """
        tarjeta = tk.Frame(padre, bg=ui_effects.CARD, highlightthickness=2,
                           highlightbackground=ui_effects.BORDER,
                           width=520, height=84, cursor="hand2")
        tarjeta.pack(pady=6)
        tarjeta.pack_propagate(False)          # la tarjeta conserva su tamaño fijo

        lbl_numero = tk.Label(tarjeta, text=numero, bg=ui_effects.CARD, fg=color,
                              font=(ui_effects.FUENTE, 34, "bold"), width=2)
        lbl_numero.pack(side="left", padx=(20, 8))

        cuerpo = tk.Frame(tarjeta, bg=ui_effects.CARD)
        cuerpo.pack(side="left", fill="both", expand=True)
        lbl_titulo = tk.Label(cuerpo, text=titulo, bg=ui_effects.CARD, fg=ui_effects.TEXTO,
                              font=(ui_effects.FUENTE, 15, "bold"), anchor="w")
        lbl_titulo.pack(fill="x", pady=(16, 0))
        lbl_detalle = tk.Label(cuerpo, text=detalle, bg=ui_effects.CARD, fg=ui_effects.MUTED,
                               font=(ui_effects.FUENTE, 10), anchor="w")
        lbl_detalle.pack(fill="x")

        partes = (tarjeta, lbl_numero, cuerpo, lbl_titulo, lbl_detalle)

        def pintar(activa):
            """Cambia los colores de toda la tarjeta según el cursor esté encima o no."""
            if activa:
                fondo = ui_effects.mezclar(ui_effects.CARD, color, 0.14)
                borde = color
                letra = "#FFFFFF"
            else:
                fondo = ui_effects.CARD
                borde = ui_effects.BORDER
                letra = ui_effects.TEXTO
            try:
                for parte in partes:
                    parte.config(bg=fondo)
                tarjeta.config(highlightbackground=borde)
                lbl_titulo.config(fg=letra)
            except tk.TclError:
                pass                           # la tarjeta ya fue destruida

        def al_entrar(evento):
            pintar(True)

        def al_salir(evento):
            # Al pasar de la tarjeta a uno de sus hijos Tk avisa "salió" por un instante.
            # Por eso se revisa, un momento después, si el cursor sigue dentro de la tarjeta.
            def revisar():
                try:
                    x = tarjeta.winfo_pointerx() - tarjeta.winfo_rootx()
                    y = tarjeta.winfo_pointery() - tarjeta.winfo_rooty()
                    dentro = 0 <= x < tarjeta.winfo_width() and 0 <= y < tarjeta.winfo_height()
                except tk.TclError:
                    return                     # la tarjeta ya fue destruida
                if not dentro:
                    pintar(False)
            self.root.after(20, revisar)

        def al_pulsar(evento):
            comando()

        for parte in partes:
            parte.bind("<Enter>", al_entrar)
            parte.bind("<Leave>", al_salir)
            parte.bind("<Button-1>", al_pulsar)

    # ======================================================================
    # Modo Local (RF-01)
    # ======================================================================
    def iniciar_local(self):
        """RF-01: dos jugadores en la misma computadora. X inicia siempre."""
        self.limpiar_contenedor()
        self.partida = game_logic.crear_partida()          # diccionario de estado nuevo
        self.pantalla = ui_effects.PantallaJuego(
            self.contenedor, "local", "Modo local · 2 jugadores",
            self.jugada_local, self.revancha_local, self.pedir_menu_local)
        self.pantalla.mensaje("Modo local: empieza el Jugador 1 (X). "
                              "Clic en una casilla o tecla del 1 al 9.", ui_effects.MUTED)

    def jugada_local(self, casilla):
        """
        Se pulsó una casilla (clic o tecla 1-9).  RF-04, RF-05, RF-06, RF-07  ·  DF2 + DF3
        game_logic.jugar() valida en dos etapas, coloca la ficha, evalúa ganador/empate
        y cambia el turno. Si la jugada es inválida, el turno se conserva.
        """
        partida = self.partida
        simbolo = game_logic.simbolo_de_turno(partida["turno"])
        ok, mensaje = game_logic.jugar(partida, casilla, simbolo)

        if not ok:
            self.pantalla.error(mensaje)                   # mensaje claro + pitido
        elif game_logic.partida_terminada(partida):        # ganador o empate (DF3)
            self.pantalla.terminar(partida["tablero"], partida["resultado"],
                                   partida["linea_ganadora"])
        else:                                              # la partida sigue (RF-03, RF-04)
            self.pantalla.actualizar(partida["tablero"], partida["turno"])

    def revancha_local(self):
        """RF-08: tablero nuevo (X vuelve a iniciar). El marcador se conserva."""
        if game_logic.partida_terminada(self.partida):
            game_logic.reiniciar_partida(self.partida)
            self.pantalla.nueva_ronda(self.partida["tablero"], self.partida["turno"])

    def pedir_menu_local(self):
        """Botón Menú del modo local: confirma si hay una partida en curso."""
        if self.pantalla.hay_partida_en_curso():
            quiere_salir = messagebox.askyesno(
                "Salir de la partida",
                "Hay una partida en curso.\n¿Seguro que quieres salir?",
                parent=self.root)
            if not quiere_salir:
                return
        self.root.after(0, self.mostrar_inicio)

    # ======================================================================
    # Modos LAN (RF-02)
    # ======================================================================
    def iniciar_servidor(self):
        """RF-02: Jugador 1 crea el servidor (la lógica vive en server.py)."""
        self.limpiar_contenedor()
        self.sesion = server.SesionServidor(self.root, self.contenedor, self.volver_menu)
        self.sesion.iniciar()

    def iniciar_cliente(self):
        """RF-02: Jugador 2 se conecta al servidor (la lógica vive en client.py)."""
        self.limpiar_contenedor()
        self.sesion = client.SesionCliente(self.root, self.contenedor, self.volver_menu)
        self.sesion.iniciar()


def main():
    root = tk.Tk()
    Aplicacion(root)
    root.mainloop()


if __name__ == "__main__":
    main()
