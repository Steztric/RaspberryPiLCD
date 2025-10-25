#!/usr/bin/env python3
import time
try:
    from smbus2 import SMBus
except ImportError:
    raise RuntimeError('Required module not available. Install with: pip3 install smbus2')

# LCD1602 I2C Address
LCD_ADDR = 0x3F

# Commands
LCD_CLEARDISPLAY = 0x01
LCD_RETURNHOME = 0x02
LCD_ENTRYMODESET = 0x04
LCD_DISPLAYCONTROL = 0x08
LCD_FUNCTIONSET = 0x20

# Flags for display entry mode
LCD_ENTRYRIGHT = 0x00
LCD_ENTRYLEFT = 0x02

# Flags for display on/off control
LCD_DISPLAYON = 0x04
LCD_DISPLAYOFF = 0x00
LCD_CURSORON = 0x02
LCD_CURSOROFF = 0x00
LCD_BLINKON = 0x01
LCD_BLINKOFF = 0x00

# Flags for function set
LCD_8BITMODE = 0x10
LCD_4BITMODE = 0x00
LCD_2LINE = 0x08
LCD_1LINE = 0x00
LCD_5x10DOTS = 0x04
LCD_5x8DOTS = 0x00

# Flags for backlight control
LCD_BACKLIGHT = 0x08
LCD_NOBACKLIGHT = 0x00

En = 0b00000100  # Enable bit
Rw = 0b00000010  # Read/Write bit
Rs = 0b00000001  # Register select bit

class LCD:
    def __init__(self, addr=LCD_ADDR):
        self.addr = addr
        self.bus = SMBus(1)  # 1 = /dev/i2c-1 (Raspberry Pi port)
        self.write(0x03)
        self.write(0x03)
        self.write(0x03)
        self.write(0x02)
        
        # Initialize display control
        self.write(LCD_FUNCTIONSET | LCD_2LINE | LCD_5x8DOTS | LCD_4BITMODE)
        self.write(LCD_DISPLAYCONTROL | LCD_DISPLAYON)
        self.write(LCD_CLEARDISPLAY)
        self.write(LCD_ENTRYMODESET | LCD_ENTRYLEFT)
        time.sleep(0.2)

    def write_cmd(self, cmd):
        self.write(cmd, Rs)

    def write(self, bits, mode=0):
        # High bits
        self.bus.write_byte(self.addr, mode | (bits & 0xF0) | LCD_BACKLIGHT)
        time.sleep(0.0005)
        self.bus.write_byte(self.addr, (mode | (bits & 0xF0) | LCD_BACKLIGHT) | En)
        time.sleep(0.0005)
        self.bus.write_byte(self.addr, mode | (bits & 0xF0) | LCD_BACKLIGHT)
        time.sleep(0.0005)
        
        # Low bits
        self.bus.write_byte(self.addr, mode | ((bits << 4) & 0xF0) | LCD_BACKLIGHT)
        time.sleep(0.0005)
        self.bus.write_byte(self.addr, (mode | ((bits << 4) & 0xF0) | LCD_BACKLIGHT) | En)
        time.sleep(0.0005)
        self.bus.write_byte(self.addr, mode | ((bits << 4) & 0xF0) | LCD_BACKLIGHT)
        time.sleep(0.0005)

    def display_string(self, string, line):
        if line == 1:
            self.write(0x80)
        if line == 2:
            self.write(0xC0)
        for char in string:
            self.write_cmd(ord(char))

    def clear(self):
        """Clear the display."""
        self.write(LCD_CLEARDISPLAY)
        time.sleep(0.002)  # Takes a bit of time to clear

    def _scroll_prepare(self, text: str, line: int) -> str:
        """Prepare text for scrolling by padding it with spaces"""
        if len(text) <= 16:
            return text
        # Add spaces at the end for smooth scrolling
        return text + "    " + text[:16]

    def display_scroll_position(self, text: str, line: int, position: int):
        """Display text at a specific scroll position"""
        if len(text) <= 16:
            self.display_string(text, line)
            return

        # Prepare scrolling text
        scroll_text = self._scroll_prepare(text, line)
        # Calculate the portion to display
        display_text = scroll_text[position:position + 16]
        
        # Set cursor position and display
        if line == 1:
            self.write(0x80)
        if line == 2:
            self.write(0xC0)
        
        for char in display_text:
            self.write_cmd(ord(char))

    def get_scroll_length(self, text: str) -> int:
        """Get the total length for scrolling a text"""
        if len(text) <= 16:
            return 0
        return len(text) + 4  # Add 4 for the padding spaces
