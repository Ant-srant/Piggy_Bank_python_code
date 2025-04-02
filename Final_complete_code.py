import RPi.GPIO as GPIO
import time
import mysql.connector
import smbus2
import threading
import cv2
import numpy as np
import tensorflow as tf
from collections import Counter
import os
from mfrc522 import SimpleMFRC522
import random
import string
import json
from queue import Queue, Empty

# Suppress GPIO warnings
GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)

# Global variables
deposit_active = False
deposit_lock = threading.Lock()
deposit_event = threading.Event()
rfid_event = threading.Event()
user_info_queue = Queue()

# ========================
# LCD Configuration
# ========================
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

# ========================
# Database Configuration
# ========================
DB_HOST = "shell.studev.groept.be"
DB_USER = "a24ib2team107"
DB_PASSWORD = "secret"
DB_NAME = "a24ib2team107"

# ========================
# Hardware Configuration
# ========================
reader = SimpleMFRC522()

# GPIO pins
solenoid_pin = 14  # BCM pin for solenoid
bill_motor_pin = 15  # BCM pin for bill motor

# Coin sensor pins and values
sensor_pins = [21, 20, 26, 19, 13, 6, 5, 0]  # Pins for coin sensors
coin_values = [0.05, 0.20, 1.00, 2.00, 0.10, 0.02, 0.05, 0.50]  # Using values from original code

# Set up pins
GPIO.setup(solenoid_pin, GPIO.OUT, initial=GPIO.LOW)
GPIO.setup(bill_motor_pin, GPIO.OUT, initial=GPIO.LOW)

# Set coin sensor pins as inputs with pull-down resistors
for pin in sensor_pins:
    GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)

# ========================
# Value Mappings
# ========================
# Coin denomination mapping
coin_denomination_map = {
    0.01: 9,
    0.02: 10,
    0.05: 11,
    0.10: 12,
    0.20: 13,
    0.50: 14,
    1.00: 15,
    2.00: 16
}

# Bill denomination mapping
bill_denomination_map = {
    5: 8,
    10: 7,
    20: 6,
    50: 5
}

# ========================
# Database Functions
# ========================
def get_db_connection():
    """Create and return a database connection."""
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        return conn
    except mysql.connector.Error as err:
        print(f"Database connection error: {err}")
        return None

def check_rfid_in_database(rfid_value):
    """Check if RFID exists in database and return account_id and user_id if it does."""
    conn = get_db_connection()
    if not conn:
        return None, None
    
    try:
        cursor = conn.cursor()
        # First check if this RFID is in the temporary bindings
        cursor.execute("SELECT binding_id, temp_code FROM rfid_bindings_temp WHERE rfid = %s", (rfid_value,))
        binding_result = cursor.fetchone()
        
        if binding_result:
            binding_id, temp_code = binding_result
            # Now get the account information
            cursor.execute("SELECT account_id, user_id FROM accounts WHERE binding_rfid = %s", (binding_id,))
            account_result = cursor.fetchone()
            
            if account_result:
                return account_result[0], account_result[1]  # account_id, user_id
            else:
                # RFID exists but no matching account
                return None, None
        else:
            # RFID not registered
            return None, None
    except mysql.connector.Error as err:
        print(f"Error checking RFID: {err}")
        return None, None
    finally:
        cursor.close()
        conn.close()

def register_new_rfid(rfid_value):
    """Register a new RFID in the temporary bindings table with a generated code."""
    conn = get_db_connection()
    if not conn:
        return None
    
    try:
        temp_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        cursor = conn.cursor()
        sql_insert = "INSERT INTO rfid_bindings_temp (rfid, temp_code) VALUES (%s, %s)"
        cursor.execute(sql_insert, (rfid_value, temp_code))
        conn.commit()
        return temp_code
    except mysql.connector.Error as err:
        print(f"Error registering new RFID: {err}")
        return None
    finally:
        cursor.close()
        conn.close()

def insert_transaction(transaction_type_id, bank_id, account_id, denomination_id, comment):
    """Insert a transaction record into transactions_cash table."""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        sql = """
            INSERT INTO transactions_cash 
            (transaction_type_id, bank_id, destination_account_id, denomination_id, transaction_date, comment)
            VALUES (%s, %s, %s, %s, NOW(), %s)
        """
        values = (transaction_type_id, bank_id, account_id, denomination_id, comment)
        cursor.execute(sql, values)
        conn.commit()
        return True
    except mysql.connector.Error as err:
        print(f"Error inserting transaction: {err}")
        return False
    finally:
        cursor.close()
        conn.close()

def insert_sensor_log(sensor_id, raw_data, sensor_data_json):
    """Insert a record into the sensor_logs table."""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        sql = """
            INSERT INTO sensor_logs 
            (sensor_id, log_timestamp, raw_data, sensor_data, processed)
            VALUES (%s, NOW(), %s, %s, 0)
        """
        values = (sensor_id, raw_data, sensor_data_json)
        cursor.execute(sql, values)
        conn.commit()
        return True
    except mysql.connector.Error as err:
        print(f"Error inserting sensor log: {err}")
        return False
    finally:
        cursor.close()
        conn.close()

def update_account_balance(account_id, amount):
    """Update the balance in the accounts table."""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        sql = "UPDATE accounts SET balance = balance + %s WHERE account_id = %s"
        values = (amount, account_id)
        cursor.execute(sql, values)
        conn.commit()
        return True
    except mysql.connector.Error as err:
        print(f"Error updating account balance: {err}")
        return False
    finally:
        cursor.close()
        conn.close()

def update_coin_transaction(account_id, coin_value):
    """在单独的线程中处理硬币事务，避免主检测循环延迟"""
    try:
        denomination_id = coin_denomination_map.get(coin_value)
        if denomination_id:
            insert_transaction(1, 1, account_id, denomination_id, f"Coin deposit: €{coin_value:.2f}")
            update_account_balance(account_id, coin_value)
    except Exception as e:
        print(f"Error updating coin transaction: {e}")

# ========================
# Bill Detection Functions
# ========================
class BillDetector:
    def __init__(self):
        self.model = None
        self.class_names = ['10', '20', '50', '5']
        self.model_path = "/home/student/EE2/models/euro_v7.h5"
        
    def load_model(self):
        """Load the TensorFlow model for bill detection."""
        try:
            if not os.path.exists(self.model_path):
                print(f"Model file not found at {self.model_path}")
                return False
                
            self.model = tf.keras.models.load_model(self.model_path)
            print("Bill detection model loaded successfully")
            return True
        except Exception as e:
            print(f"Error loading bill detection model: {e}")
            return False
    
    def detect_bill(self):
        """Detect bill from webcam images."""
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
        
        predictions_list = []
        
        for _ in range(5):  # Take 5 frames for better accuracy
            ret, frame = cap.read()
            if not ret:
                break
                
            img = cv2.resize(frame, (224, 224))
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img = np.expand_dims(img, axis=0)
            
            predictions = self.model.predict(img)
            predicted_class = np.argmax(predictions[0])
            confidence = predictions[0][predicted_class]
            
            if confidence > 0.8:
                predicted_label = self.class_names[predicted_class]
            else:
                predicted_label = None
                
            if predicted_label:
                predictions_list.append(predicted_label)
                
        cap.release()
        
        if not predictions_list:
            return None
            
        most_common_prediction = Counter(predictions_list).most_common(1)[0][0]
        return int(most_common_prediction)  # Convert string to integer

# ========================
# Thread Functions
# ========================
def rfid_thread():
    """Thread for RFID reading and solenoid control."""
    print("RFID thread started")
    lcd_init()
    
    while True:
        try:
            # Display message to place tag
            lcd_string("Place tag...", LCD_LINE_1)
            lcd_string("", LCD_LINE_2)
            
            # Read RFID (blocking call)
            rfid_id, _ = reader.read()
            print(f"RFID detected: {rfid_id}")
            
            # Check if RFID exists in database
            account_id, user_id = check_rfid_in_database(rfid_id)
            
            if account_id and user_id:
                # Valid RFID found
                print(f"Valid RFID: Account ID {account_id}, User ID {user_id}")
                
                # Enable solenoid for 5 seconds
                GPIO.output(solenoid_pin, GPIO.HIGH)
                lcd_string("Access granted", LCD_LINE_1)
                lcd_string("Bank is opened for 5 second", LCD_LINE_2)
                print("Solenoid activated for 5 seconds")
                
                # Put account info in the queue for the deposit thread
                user_info = {"account_id": account_id, "user_id": user_id}
                
                with deposit_lock:
                    # If we're already in deposit mode, this RFID scan ends it
                    if deposit_active:
                        lcd_string("Deposit session", LCD_LINE_1)
                        lcd_string("ended", LCD_LINE_2)
                        deposit_event.set()  # Signal deposit thread to end
                    else:
                        # Start deposit mode
                        lcd_string("Ready to deposit", LCD_LINE_1)
                        lcd_string("money", LCD_LINE_2)
                        user_info_queue.put(user_info)
                        deposit_event.clear()  # Make sure it's clear
                        rfid_event.set()  # Signal deposit thread to start
                
                time.sleep(5)
                GPIO.output(solenoid_pin, GPIO.LOW)
                print("Solenoid deactivated")
                
            else:
                # RFID not found, register it
                temp_code = register_new_rfid(rfid_id)
                if temp_code:
                    lcd_string(f"New tag: {rfid_id}", LCD_LINE_1)
                    lcd_string(f"Code: {temp_code}", LCD_LINE_2)
                    print(f"New RFID registered with temp code: {temp_code}")
                else:
                    lcd_string("Error registering", LCD_LINE_1)
                    lcd_string(f"tag: {rfid_id}", LCD_LINE_2)
                    
                time.sleep(3)
            
            # Wait a bit before next scan
            time.sleep(1)
            
        except Exception as e:
            print(f"Error in RFID thread: {e}")
            time.sleep(1)

def bill_detection_thread(account_id, user_id, stop_event, update_callback):
    """Thread for continuous bill detection."""
    bill_detector = BillDetector()
    if not bill_detector.load_model():
        print("Failed to load bill detector model. Bills will not be detected.")
        return

    bill_motor_active = False
    motor_end_time = 0
    
    while not stop_event.is_set():
        try:
            # Check if bill motor is active
            current_time = time.time()
            if bill_motor_active and current_time >= motor_end_time:
                GPIO.output(bill_motor_pin, GPIO.LOW)
                print("Bill motor stopped")
                bill_motor_active = False
            
            # Try to detect bills
            bill_value = bill_detector.detect_bill()
            
            if bill_value:
                # Bill detected
                print(f"Bill detected: €{bill_value}")
                
                # Activate bill motor for 3 seconds
                GPIO.output(bill_motor_pin, GPIO.HIGH)
                bill_motor_active = True
                motor_end_time = current_time + 3
                print("Bill motor activated for 3 seconds")
                
                # Record transaction
                denomination_id = bill_denomination_map.get(bill_value)
                if denomination_id:
                    insert_transaction(1, 1, account_id, denomination_id, f"Bill deposit: €{bill_value}")
                    update_account_balance(account_id, bill_value)
                    
                    # Log sensor data
                    raw_data = f"Bill detected: €{bill_value}"
                    sensor_data = json.dumps({"bill_value": bill_value})
                    insert_sensor_log(3, raw_data, sensor_data)
                
                # Send update to main thread
                update_callback("bill", bill_value)
            
            time.sleep(0.1)  # Small delay to prevent CPU overload
            
        except Exception as e:
            print(f"Error in bill detection thread: {e}")
            time.sleep(1)

def deposit_thread():
    """Thread for handling money deposits (bills and coins)."""
    print("Deposit thread started")
    global deposit_active
    
    while True:
        try:
            
            rfid_event.wait()
            
            
            user_info = user_info_queue.get()
            account_id = user_info["account_id"]
            user_id = user_info["user_id"]
            
            with deposit_lock:
                deposit_active = True
                
            print(f"Starting deposit session for account: {account_id}")
            lcd_string("Deposit mode ON", LCD_LINE_1)
            lcd_string("Place money", LCD_LINE_2)
            
            total_session_value = 0.0
            batch_coin_value = 0.0
            last_state = {pin: GPIO.input(pin) for pin in sensor_pins}
            
            last_trigger_time = {pin: 0 for pin in sensor_pins}
            debounce_time = 0.05  
            
            last_batch_time = time.time()
            last_display_update = time.time()
            display_message = ""
            
            deposit_event.clear()
            
            stop_bill_detection = threading.Event()
            
            def update_total(money_type, value):
                nonlocal total_session_value, display_message
                total_session_value += value
                if money_type == "bill":
                    display_message = f"Bill: €{value}"
                elif money_type == "coin":
                    display_message = f"Coin: €{value:.2f}"
            
            bill_thread = threading.Thread(
                target=bill_detection_thread, 
                args=(account_id, user_id, stop_bill_detection, update_total),
                daemon=True
            )
            bill_thread.start()
            
            display_queue = Queue()
            stop_display_update = threading.Event()
            
            def display_update_thread():
                last_update = time.time()
                while not stop_display_update.is_set():
                    try:
                        current_time = time.time()
                        if not display_queue.empty():
                            message, total = display_queue.get(block=False)
                            lcd_string(message, LCD_LINE_1)
                            lcd_string(f"Total: €{total:.2f}", LCD_LINE_2)
                            last_update = current_time
                        elif current_time - last_update >= 2:
                            lcd_string("Deposit mode ON", LCD_LINE_1)
                            lcd_string(f"Total: €{total_session_value:.2f}", LCD_LINE_2)
                        time.sleep(0.01)  
                    except Empty:
                        time.sleep(0.01)
                    except Exception as e:
                        print(f"Error in display thread: {e}")
            
            display_thread = threading.Thread(target=display_update_thread, daemon=True)
            display_thread.start()
            
            while not deposit_event.is_set():
                current_time = time.time()
                
                if display_message and current_time - last_display_update < 2:
                    display_queue.put((display_message, total_session_value))
                    last_display_update = current_time
                    display_message = ""
                
                if current_time - last_batch_time >= 3 and batch_coin_value > 0:
                    raw_data = f"Batch coin deposit: €{batch_coin_value:.2f}"
                    sensor_data = json.dumps({"batch_coin_value": batch_coin_value})
                    threading.Thread(
                        target=lambda: insert_sensor_log(1, raw_data, sensor_data),
                        daemon=True
                    ).start()
                    print(f"Logged batch coin deposit: €{batch_coin_value:.2f}")
                    batch_coin_value = 0.0
                    last_batch_time = current_time
                
                for i, pin in enumerate(sensor_pins):
                    current_state = GPIO.input(pin)
                    
                    if (last_state[pin] == GPIO.LOW and current_state == GPIO.HIGH and
                        current_time - last_trigger_time[pin] > debounce_time):
                        
                        coin_value = coin_values[i]
                        print(f"Coin detected: €{coin_value:.2f} (GPIO {pin})")
                        
                        total_session_value += coin_value
                        batch_coin_value += coin_value
                        
                        display_message = f"Coin: €{coin_value:.2f}"
                        last_display_update = current_time
                        
                        threading.Thread(
                            target=lambda: update_coin_transaction(account_id, coin_value),
                            daemon=True
                        ).start()
                        
                        last_trigger_time[pin] = current_time
                    
                    last_state[pin] = current_state
            
            stop_bill_detection.set()
            stop_display_update.set()
            bill_thread.join(timeout=1)
            display_thread.join(timeout=1)
            
            if batch_coin_value > 0:
                raw_data = f"Final batch coin deposit: €{batch_coin_value:.2f}"
                sensor_data = json.dumps({"batch_coin_value": batch_coin_value})
                insert_sensor_log(1, raw_data, sensor_data)
            
            print(f"Deposit session ended. Total deposited: €{total_session_value:.2f}")
            lcd_string("Session ended", LCD_LINE_1)
            lcd_string(f"Total: €{total_session_value:.2f}", LCD_LINE_2)
            
            with deposit_lock:
                deposit_active = False
                
            rfid_event.clear()
            time.sleep(3)
            
        except Exception as e:
            print(f"Error in deposit thread: {e}")
            with deposit_lock:
                deposit_active = False
            rfid_event.clear()
            time.sleep(1)

# ========================
# Main Function
# ========================
def main():
    try:
        print("Initializing banking system...")
        
        # Initialize hardware
        lcd_init()
        lcd_string("System starting", LCD_LINE_1)
        lcd_string("Please wait...", LCD_LINE_2)
        
        # Start threads
        rfid_thread_instance = threading.Thread(target=rfid_thread, daemon=True)
        deposit_thread_instance = threading.Thread(target=deposit_thread, daemon=True)
        
        rfid_thread_instance.start()
        deposit_thread_instance.start()
        
        # Wait for threads to finish (they won't unless interrupted)
        rfid_thread_instance.join()
        deposit_thread_instance.join()
        
    except KeyboardInterrupt:
        print("\nProgram terminated by user")
    except Exception as e:
        print(f"Unexpected error: {e}")
    finally:
        # Clean up resources
        GPIO.cleanup()
        print("GPIO resources released")

if __name__ == "__main__":
    main()