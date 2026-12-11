"""Reglas del tres en raya. Las casillas libres conservan su número del 1 al 9."""

JUGADOR_1 = "X"
JUGADOR_2 = "O"
SIMBOLOS = {1: JUGADOR_1, 2: JUGADOR_2}      # turno -> símbolo

NOMBRE_DEFECTO = {JUGADOR_1: "PLAYER X", JUGADOR_2: "PLAYER O"}
MAX_NOMBRE = 12                               # máximo de caracteres de un nombre

NUM_EMOTICONES = 6

LINEAS_GANADORAS = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),         # 3 filas
    (0, 3, 6), (1, 4, 7), (2, 5, 8),         # 3 columnas
    (0, 4, 8), (2, 4, 6),                    # 2 diagonales
]

EN_CURSO = "EN_CURSO"
EMPATE = "EMPATE"

MSG_FORMATO_INVALIDO = "Entrada inválida: elige una casilla del 1 al 9."
MSG_CASILLA_OCUPADA = "Casilla ocupada: elige una casilla libre."
MSG_NO_ES_TU_TURNO = "Todavía no es tu turno."
MSG_PARTIDA_TERMINADA = "La partida ya terminó."

def crear_tablero():
    return ["1", "2", "3", "4", "5", "6", "7", "8", "9"]

def crear_partida():
    return {
        "tablero": crear_tablero(),
        "turno": 1,
        "resultado": EN_CURSO,
        "linea_ganadora": None,
    }

def reiniciar_partida(partida):
    partida.update(crear_partida())

def simbolo_de_turno(turno):
    return SIMBOLOS[turno]

def cambiar_turno(turno):
    return 2 if turno == 1 else 1

def crear_nombres(nombre_x="", nombre_o=""):
    nombres = {}
    for simbolo, nombre in ((JUGADOR_1, nombre_x), (JUGADOR_2, nombre_o)):
        try:
            texto = str(nombre).strip().upper()[:MAX_NOMBRE]
        except (TypeError, ValueError):
            texto = ""
        nombres[simbolo] = texto or NOMBRE_DEFECTO[simbolo]
    return nombres

def nombre_jugador(simbolo, nombres=None):
    if nombres is not None and nombres.get(simbolo):
        nombre = nombres[simbolo]
    else:
        nombre = NOMBRE_DEFECTO.get(simbolo, "PLAYER")
    return nombre + " (" + simbolo + ")"

def validar_formato(entrada):
    texto = str(entrada).strip()
    try:
        casilla = int(texto)
    except ValueError:
        return False, MSG_FORMATO_INVALIDO
    if len(texto) != 1 or texto not in "123456789":
        return False, MSG_FORMATO_INVALIDO
    return True, casilla

def casilla_libre(tablero, casilla):
    return tablero[casilla - 1] not in (JUGADOR_1, JUGADOR_2)

def validar_jugada(tablero, entrada):
    valido, resultado = validar_formato(entrada)
    if not valido:
        return False, resultado
    if not casilla_libre(tablero, resultado):
        return False, MSG_CASILLA_OCUPADA
    return True, resultado

def aplicar_jugada(tablero, casilla, simbolo):
    tablero[casilla - 1] = simbolo

def buscar_linea_ganadora(tablero):
    for linea in LINEAS_GANADORAS:
        a, b, c = linea
        if tablero[a] in (JUGADOR_1, JUGADOR_2) and tablero[a] == tablero[b] == tablero[c]:
            return linea
    return None

def tablero_lleno(tablero):
    return all(casilla in (JUGADOR_1, JUGADOR_2) for casilla in tablero)

def evaluar_resultado(tablero):
    linea = buscar_linea_ganadora(tablero)
    if linea is not None:
        return tablero[linea[0]]
    return EMPATE if tablero_lleno(tablero) else EN_CURSO

def partida_terminada(partida):
    return partida["resultado"] != EN_CURSO

def mensaje_resultado(resultado, nombres=None):
    if resultado == JUGADOR_1 or resultado == JUGADOR_2:
        return "¡Victoria de " + nombre_jugador(resultado, nombres) + "!"
    if resultado == EMPATE:
        return "¡Empate! No quedan casillas libres."
    return ""

def jugar(partida, entrada, simbolo):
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

def validar_emoticono(texto):
    try:
        indice = int(str(texto).strip())
    except (TypeError, ValueError):
        return None
    if 0 <= indice < NUM_EMOTICONES:
        return indice
    return None

def tablero_a_texto(tablero):
    return "".join(tablero)

def texto_a_tablero(texto):
    return list(texto)

def tablero_texto_valido(texto):
    if len(texto) != 9:
        return False
    return all(c in (JUGADOR_1, JUGADOR_2, str(i)) for i, c in enumerate(texto, 1))

def linea_a_texto(linea):
    if linea is None:
        return "-"
    return str(linea[0]) + "," + str(linea[1]) + "," + str(linea[2])

def texto_a_linea(texto):
    if texto == "-":
        return None
    partes = texto.split(",")
    if len(partes) != 3:
        raise ValueError("línea inválida")
    linea = (int(partes[0]), int(partes[1]), int(partes[2]))
    if linea not in LINEAS_GANADORAS:
        raise ValueError("línea inválida")
    return linea

def renderizar_tablero(tablero):
    filas = []
    for inicio in range(0, 9, 3):
        filas.append("[" + tablero[inicio] + "][" + tablero[inicio + 1] + "][" + tablero[inicio + 2] + "]")
    return "\n".join(filas)
