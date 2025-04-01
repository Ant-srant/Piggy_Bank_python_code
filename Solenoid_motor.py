import RPi.GPIO as GPIO
import time

# GPIO setup
GPIO.setmode(GPIO.BCM)

# Pins for solenoid and motor
solenoid_pin = 14  # GPIO pin for solenoid
motor_pin = 15      # GPIO pin for motor

# Set up the pins as output
GPIO.setup(solenoid_pin, GPIO.OUT)
GPIO.setup(motor_pin, GPIO.OUT)

def activate_motor_with_solenoid():
    # Turn on the motor
    GPIO.output(motor_pin, GPIO.HIGH)
    print("Motor is ON")

    try:
        while True:
            GPIO.output(solenoid_pin, GPIO.HIGH)  # Turn on solenoid
            print("Solenoid is ON")
            time.sleep(10)  # Wait for 10 seconds

            GPIO.output(solenoid_pin, GPIO.LOW)   # Turn off solenoid
            print("Solenoid is OFF")
            time.sleep(10)  # Wait for 10 seconds
    except KeyboardInterrupt:
        print("Stopping motor and solenoid...")

    # Turn off everything when exiting
    GPIO.output(solenoid_pin, GPIO.LOW)
    GPIO.output(motor_pin, GPIO.LOW)
    print("Motor is OFF")

try:
    activate_motor_with_solenoid()
except KeyboardInterrupt:
    print("Program stopped")
finally:
    GPIO.cleanup()
    print("GPIO cleaned up")
