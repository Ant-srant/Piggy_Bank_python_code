# working_code_for_final_project

these folders contain the final code for the project, in this README ill discribe all the code in this file. 

## INTERFACE MAIN:

this code was written by out team mate Viacheslav Amelin, who is a masters student that needed to take project as a prerequisit for his masters program. Viacheslav is a very good coder. In this file you cna find all the code for the app that was used in the project. It counted the balance of the piggy bank and displayed it. It also registered into a SQL database which saved which sensor was tripped and when. 

## ALL THE CODE BELOW WAS WRITTEN BY ME:  

# FINAL_COMPLETE_CODE:

This script implements a full deposit terminal system on a Raspberry Pi, integrating RFID identification, coin sensors, bill recognition using a camera and TensorFlow model, database-backed account transactions, and user feedback through a 16x2 I2C LCD display. Multiple threads are used to keep the system responsive and concurrent.

Key components and behavior:

1. **RFID Authentication and Session Control**
   An MFRC522 RFID reader is used to identify users. The system checks the scanned RFID against a database.

   * If the RFID is linked to an account, a deposit session begins (or ends if one is already active).
   * If the RFID is new, it is registered with a generated temporary code.
     A solenoid is activated to grant physical access when a session starts.

2. **LCD User Interface**
   The LCD displays system prompts, session status, detected deposits, and final totals.
   A dedicated display-update thread ensures the screen reflects current activity without blocking detection.

3. **Coin Detection and Processing**
   Multiple GPIO inputs monitor coin sensors, each corresponding to a different coin denomination.
   Debounce logic prevents duplicate readings.
   Coins update the user's account balance and are logged in the database.
   Periodic batching logs summary coin activity to a sensor log table.

4. **Bill Recognition using Computer Vision**
   A TensorFlow model running on live webcam frames detects bill denominations.
   Detected bills trigger a motor mechanism (e.g., bill intake) and generate account transactions and logging entries.

5. **Database Interaction**
   The system reads and updates SQL tables for:

   * User account identification via RFID
   * Recording transactions (bills and coins)
   * Updating balances
   * Logging sensor data

6. **Multithreading Structure**

   * *RFID Thread*: Manages authentication and session state transitions.
   * *Deposit Thread*: Active during deposit sessions; coordinates coin and bill processing.
   * *Bill Detection Thread*: Runs continuously during a deposit session, performing classification.
   * *Display Thread*: Handles LCD updates smoothly.

Synchronization is handled via events, locks, and message queues to avoid conflicts between subsystems.

The system runs continuously until interrupted, and GPIO resources are cleaned up during shutdown.

# EVERYTHING_TOGETHER:

This script integrates three subsystems on a Raspberry Pi and runs them concurrently using threads:

1. **RFID + Database + LCD + Solenoid/Motor**:
   An MFRC522 RFID reader waits for a tag scan. When a tag is read, the script checks a MySQL database to see if the tag exists in a temporary binding table. If not, it creates a new entry with a generated temporary code. The result is shown on a 16x2 I2C LCD display. After each scan, a solenoid and motor are briefly activated to allow a mechanical action.

2. **Coin Detection**:
   Multiple GPIO inputs detect coin insertions, each assigned a predefined monetary value. The system debounces the signals to avoid double-counting and periodically prints the accumulated total value.

Both the RFID processing and coin detection run in parallel threads while the main thread remains idle. On shutdown, the script cleans up all GPIO resources.

# COIN_SENSOR:

In this code we can see the logic behind the coin sensor.
This script reads multiple coin sensor inputs on a Raspberry Pi and assigns each detected signal a specific coin value. When a sensor goes from LOW to HIGH, it adds that coin's value to a running total and prints periodic updates that simulate sending the total to a database, with basic debouncing to avoid double-counting.

# RFID_CODE:

This script uses an MFRC522 RFID reader on a Raspberry Pi to continuously detect RFID tags. When a tag is scanned, the RFID value is checked against a temporary database table: if it already exists, the program reports the existing record; if not, it generates a random temporary code and inserts a new entry. It connects to a MySQL database for these lookups and inserts, and prints feedback for each scan, while handling errors and cleaning up GPIO on exit.

# SOLENOID_MOTOR:

This script controls a motor and a solenoid through Raspberry Pi GPIO pins. It switches the motor on continuously, while repeatedly turning the solenoid on for 10 seconds and off for 10 seconds in a loop. When the program is interrupted, it safely turns off both components and performs GPIO cleanup. This code is used to check if the solenoid and motor are working well on the PCB, and to check if no connections are severed by burnt mosfets and other components.

# LCD_SCREEN:

This script drives a 16x2 character LCD over I2C using the smbus2 library on a Raspberry Pi. It initializes the display in 4-bit mode, provides helper functions to send commands and characters, and repeatedly writes two lines of text to the LCD. The `lcd_string` function formats and sends text to a specific display line, while `lcd_byte` and `lcd_toggle_enable` handle the low-level I2C signaling required to update the screen.

## end.
