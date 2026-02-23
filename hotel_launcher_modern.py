
import customtkinter as ctk
import subprocess
import threading
import sys
import os
import time
import socket
import webbrowser
import psutil
from PIL import Image, ImageDraw
import pystray
from pystray import MenuItem as item

# --- Modern Configuration ---
ctk.set_appearance_mode("Dark")  # Dark mode is generally perceived as more modern
ctk.set_default_color_theme("dark-blue")

# Modern Color Palette
COLORS = {
    "bg": "#1a1a1a",            # Main Window Background
    "card_bg": "#2b2b2b",       # Card Background
    "text_primary": "#ffffff",  # Main Text
    "text_secondary": "#cccccc",# Sub-text
    "accent_green": "#2CC985",  # Success/Start
    "accent_red": "#FF4D4D",    # Error/Stop
    "accent_blue": "#3B8ED0",   # Info/Action
    "border": "#404040"         # Borders
}

PUBLIC_PORT = 8000
INTERNAL_PORT = 8000

class ModernHotelLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Setup
        self.title("Hotel Management System Pro")
        self.geometry("800x600")
        self.configure(fg_color=COLORS["bg"])
        self.protocol("WM_DELETE_WINDOW", self.minimize_to_tray)
        
        # Paths & Environment Setup
        if getattr(sys, 'frozen', False):
            self.base_dir = os.path.dirname(sys.executable)
        else:
            self.base_dir = os.path.dirname(os.path.abspath(__file__))

        self.venv_python = os.path.join(self.base_dir, ".venv", "Scripts", "python.exe")
        if not os.path.exists(self.venv_python):
            self.venv_python = sys.executable

        self.mysql_bin = r"C:\xampp\mysql\bin\mysqld.exe"
        
        # State
        self.server_process = None
        self.mysql_process = None
        self.tray_icon = None

        # Build UI
        self.create_modern_ui()
        
        # Start Checks
        self.update_status_loop()

    def create_modern_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1) # Log expands

        # 1. Header Section
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, padx=30, pady=(30, 20), sticky="ew")
        
        title = ctk.CTkLabel(
            self.header_frame, 
            text="HOTEL MANAGEMENT PRO", 
            font=("Roboto Medium", 24),
            text_color=COLORS["text_primary"]
        )
        title.pack(anchor="w")
        
        subtitle = ctk.CTkLabel(
            self.header_frame, 
            text="Server Control Dashboard v3.0", 
            font=("Roboto", 13),
            text_color=COLORS["text_secondary"]
        )
        subtitle.pack(anchor="w")

        # 2. Status Cards (Grid of 2)
        self.status_container = ctk.CTkFrame(self, fg_color="transparent")
        self.status_container.grid(row=1, column=0, padx=30, pady=0, sticky="ew")
        self.status_container.columnconfigure((0, 1), weight=1, uniform="group1")

        # MySQL Card
        self.card_mysql = self.create_status_card(
            self.status_container, column=0, 
            title="MySQL Database", 
            icon="🗄️"
        )

        # Django Card
        self.card_django = self.create_status_card(
            self.status_container, column=1, 
            title="Web Server", 
            icon="🚀"
        )

        # 3. Log Console
        self.log_frame = ctk.CTkFrame(self, fg_color=COLORS["card_bg"], corner_radius=10, border_width=1, border_color=COLORS["border"])
        self.log_frame.grid(row=2, column=0, padx=30, pady=20, sticky="nsew")
        self.log_frame.rowconfigure(0, weight=1)
        self.log_frame.columnconfigure(0, weight=1)
        
        self.log_box = ctk.CTkTextbox(
            self.log_frame, 
            font=("Consolas", 12),
            fg_color="transparent",
            text_color="#e0e0e0",
            state="disabled"
        )
        self.log_box.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.log("--- System Initialized ---")

        # 4. Action Buttons (Footer)
        self.footer_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.footer_frame.grid(row=3, column=0, padx=30, pady=(0, 30), sticky="ew")
        self.footer_frame.columnconfigure((0, 1, 2), weight=1)

        self.btn_start = ctk.CTkButton(
            self.footer_frame, 
            text="▶ START SYSTEM",
            font=("Roboto", 14, "bold"),
            fg_color=COLORS["accent_green"],
            hover_color="#26a670",
            corner_radius=8,
            height=45,
            command=self.start_system
        )
        self.btn_start.grid(row=0, column=0, padx=(0, 10), sticky="ew")

        self.btn_stop = ctk.CTkButton(
            self.footer_frame, 
            text="■ STOP SYSTEM",
            font=("Roboto", 14, "bold"),
            fg_color=COLORS["accent_red"],
            hover_color="#d63f3f",
            corner_radius=8,
            height=45,
            state="disabled",
            command=self.stop_all
        )
        self.btn_stop.grid(row=0, column=1, padx=10, sticky="ew")

        self.btn_browser = ctk.CTkButton(
            self.footer_frame, 
            text="🌐 OPEN BROWSER", # Globe icon
            font=("Roboto", 14, "bold"),
            fg_color=COLORS["accent_blue"],
            hover_color="#3074a8",
            corner_radius=8,
            height=45,
            command=self.open_browser
        )
        self.btn_browser.grid(row=0, column=2, padx=(10, 0), sticky="ew")

    def create_status_card(self, parent, column, title, icon):
        card = ctk.CTkFrame(parent, fg_color=COLORS["card_bg"], corner_radius=10, border_width=1, border_color=COLORS["border"])
        card.grid(row=0, column=column, padx=10, pady=10, sticky="nsew")
        
        # Icon & Title
        ctk.CTkLabel(card, text=f"{icon}  {title}", font=("Roboto", 14, "bold"), text_color=COLORS["text_secondary"]).pack(pady=(15, 5))
        
        # Status Text (Will be updated)
        lbl_status = ctk.CTkLabel(card, text="CHECKING...", font=("Roboto Medium", 16), text_color="gray")
        lbl_status.pack(pady=(0, 15))
        
        return lbl_status

    # --- Logic ---
    def log(self, message):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"[{time.strftime('%H:%M:%S')}] {message}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def check_port(self, port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            return s.connect_ex(('127.0.0.1', port)) == 0

    def update_status_loop(self):
        mysql_online = self.check_port(3306)
        django_online = self.check_port(INTERNAL_PORT)

        # Update UI: MySQL
        if mysql_online:
            self.card_mysql.configure(text="● ONLINE", text_color=COLORS["accent_green"])
        else:
            self.card_mysql.configure(text="● OFFLINE", text_color=COLORS["accent_red"])

        # Update UI: Django
        if django_online:
            self.card_django.configure(text="● RUNNING", text_color=COLORS["accent_green"])
        else:
            self.card_django.configure(text="● STOPPED", text_color=COLORS["accent_red"])

        # Update Buttons
        if django_online and mysql_online:
            self.btn_start.configure(state="disabled", fg_color="#1e3a2e") # Dimmed green
            self.btn_stop.configure(state="normal", fg_color=COLORS["accent_red"])
        elif not django_online and not mysql_online:
            self.btn_start.configure(state="normal", fg_color=COLORS["accent_green"])
            self.btn_stop.configure(state="disabled", fg_color="#3a1e1e") # Dimmed red
        else:
            # Partial state
            self.btn_start.configure(state="normal")
            self.btn_stop.configure(state="normal")

        self.after(2000, self.update_status_loop)

    def _stream_process_output(self, proc, label):
        try:
            for line in iter(proc.stdout.readline, ''):
                if not line:
                    break
                self.log(f"{label}: {line.rstrip()}")
        except Exception as e:
            self.log(f"{label} output error: {e}")
        finally:
            try:
                if proc.stdout:
                    proc.stdout.close()
            except Exception:
                pass

    def _watch_process_exit(self, proc, label):
        try:
            exit_code = proc.wait()
            self.log(f"{label} exited with code {exit_code}")
        except Exception as e:
            self.log(f"{label} exit watch error: {e}")
        finally:
            if label == "Django":
                self.server_process = None

    def start_system(self):
        threading.Thread(target=self._start_sequence, daemon=True).start()

    def _start_sequence(self):
        # 1. Start MySQL
        if not self.check_port(3306):
            self.log("Starting MySQL Database...")
            try:
                if os.path.exists(self.mysql_bin):
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    self.mysql_process = subprocess.Popen([self.mysql_bin], creationflags=subprocess.CREATE_NO_WINDOW, startupinfo=startupinfo)
                    
                    for _ in range(15):
                        if self.check_port(3306): break
                        time.sleep(1)
                    
                    if self.check_port(3306): self.log("MySQL Started Successfully.")
                    else: self.log("Error: MySQL Timed Out.")
                else:
                    self.log("Error: mysqld.exe not found.")
            except Exception as e:
                self.log(f"MySQL Error: {e}")
        
        # 2. Start Django
        if not self.check_port(INTERNAL_PORT):
            self.log("Starting Django Server...")
            
            # Cleanup internal port
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    for conn in proc.connections(kind='inet'):
                        if conn.laddr.port == INTERNAL_PORT: proc.terminate()
                except: pass

            script = "run_waitress.py" if os.path.exists(os.path.join(self.base_dir, "run_waitress.py")) else "manage.py"
            args = [self.venv_python, os.path.join(self.base_dir, script)]
            if script == "manage.py": args += ["runserver", f"0.0.0.0:{INTERNAL_PORT}", "--noreload"]

            try:
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                self.server_process = subprocess.Popen(
                    args, 
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    startupinfo=startupinfo,
                    text=True,
                    bufsize=1
                )
                self.log(f"Server backend ({script}) launched.")
                threading.Thread(
                    target=self._stream_process_output,
                    args=(self.server_process, "Django"),
                    daemon=True
                ).start()
                threading.Thread(
                    target=self._watch_process_exit,
                    args=(self.server_process, "Django"),
                    daemon=True
                ).start()
            except Exception as e:
                self.log(f"Server Error: {e}")

    def stop_all(self):
        self.log("Shutting down system...")
        
        # Stop Django (Method 1: Process Handle)
        if self.server_process:
            try:
                subprocess.call(['taskkill', '/F', '/T', '/PID', str(self.server_process.pid)], creationflags=subprocess.CREATE_NO_WINDOW)
                self.server_process = None
                self.log("Django Server Stopped (PID).")
            except:
                pass
        
        # Stop Django (Method 2: Force Kill Internal Port)
        killed_any = False
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                for conn in proc.connections(kind='inet'):
                    if conn.laddr.port == INTERNAL_PORT:
                        proc.terminate()
                        killed_any = True
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        if killed_any:
            self.log(f"Django Server Stopped (Port {INTERNAL_PORT}).")

        # Try to kill mysqld
        if self.check_port(3306):
             subprocess.call(['taskkill', '/F', '/IM', 'mysqld.exe'], creationflags=subprocess.CREATE_NO_WINDOW)
             self.log("MySQL Stopped.")

    def open_browser(self):
        webbrowser.open(f"http://127.0.0.1:{PUBLIC_PORT}")

    def minimize_to_tray(self):
        self.withdraw()
        image = Image.new('RGB', (64, 64), color=(44, 201, 133)) # Green icon
        d = ImageDraw.Draw(image)
        d.rectangle([20, 20, 44, 44], fill="white")
        
        menu = pystray.Menu(
            item('Show Dashboard', lambda: self.after(0, self.deiconify) or self.tray_icon.stop()),
            item('Quit', self.quit_app)
        )
        self.tray_icon = pystray.Icon("HotelApp", image, "Hotel Manager", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def quit_app(self, icon=None, item=None):
        if self.tray_icon: self.tray_icon.stop()
        self.stop_all()
        self.destroy()
        sys.exit()

if __name__ == "__main__":
    app = ModernHotelLauncher()
    app.mainloop()
