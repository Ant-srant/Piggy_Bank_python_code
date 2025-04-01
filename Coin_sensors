import RPi.GPIO as GPIO
import time

# GPIO-instellingen
GPIO.setmode(GPIO.BCM)

# Definieer sensorpins en bijbehorende muntwaarden
sensor_pins = [21, 20, 26, 19, 13, 6, 5, 0]  # 1, 2, 5, 10, 20, 50 cent, 1, 2 euro
coin_values = [0.05, 0.20, 1.00, 2.00, 0.10, 0.50, 0.01, 0.02]

# Stel GPIO-pinnen in als ingangen met pull-down weerstanden
for pin in sensor_pins:
    GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)

# Status bijhouden om alleen nieuwe muntinvoer te registreren
last_state = {pin: GPIO.input(pin) for pin in sensor_pins}
DEBOUNCE_TIME = 0.5  # 0.5 seconde pauze na detectie

def print_total_value(total_value):
    """
    Print de totale muntwaarde die normaal naar de database zou worden gestuurd.
    """
    raw_data = f"Total detected value: {total_value:.2f} EUR"
    sensor_data_json = f'{{"total_value": {total_value:.2f}}}'
    print("Simulatie: zou volgende data naar database sturen:")
    print(f"Raw Data: {raw_data}")
    print(f"Sensor Data JSON: {sensor_data_json}")

try:
    total_value = 0.0
    start_time = time.time()

    while True:
        current_time = time.time()

        # Update elke 3 seconden
        if current_time - start_time >= 3:
            print_total_value(total_value)
            start_time = current_time  # Reset update-timer

        # Check alle sensoren continu
        for i, pin in enumerate(sensor_pins):
            current_state = GPIO.input(pin)

            # Detecteer overgang van LOW naar HIGH (munt gezien)
            if last_state[pin] == GPIO.LOW and current_state == GPIO.HIGH:
                total_value += coin_values[i]
                print(f"Munt gedetecteerd: €{coin_values[i]:.2f} (GPIO {pin})")

                # Wacht 0.5 seconde en reset detectie
                time.sleep(DEBOUNCE_TIME)
                last_state = {p: GPIO.input(p) for p in sensor_pins}  # Reset alle statussen
                break  # Stop de sensorcontrole en begin opnieuw

            # Update laatste status
            last_state[pin] = current_state

        time.sleep(0.01)  # Minimaal wachten tussen metingen

except KeyboardInterrupt:
    print("\nScript gestopt door gebruiker.")
    GPIO.cleanup()
    print("GPIO opgeruimd.")
