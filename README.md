# Three Code · Tres en raya · Fase 5

**UIDE · Ingeniería en Sistemas · Lógica de Programación · Semana 15**  
**Equipo:** Emily Ashqui, Meir Fernández y Javier Paguay.

Juego de tres en raya en Python con interfaz Tkinter. Dos personas pueden compartir una computadora o jugar desde dos equipos conectados por TCP. En esta fase se comprueban las reglas del modo local, las entradas inesperadas y el comportamiento del servidor cuando el cliente abandona una partida.

**Video demostrativo de la Fase 5:** [Ver el video del equipo Three Code (4 min 30 s)](https://drive.google.com/file/d/1b4vkxTuAKN33uZIIEptXOPVH99IN9v55/view?usp=drive_link).  
**Documento de pruebas y anexos:** `PI_Fase5_Logica_Three_Code.pdf` (11 casos registrados).  
**Repositorio:** [Three-Code-Tres-en-Raya en GitHub](https://github.com/mmmeir112/Three-Code-Tres-en-Raya).

## Ejecutar el juego en Windows

1. Descarga y extrae el ZIP. Abre en VS Code la carpeta que contiene `juego.py` y `red.py`.
2. Abre **Terminal → New Terminal**. Se necesita Python 3 con Tkinter. Puedes comprobar la instalación con `python -m tkinter`.
3. Ejecuta el juego desde esa carpeta:

```bash
python juego.py
```

En Windows también puedes usar `py juego.py`. El juego utiliza módulos de la biblioteca estándar de Python.

### Partida local

Selecciona **MODO LOCAL**, introduce los nombres e inicia la ronda. Si dejas los nombres vacíos, el juego usa **PLAYER X** y **PLAYER O**. X empieza. Haz clic en una casilla o pulsa su número del 1 al 9. La primera fila corresponde a 1–2–3, la segunda a 4–5–6 y la tercera a 7–8–9. Una casilla ocupada conserva su ficha y el jugador mantiene el turno. La ronda termina al formar una línea o al llenar el tablero sin ganador.

### Partida en red entre dos máquinas virtuales

Las dos máquinas Windows deben ejecutar la misma versión del proyecto y tener comunicación en la misma red. En VirtualBox pueden usar adaptadores conectados a la misma **red interna**.

1. En la máquina **servidor**, consulta la IPv4 del adaptador de esa red con `ipconfig`. Ejecuta `python juego.py`, selecciona **CREAR PARTIDA LAN** e inicia la escucha. El puerto predeterminado es **5000**. El servidor juega con X.
2. En la máquina **cliente**, ejecuta `python juego.py`, selecciona **UNIRSE A PARTIDA LAN**, escribe la IPv4 del servidor y el mismo puerto. Conéctate para jugar con O.
3. Juega alternando entre ambas ventanas. El servidor aplica las reglas y comunica el tablero y el resultado al cliente.
4. Para probar la desconexión, inicia otra ronda, realiza una jugada y cierra el cliente. Confirma la salida si se solicita. Observa en el servidor el aviso, el regreso al menú y la terminal. Registra en el PDF lo que ocurrió realmente.

## Archivos y relación con el diseño

| Archivo | Responsabilidad |
| --- | --- |
| `juego.py` | Abre el menú, inicia las rondas locales y permite crear o unirse a una sesión LAN. |
| `game_logic.py` | Comparte las reglas entre ambos modos. Guarda las nueve casillas en una lista y el tablero, turno, resultado y línea ganadora en un diccionario. |
| `ui_effects.py` | Dibuja el tablero y muestra turnos, avisos, marcador y resultado. Recibe clics y teclas. |
| `server.py` | Espera al cliente, procesa las jugadas, comunica el estado oficial y atiende la pérdida de conexión. |
| `client.py` | Conecta con el servidor, envía las jugadas de O y muestra el estado recibido. |
| `red.py` | Comparte la validación del puerto, el envío de mensajes TCP y el cierre de conexiones. |
| `vista_previa_banner.webp` | Imagen de vista previa del banner. |

| Diagrama de la Fase 2 | Función | Recibe | Devuelve |
| --- | --- | --- | --- |
| DF1 · Inicio de partida | `crear_partida()` | Sin argumentos | Diccionario de una ronda nueva, con X al turno |
| DF2 · Validación | `validar_jugada(tablero, entrada)` | Tablero y casilla elegida | `(True, casilla)` o `(False, mensaje)` |
| DF3 · Fin de partida | `evaluar_resultado(tablero)` | Tablero actual | `X`, `O`, `EMPATE` o `EN_CURSO` |

## Cómo reproducir las pruebas

Empieza una ronda nueva para cada secuencia. Cada número es una jugada y X empieza siempre. El PDF documenta las comprobaciones en Tkinter y la desconexión observada en la grabación LAN.

| Caso | Acción o entrada | Resultado esperado | Comprobación |
| --- | --- | --- | --- |
| Victoria de X | 3, 1, 5, 2, 7 | X completa la diagonal 3–5–7 | Verificado en la lógica |
| Victoria de O | 1, 4, 2, 5, 9, 6 | O completa la fila 4–5–6 | Verificado en la lógica |
| Empate | 1, 2, 3, 5, 4, 6, 8, 7, 9 | Tablero lleno sin ganador | Verificado en la lógica |
| Formato inválido | Pasar `"A"` como jugada | Mensaje de formato inválido. Se conservan tablero y turno | Verificado en la lógica |
| Casilla ocupada | X juega 3 y O intenta repetir 3 | Se rechaza el intento y O conserva el turno | Verificado en la lógica |
| Opción de menú inválida | Pulsar 9 en el menú principal | El menú permanece abierto. Sus atajos de modo son 1, 2 y 3 | Verificado en Tkinter (Linux/Xvfb) |
| Entrada vacía | Pasar `""` como jugada | Se rechaza y se conserva el estado | Verificado en la lógica |
| Salir | En el menú principal, pulsar **SALIR** | Se cierra la aplicación sin traceback | Verificado en Tkinter (Linux/Xvfb) |
| Desconexión del cliente | Cerrar el cliente durante una ronda entre dos VM | El servidor detecta la desconexión, cierra la sesión y permite regresar al menú sin traceback | Verificado en el video LAN |
| Puerto inválido | Introducir `abc` o `65536` en el puerto | Se indica el intervalo válido y el formulario sigue abierto | Verificado en Tkinter (Linux/Xvfb) |
| IP inválida | Introducir `999.0.0.1` al unirse a una partida | Se muestra un aviso y se puede corregir la IP | Verificado en Tkinter (Linux/Xvfb) |

El tablero gráfico solo envía como jugadas las teclas del 1 al 9 y los clics en casillas. Para reproducir las pruebas de texto y entrada vacía directamente en la lógica, ejecuta desde la carpeta del juego:

```bash
python -c "import game_logic as g; p=g.crear_partida(); print(g.jugar(p,'A','X')); print(g.jugar(p,'','X')); print(p)"
```

Las dos jugadas deben devolver `False` con el mensaje «Entrada inválida: elige una casilla del 1 al 9.». El tablero debe seguir vacío y el turno debe seguir en 1.

## Validaciones y manejo de errores

- **Casilla.** `validar_formato` comprueba que la entrada contenga un único dígito del 1 al 9 antes de llamar a `int`. `validar_jugada` comprueba después si la casilla está libre. La versión corregida protege la conversión con `try/except ValueError`.
- **Puerto.** `leer_puerto` captura `ValueError` al convertir texto, admite puertos entre 1024 y 65535 y usa 5000 si se deja vacío. Un puerto inválido impide iniciar la conexión.
- **Desconexión.** El servidor lee mensajes TCP por líneas. Una lectura vacía indica que el cliente cerró la conexión. El bucle también captura errores de lectura. La sesión libera los sockets y la interfaz gestiona el aviso y el regreso al menú.
- **Datos intercambiados.** La conexión usa direcciones IP y puerto. El protocolo intercambia nombres de juego, jugadas, tablero, turno, resultados, solicitudes de revancha y emoticonos. Para la demostración se pueden usar los nombres predeterminados.

## Evidencias y créditos

La entrega incluye el enlace al repositorio, el ZIP final, la infografía de diseño centrado en el usuario y el documento de pruebas. El PDF reúne las tres tablas solicitadas (plan y resultados, registro de al menos tres errores reales y manejo de errores) y los anexos de integridad académica, licenciamiento y privacidad. Los resultados observados en Windows y en las dos máquinas virtuales se registran al ejecutar las pruebas.

El proyecto pertenece al equipo Three Code y utiliza la licencia MIT indicada en el archivo `LICENSE` del repositorio. Se utilizó ChatGPT como apoyo para preparar el guion de presentación, revisar casos de prueba y redactar esta documentación a partir del código de la Fase 5.
