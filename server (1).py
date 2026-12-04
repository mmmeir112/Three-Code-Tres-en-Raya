"""
server.py - Servidor TCP del "Tres en raya" (Jugador 1 / 'X').
Equipo: Three Code

Pasos del servidor (Fase 4, modo multijugador - Servidor):
  1. Crear el socket          -> iniciar_escucha()
  2. Esperar la conexión      -> hilo_red()  (hilo secundario)
  3. Recibir la jugada del cliente -> escuchar() + procesar()
  4. Procesar el resultado    -> game_logic.jugar()  (el servidor es la AUTORIDAD del juego)
  5. Enviar el resultado      -> sincronizar()  (ESTADO o FIN)

Relación con los requisitos y diagramas:
  RF-02 multijugador cliente-servidor     RF-03 mostrar estado
  RF-04 turnos     RF-05 validar jugada   RF-06 ganador   RF-07 empate   RF-08 revancha
  DF1 = flujo general   DF2 = validación de jugada   DF3 = ganador / empate

Hilos y Tkinter:
  - El hilo secundario SOLO lee mensajes del rival.
  - Cada mensaje se entrega al hilo principal con root.after(0, ...), porque Tkinter
    solo debe tocarse desde el hilo principal. Todos los send() ocurren ahí también.

PROTOCOLO (texto UTF-8, un mensaje por línea terminada en '\\n'):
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

PUERTO_POR_DEFECTO = 5000
HOST = "0.0.0.0"          # escucha en todas las interfaces (necesario para la red LAN / VM)
MAX_LINEA = 1024          # tamaño máximo de un mensaje


# --------------------------------------------------------------------------
# Utilidades de red
# --------------------------------------------------------------------------
def obtener_ips_locales():
    """Devuelve las IPs de esta PC/VM (sin 127.x) para que el Jugador 2 sepa a dónde conectarse."""
    ips = []
    try:                                    # IP de salida habitual (no envía ningún paquete)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:                                    # todas las IPs que tenga el equipo
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if ip not in ips:
                ips.append(ip)
    except OSError:
        pass
    resultado = []
    for ip in ips:
        if not ip.startswith("127."):
            resultado.append(ip)
    if len(resultado) == 0:
        resultado.append("127.0.0.1")
    return resultado


def limpiar_texto(texto):
    """Quita caracteres raros y recorta a 200 caracteres (lo que manda el rival no es confiable)."""
    limpio = ""
    for caracter in texto:
        if caracter.isprintable():
            limpio = limpio + caracter
    return limpio[:200].strip()


# --------------------------------------------------------------------------
# Sesión del servidor
# --------------------------------------------------------------------------
class SesionServidor:
    """
    Controla todo el modo "Crear partida".
      root       -> ventana principal (tk.Tk)
      contenedor -> frame donde se dibuja el formulario y luego la pantalla de juego
      al_salir   -> función sin argumentos: juego.py vuelve al menú principal
    """

    def __init__(self, root, contenedor, al_salir):
        self.root = root
        self.al_salir = al_salir
        self.raiz = tk.Frame(contenedor, bg=ui_effects.BG)
        self.raiz.pack(fill="both", expand=True)

        self.partida = game_logic.crear_partida()      # estado OFICIAL (diccionario)
        self.pantalla = None                           # PantallaJuego (cuando hay rival)
        self.formulario = None
        self.socket_servidor = None
        self.conn = None                               # socket del Jugador 2
        self.puerto = PUERTO_POR_DEFECTO
        self.ips = []
        self.cerrado = False
        self.perdida = False
        self.puntos = 0

    # ======================================================================
    # Pantallas previas a la partida (puerto, IPs y espera)
    # ======================================================================
    def iniciar(self):
        self.mostrar_config()

    def mostrar_config(self):
        """Formulario del puerto (RF-02)."""
        if self.formulario is not None:
            self.formulario.destroy()
        self.formulario, caja = ui_effects.crear_formulario(
            self.raiz, "CREAR PARTIDA", "Servidor · Jugador 1 (X)")
        self.ent_puerto = ui_effects.campo_texto(
            caja, "Puerto (Enter = %d)" % PUERTO_POR_DEFECTO, str(PUERTO_POR_DEFECTO))
        self.ent_puerto.bind("<Return>", lambda evento: self.iniciar_escucha())
        self.ent_puerto.focus_set()
        self.lbl_error = tk.Label(caja, text="", bg=ui_effects.CARD, fg=ui_effects.AMBAR,
                                  font=(ui_effects.FUENTE, 10), wraplength=380)
        self.lbl_error.pack(pady=(8, 0))
        ui_effects.boton(caja, "Iniciar servidor", self.iniciar_escucha,
                         ui_effects.VERDE).pack(pady=(14, 6))
        ui_effects.boton(caja, "Volver al menú", self.cerrar, ui_effects.TEXTO).pack()

    def leer_puerto(self):
        """Devuelve el puerto escrito (1024-65535) o None si es inválido (prevención de errores)."""
        texto = self.ent_puerto.get().strip()
        if texto == "":
            return PUERTO_POR_DEFECTO
        if texto.isdigit() and 1024 <= int(texto) <= 65535:
            return int(texto)
        return None

    def iniciar_escucha(self):
        """PASO 1 del servidor: crear el socket, enlazarlo al puerto y ponerlo a escuchar."""
        puerto = self.leer_puerto()
        if puerto is None:
            self.lbl_error.config(text="Puerto inválido: usa un número entre 1024 y 65535.")
            return
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)      # TCP
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            srv.bind((HOST, puerto))
            srv.listen(1)
        except OSError as error:
            srv.close()
            self.lbl_error.config(text="No se pudo usar el puerto %d: %s" % (puerto, error))
            return
        srv.settimeout(0.5)          # así el hilo puede revisar si se canceló
        self.socket_servidor = srv
        self.puerto = puerto
        self.ips = obtener_ips_locales()
        self.mostrar_espera()
        hilo = threading.Thread(target=self.hilo_red, daemon=True)
        hilo.start()

    def mostrar_espera(self):
        """Muestra las IPs del servidor mientras llega el Jugador 2."""
        self.formulario.destroy()
        self.formulario, caja = ui_effects.crear_formulario(
            self.raiz, "SERVIDOR ACTIVO", "Comparte esta IP con el Jugador 2:")
        for ip in self.ips:
            tk.Label(caja, text=ip, bg=ui_effects.BG, fg=ui_effects.CIAN,
                     font=("Courier", 22, "bold"), padx=18, pady=4).pack(pady=(10, 0))
        tk.Label(caja, text="Puerto: %d" % self.puerto, bg=ui_effects.CARD, fg=ui_effects.TEXTO,
                 font=("Courier", 13)).pack(pady=(12, 14))
        self.lbl_espera = tk.Label(caja, text="Esperando al Jugador 2", bg=ui_effects.CARD,
                                   fg=ui_effects.AMBAR, font=(ui_effects.FUENTE, 12, "bold"))
        self.lbl_espera.pack()
        ui_effects.boton(caja, "Cancelar", self.cerrar, ui_effects.TEXTO).pack(pady=(14, 0))
        self.animar_puntos()

    def animar_puntos(self):
        """Pequeña animación 'Esperando al Jugador 2...' (feedback para el usuario)."""
        if self.cerrado or self.pantalla is not None:
            return
        try:
            self.puntos = (self.puntos + 1) % 4
            self.lbl_espera.config(text="Esperando al Jugador 2" + "." * self.puntos)
            self.root.after(450, self.animar_puntos)
        except tk.TclError:
            pass

    # ======================================================================
    # HILO DE RED (solo lee; nunca toca widgets)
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

    def hilo_red(self):
        """PASO 2: esperar la conexión del cliente (accept) y luego escuchar sus mensajes."""
        while not self.cerrado:
            try:
                conn, direccion = self.socket_servidor.accept()
            except socket.timeout:
                continue                       # nadie se conectó aún: seguir esperando
            except OSError:
                return                         # el socket se cerró (se canceló)
            archivo = self.hacer_saludo(conn)
            if archivo is None:
                continue                       # saludo inválido: seguir esperando
            self.conn = conn
            try:
                self.socket_servidor.close()   # solo se admite UN rival
            except OSError:
                pass
            self.ejecutar_en_tk(self.cliente_conectado, direccion[0])
            self.escuchar(archivo)
            return

    def hacer_saludo(self, conn):
        """El cliente debe enviar 'CONECTAR|J2'. Devuelve el lector del socket o None."""
        try:
            conn.settimeout(5)
            archivo = conn.makefile("r", encoding="utf-8", errors="replace", newline="\n")
            linea = archivo.readline(MAX_LINEA).strip()
            if linea != "CONECTAR|J2":
                conn.sendall("ERROR|Protocolo inválido: se esperaba CONECTAR|J2\n".encode("utf-8"))
                conn.close()
                return None
            conn.settimeout(None)
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            return archivo
        except OSError:
            conn.close()
            return None

    def escuchar(self, archivo):
        """PASO 3: leer mensajes (uno por línea) hasta que el rival se desconecte."""
        try:
            while not self.cerrado:
                linea = archivo.readline(MAX_LINEA)
                if linea == "":                # el otro lado cerró la conexión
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
    def cliente_conectado(self, ip):
        """Llegó el Jugador 2: se reemplaza el formulario por la pantalla de juego (RF-02, RF-03)."""
        self.formulario.destroy()
        self.formulario = None
        self.pantalla = ui_effects.PantallaJuego(
            self.raiz, "lan", "Servidor · puerto %d · Jugador 2: %s" % (self.puerto, ip),
            self.jugada_local, self.revancha, self.pedir_menu,
            mi_simbolo=game_logic.JUGADOR_1, al_chat=self.enviar_chat)
        self.pantalla.sistema("Jugador 2 conectado desde " + ip + ". Empiezas tú (X).")
        self.enviar_estado()

    def jugada_local(self, casilla):
        """El Jugador 1 pulsó una casilla (RF-05, DF2). Si es inválida, conserva su turno."""
        ok, mensaje = game_logic.jugar(self.partida, casilla, game_logic.JUGADOR_1)
        if not ok:
            self.pantalla.error(mensaje)
            return
        self.sincronizar()

    def sincronizar(self):
        """
        PASO 5: tras una jugada válida (de X o de O) se envía el resultado al cliente
        y se actualiza también la pantalla del servidor (RF-03, RF-06, RF-07, DF3).
        """
        p = self.partida
        if game_logic.partida_terminada(p):
            texto_tablero = game_logic.tablero_a_texto(p["tablero"])
            texto_linea = game_logic.linea_a_texto(p["linea_ganadora"])
            self.enviar("FIN|" + texto_tablero + "|" + p["resultado"] + "|" + texto_linea)
            self.pantalla.terminar(p["tablero"], p["resultado"], p["linea_ganadora"])
        else:
            self.enviar_estado()
            self.pantalla.actualizar(p["tablero"], p["turno"])

    def enviar_estado(self):
        p = self.partida
        self.enviar("ESTADO|" + game_logic.tablero_a_texto(p["tablero"]) + "|" + str(p["turno"]))

    def revancha(self):
        """Botón Revancha del Jugador 1 (RF-08). Solo funciona si la partida ya terminó."""
        if game_logic.partida_terminada(self.partida):
            self.reiniciar_y_avisar()

    def reiniciar_y_avisar(self):
        """Tablero nuevo (X inicia), se avisa al cliente con REINICIO y se limpia la pantalla."""
        game_logic.reiniciar_partida(self.partida)
        p = self.partida
        self.enviar("REINICIO|" + game_logic.tablero_a_texto(p["tablero"]) + "|" + str(p["turno"]))
        self.pantalla.nueva_ronda(p["tablero"], p["turno"])

    def enviar_chat(self, texto):
        self.enviar("CHAT|" + texto)

    def procesar(self, linea):
        """Mensaje completo recibido del Jugador 2 (PASO 3 y 4)."""
        orden, _, resto = linea.partition("|")
        if orden == "JUGADA":
            # RF-05: el servidor valida TAMBIÉN las jugadas del cliente (DF2)
            ok, mensaje = game_logic.jugar(self.partida, resto.strip(), game_logic.JUGADOR_2)
            if ok:
                self.sincronizar()
            else:
                self.enviar("ERROR|" + mensaje)          # el turno no cambia
        elif orden == "CHAT":
            texto = limpiar_texto(resto)
            if texto != "":
                self.pantalla.chat("Rival", texto, False)
        elif orden == "REINICIO":
            if game_logic.partida_terminada(self.partida):
                self.reiniciar_y_avisar()
        elif orden != "CONECTAR":
            self.enviar("ERROR|Mensaje no reconocido.")

    # ======================================================================
    # ENVÍO Y CIERRE
    # ======================================================================
    def enviar(self, mensaje):
        """Envía una línea al cliente. Devuelve False si no se pudo (desconexión)."""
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
        """El Jugador 2 se fue (cierre o caída): se avisa y se vuelve al menú sin que el servidor falle."""
        if self.cerrado or self.perdida:
            return
        self.perdida = True
        self.cerrar_sockets()
        try:
            messagebox.showwarning(
                "Conexión perdida",
                "Se perdió la conexión con el Jugador 2.\nVolverás al menú principal.",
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

    def cerrar_sockets(self):
        if self.conn is not None:
            try:
                self.conn.shutdown(socket.SHUT_RDWR)   # despierta al hilo que está leyendo
            except OSError:
                pass
            try:
                self.conn.close()
            except OSError:
                pass
        if self.socket_servidor is not None:
            try:
                self.socket_servidor.close()
            except OSError:
                pass

    def cerrar(self):
        """Cierra los sockets y vuelve al menú (sin cerrar el programa)."""
        if self.cerrado:
            return
        self.cerrado = True
        self.cerrar_sockets()
        if self.al_salir is not None:
            self.al_salir()
