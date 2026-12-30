#!/usr/bin/env python3
"""
RaspyJack WiFi LCD Interface
===========================
LCD-based WiFi management interface for RaspyJack

Features:
- Network scanning and selection
- Profile management (add/edit/delete)
- Connection status display
- Interface selection for tools

Button Layout:
- UP/DOWN: Navigate menus
- LEFT/RIGHT: Change values
- CENTER: Select/Confirm
- KEY1: Quick connect/disconnect
- KEY2: Refresh/Scan
- KEY3: Back/Exit
"""

import sys
import time
import threading
sys.path.append('/root/Raspyjack/')

try:
    import LCD_480x320, LCD_Config
    from PIL import Image, ImageDraw, ImageFont
    import RPi.GPIO as GPIO
    from wifi_manager import WiFiManager
    import rj_input
    LCD_AVAILABLE = True
except Exception as e:
    print(f"LCD not available: {e}")
    LCD_AVAILABLE = False

# Layout for 480x320. The touch button bar covers everything below y=270.
TOP = 34            # first row
ROW = 28            # row height
ROWS = 6            # rows that fit
HINT_Y = 212
STATUS_Y = 240
KEY_W, KEY_H = 38, 22       # keyboard cells

TOUCH_BUTTONS = {
    "KEY_UP_PIN": "UP", "KEY_DOWN_PIN": "DOWN", "KEY_LEFT_PIN": "LEFT",
    "KEY_RIGHT_PIN": "RIGHT", "KEY_PRESS_PIN": "CENTER",
    "KEY1_PIN": "KEY1", "KEY2_PIN": "KEY2", "KEY3_PIN": "KEY3",
}


class WiFiLCDInterface:
    def __init__(self):
        if not LCD_AVAILABLE:
            raise Exception("LCD hardware not available")
        
        self.wifi_manager = WiFiManager()
        
        # LCD setup
        self.LCD = LCD_480x320.LCD()
        self.LCD.LCD_Init(LCD_480x320.SCAN_DIR_DFT)
        self.canvas = Image.new("RGB", (480, 320), "black")
        self.draw = ImageDraw.Draw(self.canvas)
        self.font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
        
        # GPIO setup
        GPIO.setmode(GPIO.BCM)
        self.setup_buttons()
        
        # Menu state
        self.current_menu = "main"
        self.menu_index = 0
        self.in_submenu = False
        self.running = True
        
        # Keyboard state
        self.kb_layout = [
            "abcdefghijkl",
            "mnopqrstuvwx",
            "yzABCDEFGHIJ",
            "KLMNOPQRSTUV",
            "WXYZ01234567",
            "89!@#$%^&*()",
            "_+-=[]{}|;':",
            "\",./<>?     "
        ]
        self.kb_text = ""
        self.kb_cursor_x = 0
        self.kb_cursor_y = 0
        self.kb_target_ssid = ""
        
        # Data
        self.scanned_networks = []
        self.saved_profiles = []
        self.show_message("Scanning for networks...", duration=0)
        self.refresh_data()
    
    def setup_buttons(self):
        """Setup GPIO buttons."""
        self.buttons = {
            'UP': 6,
            'DOWN': 19, 
            'LEFT': 5,
            'RIGHT': 26,
            'CENTER': 13,
            'KEY1': 21,
            'KEY2': 20,
            'KEY3': 16
        }
        
        for pin in self.buttons.values():
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    
    def refresh_data(self):
        """Refresh networks and profiles."""
        self.wifi_manager.log("Refreshing WiFi data...")
        self.scanned_networks = self.wifi_manager.scan_networks()
        self.saved_profiles = self.wifi_manager.load_profiles()
    
    def draw_header(self, title):
        """Draw menu header."""
        self.canvas.paste(Image.new("RGB", (480, 320), "black"))
        self.draw.text((4, 0), title[:40], fill="yellow", font=self.font)
        self.draw.line([(0, 26), (480, 26)], fill="blue", width=1)
    
    def draw_status_bar(self):
        """Draw connection status above the button bar."""
        status = self.wifi_manager.get_connection_status()
        if status["status"] == "connected":
            text, color = f"Connected: {status['ssid'][:30]}", "green"
        else:
            text, color = "Disconnected", "red"
        self.draw.text((4, STATUS_Y), text, fill=color, font=self.font)

    def draw_hint(self, text):
        self.draw.text((4, HINT_Y), text, fill="cyan", font=self.font)

    def draw_rows(self, rows, selected, top=TOP, count=ROWS):
        """Draw a list, scrolled so that the selected row is visible."""
        start = max(0, min(selected - count // 2, len(rows) - count))
        for line, row in enumerate(rows[start:start + count]):
            y = top + line * ROW
            if start + line == selected:
                self.draw.rectangle([(0, y - 2), (480, y + ROW - 5)], fill="blue")
            self.draw.text((8, y), row, fill="white", font=self.font)

    def draw_main_menu(self):
        """Draw main WiFi menu."""
        self.draw_header("WiFi Manager")
        self.draw_rows(["Scan Networks", "Saved Profiles", "Quick Connect",
                        "Interface Config", "Status & Info", "Exit"], self.menu_index)
        self.draw_hint("OK: Select")
        self.draw_status_bar()

    def draw_network_scan(self):
        """Draw scanned networks list."""
        self.draw_header("Available Networks")
        if self.scanned_networks:
            self.draw_rows([f"{(n.get('ssid') or 'Unknown')[:30]}"
                            f"{'' if n.get('encrypted', False) else '  (open)'}"
                            for n in self.scanned_networks], self.menu_index)
        else:
            self.draw.text((8, TOP), "No networks found", fill="red", font=self.font)
        self.draw_hint("OK: Connect   K2: Scan again   K3: Back")
        self.draw_status_bar()

    def draw_saved_profiles(self):
        """Draw saved WiFi profiles."""
        self.draw_header("Saved Profiles")
        if self.saved_profiles:
            self.draw_rows([f"{(p.get('ssid') or 'Unknown')[:30]}  ({p.get('priority', 1)})"
                            for p in self.saved_profiles], self.menu_index)
        else:
            self.draw.text((8, TOP), "No saved profiles", fill="red", font=self.font)
        self.draw_hint("OK: Connect   K2: Delete   K3: Back")
        self.draw_status_bar()

    def draw_interface_config(self):
        """Draw interface configuration."""
        self.draw_header("Interface Config")
        interfaces = ["eth0"] + self.wifi_manager.wifi_interfaces
        current = self.wifi_manager.get_interface_for_tool()
        self.draw.text((8, TOP), "Default interface:", fill="yellow", font=self.font)
        self.draw_rows([f"{'>' if name == current else '  '} {name}" for name in interfaces],
                       self.menu_index, top=TOP + ROW, count=ROWS - 1)
        self.draw_hint("OK: Select   K3: Back")
        self.draw_status_bar()

    def draw_status_info(self):
        """Draw detailed status information."""
        self.draw_header("Status & Info")
        status = self.wifi_manager.get_connection_status()
        if status["status"] == "connected":
            lines = [(f"WiFi: {status['ssid']}", "green"), (f"IP: {status['ip']}", "green"),
                     (f"Interface: {status['interface']}", "green")]
        else:
            lines = [("WiFi: Disconnected", "red")]
        adapters = self.wifi_manager.wifi_interfaces
        lines += [(f"WiFi adapters: {len(adapters)}", "white"),
                  ("  ".join(adapters), "cyan")]
        for number, (text, color) in enumerate(lines):
            self.draw.text((8, TOP + number * ROW), text[:44], fill=color, font=self.font)
        self.draw_hint("K3: Back")

    def draw_keyboard(self):
        """Draw the on-screen keyboard for password entry."""
        self.draw_header(f"Password for {self.kb_target_ssid[:24]}")
        text = self.kb_text if len(self.kb_text) <= 32 else "..." + self.kb_text[-29:]
        self.draw.text((8, 30), f"> {text}_", fill="green", font=self.font)
        for r, row in enumerate(self.kb_layout):
            for c, char in enumerate(row):
                x, y = 12 + c * KEY_W, 58 + r * KEY_H
                if (r, c) == (self.kb_cursor_y, self.kb_cursor_x):
                    self.draw.rectangle([(x, y), (x + KEY_W - 4, y + KEY_H - 1)], fill="blue")
                self.draw.text((x + 11, y), "SP" if char == " " else char,
                               fill="white", font=self.font)
        self.draw.text((4, STATUS_Y), "OK: Type   K1: Delete   K2: Connect   K3: Back",
                       fill="cyan", font=self.font)

    def handle_main_menu(self, button):
        """Handle main menu button presses."""
        if button == "UP":
            self.menu_index = (self.menu_index - 1) % 6
        elif button == "DOWN":
            self.menu_index = (self.menu_index + 1) % 6
        elif button == "CENTER":
            if self.menu_index == 0:  # Scan Networks
                self.current_menu = "scan"
                self.menu_index = 0
                self.refresh_data()
            elif self.menu_index == 1:  # Saved Profiles
                self.current_menu = "profiles"
                self.menu_index = 0
            elif self.menu_index == 2:  # Quick Connect
                self.quick_connect()
            elif self.menu_index == 3:  # Interface Config
                self.current_menu = "interface"
                self.menu_index = 0
            elif self.menu_index == 4:  # Status
                self.current_menu = "status"
            elif self.menu_index == 5:  # Exit
                self.running = False
    
    def handle_scan_menu(self, button):
        """Handle network scan menu."""
        if button == "UP" and self.scanned_networks:
            self.menu_index = (self.menu_index - 1) % len(self.scanned_networks)
        elif button == "DOWN" and self.scanned_networks:
            self.menu_index = (self.menu_index + 1) % len(self.scanned_networks)
        elif button == "CENTER" and self.scanned_networks:
            self.connect_to_scanned_network()
        elif button == "KEY2":
            self.refresh_data()
        elif button == "KEY3":
            self.current_menu = "main"
            self.menu_index = 0
    
    def handle_profiles_menu(self, button):
        """Handle saved profiles menu."""
        if not self.saved_profiles:
            if button == "KEY3":
                self.current_menu = "main"
                self.menu_index = 0
            return
            
        if button == "UP":
            self.menu_index = (self.menu_index - 1) % len(self.saved_profiles)
        elif button == "DOWN":
            self.menu_index = (self.menu_index + 1) % len(self.saved_profiles)
        elif button == "CENTER":
            self.connect_to_saved_profile()
        elif button == "KEY2":
            self.delete_profile()
        elif button == "KEY3":
            self.current_menu = "main"
            self.menu_index = 0
    
    def handle_interface_menu(self, button):
        """Handle interface configuration menu."""
        interfaces = ["eth0"] + self.wifi_manager.wifi_interfaces
        
        if button == "UP":
            self.menu_index = (self.menu_index - 1) % len(interfaces)
        elif button == "DOWN":
            self.menu_index = (self.menu_index + 1) % len(interfaces)
        elif button == "CENTER":
            selected_interface = interfaces[self.menu_index]
            # Here you would save the interface preference
            self.show_message(f"Selected: {selected_interface}")
        elif button == "KEY3":
            self.current_menu = "main"
            self.menu_index = 0
            
    def handle_keyboard_menu(self, button):
        """Handle keyboard input."""
        if button == "UP":
            self.kb_cursor_y = (self.kb_cursor_y - 1) % len(self.kb_layout)
        elif button == "DOWN":
            self.kb_cursor_y = (self.kb_cursor_y + 1) % len(self.kb_layout)
        elif button == "LEFT":
            self.kb_cursor_x = (self.kb_cursor_x - 1) % len(self.kb_layout[0])
        elif button == "RIGHT":
            self.kb_cursor_x = (self.kb_cursor_x + 1) % len(self.kb_layout[0])
        elif button == "CENTER":
            char = self.kb_layout[self.kb_cursor_y][self.kb_cursor_x]
            if char == ' ':
                self.kb_text += ' '
            else:
                self.kb_text += char
        elif button == "KEY1":  # Backspace
            if len(self.kb_text) > 0:
                self.kb_text = self.kb_text[:-1]
        elif button == "KEY2":  # Submit
            self.show_message(f"Connecting...")
            success = self.wifi_manager.connect_to_network(self.kb_target_ssid, self.kb_text)
            if success:
                self.show_message("Connected!")
                self.wifi_manager.save_profile(self.kb_target_ssid, self.kb_text, "auto", 1, True)
                self.current_menu = "main"
                self.menu_index = 0
            else:
                self.show_message("Connection failed")
        elif button == "KEY3":  # Cancel
            self.current_menu = "scan"
    
    def quick_connect(self):
        """Quick connect to best available network."""
        self.show_message("Connecting...")
        success = self.wifi_manager.auto_connect()
        if success:
            self.show_message("Connected!")
        else:
            self.show_message("Connection failed")
    
    def connect_to_scanned_network(self):
        """Connect to selected scanned network."""
        if self.menu_index < len(self.scanned_networks):
            network = self.scanned_networks[self.menu_index]
            ssid = network.get('ssid')
            
            if network.get('encrypted', False):
                # Switch to keyboard mode for password input
                self.kb_target_ssid = ssid
                self.kb_text = ""
                self.kb_cursor_x = 0
                self.kb_cursor_y = 0
                self.current_menu = "keyboard"
                return
            
            self.show_message(f"Connecting to {ssid}...")
            success = self.wifi_manager.connect_to_network(ssid)
            
            if success:
                self.show_message("Connected!")
                # Auto-save successful connections
                self.wifi_manager.save_profile(ssid, "", "auto", 1, True)
            else:
                self.show_message("Connection failed")
    
    def connect_to_saved_profile(self):
        """Connect to selected saved profile."""
        if self.menu_index < len(self.saved_profiles):
            profile = self.saved_profiles[self.menu_index]
            ssid = profile.get('ssid')
            
            self.show_message(f"Connecting to {ssid}...")
            success = self.wifi_manager.connect_to_profile(profile)
            
            if success:
                self.show_message("Connected!")
            else:
                self.show_message("Connection failed")
    
    def delete_profile(self):
        """Delete selected profile."""
        if self.menu_index < len(self.saved_profiles):
            profile = self.saved_profiles[self.menu_index]
            ssid = profile.get('ssid')
            
            success = self.wifi_manager.delete_profile(ssid)
            if success:
                self.show_message(f"Deleted {ssid}")
                self.saved_profiles = self.wifi_manager.load_profiles()
                if self.menu_index >= len(self.saved_profiles):
                    self.menu_index = max(0, len(self.saved_profiles) - 1)
            else:
                self.show_message("Delete failed")
    
    def show_message(self, message, duration=2):
        """Show a temporary message."""
        self.canvas.paste(Image.new("RGB", (480, 320), "black"))
        self.draw.text((4, 130), message[:44], fill="yellow", font=self.font)
        self.LCD.LCD_ShowImage(self.canvas, 0, 0)
        time.sleep(duration)
    
    def check_buttons(self):
        """Check touch and WebUI first, then physical buttons."""
        touched = TOUCH_BUTTONS.get(rj_input.get_virtual_button())
        if touched:
            return touched

        if not hasattr(self, '_last_pressed'):
            self._last_pressed = {}
            self._button_states = {name: 1 for name in self.buttons.keys()}
            
        current_time = time.time()
        for name, pin in self.buttons.items():
            current_state = GPIO.input(pin)
            
            # Detect falling edge (1 -> 0)
            if self._button_states[name] == 1 and current_state == 0:
                # Basic debounce (ignore if pressed in last 150ms)
                if current_time - self._last_pressed.get(name, 0) > 0.15:
                    self._last_pressed[name] = current_time
                    self._button_states[name] = current_state
                    return name
            
            self._button_states[name] = current_state
            
        return None
    
    def update_display(self):
        """Update the LCD display based on current menu."""
        if self.current_menu == "main":
            self.draw_main_menu()
        elif self.current_menu == "scan":
            self.draw_network_scan()
        elif self.current_menu == "profiles":
            self.draw_saved_profiles()
        elif self.current_menu == "interface":
            self.draw_interface_config()
        elif self.current_menu == "status":
            self.draw_status_info()
        elif self.current_menu == "keyboard":
            self.draw_keyboard()
        
        self.LCD.LCD_ShowImage(self.canvas, 0, 0)
    
    def run(self):
        """Main interface loop."""
        self.wifi_manager.log("Starting WiFi LCD interface")
        
        # Force initial display update
        self.update_display()
        last_update = time.time()
        
        try:
            while self.running:
                # Update display periodically if no buttons pressed (e.g. for status changes)
                # But don't do it every single tight loop iteration
                if time.time() - last_update > 2.0:
                    self.update_display()
                    last_update = time.time()
                
                button = self.check_buttons()
                if button:
                    if self.current_menu == "main":
                        self.handle_main_menu(button)
                    elif self.current_menu == "scan":
                        self.handle_scan_menu(button)
                    elif self.current_menu == "profiles":
                        self.handle_profiles_menu(button)
                    elif self.current_menu == "interface":
                        self.handle_interface_menu(button)
                    elif self.current_menu == "keyboard":
                        self.handle_keyboard_menu(button)
                    elif self.current_menu == "status":
                        if button == "KEY3":
                            self.current_menu = "main"
                            self.menu_index = 0
                            
                    # Update display immediately after a button press
                    self.update_display()
                    last_update = time.time()
                
                # Tiny sleep to prevent 100% CPU usage, but fast enough for snappy input
                time.sleep(0.01)
                
        except KeyboardInterrupt:
            pass
        finally:
            self.wifi_manager.log("WiFi LCD interface stopped")
            GPIO.cleanup()

def main():
    """Run the WiFi LCD interface."""
    try:
        interface = WiFiLCDInterface()
        interface.run()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main() 