"""Tres en raya de Three Code. Menú, partidas locales y acceso al modo LAN."""

import tkinter as tk
from tkinter import messagebox

import client
import game_logic
import server
import ui_effects

ANCHO = 960
ALTO = 660
PAUSA_DESCONEXION = 2500        # ms que se ve "RIVAL DESCONECTADO" antes de volver al menú

def decidir_banner(resultado, mi_simbolo, nombre_x, nombre_o):
    nombres = {game_logic.JUGADOR_1: nombre_x, game_logic.JUGADOR_2: nombre_o}
    colores = {game_logic.JUGADOR_1: ui_effects.CIAN, game_logic.JUGADOR_2: ui_effects.CORAL}

    if resultado == game_logic.EMPATE:
        return {"titulo": "¡EMPATE!", "color": ui_effects.DORADO, "acento": ui_effects.DORADO,
                "subtitulo": [("NADIE GANÓ • PULSA REVANCHA", ui_effects.TEXTO)]}

    if resultado != game_logic.JUGADOR_1 and resultado != game_logic.JUGADOR_2:
        return None                                       # EN_CURSO u otro valor: sin cartel

    ganador = resultado
    perdedor = game_logic.JUGADOR_2 if ganador == game_logic.JUGADOR_1 else game_logic.JUGADOR_1
    nombre_ganador = "%s (%s)" % (nombres[ganador], ganador)
    nombre_perdedor = "%s (%s)" % (nombres[perdedor], perdedor)

    if mi_simbolo is None:
        return {"titulo": "¡GANÓ %s!" % nombres[ganador], "color": colores[ganador],
                "acento": colores[ganador],
                "subtitulo": [("VENCIÓ A ", ui_effects.TEXTO),
                              (nombre_perdedor, colores[perdedor]),
                              (" • PULSA REVANCHA", ui_effects.TEXTO)]}

    if ganador == mi_simbolo:
        return {"titulo": "¡GANASTE!", "color": ui_effects.DORADO, "acento": ui_effects.CIAN,
                "subtitulo": [("VENCISTE A ", ui_effects.TEXTO),
                              (nombre_perdedor, colores[perdedor]),
                              (" • PULSA REVANCHA", ui_effects.TEXTO)]}
    return {"titulo": "¡PERDISTE!", "color": ui_effects.CORAL, "acento": ui_effects.CORAL,
            "subtitulo": [("GANÓ ", ui_effects.TEXTO),
                          (nombre_ganador, colores[ganador]),
                          (" EN LAN • PULSA REVANCHA", ui_effects.TEXTO)]}

class Aplicacion:

    def __init__(self, root):
        self.root = root
        self.pantalla = None
        self.partida = None
        self.sesion = None
        self.saliendo = False
        self.id_menu = None          # temporizador pendiente de "volver al menú"

        root.title("Tres en raya · Three Code")
        root.configure(bg=ui_effects.BG)
        root.minsize(900, 600)

        ancho = ANCHO
        alto = min(ALTO, root.winfo_screenheight() - 80)
        x = (root.winfo_screenwidth() - ancho) // 2
        y = max(0, (root.winfo_screenheight() - alto) // 2 - 20)
        root.geometry("%dx%d+%d+%d" % (ancho, alto, x, y))

        root.protocol("WM_DELETE_WINDOW", self.cerrar_app)

        ui_effects.configurar_banner(decidir_banner)

        self.contenedor = tk.Frame(root, bg=ui_effects.BG)
        self.contenedor.pack(fill="both", expand=True)

        self.mostrar_inicio()

    def diferir(self, funcion):
        if not self.saliendo:
            self.root.after(0, funcion)

    def quitar_banner(self, pantalla):
        if pantalla is None:
            return
        try:
            pantalla.ocultar_banner()
        except (tk.TclError, AttributeError):
            pass                                  # la pantalla ya se destruyó

    def limpiar_contenedor(self):
        self.quitar_banner(self.pantalla)
        self.quitar_banner(getattr(self.sesion, "pantalla", None))
        if self.id_menu is not None:
            try:
                self.root.after_cancel(self.id_menu)
            except tk.TclError:
                pass
            self.id_menu = None
        for tecla in ("<Key>", "<Key-1>", "<Key-2>", "<Key-3>", "<Escape>"):
            self.root.unbind(tecla)
        for widget in self.contenedor.winfo_children():
            widget.destroy()

    def mostrar_inicio(self):
        if self.saliendo:
            return
        self.limpiar_contenedor()
        self.pantalla = None
        self.partida = None
        self.sesion = None
        ui_effects.PantallaMenu(
            self.contenedor,
            lambda: self.diferir(self.iniciar_local),
            lambda: self.diferir(self.iniciar_servidor),
            lambda: self.diferir(self.iniciar_cliente),
            lambda: self.diferir(self.cerrar_app))
        self.root.bind("<Key-1>", lambda evento: self.iniciar_local())
        self.root.bind("<Key-2>", lambda evento: self.iniciar_servidor())
        self.root.bind("<Key-3>", lambda evento: self.iniciar_cliente())
        self.root.bind("<Escape>", lambda evento: self.cerrar_app())

    def volver_menu(self):
        if self.saliendo:
            return
        sesion = self.sesion
        pantalla = getattr(sesion, "pantalla", None) if sesion is not None else None
        if sesion is not None and getattr(sesion, "perdida", False) and pantalla is not None:
            self.quitar_banner(pantalla)          # [BANNER] el aviso de desconexión se ve completo
            try:
                pantalla.rival_desconectado()
                self.id_menu = self.root.after(PAUSA_DESCONEXION, self.mostrar_inicio)
                return
            except tk.TclError:
                pass                              # la pantalla ya no existe: ir directo al menú
        self.root.after(0, self.mostrar_inicio)

    def cerrar_app(self):
        en_curso = False
        try:
            if self.sesion is not None and self.sesion.pantalla is not None:
                en_curso = self.sesion.pantalla.hay_partida_en_curso()
            elif self.pantalla is not None:
                en_curso = self.pantalla.hay_partida_en_curso()
        except tk.TclError:
            en_curso = False

        if en_curso:
            quiere_salir = messagebox.askyesno(
                "Salir del juego",
                "Hay una partida en curso.\n¿Seguro que quieres salir?",
                parent=self.root)
            if not quiere_salir:
                return

        self.saliendo = True
        if self.sesion is not None:
            try:
                self.sesion.cerrar()          # cierra los sockets de la sesión LAN
            except (OSError, tk.TclError):
                pass
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def iniciar_local(self):
        self.limpiar_contenedor()
        self.pantalla = None
        self.partida = None
        self.sesion = None
        ui_effects.formulario_nombres_local(
            self.contenedor,
            lambda nombre_x, nombre_o: self.diferir(lambda: self.comenzar_local(nombre_x, nombre_o)),
            lambda: self.diferir(self.mostrar_inicio))
        self.root.bind("<Escape>", lambda evento: self.mostrar_inicio())

    def comenzar_local(self, nombre_x, nombre_o):
        nombre_x = ui_effects.normalizar_nombre(nombre_x, "PLAYER X")
        nombre_o = ui_effects.normalizar_nombre(nombre_o, "PLAYER O")
        self.limpiar_contenedor()
        self.partida = game_logic.crear_partida()          # diccionario de estado nuevo
        self.pantalla = ui_effects.PantallaJuego(
            self.contenedor, "local", nombre_x, nombre_o,
            self.jugada_local, self.revancha_local, self.pedir_menu_local)
        self.pantalla.mensaje("Modo local: empieza %s (X). Clic en una casilla o tecla del 1 al 9."
                              % nombre_x, ui_effects.MUTED)

    def jugada_local(self, casilla):
        partida = self.partida
        simbolo = game_logic.simbolo_de_turno(partida["turno"])
        ok, mensaje = game_logic.jugar(partida, casilla, simbolo)

        if not ok:
            self.pantalla.error(mensaje)                   # aviso en la barra inferior
        elif game_logic.partida_terminada(partida):        # ganador o empate (DF3)
            self.pantalla.terminar(partida["tablero"], partida["resultado"],
                                   partida["linea_ganadora"])
        else:                                              # la partida sigue (RF-03, RF-04)
            self.pantalla.actualizar(partida["tablero"], partida["turno"])

    def revancha_local(self):
        if self.partida is not None and game_logic.partida_terminada(self.partida):
            self.quitar_banner(self.pantalla)     # [BANNER] la ronda nueva empieza sin cartel
            game_logic.reiniciar_partida(self.partida)
            self.pantalla.nueva_ronda(self.partida["tablero"], self.partida["turno"])

    def pedir_menu_local(self):
        if self.pantalla is not None and self.pantalla.hay_partida_en_curso():
            quiere_salir = messagebox.askyesno(
                "Salir de la partida",
                "Hay una partida en curso.\n¿Seguro que quieres salir?",
                parent=self.root)
            if not quiere_salir:
                return
        self.diferir(self.mostrar_inicio)

    def iniciar_servidor(self):
        self.iniciar_lan(server.SesionServidor)

    def iniciar_cliente(self):
        self.iniciar_lan(client.SesionCliente)

    def iniciar_lan(self, tipo_sesion):
        self.limpiar_contenedor()
        self.pantalla = None
        self.sesion = tipo_sesion(self.root, self.contenedor, self.volver_menu)
        self.sesion.iniciar()

def main():
    root = tk.Tk()
    ui_effects.iniciar_fuente(root)
    Aplicacion(root)
    root.mainloop()

if __name__ == "__main__":
    main()
