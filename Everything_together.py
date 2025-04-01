import threading
import RPi.GPIO as GPIO
import time
import smbus2
import mysql.connector
from mfrc522 import SimpleMFRC522
import random
import string

# ---------------------------
# Global GPIO Setup
# ---------------------------
GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)

# ---------------------------
# LCD Configuration
# ---------------------------
I2C_ADDR = 0x27         # I2C address of the LCD
LCD_WIDTH = 16          # Maximum characters per line

LCD_CHR = 1             # Mode - Sending data (characters)
LCD_CMD = 0             # Mode - Sending command

LCD_LINE_1 = 0x80       # LCD RAM address for the 1st line
LCD_LINE_2 = 0xC0       # LCD RAM address for the 2nd line

LCD_BACKLIGHT = 0x08    # Backlight on
ENABLE = 0b00000100     # Enable bit

# Initialize I2C bus for LCD
bus = smbus2.SMBus(1)

def lcd_init():
    """Initialize the LCD display."""
    lcd_byte(0x33, LCD_CMD)  # Initialize
    lcd_byte(0x32, LCD_CMD)  # Set to 4-bit mode
    lcd_byte(0x06, LCD_CMD)  # Cursor move direction
    lcd_byte(0x0C, LCD_CMD)  # Turn cursor off
    lcd_byte(0x28, LCD_CMD)  # 2-line display
    lcd_byte(0x01, LCD_CMD)  # Clear display
    time.sleep(0.005)

def lcd_byte(bits, mode):
    """Send byte to data pins."""
    bits_high = mode | (bits & 0xF0) | LCD_BACKLIGHT
    bits_low = mode | ((bits << 4) & 0xF0) | LCD_BACKLIGHT

    bus.write_byte(I2C_ADDR, bits_high)
    lcd_toggle_enable(bits_high)
    
    bus.write_byte(I2C_ADDR, bits_low)
    lcd_toggle_enable(bits_low)

def lcd_toggle_enable(bits):
    """Toggle enable pin on the LCD."""
    time.sleep(0.0005)
    bus.write_byte(I2C_ADDR, (bits | ENABLE))
    time.sleep(0.0005)
    bus.write_byte(I2C_ADDR, (bits & ~ENABLE))
    time.sleep(0.0005)

def lcd_string(message, line):
    """Display a string on the LCD."""
    message = message.ljust(LCD_WIDTH, ' ')
    lcd_byte(line, LCD_CMD)
    for char in message:
        lcd_byte(ord(char), LCD_CHR)

# ---------------------------
# Database and RFID Configuration
# ---------------------------
DB_HOST = "shell.studev.groept.be"
DB_USER = "a24ib2team107"
DB_PASSWORD = "secret"
DB_NAME = "a24ib2team107"

reader = SimpleMFRC522()

def generate_temp_code(length=6):
    """Generate a temporary code of specified length."""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def check_and_insert_rfid(rfid_value):
    """
    Check if the RFID tag is registered in the temporary table.
    If registered, return a success message.
    If not, insert the tag with a temporary code and return that code.
    """
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        cursor = conn.cursor(dictionary=True)
        sql_check = "SELECT binding_id FROM rfid_bindings_temp WHERE rfid = %s"
        cursor.execute(sql_check, (rfid_value,))
        result = cursor.fetchone()
        
        if result:
            message = "Tag scanned successfully"
            print(f"RFID {rfid_value} already registered (binding_id: {result['binding_id']}).")
        else:
            temp_code = generate_temp_code()
            sql_insert = "INSERT INTO rfid_bindings_temp (rfid, temp_code) VALUES (%s, %s)"
            cursor.execute(sql_insert, (rfid_value, temp_code))
            conn.commit()
            message = f"Temp code: {temp_code}"
            print(f"New RFID {rfid_value} inserted with temporary code: {temp_code}")
        
        cursor.close()
        conn.close()
        return message
        
    except mysql.connector.Error as err:
        error_message = f"DB error: {err}"
        print(error_message)
        return error_message

# ---------------------------
# Solenoid and Motor Configuration
# ---------------------------
solenoid_pin = 14  # BCM pin for solenoid
motor_pin = 15     # BCM pin for motor

# Set initial state to OFF for both devices
GPIO.setup(solenoid_pin, GPIO.OUT, initial=GPIO.LOW)
GPIO.setup(motor_pin, GPIO.OUT, initial=GPIO.LOW)

def activate_solenoid():
    """Activate the solenoid (and motor) for 3 seconds when an RFID tag is scanned."""
    # Turn on the motor
    GPIO.output(motor_pin, GPIO.HIGH)
    print("Motor is ON")
    
    # Activate solenoid for 3 seconds
    GPIO.output(solenoid_pin, GPIO.HIGH)
    print("Solenoid is ON")
    time.sleep(3)
    GPIO.output(solenoid_pin, GPIO.LOW)
    print("Solenoid is OFF")
    
    # Turn off the motor immediately after
    GPIO.output(motor_pin, GPIO.LOW)
    print("Motor is OFF")

# ---------------------------
# Coin Sensor Configuration
# ---------------------------
sensor_pins = [21, 20, 26, 19, 13, 6, 5, 0]  # Sensor pins (for different coin values)
coin_values = [0.05, 0.20, 1.00, 2.00, 0.10, 0.50, 0.01, 0.02]  # Corresponding coin values

# Set each sensor pin as input with pull-down resistor
for pin in sensor_pins:
    GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)

# Store last state for debounce detection
last_state = {pin: GPIO.input(pin) for pin in sensor_pins}
DEBOUNCE_TIME = 0.5  # 0.5 second pause after detection

def print_total_value(total_value):
    """
    Print the total coin value (simulating data that would normally be sent to a database).
    """
    raw_data = f"Total detected value: {total_value:.2f} EUR"
    sensor_data_json = f'{{"total_value": {total_value:.2f}}}'
    print("Simulation: Data that would be sent to the database:")
    print(f"Raw Data: {raw_data}")
    print(f"Sensor Data JSON: {sensor_data_json}")

def coin_sensor_thread():
    """Thread function to continuously monitor coin sensors."""
    total_value = 0.0
    start_time = time.time()
    global last_state
    while True:
        current_time = time.time()
        
        # Update every 3 seconds
        if current_time - start_time >= 3:
            print_total_value(total_value)
            start_time = current_time
        
        # Check each sensor continuously
        for i, pin in enumerate(sensor_pins):
            current_state = GPIO.input(pin)
            # Detect transition from LOW to HIGH (coin detected)
            if last_state[pin] == GPIO.LOW and current_state == GPIO.HIGH:
                total_value += coin_values[i]
                print(f"Coin detected: €{coin_values[i]:.2f} (GPIO {pin})")
                time.sleep(DEBOUNCE_TIME)
                last_state = {p: GPIO.input(p) for p in sensor_pins}  # Reset states
                break
            last_state[pin] = current_state
        
        time.sleep(0.01)  # Minimal delay between checks

# ---------------------------
# RFID Thread
# ---------------------------
def rfid_thread():
    """Thread function to handle RFID scanning, LCD display, and solenoid activation."""
    lcd_init()  # Initialize LCD display
    while True:
        print("System ready. Place a tag to read...")
        lcd_string("Place tag...", LCD_LINE_1)
        
        # Wait for an RFID tag (this call blocks until a tag is detected)
        rfid_id, _ = reader.read()
        print(f"RFID ID: {rfid_id}")
        
        # Check RFID tag in the database and get a response message
        response_message = check_and_insert_rfid(rfid_id)
        
        # Display the response on the LCD
        lcd_string(response_message, LCD_LINE_1)
        lcd_string("Scan complete", LCD_LINE_2)
        
        # Activate solenoid and motor for 3 seconds
        activate_solenoid()
        
        time.sleep(2)  # Brief pause before next scan

# ---------------------------
# Main Program
# ---------------------------
if __name__ == "__main__":
    try:
        # Create and start threads for coin sensor monitoring and RFID processing
        t1 = threading.Thread(target=coin_sensor_thread, daemon=True)
        t2 = threading.Thread(target=rfid_thread, daemon=True)
        t1.start()
        t2.start()
        
        # Main thread simply waits while both threads run
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nProgram terminated by user.")
    finally:
        GPIO.cleanup()
        print("GPIO cleaned up.")
