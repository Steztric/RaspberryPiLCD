#!/usr/bin/env python3
import time
from lcd1602 import LCD

def main():
    # Initialize display
    lcd = LCD()
    
    # Display "Hello, World!" on first line
    lcd.display_string("Hello, Nerds!", 1)
    lcd.display_string("Who ordered pi?", 2)
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        # Clear display on exit
        lcd.clear()

if __name__ == "__main__":
    main()