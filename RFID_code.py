import mysql.connector
import RPi.GPIO as GPIO
from mfrc522 import SimpleMFRC522
import time
import random
import string

# Database configuration
DB_HOST = "shell.studev.groept.be"
DB_USER = "a24ib2team107"
DB_PASSWORD = "secret"
DB_NAME = "a24ib2team107"

reader = SimpleMFRC522()

def generate_temp_code(length=6):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def check_and_insert_rfid(rfid_value):
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        cursor = conn.cursor(dictionary=True)
        # Check if RFID already exists in the temporary table
        sql_check = "SELECT binding_id FROM rfid_bindings_temp WHERE rfid = %s"
        cursor.execute(sql_check, (rfid_value,))
        result = cursor.fetchone()
        if result:
            print(f"RFID {rfid_value} already registered (binding_id: {result['binding_id']}).")
        else:
            temp_code = generate_temp_code()
            sql_insert = "INSERT INTO rfid_bindings_temp (rfid, temp_code) VALUES (%s, %s)"
            cursor.execute(sql_insert, (rfid_value, temp_code))
            conn.commit()
            print(f"New RFID {rfid_value} inserted with temporary code: {temp_code}")
        cursor.close()
        conn.close()
    except mysql.connector.Error as err:
        print(f"Database error: {err}")

try:
    while True:
        print("System ready. Place a tag to read...")
        rfid_id, _ = reader.read()
        print(f"RFID ID: {rfid_id}")
        check_and_insert_rfid(rfid_id)
        print("Waiting for the next read...")
        time.sleep(1)
except KeyboardInterrupt:
    print("\nProgram terminated.")
finally:
    GPIO.cleanup()
    