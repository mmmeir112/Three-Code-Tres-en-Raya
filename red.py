"""Operaciones compartidas por las sesiones LAN de Three Code."""
import socket
import tkinter as tk
from tkinter import messagebox

import game_logic
import ui_effects

PUERTO_POR_DEFECTO = 5000

def leer_puerto(texto):
    try:
        puerto = int(texto or PUERTO_POR_DEFECTO)
    except ValueError:
        return None
    return puerto if 1024 <= puerto <= 65535 else None

class SesionLAN:
    def __init__(self, root, contenedor, al_salir):
        self.root = root
        self.al_salir = al_salir
        self.raiz = tk.Frame(contenedor, bg=ui_effects.BG)
        self.raiz.pack(fill="both", expand=True)
        self.pantalla = None
        self.formulario = None
        self.conn = None
        self.puerto = PUERTO_POR_DEFECTO
        self.nombre_o = game_logic.NOMBRE_DEFECTO[game_logic.JUGADOR_2]
        self.nombre_x = game_logic.NOMBRE_DEFECTO[game_logic.JUGADOR_1]
        self.cerrado = False
        self.perdida = False

    def cerrar_sockets(self):
        self.cerrar_socket()

    def ejecutar_en_tk(self, funcion, *args):
        try:
            self.root.after(0, self.ejecutar_si_activo, funcion, args)
        except (RuntimeError, tk.TclError):
            pass

    def ejecutar_si_activo(self, funcion, args):
        if not self.cerrado:
            try:
                funcion(*args)
            except tk.TclError:
                pass                               # la pantalla ya no existe

    def enviar(self, mensaje):
        if self.conn is None or self.perdida or self.cerrado:
            return False
        mensaje = mensaje.replace("\r", " ").replace("\n", " ")
        try:
            self.conn.sendall((mensaje + "\n").encode("utf-8"))
            return True
        except OSError:
            self.conexion_perdida()
            return False

    def pedir_menu(self):
        if self.pantalla is not None and self.pantalla.hay_partida_en_curso():
            try:
                quiere_salir = messagebox.askyesno(
                    "Salir de la partida",
                    "Hay una partida en curso.\n¿Seguro que quieres salir?",
                    parent=self.root)
            except tk.TclError:
                quiere_salir = True
            if not quiere_salir:
                return
        self.cerrar()

    def cerrar_socket(self):
        if self.conn is not None:
            try:
                self.conn.shutdown(socket.SHUT_RDWR)   # despierta al hilo que está leyendo
            except OSError:
                pass
            try:
                self.conn.close()
            except OSError:
                pass

    def cerrar(self):
        if self.cerrado:
            return
        self.cerrado = True
        self.cerrar_sockets()
        try:
            self.root.unbind("<Escape>")
        except tk.TclError:
            pass
        if self.al_salir is not None:
            self.al_salir()
