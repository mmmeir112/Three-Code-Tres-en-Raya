"""
client.py - Cliente TCP del "Tres en raya" (Jugador 2 / 'O').
Equipo: Three Code

Pasos del cliente (Fase 4, modo multijugador - Cliente):
  1. Conectarse al servidor   -> conectar() + hilo_conexion()
  2. Enviar la jugada         -> jugada_local()   (valida primero y luego envía JUGADA|n)
  3. Recibir el resultado     -> escuchar() + procesar()  (ESTADO o FIN)
  4. Mostrar el resultado     -> pantalla.actualizar() / pantalla.terminar()

Relación con los requisitos y diagramas:
  RF-02 multijugador cliente-servidor     RF-03 mostrar estado
  RF-04 turnos     RF-05 validar jugada   RF-06 ganador   RF-07 empate   RF-08 revancha
  DF1 = flujo general   DF2 = validación de jugada   DF3 = ganador / empate

Hilos y Tkinter:
  - Un hilo secundario conecta y lee mensajes del servidor (así la ventana no se congela).
  - Cada mensaje pasa al hilo principal con root.after(0, ...), el único que toca Tkinter.

PROTOCOLO (idéntico al de server.py; texto UTF-8, un mensaje por línea '\\n'):
  Cliente -> Servidor              Servidor -> Cliente
    CONECTAR|J2                      ESTADO|<9 caracteres>|<turno 1 o 2>
    JUGADA|<1..9>                    FIN|<9 caracteres>|<X, O o EMPATE>|<línea, p. ej. 0,1,2 o ->
    CHAT|<texto>                     ERROR|<mensaje>
    REINICIO                         REINICIO|<9 caracteres>|<turno>
  (CHAT va en ambos sentidos)
"""

import socket
import threading
import tkinter as tk
from tkinter import messagebox

import game_logic
import ui_effects

IP_POR_DEFECTO = "127.0.0.1"
PUERTO_POR_DEFECTO = 5000
TIMEOUT_CONEXION = 5          # segundos para conectarse
MAX_LINEA = 1024              # tamaño máximo de un mensaje


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def ip_valida(texto):
    """True si 'texto' es una IPv4 válida: cuatro números del 0 al 255 separados por puntos."""
    partes = texto.split(".")
    if len(partes) != 4:
        return False
    for parte in partes:
        if not parte.isdigit() or int(parte) > 255:
            return False
    return True


def limpiar_texto(texto):
    """Quita caracteres raros y recorta a 200 caracteres (lo que manda el servidor no es confiable)."""
    limpio = ""
    for caracter in texto:
        if caracter.isprintable():
            limpio = limpio + caracter
    return limpio[:200].strip()


def tablero_valido(texto):
    """True si son 9 caracteres y cada uno es 'X', 'O' o el número de su propia casilla."""
    if len(texto) != 9:
        return False
    for indice in range(9):
        c = texto[indice]
        if c != "X" and c != "O" and c != str(indice + 1):
            return False
    return True


def leer_estado(resto):
    """
    Interpreta '<9 caracteres>|<turno>' (mensajes ESTADO y REINICIO).
    Devuelve (tablero_lista, turno_int) o None si el mensaje no es válido.
    """
    partes = resto.split("|")
    if len(partes) != 2:
        return None
    if partes[1] != "1" and partes[1] != "2":
        return None
    if not tablero_valido(partes[0]):
        return None
    return game_logic.texto_a_tablero(partes[0]), int(partes[1])


# --------------------------------------------------------------------------
# Sesión del cliente
# --------------------------------------------------------------------------
class SesionCliente:
    """
    Controla todo el modo "Unirse a partida".
      root       -> ventana principal (tk.Tk)
      contenedor -> frame donde se dibuja el formulario y luego la pantalla de juego
      al_salir   -> función sin argumentos: juego.py vuelve al menú principal
    """

    def __init__(self, root, contenedor, al_salir):
        self.root = root
        self.al_salir = al_salir
        self.raiz = tk.Frame(contenedor, bg=ui_effects.BG)
        self.raiz.pack(fill="both", expand=True)

        self.pantalla = None
        self.formulario = None
        self.conn = None
        self.ip = IP_POR_DEFECTO
        self.puerto = PUERTO_POR_DEFECTO
        self.conectando = False        # True mientras se intenta conectar
        self.pendiente = False         # True si ya se envió una JUGADA y falta la respuesta
        self.cerrado = False
        self.perdida = False

    # ======================================================================
    # Formulario de conexión (IP y puerto)
    # ======================================================================
    def iniciar(self):
        self.mostrar_config("")

    def mostrar_config(self, mensaje):
        """Formulario con IP y puerto (RF-02). Los datos se validan ANTES de conectar."""
        if self.formulario is not None:
            self.formulario.destroy()
        self.formulario, caja = ui_effects.crear_formulario(
            self.raiz, "UNIRSE A PARTIDA", "Cliente · Jugador 2 (O)")
        self.ent_ip = ui_effects.campo_texto(
            caja, "IP del servidor (Enter = %s)" % IP_POR_DEFECTO, self.ip)
        self.ent_puerto = ui_effects.campo_texto(
            caja, "Puerto (Enter = %d)" % PUERTO_POR_DEFECTO, str(self.puerto))
        self.ent_ip.bind("<Return>", lambda evento: self.conectar())
        self.ent_puerto.bind("<Return>", lambda evento: self.conectar())
        self.ent_ip.focus_set()
        self.lbl_error = tk.Label(caja, text=mensaje, bg=ui_effects.CARD, fg=ui_effects.AMBAR,
                                  font=(ui_effects.FUENTE, 10), wraplength=380)
        self.lbl_error.pack(pady=(8, 0))
        self.btn_conectar = ui_effects.boton(caja, "Conectar", self.conectar, ui_effects.VERDE)
        self.btn_conectar.pack(pady=(14, 6))
        ui_effects.boton(caja, "Volver al menú", self.cerrar, ui_effects.TEXTO).pack()

    def conectar(self):
        """PASO 1: valida IP y puerto y lanza el hilo que se conecta al servidor."""
        if self.conectando or self.conn is not None:
            return
        ip = self.ent_ip.get().strip()
        if ip == "":
            ip = IP_POR_DEFECTO
        texto_puerto = self.ent_puerto.get().strip()
        if texto_puerto == "":
            texto_puerto = str(PUERTO_POR_DEFECTO)

        if not ip_valida(ip):                                      # prevención de errores
            self.lbl_error.config(text="IP inválida: usa el formato 192.168.56.10",
                                  fg=ui_effects.AMBAR)
            return
        if not (texto_puerto.isdigit() and 1024 <= int(texto_puerto) <= 65535):
            self.lbl_error.config(text="Puerto inválido: usa un número entre 1024 y 65535.",
                                  fg=ui_effects.AMBAR)
            return

        self.ip = ip
        self.puerto = int(texto_puerto)
        self.conectando = True
        self.perdida = False
        self.lbl_error.config(text="Conectando a %s:%d..." % (self.ip, self.puerto),
                              fg=ui_effects.VERDE)
        ui_effects.activar_boton(self.btn_conectar, False)
        hilo = threading.Thread(target=self.hilo_conexion, daemon=True)
        hilo.start()

    def fallo_conexion(self, mensaje):
        """No se pudo conectar: se vuelve al formulario para reintentar."""
        self.conectando = False
        self.cerrar_socket()
        self.conn = None
        if self.pantalla is None:
            self.mostrar_config(mensaje)

    # ======================================================================
    # HILO DE RED (solo conecta y lee; nunca toca widgets)
    # ======================================================================
    def ejecutar_en_tk(self, funcion, *args):
        """Pide al hilo principal de Tkinter que ejecute 'funcion' (root.after(0, ...))."""
        try:
            self.root.after(0, self.ejecutar_si_activo, funcion, args)
        except (RuntimeError, tk.TclError):
            pass

    def ejecutar_si_activo(self, funcion, args):
        if not self.cerrado:
            funcion(*args)

    def hilo_conexion(self):
        """Se conecta al servidor (connect) y le envía CONECTAR|J2."""
        try:
            s = socket.create_connection((self.ip, self.puerto), timeout=TIMEOUT_CONEXION)
            s.settimeout(None)
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            s.sendall(b"CONECTAR|J2\n")
        except ConnectionRefusedError:
            self.ejecutar_en_tk(self.fallo_conexion,
                                "Conexión rechazada: verifica que el servidor esté creado "
                                "y que la IP y el puerto sean correctos.")
            return
        except socket.timeout:
            self.ejecutar_en_tk(self.fallo_conexion,
                                "Tiempo de espera agotado: el servidor no respondió.")
            return
        except OSError as error:
            self.ejecutar_en_tk(self.fallo_conexion, "No se pudo conectar: %s" % error)
            return

        if self.cerrado:                       # el usuario volvió al menú mientras conectaba
            s.close()
            return
        self.conn = s
        self.escuchar(s)

    def escuchar(self, s):
        """PASO 3: leer mensajes del servidor (uno por línea) hasta que se desconecte."""
        archivo = s.makefile("r", encoding="utf-8", errors="replace", newline="\n")
        try:
            while not self.cerrado:
                linea = archivo.readline(MAX_LINEA)
                if linea == "":                # el servidor cerró la conexión
                    break
                linea = linea.strip()
                if linea != "":
                    self.ejecutar_en_tk(self.procesar, linea)
        except (OSError, ValueError):          # desconexión abrupta
            pass
        self.ejecutar_en_tk(self.conexion_perdida)

    # ======================================================================
    # PARTIDA (hilo principal de Tkinter)
    # ======================================================================
    def procesar(self, linea):
        """Mensaje completo recibido del servidor."""
        orden, _, resto = linea.partition("|")

        if self.pantalla is None:                    # todavía no empieza la partida
            if orden == "ESTADO":
                estado = leer_estado(resto)
                if estado is not None:
                    self.iniciar_partida(estado[0], estado[1])
            elif orden == "ERROR":
                texto = limpiar_texto(resto)
                if texto == "":
                    texto = "El servidor rechazó la conexión."
                self.fallo_conexion(texto)
            return

        if orden == "ESTADO":                        # RF-03: mostrar el estado
            estado = leer_estado(resto)
            if estado is not None:
                self.pendiente = False
                self.pantalla.actualizar(estado[0], estado[1])
        elif orden == "FIN":                         # RF-06 / RF-07: ganador o empate (DF3)
            self.procesar_fin(resto)
        elif orden == "REINICIO":                    # RF-08: revancha
            estado = leer_estado(resto)
            if estado is not None:
                self.pendiente = False
                self.pantalla.nueva_ronda(estado[0], estado[1])
        elif orden == "ERROR":
            self.pendiente = False
            texto = limpiar_texto(resto)
            if texto == "":
                texto = "Jugada no válida."
            self.pantalla.error(texto)
        elif orden == "CHAT":
            texto = limpiar_texto(resto)
            if texto != "":
                self.pantalla.chat("Rival", texto, False)

    def procesar_fin(self, resto):
        """FIN|<tablero>|<X, O o EMPATE>|<línea>: muestra el resultado final."""
        partes = resto.split("|")
        if len(partes) != 3 or not tablero_valido(partes[0]):
            return
        resultado = partes[1]
        if resultado != game_logic.JUGADOR_1 and resultado != game_logic.JUGADOR_2 \
                and resultado != game_logic.EMPATE:
            return
        try:
            linea = game_logic.texto_a_linea(partes[2])
        except ValueError:
            return
        if linea is not None:
            for indice in linea:
                if indice < 0 or indice > 8:
                    return
        self.pendiente = False
        self.pantalla.terminar(game_logic.texto_a_tablero(partes[0]), resultado, linea)

    def iniciar_partida(self, tablero, turno):
        """Llegó el primer ESTADO: se reemplaza el formulario por la pantalla de juego."""
        self.conectando = False
        self.formulario.destroy()
        self.formulario = None
        self.pantalla = ui_effects.PantallaJuego(
            self.raiz, "lan", "Cliente · %s:%d" % (self.ip, self.puerto),
            self.jugada_local, self.revancha, self.pedir_menu,
            mi_simbolo=game_logic.JUGADOR_2, al_chat=self.enviar_chat)
        self.pantalla.sistema("Conectado a %s:%d. Tú eres el Jugador 2 (O)." % (self.ip, self.puerto))
        self.pantalla.actualizar(tablero, turno)

    def jugada_local(self, casilla):
        """
        PASO 2: el Jugador 2 pulsó una casilla (RF-05, DF2).
        Se valida aquí (formato, casilla libre, turno) y recién después se envía.
        El servidor vuelve a validar: él es la autoridad.
        """
        if self.pendiente:                         # ya hay una jugada en camino
            return
        if self.pantalla.fin:
            self.pantalla.error(game_logic.MSG_PARTIDA_TERMINADA)
            return
        if not self.pantalla.es_mi_turno():
            self.pantalla.error(game_logic.MSG_NO_ES_TU_TURNO)
            return
        ok, resultado = game_logic.validar_jugada(self.pantalla.tablero, casilla)
        if not ok:
            self.pantalla.error(resultado)         # el turno se conserva
            return
        if self.enviar("JUGADA|" + str(resultado)):
            self.pendiente = True

    def revancha(self):
        """Botón Revancha (RF-08): pide al servidor una nueva ronda (solo si la partida terminó)."""
        if self.pantalla.fin:
            ui_effects.activar_boton(self.pantalla.btn_revancha, False)   # evita pulsarlo dos veces
            self.enviar("REINICIO")

    def enviar_chat(self, texto):
        self.enviar("CHAT|" + texto)

    # ======================================================================
    # ENVÍO Y CIERRE
    # ======================================================================
    def enviar(self, mensaje):
        """Envía una línea al servidor. Devuelve False si no se pudo (desconexión)."""
        if self.conn is None or self.perdida:
            return False
        mensaje = mensaje.replace("\r", " ").replace("\n", " ")
        try:
            self.conn.sendall((mensaje + "\n").encode("utf-8"))
            return True
        except OSError:
            self.conexion_perdida()
            return False

    def conexion_perdida(self):
        """El servidor se fue (cierre o caída): se avisa y se vuelve al menú."""
        if self.cerrado or self.perdida:
            return
        if self.pantalla is None:                  # se cayó antes de empezar la partida
            self.fallo_conexion("El servidor cerró la conexión antes de empezar.")
            return
        self.perdida = True
        self.cerrar_socket()
        try:
            messagebox.showwarning(
                "Conexión perdida",
                "Se perdió la conexión con el servidor.\nVolverás al menú principal.",
                parent=self.root)
        except tk.TclError:
            pass
        self.cerrar()

    def pedir_menu(self):
        """Botón Menú: pide confirmación si hay una partida en curso (prevención de errores)."""
        if self.pantalla is not None and self.pantalla.hay_partida_en_curso():
            if not messagebox.askyesno("Salir de la partida",
                                       "Hay una partida en curso.\n¿Seguro que quieres salir?",
                                       parent=self.root):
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
        """Cierra el socket y vuelve al menú (sin cerrar el programa)."""
        if self.cerrado:
            return
        self.cerrado = True
        self.cerrar_socket()
        if self.al_salir is not None:
            self.al_salir()
