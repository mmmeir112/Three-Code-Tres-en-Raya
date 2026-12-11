"""Cliente LAN. Envía las jugadas de O y muestra el estado del servidor."""

import socket
import threading
import tkinter as tk
from red import SesionLAN, PUERTO_POR_DEFECTO, leer_puerto

import game_logic
import ui_effects

IP_POR_DEFECTO = "127.0.0.1"

TIMEOUT_CONEXION = 5          # segundos para conectarse
MAX_LINEA = 1024              # tamaño máximo de un mensaje

def ip_valida(texto):
    partes = texto.split(".")
    if len(partes) != 4:
        return False
    for parte in partes:
        if not (1 <= len(parte) <= 3 and parte.isascii() and parte.isdigit()):
            return False
        try:
            valor = int(parte)
        except ValueError:
            return False
        if valor > 255:
            return False
    return True

def limpiar_texto(texto):
    limpio = ""
    for caracter in texto:
        if caracter.isprintable():
            limpio = limpio + caracter
    return limpio[:200].strip()

def leer_estado(resto):
    partes = resto.split("|")
    if len(partes) != 2 and len(partes) != 4:
        return None
    if partes[1] != "1" and partes[1] != "2":
        return None
    if not game_logic.tablero_texto_valido(partes[0]):
        return None
    nombre_x = None
    nombre_o = None
    if len(partes) == 4:
        nombre_x = ui_effects.normalizar_nombre(partes[2], game_logic.NOMBRE_DEFECTO[game_logic.JUGADOR_1])
        nombre_o = ui_effects.normalizar_nombre(partes[3], game_logic.NOMBRE_DEFECTO[game_logic.JUGADOR_2])
    return game_logic.texto_a_tablero(partes[0]), int(partes[1]), nombre_x, nombre_o

def leer_fin(resto):
    partes = resto.split("|")
    if len(partes) != 3 or not game_logic.tablero_texto_valido(partes[0]):
        return None
    resultado = partes[1]
    if resultado != game_logic.JUGADOR_1 and resultado != game_logic.JUGADOR_2 \
            and resultado != game_logic.EMPATE:
        return None
    try:
        linea = game_logic.texto_a_linea(partes[2])
    except ValueError:
        return None
    return game_logic.texto_a_tablero(partes[0]), resultado, linea

class SesionCliente(SesionLAN):

    def __init__(self, root, contenedor, al_salir):
        super().__init__(root, contenedor, al_salir)
        self.ip = IP_POR_DEFECTO
        self.texto_nombre = ""                        # lo que se escribió (para reintentos)
        self.intento = 0               # número de intento de conexión (ignora mensajes viejos)
        self.conectando = False        # True mientras se intenta conectar
        self.pendiente = False         # True si ya se envió una JUGADA y falta la respuesta

    def iniciar(self):
        self.mostrar_config("")

    def mostrar_config(self, mensaje):
        if self.formulario is not None:
            self.formulario.destroy()
        self.formulario, caja = ui_effects.crear_formulario(
            self.raiz, "UNIRSE A PARTIDA LAN", "Te unirás como CLIENTE y jugarás con la O")
        self.ent_nombre = ui_effects.campo_texto(
            caja, "TU NOMBRE (CLIENTE - O):", self.texto_nombre, nombre=True, acento=ui_effects.CORAL)
        self.ent_ip = ui_effects.campo_texto(
            caja, "IP DEL SERVIDOR:", self.ip)
        self.ent_puerto = ui_effects.campo_texto(
            caja, "PUERTO (ENTER = %d):" % PUERTO_POR_DEFECTO, str(self.puerto))
        self.ent_nombre.bind("<Return>", lambda evento: self.ent_ip.focus_set())
        self.ent_ip.bind("<Return>", lambda evento: self.conectar())
        self.ent_puerto.bind("<Return>", lambda evento: self.conectar())
        self.ent_nombre.focus_set()

        self.lbl_error = tk.Label(caja, text=mensaje.upper(), bg=ui_effects.CARD, fg=ui_effects.CORAL,
                                  font=(ui_effects.FUENTE, 10, "bold"), wraplength=400)
        self.lbl_error.pack(pady=(8, 0))
        self.btn_conectar = ui_effects.boton(caja, "CONECTAR", self.conectar, ui_effects.MAGENTA_BTN)
        self.btn_conectar.pack(pady=(14, 6))
        ui_effects.boton(caja, "VOLVER", self.cerrar, ui_effects.GRIS).pack()
        self.root.bind("<Escape>", lambda evento: self.cerrar())

    def leer_formulario(self):
        try:
            texto_nombre = self.ent_nombre.get()
            ip = self.ent_ip.get().strip()
            texto_puerto = self.ent_puerto.get().strip()
        except tk.TclError:
            return None, "No se pudo leer el formulario.", None

        self.texto_nombre = texto_nombre
        nombre = ui_effects.normalizar_nombre(texto_nombre, game_logic.NOMBRE_DEFECTO[game_logic.JUGADOR_2])
        if ip == "":
            ip = IP_POR_DEFECTO
        if not ip_valida(ip):                                      # prevención de errores
            return None, "IP inválida: usa el formato 192.168.1.10", None
        puerto = leer_puerto(texto_puerto)
        if puerto is None:
            return None, "Puerto inválido: usa un número entre 1024 y 65535.", None
        return nombre, ip, puerto

    def conectar(self):
        if self.cerrado or self.conectando or self.conn is not None:
            return
        nombre, ip, puerto = self.leer_formulario()
        if nombre is None:
            self.lbl_error.config(text=ip.upper(), fg=ui_effects.CORAL)
            return

        self.nombre_o = nombre
        self.ip = ip
        self.puerto = puerto
        self.conectando = True
        self.perdida = False
        self.intento += 1
        self.lbl_error.config(text="CONECTANDO A %s:%d..." % (self.ip, self.puerto),
                              fg=ui_effects.DORADO)
        ui_effects.activar_boton(self.btn_conectar, False)
        hilo = threading.Thread(target=self.hilo_conexion, args=(self.intento,), daemon=True)
        hilo.start()

    def fallo_conexion(self, intento, mensaje):
        if intento != self.intento or self.pantalla is not None:
            return                                 # aviso de un intento anterior: se ignora
        self.intento += 1                          # descarta lo que aún mande ese hilo
        self.conectando = False
        self.cerrar_socket()
        self.conn = None
        self.mostrar_config(mensaje)

    def hilo_conexion(self, intento):
        try:
            s = socket.create_connection((self.ip, self.puerto), timeout=TIMEOUT_CONEXION)
        except ConnectionRefusedError:
            self.ejecutar_en_tk(self.fallo_conexion, intento,
                                "Conexión rechazada: verifica que la sala esté creada "
                                "y que la IP y el puerto sean correctos.")
            return
        except socket.timeout:
            self.ejecutar_en_tk(self.fallo_conexion, intento,
                                "Tiempo de espera agotado: el servidor no respondió.")
            return
        except OSError as error:
            self.ejecutar_en_tk(self.fallo_conexion, intento, "No se pudo conectar: %s" % error)
            return

        try:
            s.settimeout(None)
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            s.sendall(("CONECTAR|J2|" + self.nombre_o + "\n").encode("utf-8"))
        except OSError as error:
            try:
                s.close()
            except OSError:
                pass
            self.ejecutar_en_tk(self.fallo_conexion, intento, "No se pudo conectar: %s" % error)
            return

        if self.cerrado or intento != self.intento:   # se volvió al menú mientras conectaba
            try:
                s.close()
            except OSError:
                pass
            return
        self.conn = s
        self.escuchar(s, intento)

    def escuchar(self, s, intento):
        try:
            archivo = s.makefile("r", encoding="utf-8", errors="replace", newline="\n")
            while not self.cerrado:
                linea = archivo.readline(MAX_LINEA)
                if linea == "":                # el servidor cerró la conexión
                    break
                linea = linea.strip()
                if linea != "":
                    self.ejecutar_en_tk(self.procesar, intento, linea)
        except (OSError, ValueError):          # desconexión abrupta
            pass
        self.ejecutar_en_tk(self.conexion_perdida, intento)

    def procesar(self, intento, linea):
        if intento != self.intento:
            return                                   # mensaje de una conexión anterior
        orden, _, resto = linea.partition("|")

        if self.pantalla is None:                    # todavía no empieza la partida
            if orden == "ESTADO":
                estado = leer_estado(resto)
                if estado is not None:
                    self.iniciar_partida(*estado)
            elif orden == "ERROR":
                texto = limpiar_texto(resto)
                if texto == "":
                    texto = "El servidor rechazó la conexión."
                self.fallo_conexion(intento, texto)
            return

        if orden == "ESTADO":                        # RF-03: mostrar el estado
            estado = leer_estado(resto)
            if estado is not None:
                self.pendiente = False
                self.revisar_nombres(estado[2], estado[3])
                self.pantalla.actualizar(estado[0], estado[1])
        elif orden == "FIN":                         # RF-06 / RF-07: ganador o empate (DF3)
            fin = leer_fin(resto)
            if fin is not None:
                self.pendiente = False
                self.pantalla.terminar(fin[0], fin[1], fin[2])
        elif orden == "REINICIO":                    # RF-08: revancha
            estado = leer_estado(resto)
            if estado is not None:
                self.pendiente = False
                self.revisar_nombres(estado[2], estado[3])
                self.pantalla.nueva_ronda(estado[0], estado[1])
                self.pantalla.sistema("¡Revancha! empieza %s (X)" % self.nombre_x)
        elif orden == "EMOTICON":                    # emoticón del HOST: se anima en su tarjeta
            indice = game_logic.validar_emoticono(resto)
            if indice is not None:
                self.pantalla.recibir_emoticono(indice)
        elif orden == "ERROR":
            self.pendiente = False
            texto = limpiar_texto(resto)
            if texto == "":
                texto = game_logic.MSG_FORMATO_INVALIDO
            self.pantalla.error(texto)

    def revisar_nombres(self, nombre_x, nombre_o):
        if nombre_x is None or nombre_o is None:
            return                                   # servidor antiguo: no manda nombres
        if nombre_x != self.nombre_x or nombre_o != self.nombre_o:
            self.nombre_x = nombre_x
            self.nombre_o = nombre_o
            self.pantalla.poner_nombres(self.nombre_x, self.nombre_o)

    def iniciar_partida(self, tablero, turno, nombre_x, nombre_o):
        self.conectando = False
        if nombre_x is not None:
            self.nombre_x = nombre_x
        if nombre_o is not None:
            self.nombre_o = nombre_o
        self.root.unbind("<Escape>")                 # en partida, Escape no saca al jugador
        if self.formulario is not None:
            self.formulario.destroy()
            self.formulario = None
        self.pantalla = ui_effects.PantallaJuego(
            self.raiz, "lan", self.nombre_x, self.nombre_o,
            self.jugada_local, self.revancha, self.pedir_menu,
            mi_simbolo=game_logic.JUGADOR_2, al_emoticono=self.enviar_emoticono)
        self.pantalla.sistema("Conectado a %s (X) • tú eres %s (O)" % (self.nombre_x, self.nombre_o))
        self.pantalla.actualizar(tablero, turno)

    def jugada_local(self, casilla):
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
        if self.pantalla is not None and self.pantalla.fin:
            ui_effects.activar_boton(self.pantalla.btn_revancha, False)   # evita pulsarlo dos veces
            if self.enviar("REINICIO"):
                self.pantalla.sistema("Revancha pedida • esperando a %s (X)" % self.nombre_x)

    def enviar_emoticono(self, indice):
        if game_logic.validar_emoticono(indice) is not None:
            self.enviar("EMOTICON|%d" % indice)

    def conexion_perdida(self, intento=None):
        if intento is None:
            intento = self.intento
        if self.cerrado or self.perdida or intento != self.intento:
            return
        if self.pantalla is None:                  # se cayó antes de empezar la partida
            self.fallo_conexion(intento, "El servidor cerró la conexión antes de empezar.")
            return
        self.perdida = True
        self.cerrar()
