"""
game_logic.py - Lógica del "Tres en raya" (Fase 4).
Equipo: Three Code

Aquí NO hay red ni interfaz gráfica. Lo usan juego.py (modo local),
server.py (Jugador 1 / X) y client.py (Jugador 2 / O).

Estado del juego:
  - El tablero es una LISTA de 9 elementos: ["1","2","3","4","5","6","7","8","9"].
    Una casilla libre conserva su número; una ocupada contiene "X" u "O".
    La casilla N está en el índice N - 1 (la casilla 5 es el índice 4).
  - La partida es un DICCIONARIO:
        {"tablero": [...], "turno": 1, "resultado": "EN_CURSO", "linea_ganadora": None}
    turno 1 = Jugador 1 (X), turno 2 = Jugador 2 (O).

Relación con los requisitos (Fase 1) y los diagramas RAPTOR (Fase 2):
  RF-01 modo local        RF-02 multijugador cliente-servidor
  RF-03 mostrar tablero   RF-04 alternar turnos
  RF-05 validar jugada    RF-06 detectar ganador
  RF-07 detectar empate   RF-08 reiniciar partida (revancha)
  DF1 = menú / flujo general   DF2 = validación de jugada   DF3 = ganador / empate
"""

# --------------------------------------------------------------------------
# Constantes
# --------------------------------------------------------------------------
JUGADOR_1 = "X"
JUGADOR_2 = "O"
SIMBOLOS = {1: JUGADOR_1, 2: JUGADOR_2}      # turno -> símbolo

# Las 8 líneas ganadoras, escritas con ÍNDICES de la lista (0 a 8)
LINEAS_GANADORAS = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),         # 3 filas
    (0, 3, 6), (1, 4, 7), (2, 5, 8),         # 3 columnas
    (0, 4, 8), (2, 4, 6),                    # 2 diagonales
]

# Posibles valores de partida["resultado"]
EN_CURSO = "EN_CURSO"
EMPATE = "EMPATE"
# Cuando alguien gana, el resultado es su símbolo: "X" u "O"

# Mensajes (se mantienen exactos de las Fases 1 y 2)
MSG_FORMATO_INVALIDO = "Entrada inválida: elige una casilla del 1 al 9."
MSG_CASILLA_OCUPADA = "Casilla ocupada: elige una casilla libre."
MSG_NO_ES_TU_TURNO = "Todavía no es tu turno."
MSG_PARTIDA_TERMINADA = "La partida ya terminó."


# --------------------------------------------------------------------------
# Creación y reinicio del estado (RF-01, RF-08)  ·  DF1
# --------------------------------------------------------------------------
def crear_tablero():
    """Devuelve un tablero nuevo: lista con los números del '1' al '9'."""
    return ["1", "2", "3", "4", "5", "6", "7", "8", "9"]


def crear_partida():
    """Devuelve el diccionario de estado de una partida nueva. X siempre inicia."""
    return {
        "tablero": crear_tablero(),
        "turno": 1,
        "resultado": EN_CURSO,
        "linea_ganadora": None,
    }


def reiniciar_partida(partida):
    """Deja la partida como nueva (RF-08: revancha). Modifica el diccionario recibido."""
    partida["tablero"] = crear_tablero()
    partida["turno"] = 1
    partida["resultado"] = EN_CURSO
    partida["linea_ganadora"] = None


# --------------------------------------------------------------------------
# Turnos y nombres (RF-04)
# --------------------------------------------------------------------------
def simbolo_de_turno(turno):
    """Convierte el número de turno (1 o 2) en símbolo ('X' u 'O')."""
    return SIMBOLOS[turno]


def cambiar_turno(turno):
    """RF-04: alterna el turno entre el jugador 1 y el jugador 2."""
    if turno == 1:
        return 2
    return 1


def nombre_jugador(simbolo):
    """'Jugador 1 (X)' o 'Jugador 2 (O)'."""
    if simbolo == JUGADOR_1:
        return "Jugador 1 (X)"
    return "Jugador 2 (O)"


# --------------------------------------------------------------------------
# Validación de la jugada en dos etapas (RF-05)  ·  DF2
# --------------------------------------------------------------------------
def validar_formato(entrada):
    """
    Etapa 1: la entrada debe ser un solo dígito del 1 al 9.
    Devuelve (True, casilla_int) o (False, mensaje_de_error).
    """
    texto = str(entrada).strip()
    if len(texto) != 1 or texto not in "123456789":
        return False, MSG_FORMATO_INVALIDO
    return True, int(texto)


def casilla_libre(tablero, casilla):
    """Etapa 2: la casilla (1-9) está libre si su posición en la lista no tiene 'X' ni 'O'."""
    indice = casilla - 1
    if tablero[indice] == JUGADOR_1 or tablero[indice] == JUGADOR_2:
        return False
    return True


def validar_jugada(tablero, entrada):
    """
    Aplica las dos etapas en orden: primero formato y luego casilla libre.
    Devuelve (True, casilla) o (False, mensaje_de_error).
    """
    valido, resultado = validar_formato(entrada)
    if not valido:
        return False, resultado
    if not casilla_libre(tablero, resultado):
        return False, MSG_CASILLA_OCUPADA
    return True, resultado


def aplicar_jugada(tablero, casilla, simbolo):
    """Coloca el símbolo en la lista del tablero (casilla 1-9 -> índice casilla - 1)."""
    indice = casilla - 1
    tablero[indice] = simbolo


# --------------------------------------------------------------------------
# Ganador y empate (RF-06, RF-07)  ·  DF3
# --------------------------------------------------------------------------
def buscar_linea_ganadora(tablero):
    """
    Recorre las 8 líneas ganadoras con un bucle.
    Devuelve la línea ganadora como tupla de índices (a, b, c) o None si no hay.
    """
    for linea in LINEAS_GANADORAS:
        a, b, c = linea
        if tablero[a] == tablero[b] and tablero[b] == tablero[c]:
            if tablero[a] == JUGADOR_1 or tablero[a] == JUGADOR_2:
                return linea
    return None


def tablero_lleno(tablero):
    """True si las 9 casillas tienen 'X' u 'O'."""
    for casilla in tablero:
        if casilla != JUGADOR_1 and casilla != JUGADOR_2:
            return False
    return True


def evaluar_resultado(tablero):
    """
    Primero se busca ganador y SOLO después se revisa el empate
    (así, si la jugada 9 completa una línea, gana ese jugador).
    Devuelve 'X', 'O', EMPATE o EN_CURSO.
    """
    linea = buscar_linea_ganadora(tablero)
    if linea is not None:
        return tablero[linea[0]]
    if tablero_lleno(tablero):
        return EMPATE
    return EN_CURSO


def partida_terminada(partida):
    """True si ya hay ganador o empate."""
    return partida["resultado"] != EN_CURSO


def mensaje_resultado(resultado):
    """Texto final según el resultado."""
    if resultado == JUGADOR_1 or resultado == JUGADOR_2:
        return "¡" + nombre_jugador(resultado) + " gana la partida!"
    if resultado == EMPATE:
        return "¡Empate! No quedan casillas libres."
    return ""


# --------------------------------------------------------------------------
# Una jugada completa (une todo lo anterior)  ·  DF2 + DF3
# --------------------------------------------------------------------------
def jugar(partida, entrada, simbolo):
    """
    Intenta que 'simbolo' juegue en la casilla 'entrada' (int o str).
    Devuelve (True, "") si la jugada se aplicó, o (False, mensaje) si no.
    Si la jugada es inválida, el turno NO cambia: vuelve a jugar el mismo jugador.
    """
    if partida_terminada(partida):
        return False, MSG_PARTIDA_TERMINADA
    if simbolo != simbolo_de_turno(partida["turno"]):
        return False, MSG_NO_ES_TU_TURNO

    valido, resultado = validar_jugada(partida["tablero"], entrada)
    if not valido:
        return False, resultado                      # turno conservado

    aplicar_jugada(partida["tablero"], resultado, simbolo)
    partida["resultado"] = evaluar_resultado(partida["tablero"])

    if partida["resultado"] == EN_CURSO:
        partida["turno"] = cambiar_turno(partida["turno"])
    else:
        partida["linea_ganadora"] = buscar_linea_ganadora(partida["tablero"])
    return True, ""


# --------------------------------------------------------------------------
# Compatibilidad con la red (RF-02): lista <-> texto
# --------------------------------------------------------------------------
def tablero_a_texto(tablero):
    """Lista de 9 elementos -> texto de 9 caracteres, p. ej. '123X5O789'."""
    return "".join(tablero)


def texto_a_tablero(texto):
    """Texto de 9 caracteres -> lista de 9 elementos."""
    return list(texto)


def linea_a_texto(linea):
    """(0, 1, 2) -> '0,1,2'.  None -> '-'  (para enviarla en el mensaje FIN)."""
    if linea is None:
        return "-"
    return str(linea[0]) + "," + str(linea[1]) + "," + str(linea[2])


def texto_a_linea(texto):
    """'0,1,2' -> (0, 1, 2).  '-' -> None.  Lanza ValueError si el texto es inválido."""
    if texto == "-":
        return None
    partes = texto.split(",")
    if len(partes) != 3:
        raise ValueError("línea inválida")
    return (int(partes[0]), int(partes[1]), int(partes[2]))


# --------------------------------------------------------------------------
# Ayuda para depurar en consola (RF-03)
# --------------------------------------------------------------------------
def renderizar_tablero(tablero):
    """Tablero en texto de 3 filas, útil para imprimir en consola."""
    filas = []
    for inicio in range(0, 9, 3):
        filas.append("[" + tablero[inicio] + "][" + tablero[inicio + 1] + "][" + tablero[inicio + 2] + "]")
    return "\n".join(filas)
