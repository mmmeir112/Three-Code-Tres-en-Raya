# Three Code | Tres en raya | Proyecto integrador final - Fase 6

**Universidad Internacional del Ecuador (UIDE)**  
Ingeniería en Sistemas de Información - Primer nivel  
Asignatura: Lógica de Programación  
Equipo: Emily Ashqui, Meir Fernández y Javier Paguay

Three Code es un juego de Tres en raya desarrollado en Python. Permite jugar a dos participantes en una misma computadora mediante una interfaz gráfica Tkinter o en dos equipos conectados por una red local mediante comunicación TCP cliente-servidor.

## Entregables de la Fase 6

Los documentos finales del equipo se encuentran en [`entregables/Fase6/`](entregables/Fase6/):

- [Informe de pruebas corregido](entregables/Fase6/Three_Code_Informe_Pruebas_Fase6_Aprobado.pdf): resume los once casos que figuran aprobados en las evidencias de Fase 5 y el registro clasificado de hallazgos y correcciones. Su reutilización para Fase 6 requiere que el código final sea la misma versión que se probó.
- [Presentación final de defensa - 13 diapositivas](entregables/Fase6/Three_Code_Defensa_Final_13_Diapositivas.pdf).
- [Reflexión técnica de Fase 6](entregables/Fase6/Reflexion_Tecnica_Fase6_Three_Code.pdf): explica el paso del análisis al diseño y al código, dos ejemplos del juego, una decisión de diseño y una corrección técnica.

## Funcionalidades

- Modo local para dos participantes en un mismo equipo.
- Modo LAN con un jugador servidor (X) y otro cliente (O).
- Tablero de nueve casillas y alternancia de turnos.
- Validación de jugadas, rechazo de casillas ocupadas y detección de victoria o empate.
- Comunicación TCP para transmitir las jugadas y sincronizar el tablero.
- Manejo de entradas no válidas, validación de puerto y dirección IPv4, y gestión de desconexión del cliente.
- Interfaz gráfica desarrollada con Tkinter.

## Requisitos

- Python 3.
- Tkinter disponible en la instalación de Python.
- Para jugar por LAN: dos equipos conectados a la misma red y con permiso de comunicación en el puerto configurado (5000 por defecto).

El proyecto utiliza módulos de la biblioteca estándar de Python; no requiere instalar paquetes externos con `pip`.

## Ejecución en Windows

1. Descarga el repositorio y extrae los archivos.
2. Abre la carpeta del proyecto en Visual Studio Code.
3. Abre una terminal en la carpeta donde se encuentra `juego.py`.
4. Comprueba Tkinter con:

   ```bash
   python -m tkinter
   ```

5. Inicia el juego con:

   ```bash
   python juego.py
   ```

En Windows también puede utilizarse `py juego.py`.

## Cómo jugar en modo local

1. Ejecuta `juego.py`.
2. Selecciona el modo local.
3. Introduce los nombres o utiliza los nombres predeterminados.
4. X inicia la partida. Cada jugador selecciona una casilla libre del 1 al 9.
5. La ronda termina cuando se forma una línea de tres símbolos o se ocupan las nueve casillas sin ganador.

## Cómo jugar por red LAN

1. En el equipo servidor, consulta la dirección IPv4 de la interfaz de red local con `ipconfig`.
2. Ejecuta `python juego.py`, selecciona crear partida LAN y utiliza el puerto predeterminado 5000 o uno permitido.
3. En el equipo cliente, ejecuta `python juego.py`, selecciona unirse a partida LAN e introduce la IPv4 del servidor y el mismo puerto.
4. El servidor juega con X y el cliente con O. El servidor procesa las jugadas y comunica el estado actualizado al cliente.

Ambos equipos deben ejecutar la misma versión del proyecto. La comunicación debe realizarse dentro de una red local controlada. El protocolo no incorpora cifrado ni autenticación adicional; no se debe exponer el puerto del juego directamente a Internet.

## Organización del código

| Archivo | Responsabilidad |
|---|---|
| `juego.py` | Punto de entrada, menú y coordinación del modo local y LAN. |
| `game_logic.py` | Estado de la partida, validación de jugadas, aplicación de movimientos y evaluación del resultado. |
| `ui_effects.py` | Elementos gráficos, tablero, avisos, turnos y resultados. |
| `server.py` | Lado servidor: recibe y valida las propuestas del cliente, mantiene el estado oficial y atiende la desconexión. |
| `client.py` | Lado cliente: conecta al servidor, envía las jugadas de O y presenta el estado recibido. |
| `red.py` | Funciones compartidas de red, validación de puerto y operaciones de comunicación TCP. |
| `diseno/` | Material de diseño asociado al proyecto. |
| `LICENSE` | Licencia MIT del proyecto. |

## Relación entre análisis, diseño y código

Los requisitos analizados en la Fase 1 se tradujeron en tres responsabilidades de diseño: iniciar una partida, validar una jugada y evaluar el fin de la partida. En el código, estas responsabilidades se concentran principalmente en `game_logic.py`; la interfaz y la red utilizan esa lógica sin duplicar las reglas del juego.

## Pruebas

El informe incluido documenta once escenarios: victoria de X, victoria de O, empate, formato inválido, casilla ocupada, opción de menú inválida, entrada vacía, salida del juego, desconexión del cliente, puerto inválido y dirección IP inválida. El informe distingue las comprobaciones realizadas en la interfaz, las pruebas de lógica y la evidencia de la sesión LAN.

La entrega de Fase 6 debe corresponder exactamente a la versión del código usada en la defensa. Cuando el código no ha cambiado desde las pruebas documentadas en Fase 5, la consigna permite reutilizar ese informe; si hubo modificaciones posteriores, se deben volver a ejecutar los once casos con la versión final y actualizar las evidencias.

## Licencia y uso de herramientas

El proyecto se distribuye bajo la licencia MIT incluida en `LICENSE`. El equipo declara el uso de herramientas de apoyo para revisar el código, preparar documentación y analizar casos de prueba; los integrantes son responsables de comprender y validar el trabajo presentado.
