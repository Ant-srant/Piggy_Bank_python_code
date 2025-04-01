import smbus2
import time

#connected to pin GPIO 2 (pin 3) SDA
#connected to pin GPIO 3 (pin 5) SCL

# Define some device parameters
I2C_ADDR = 0x27  # I2C address of the LCD (change if needed)
LCD_WIDTH = 16   # Maximum characters per line

# LCD commands
LCD_CHR = 1  # Mode - Sending data
LCD_CMD = 0  # Mode - Sending command

LCD_LINE_1 = 0x80  # LCD RAM address for the 1st line
LCD_LINE_2 = 0xC0  # LCD RAM address for the 2nd line

# Backlight control
LCD_BACKLIGHT = 0x08  # On
ENABLE = 0b00000100   # Enable bit

# Initialize I2C bus
bus = smbus2.SMBus(1)

def lcd_init():
    """Initialize LCD display."""
    lcd_byte(0x33, LCD_CMD)  # Initialize
    lcd_byte(0x32, LCD_CMD)  # Set to 4-bit mode
    lcd_byte(0x06, LCD_CMD)  # Cursor move direction
    lcd_byte(0x0C, LCD_CMD)  # Turn cursor off
    lcd_byte(0x28, LCD_CMD)  # 2 line display
    lcd_byte(0x01, LCD_CMD)  # Clear display
    time.sleep(0.005)  # Delay to allow commands to process

def lcd_byte(bits, mode):
    """Send byte to data pins."""
    bits_high = mode | (bits & 0xF0) | LCD_BACKLIGHT
    bits_low = mode | ((bits << 4) & 0xF0) | LCD_BACKLIGHT
    
    bus.write_byte(I2C_ADDR, bits_high)
    lcd_toggle_enable(bits_high)
    
    bus.write_byte(I2C_ADDR, bits_low)
    lcd_toggle_enable(bits_low)

def lcd_toggle_enable(bits):
    """Toggle enable pin on LCD."""
    time.sleep(0.0005)
    bus.write_byte(I2C_ADDR, (bits | ENABLE))
    time.sleep(0.0005)
    bus.write_byte(I2C_ADDR, (bits & ~ENABLE))
    time.sleep(0.0005)

def lcd_string(message, line):
    """Send string to LCD display."""
    message = message.ljust(LCD_WIDTH, ' ')
    lcd_byte(line, LCD_CMD)
    for char in message:
        lcd_byte(ord(char), LCD_CHR)

if __name__ == "__main__":
    lcd_init()
    while True:
        lcd_string("Hello, Antoni!", LCD_LINE_1)
        lcd_string("it works", LCD_LINE_2)
        time.sleep(2)
        
        lcd_string("today is 28.03", LCD_LINE_1)
        lcd_string("sprint acheved", LCD_LINE_2)
        time.sleep(2)
