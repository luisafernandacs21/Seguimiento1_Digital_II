# Importación de Librerías
# Pin: Para controlar los pines GPIO 
# time: Para manejar pausas y medir el tiempo
# random: Para generar números aleatorios
from machine import Pin
import time, random

# Configuración de Hardware, salidas: leds y buzzer, j1 y j2: botones jugadores.
PINES = {'salidas': [12, 13, 14, 15], 'j1': [25, 26, 27, 32], 'j2': [19, 21, 22, 23], 'inicio': 16, 'modo': 17}
# Se configuran como pines de SALIDA (Pin.OUT).
ESTIMULOS = [Pin(p, Pin.OUT) for p in PINES['salidas']]
BOTONES = {
    "Jugador1": [Pin(p, Pin.IN, Pin.PULL_DOWN) for p in PINES['j1']],
    "Jugador2": [Pin(p, Pin.IN, Pin.PULL_DOWN) for p in PINES['j2']],
    "inicio": Pin(PINES['inicio'], Pin.IN, Pin.PULL_DOWN),
    "modo": Pin(PINES['modo'], Pin.IN, Pin.PULL_DOWN)
}

# --- Control de Modo de Juego ---
simon_dice_modo = False  # Variable que indica el modo actual (Simón Dice o Reflejos)
cambio_modo_pendiente = False  # Bandera que indica si hay un cambio de modo pendiente
ultimo_tiempo_interrupcion = 0  # Para evitar rebotes en la interrupción

# Función que se ejecuta cuando se presiona el botón para cambiar de modo
def isr_modo(pin):
    global simon_dice_modo, cambio_modo_pendiente, ultimo_tiempo_interrupcion
    tiempo_actual = time.ticks_ms()
    if tiempo_actual - ultimo_tiempo_interrupcion > 300:  # Ignorar interrupciones repetidas por rebotes
        simon_dice_modo = not simon_dice_modo  # Cambiar entre modo "Simón Dice" y "Reflejos"
        cambio_modo_pendiente = True  # Indicar que se ha solicitado un cambio de modo
        ultimo_tiempo_interrupcion = tiempo_actual  # Actualizar el tiempo de la última interrupción
# Asignamos la interrupción al pin de "modo"
BOTONES["modo"].irq(trigger=Pin.IRQ_RISING, handler=isr_modo)

# --- Funciones de Ayuda ---

# Función para activar un estímulo (LED o Buzzer) en un índice específico
def activar_estimulo(idx, state): 
    ESTIMULOS[idx].value(state)

# Función para apagar todos los estímulos (LEDs o Buzzer)
def apagar_estimulos(): 
    [p.off() for p in ESTIMULOS]

# Función para esperar que un jugador presione un botón
def esperar_pulsacion(jugador):
    clave_jugador = f"Jugador{jugador}"
    botones_jugador = BOTONES[clave_jugador]
    while any(b.value() for b in botones_jugador): time.sleep_ms(10)  # Espera a que los botones se liberen
    while True:
        for i, b in enumerate(botones_jugador):
            if b.value():  # Si el botón está presionado
                time.sleep_ms(20)  # Antirebote
                if b.value():  # Verificar que el botón sigue presionado
                    while b.value(): pass  # Esperar a que el botón se suelte
                    return i  # Devolver el índice del botón presionado

# --- Lógica de Juegos ---

# Juego de Reflejos
def juego_reflejos(jugadores):
    puntuaciones, ronda = {1: 0, 2: 0}, 1  # Inicializar puntuaciones y ronda
    while True:
        if simon_dice_modo:  # Si se cambió el modo a Simón Dice, salir del juego
            print("\nModo cambiado.")
            break
        apagar_estimulos()  # Apagar todos los estímulos
        print(f"\n--- Ronda {ronda} ---")
        time.sleep(random.uniform(1, 4))  # Espera aleatoria antes de mostrar el estímulo
        
        estimulo_idx = random.randint(0, 3)  # Elegir un estímulo aleatorio
        activar_estimulo(estimulo_idx, 1)  # Activar el estímulo (encender el LED o buzzer)
        t0 = time.ticks_ms()  # Registrar el tiempo de inicio del estímulo
        time.sleep(0.2)
        activar_estimulo(estimulo_idx, 0)  # Apagar el estímulo

        primer_jugador = None
        while primer_jugador is None:  # Espera hasta que un jugador presione un botón
            if simon_dice_modo: break  # Si el modo cambia, terminar el juego
            for p_num, p_key in enumerate(["Jugador1", "Jugador2"][:jugadores], 1):
                for i, btn in enumerate(BOTONES[p_key]):
                    if btn.value():  # Si el botón está presionado
                        primer_jugador = {'jugador': p_num, 'boton': i, 'tiempo': time.ticks_diff(time.ticks_ms(), t0)}
                        break
                if primer_jugador: break  # Salir del ciclo si ya se ha registrado el jugador

        if primer_jugador is None: continue  # Si no hay jugador que presione, continuar con la siguiente ronda
        
        acierto = primer_jugador['boton'] == estimulo_idx  # Verificar si el jugador presionó el botón correcto
        puntuaciones[primer_jugador['jugador']] += 1 if acierto else -1  # Sumar o restar puntos
        print(f"J{primer_jugador['jugador']} {'acertó' if acierto else 'erró'}! T: {primer_jugador['tiempo']}ms. Puntos: {puntuaciones[1]}" + (f"|J2:{puntuaciones[2]}" if jugadores == 2 else ""))
        
        clave_jugador = f"Jugador{primer_jugador['jugador']}"
        while BOTONES[clave_jugador][primer_jugador['boton']].value(): pass  # Esperar a que el jugador suelte el botón
        
        ronda += 1  # Pasar a la siguiente ronda

# --- Juego Simón Dice ---
def simon_dice(jugadores):
    secuencia, ronda = [], 1  # Inicializar la secuencia de estímulos y la ronda
    while True:
        if not simon_dice_modo:  # Si se cambia el modo a Reflejos, salir del juego
            print("\nModo cambiado.")
            break
        secuencia.append(random.randint(0, 3))  # Agregar un nuevo estímulo aleatorio a la secuencia
        print(f"\nObserva (Ronda {ronda})...")
        time.sleep(1)  # Tiempo para que el jugador observe la secuencia

        # Mostrar la secuencia al jugador
        for s in secuencia:
            activar_estimulo(s, 1)
            time.sleep(0.4)
            activar_estimulo(s, 0)
            time.sleep(0.2)

        # Turno de cada jugador para repetir la secuencia
        for j in range(1, jugadores + 1):
            print(f"\n👉 Turno J{j}")
            for paso_correcto in secuencia:
                if esperar_pulsacion(j) != paso_correcto:  # Si el jugador no presiona el botón correcto
                    print(f"❌ ¡Incorrecto! Puntuación: {len(secuencia) - 1}")
                    return  # Fin del juego si hay error
            print(f"✅ ¡Correcto!")
        ronda += 1  # Pasar a la siguiente ronda

# --- Bucle Principal ---
while True:
    if cambio_modo_pendiente:
        print(f"\n--- Modo cambiado a: {'Simón Dice' if simon_dice_modo else 'Reflejos'} ---")
        cambio_modo_pendiente = False
        
    print(f"\nListo. Modo: {'Simón Dice' if simon_dice_modo else 'Reflejos'}. Presiona INICIO.")
    
    while not BOTONES["inicio"].value():  # Esperar que se presione el botón de inicio
        if cambio_modo_pendiente: break
    if cambio_modo_pendiente: continue
        
    while BOTONES["inicio"].value(): pass  # Esperar a que se suelte el botón de inicio
    
    try:
        jugadores = int(input("Jugadores (1 o 2)?: ") or "1")  # Solicitar número de jugadores
        (simon_dice if simon_dice_modo else juego_reflejos)(1 if jugadores not in [1, 2] else jugadores
