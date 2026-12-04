# Tres en raya · Fase 4 de desarrollo

**Three Code · Universidad Internacional del Ecuador (UIDE)**  
Proyecto integrador de Lógica de Programación e Introducción a las Redes de Datos.

Dos personas juegan con X y O en un tablero de 3 × 3. Pueden compartir una computadora o conectarse por red local. X inicia cada ronda. Gana quien complete una fila, columna o diagonal. Si se ocupan las nueve casillas sin formar una línea, la partida termina en empate.

**Integrantes:** Emily Ashqui, Meir Fernandez y Javier Paguay.

# Link video: https://drive.google.com/file/d/1JmO735woBONm39bvDHaLb3RHN05NOxBr/view?usp=sharing


## Cómo ejecutar el proyecto

Se necesita Python 3 con Tkinter y un escritorio gráfico. El proyecto usa únicamente módulos de la biblioteca estándar. Descarga y descomprime el proyecto. En Windows, abre la carpeta donde aparece `juego.py`, escribe `cmd` en la barra de dirección del Explorador y presiona Enter. Desde esa terminal, ejecuta:

```bash
python juego.py
```

En Windows también puedes usar `py juego.py`. Para comprobar por separado que Tkinter puede abrir ventanas, ejecuta `python -m tkinter`.

### Partida local

1. Selecciona **Modo Local** en el menú.
2. Haz clic en una casilla o pulsa una tecla del 1 al 9. Las casillas se numeran de izquierda a derecha: 1–3 arriba, 4–6 en el centro y 7–9 abajo.
3. Sigue el indicador de turno. Si eliges una casilla ocupada, la pantalla muestra el motivo y puedes elegir otra con la misma ficha.
4. Al finalizar, la pantalla muestra el resultado y actualiza el marcador. **Revancha** limpia el tablero y vuelve a iniciar con X. El marcador se conserva durante la sesión.

### Partida por red (TCP)

| Paso | Servidor · Jugador 1 (X) | Cliente · Jugador 2 (O) |
| --- | --- | --- |
| 1 | Ejecuta `python juego.py` y elige **Crear Partida LAN**. | En otra terminal o en el segundo equipo, ejecuta `python juego.py` y elige **Unirse a Partida LAN**. |
| 2 | Deja el puerto `5000` y pulsa **Iniciar servidor**. La ventana queda a la espera. | Introduce la IPv4 del servidor y el mismo puerto. Para probar con dos ventanas en una computadora, usa `127.0.0.1`. |
| 3 | Espera a que se conecte el cliente y juega con X. | Pulsa **Conectar**, espera la primera jugada de X y responde con O. |

En dos equipos, ambos deben estar en la misma red y el servidor debe aceptar la conexión al puerto elegido. El cliente envía una casilla, por ejemplo `JUGADA|5`. El servidor procesa la solicitud con la misma función `game_logic.jugar()` que usa el modo local. Si la acepta, envía `ESTADO` con el tablero y el turno, o `FIN` con el resultado y la línea ganadora cuando corresponde. Ante una jugada rechazada, devuelve `ERROR` con el motivo. El cliente interpreta la respuesta y la muestra.

## Organización y estado de la partida

| Archivo | Responsabilidad |
| --- | --- |
| `juego.py` | Abre el menú, recibe las acciones de los jugadores locales y muestra lo que devuelve la lógica. También abre las sesiones LAN. |
| `game_logic.py` | Crea el estado, valida entradas, aplica jugadas y determina el resultado. Sus funciones se pueden probar sin ventana y no utilizan `input()` ni `print()`. |
| `ui_effects.py` | Dibuja el tablero en Tkinter y presenta turnos, mensajes, marcador y línea ganadora. |
| `server.py` | Crea el socket TCP, acepta la conexión y mantiene el estado oficial de la partida en red. |
| `client.py` | Se conecta, envía la jugada de O, recibe la respuesta y actualiza su pantalla. |

Este es el diccionario que devuelve `crear_partida()` al empezar:

```python
{
    "tablero": ["1", "2", "3", "4", "5", "6", "7", "8", "9"],
    "turno": 1,
    "resultado": "EN_CURSO",
    "linea_ganadora": None,
}
```

El tablero es una lista. La casilla 5 está en el índice 4 porque Python cuenta desde cero. Al jugar X en el centro, el valor `"5"` cambia a `"X"`. El turno 1 corresponde a X y el 2 a O. Ambos pasan por `jugar(partida, entrada, simbolo)`. Una jugada rechazada deja intacto el diccionario. Una aceptada cambia el turno únicamente si la ronda continúa.

## Funciones y diagramas de la Fase 2

Las referencias corresponden a los diagramas RAPTOR identificados en el código: **DF1** para menú y flujo general, **DF2** para validación de la jugada y **DF3** para ganador o empate. En los métodos de interfaz y red, la columna «Recibe» omite `self`.

| Función | Archivo | Recibe | Devuelve | Diagrama de la Fase 2 |
| --- | --- | --- | --- | --- |
| `crear_tablero` | `game_logic.py` | Sin argumentos | Lista nueva de nueve casillas numeradas | DF1 |
| `crear_partida` | `game_logic.py` | Sin argumentos | Diccionario con el tablero, turno, resultado y línea ganadora | DF1 |
| `reiniciar_partida` | `game_logic.py` | Partida | `None`. Restablece el diccionario recibido | DF1 |
| `simbolo_de_turno` | `game_logic.py` | Turno 1 o 2 | `"X"` u `"O"` | DF1 |
| `cambiar_turno` | `game_logic.py` | Turno actual | Número del siguiente jugador | DF1 |
| `nombre_jugador` | `game_logic.py` | Símbolo | Nombre del jugador con su ficha | DF1 |
| `validar_formato` | `game_logic.py` | Entrada | `(True, casilla)` si es un dígito del 1 al 9 tras quitar espacios exteriores. En caso de error, `(False, mensaje)` | DF2 |
| `casilla_libre` | `game_logic.py` | Tablero y casilla válida | Booleano que indica si está libre | DF2 |
| `validar_jugada` | `game_logic.py` | Tablero y entrada | `(True, casilla)` o `(False, mensaje)` según formato y disponibilidad | DF2 |
| `aplicar_jugada` | `game_logic.py` | Tablero, casilla validada y símbolo | `None`. Escribe la ficha en la lista | DF2, jugada aceptada |
| `buscar_linea_ganadora` | `game_logic.py` | Tablero | Tupla de tres índices ganadores o `None` | DF3 |
| `tablero_lleno` | `game_logic.py` | Tablero | `True` si las nueve casillas tienen ficha | DF3 |
| `evaluar_resultado` | `game_logic.py` | Tablero | `"X"`, `"O"`, `"EMPATE"` o `"EN_CURSO"` | DF3 |
| `partida_terminada` | `game_logic.py` | Partida | Booleano que indica si terminó | DF3 |
| `mensaje_resultado` | `game_logic.py` | Resultado | Texto de victoria o empate, o cadena vacía | DF3 |
| `jugar` | `game_logic.py` | Partida, entrada y símbolo | `(True, "")` si actualiza el estado o `(False, mensaje)` si rechaza la jugada | DF2 y DF3 |
| `tablero_a_texto` / `texto_a_tablero` | `game_logic.py` | Lista / texto de nueve caracteres | Texto para transmitir / lista reconstruida | Apoyo de red al DF1 |
| `linea_a_texto` / `texto_a_linea` | `game_logic.py` | Tupla o `None` / texto | Índices separados por comas o guion / tupla o `None` | Apoyo de red al DF3 |
| `renderizar_tablero` | `game_logic.py` | Tablero | Texto con tres filas para depuración | Apoyo al DF1 |
| `iniciar_local` / `jugada_local` | `juego.py` | Sin argumentos / casilla | `None`. Abren la ronda o muestran el efecto de la jugada | DF1 / DF2 y DF3 |
| `iniciar_escucha` / `hilo_red` | `server.py` | Sin argumentos | `None`. Preparan el socket y esperan al cliente | Extensión de red del DF1 |
| `procesar` / `sincronizar` | `server.py` | Línea recibida / sin argumentos | `None`. Procesan la solicitud y comunican el estado o el final | DF2 y DF3 |
| `hilo_conexion` / `jugada_local` / `procesar` | `client.py` | Sin argumentos / casilla / línea recibida | `None`. Conectan al cliente, envían su jugada o muestran la respuesta | DF1, DF2 y DF3 |

## Cambios desde la Fase 3

En la Fase 3 se trasladó el flujo de RAPTOR a Python. En la Fase 4, ese flujo se organiza en archivos y funciones que permiten jugar una ronda completa tanto en local como por red.

| Parte del proyecto | Implementación en la Fase 4 |
| --- | --- |
| Menú y partida | El menú de Tkinter recibe clics y teclas. El modo local utiliza un diccionario por partida y permite jugar la revancha. |
| Validación y turnos | X y O llaman a la misma función. El formato se comprueba antes de consultar la lista y una casilla ocupada conserva el turno. |
| Fin de partida | Un bucle revisa tres filas, tres columnas y dos diagonales. Primero se busca una línea ganadora y después se comprueba si el tablero está lleno. Así se reconoce una victoria incluso en la novena jugada. |
| Multijugador | Las sesiones de servidor y cliente intercambian mensajes TCP. El servidor reutiliza las reglas del modo local. |

## Demostración local y comprobación de las reglas

Desde **Modo Local**, se puede reproducir una partida completa con la siguiente secuencia. Las casillas 3, 5 y 7 forman la diagonal que va de la esquina superior derecha a la inferior izquierda.

| Acción | Resultado que se observa |
| --- | --- |
| X elige **3**. | Aparece X y el turno pasa a O. |
| O intenta elegir **3**. | Se muestra «Casilla ocupada: elige una casilla libre.» La ficha X permanece en su lugar y O conserva el turno. |
| O elige **1** y X elige **5**. | O ocupa la esquina superior izquierda y X el centro. |
| O elige **2** y X elige **7**. | X completa la diagonal **3–5–7**. La interfaz resalta la línea y suma una victoria a X. |

**Dos funciones que explican el resultado de esta partida**

1. **`validar_jugada(tablero, entrada)` — DF2.** Cuando O vuelve a elegir 3, el número pasa la comprobación de formato, pero la casilla ya contiene X. La función devuelve `(False, MSG_CASILLA_OCUPADA)`. Al recibir esa respuesta, `jugar` termina el intento antes de modificar la lista o cambiar el turno.
2. **`evaluar_resultado(tablero)` — DF3.** Al colocar la última X, `buscar_linea_ganadora` encuentra los índices `(2, 4, 6)`, correspondientes a las casillas 3, 5 y 7. La función devuelve `"X"`. Cuando ninguna línea gana, comprueba si el tablero está lleno para decidir entre `"EMPATE"` y `"EN_CURSO"`.

Para comprobar el **empate**, pulsa **Revancha** y juega **1 → 2 → 3 → 5 → 4 → 6 → 8 → 7 → 9**. Para comprobar una **victoria en la novena jugada**, empieza otra ronda y juega **1 → 2 → 3 → 4 → 5 → 6 → 8 → 7 → 9**. En este segundo caso, X completa la diagonal 1–5–9 al llenar la última casilla.

## Entrega académica

| Entregable | Contenido solicitado |
| --- | --- |
| Repositorio y ZIP en Canvas | Enlace al repositorio y archivo ZIP de la misma versión, con los cinco módulos Python y este README. |
| Video de avance | Grabación de máximo cinco minutos con participación de Emily Ashqui, Meir Fernandez y Javier Paguay. Debe mostrar una partida completa, una jugada inválida y la explicación de dos funciones de `game_logic.py`. |
| Demostración en clase | Partida local en vivo. Cada integrante debe poder explicar la validación, los turnos, la detección del resultado y la organización de los módulos. |

En **Lógica de Programación**, el modo local representa el **50 %** de la calificación y la organización del código el **50 %** restante. La conectividad mediante sockets se evalúa en **Introducción a las Redes de Datos**.

## Créditos y uso de IA

**Equipo Three Code:** Emily Ashqui, Meir Fernandez y Javier Paguay.

Se utilizó ChatGPT como apoyo para revisar la correspondencia entre el código y los diagramas, comprobar ejemplos de victoria y empate, preparar el guion de la exposición y redactar la documentación de esta fase.
