"""Servidor LAN. Valida las jugadas de ambos jugadores y distribuye el estado."""

import socket
import threading
import tkinter as tk
from red import SesionLAN, PUERTO_POR_DEFECTO, leer_puerto

import game_logic
import ui_effects

HOST = "0.0.0.0"          # escucha en todas las interfaces (necesario para la red LAN / VM)
MAX_LINEA = 1024          # tamaño máximo de un mensaje
TIMEOUT_SALUDO = 5        # segundos que se espera el CONECTAR del cliente

def obtener_ips_locales():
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

def leer_saludo(linea):
    partes = linea.split("|")
    if len(partes) < 2 or partes[0] != "CONECTAR" or partes[1] != "J2":
        return None
    if len(partes) == 2:
        return game_logic.NOMBRE_DEFECTO[game_logic.JUGADOR_2], False
    nombre = ui_effects.normalizar_nombre(partes[2], game_logic.NOMBRE_DEFECTO[game_logic.JUGADOR_2])
    return nombre, True

class SesionServidor(SesionLAN):

    def __init__(self, root, contenedor, al_salir):
        super().__init__(root, contenedor, al_salir)
        self.partida = game_logic.crear_partida()      # estado OFICIAL (diccionario)
        self.socket_servidor = None
        self.ips = []
        self.puntos = 0
        self.cliente_nuevo = True      # False si el cliente usa el protocolo viejo

    def iniciar(self):
        self.mostrar_config()

    def mostrar_config(self):
        if self.formulario is not None:
            self.formulario.destroy()
        self.formulario, caja = ui_effects.crear_formulario(
            self.raiz, "CREAR PARTIDA LAN", "Tú serás el HOST y jugarás con la X")
        self.ent_nombre = ui_effects.campo_texto(
            caja, "TU NOMBRE (HOST - X):", "", nombre=True, acento=ui_effects.CIAN)
        self.ent_puerto = ui_effects.campo_texto(
            caja, "PUERTO (ENTER = %d):" % PUERTO_POR_DEFECTO, str(PUERTO_POR_DEFECTO))
        self.ent_nombre.bind("<Return>", lambda evento: self.ent_puerto.focus_set())
        self.ent_puerto.bind("<Return>", lambda evento: self.iniciar_escucha())
        self.ent_nombre.focus_set()

        self.lbl_error = tk.Label(caja, text="", bg=ui_effects.CARD, fg=ui_effects.CORAL,
                                  font=(ui_effects.FUENTE, 10, "bold"), wraplength=400)
        self.lbl_error.pack(pady=(8, 0))
        ui_effects.boton(caja, "ABRIR SALA", self.iniciar_escucha,
                         ui_effects.VERDE_BTN).pack(pady=(14, 6))
        ui_effects.boton(caja, "VOLVER", self.cerrar, ui_effects.GRIS).pack()
        self.root.bind("<Escape>", lambda evento: self.cerrar())

    def leer_nombre(self):
        try:
            texto = self.ent_nombre.get()
        except tk.TclError:
            texto = ""
        return ui_effects.normalizar_nombre(texto, game_logic.NOMBRE_DEFECTO[game_logic.JUGADOR_1])

    def leer_puerto(self):
        try:
            texto = self.ent_puerto.get().strip()
        except tk.TclError:
            return None
        return leer_puerto(texto)

    def iniciar_escucha(self):
        if self.cerrado or self.socket_servidor is not None:
            return
        puerto = self.leer_puerto()
        if puerto is None:
            self.lbl_error.config(text="PUERTO INVÁLIDO: USA UN NÚMERO ENTRE 1024 Y 65535.")
            return
        self.nombre_x = self.leer_nombre()

        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)      # TCP
        try:
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind((HOST, puerto))
            srv.listen(1)
            srv.settimeout(0.5)          # así el hilo puede revisar si se canceló
        except OSError as error:
            srv.close()
            self.lbl_error.config(text="NO SE PUDO USAR EL PUERTO %d: %s" % (puerto, error))
            return
        self.socket_servidor = srv
        self.puerto = puerto
        self.ips = obtener_ips_locales()
        self.mostrar_espera()
        hilo = threading.Thread(target=self.hilo_red, daemon=True)
        hilo.start()

    def mostrar_espera(self):
        self.formulario.destroy()
        self.formulario, caja = ui_effects.crear_formulario(
            self.raiz, "SALA DE ESPERA", "HOST: %s (X)" % self.nombre_x)
        tk.Label(caja, text="COMPARTE ESTA IP CON TU RIVAL:", bg=ui_effects.CARD,
                 fg=ui_effects.MUTED, font=(ui_effects.FUENTE, 11, "bold")).pack(pady=(10, 0))
        for ip in self.ips:
            tk.Label(caja, text=ip, bg=ui_effects.NEGRO, fg=ui_effects.CIAN,
                     font=(ui_effects.FUENTE, 22, "bold"), padx=18, pady=4).pack(pady=(8, 0))
        tk.Label(caja, text="PUERTO: %d" % self.puerto, bg=ui_effects.CARD, fg=ui_effects.TEXTO,
                 font=(ui_effects.FUENTE, 13, "bold")).pack(pady=(12, 14))
        self.lbl_espera = tk.Label(caja, text="ESPERANDO RIVAL (O)", bg=ui_effects.CARD,
                                   fg=ui_effects.DORADO, font=(ui_effects.FUENTE, 12, "bold"))
        self.lbl_espera.pack()
        ui_effects.boton(caja, "CANCELAR", self.cerrar, ui_effects.ROJO_BTN).pack(pady=(14, 0))
        self.animar_puntos()

    def animar_puntos(self):
        if self.cerrado or self.pantalla is not None:
            return
        try:
            self.puntos = (self.puntos + 1) % 4
            self.lbl_espera.config(text="ESPERANDO RIVAL (O)" + "." * self.puntos)
            self.root.after(450, self.animar_puntos)
        except tk.TclError:
            pass

    def hilo_red(self):
        while not self.cerrado:
            try:
                conn, direccion = self.socket_servidor.accept()
            except socket.timeout:
                continue                       # nadie se conectó aún: seguir esperando
            except OSError:
                return                         # el socket se cerró (se canceló)
            saludo = self.hacer_saludo(conn)
            if saludo is None:
                continue                       # saludo inválido: seguir esperando
            archivo, nombre_o, cliente_nuevo = saludo
            if self.cerrado:
                try:
                    conn.close()
                except OSError:
                    pass
                return
            self.conn = conn
            try:
                self.socket_servidor.close()   # solo se admite UN rival
            except OSError:
                pass
            self.ejecutar_en_tk(self.cliente_conectado, direccion[0], nombre_o, cliente_nuevo)
            self.escuchar(archivo)
            return

    def hacer_saludo(self, conn):
        try:
            conn.settimeout(TIMEOUT_SALUDO)
            archivo = conn.makefile("r", encoding="utf-8", errors="replace", newline="\n")
            linea = archivo.readline(MAX_LINEA).strip()
            datos = leer_saludo(linea)
            if datos is None:
                conn.sendall("ERROR|Protocolo inválido: se esperaba CONECTAR|J2|<nombre>\n"
                             .encode("utf-8"))
                conn.close()
                return None
            conn.settimeout(None)
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            return archivo, datos[0], datos[1]
        except (OSError, ValueError):
            try:
                conn.close()
            except OSError:
                pass
            return None

    def escuchar(self, archivo):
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

    def cliente_conectado(self, ip, nombre_o, cliente_nuevo):
        self.nombre_o = nombre_o
        self.cliente_nuevo = cliente_nuevo
        self.root.unbind("<Escape>")           # en partida, Escape no debe sacar al jugador
        if self.formulario is not None:
            self.formulario.destroy()
            self.formulario = None
        self.pantalla = ui_effects.PantallaJuego(
            self.raiz, "lan", self.nombre_x, self.nombre_o,
            self.jugada_local, self.revancha, self.pedir_menu,
            mi_simbolo=game_logic.JUGADOR_1, al_emoticono=self.enviar_emoticono)
        self.pantalla.sistema("%s (O) se conectó desde %s • empiezas tú (X)" % (self.nombre_o, ip))
        self.enviar_estado()

    def jugada_local(self, casilla):
        ok, mensaje = game_logic.jugar(self.partida, casilla, game_logic.JUGADOR_1)
        if not ok:
            self.pantalla.error(mensaje)
            return
        self.sincronizar()

    def sincronizar(self):
        p = self.partida
        if game_logic.partida_terminada(p):
            texto_tablero = game_logic.tablero_a_texto(p["tablero"])
            texto_linea = game_logic.linea_a_texto(p["linea_ganadora"])
            if not self.enviar("FIN|" + texto_tablero + "|" + p["resultado"] + "|" + texto_linea):
                return
            self.pantalla.terminar(p["tablero"], p["resultado"], p["linea_ganadora"])
        else:
            if not self.enviar_estado():
                return
            self.pantalla.actualizar(p["tablero"], p["turno"])

    def enviar_estado(self):
        p = self.partida
        mensaje = "ESTADO|" + game_logic.tablero_a_texto(p["tablero"]) + "|" + str(p["turno"])
        if self.cliente_nuevo:
            mensaje = mensaje + "|" + self.nombre_x + "|" + self.nombre_o
        return self.enviar(mensaje)

    def revancha(self):
        if game_logic.partida_terminada(self.partida):
            self.reiniciar_y_avisar()

    def reiniciar_y_avisar(self):
        game_logic.reiniciar_partida(self.partida)
        p = self.partida
        if not self.enviar("REINICIO|" + game_logic.tablero_a_texto(p["tablero"]) + "|" + str(p["turno"])):
            return
        self.pantalla.nueva_ronda(p["tablero"], p["turno"])
        self.pantalla.sistema("¡Revancha! empieza %s (X)" % self.nombre_x)

    def enviar_emoticono(self, indice):
        if self.cliente_nuevo and game_logic.validar_emoticono(indice) is not None:
            self.enviar("EMOTICON|%d" % indice)

    def procesar(self, linea):
        if self.pantalla is None:
            return
        orden, _, resto = linea.partition("|")
        if orden == "JUGADA":
            ok, mensaje = game_logic.jugar(self.partida, resto.strip(), game_logic.JUGADOR_2)
            if ok:
                self.sincronizar()
            else:
                self.enviar("ERROR|" + mensaje)          # el turno no cambia
        elif orden == "EMOTICON":
            indice = game_logic.validar_emoticono(resto)
            if indice is not None:
                self.pantalla.recibir_emoticono(indice)  # se anima en la tarjeta del rival
        elif orden == "REINICIO":
            if game_logic.partida_terminada(self.partida):
                self.reiniciar_y_avisar()
        elif orden == "CHAT" or orden == "CONECTAR":
            pass                                         # versiones viejas: se ignora
        else:
            self.enviar("ERROR|Mensaje no reconocido.")

    def conexion_perdida(self):
        if self.cerrado or self.perdida:
            return
        self.perdida = True
        self.cerrar()

    def cerrar_sockets(self):
        self.cerrar_socket()
        if self.socket_servidor is not None:
            try:
                self.socket_servidor.close()
            except OSError:
                pass
