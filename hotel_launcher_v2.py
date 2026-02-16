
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

# --- Configuration ---
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class HotelSystemLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Setup
        self.title("Hotel Management System Pro - Launcher")
        self.geometry("700x550")
        self.protocol("WM_DELETE_WINDOW", self.minimize_to_tray)
        
        # Paths
        if getattr(sys, 'frozen', False):
            # Running as compiled exe
            self.base_dir = os.path.dirname(sys.executable)
        else:
            # Running as script
            self.base_dir = os.path.dirname(os.path.abspath(__file__))

        # Locate Python in venv
        self.venv_python = os.path.join(self.base_dir, ".venv", "Scripts", "python.exe")
        if not os.path.exists(self.venv_python):
            self.venv_python = sys.executable # Fallback

        # XAMPP / MySQL Detection
        self.mysql_bin = r"C:\xampp\mysql\bin\mysqld.exe"
        self.mysql_start_script = r"C:\xampp\mysql_start.bat"

        # State
        self.server_process = None
        self.mysql_process = None
        self.stop_event = threading.Event()
        self.tray_icon = None

        # Build UI
        self.create_widgets()
        
        # Start background check loop
        self.update_status_loop()

    def create_widgets(self):
        # Grid Layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header
        self.header_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        
        title = ctk.CTkLabel(self.header_frame, text="Hotel Management System Pro", font=("Roboto", 24, "bold"))
        title.pack(pady=5)
        subtitle = ctk.CTkLabel(self.header_frame, text="Dashboard & Server Control", font=("Roboto", 14))
        subtitle.pack(pady=0)

        # Status Indicators
        self.status_frame = ctk.CTkFrame(self, corner_radius=10)
        self.status_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.status_frame.grid_columnconfigure((0, 1), weight=1)

        self.lbl_mysql = ctk.CTkLabel(self.status_frame, text="Checking MySQL...", font=("Roboto", 16))
        self.lbl_mysql.grid(row=0, column=0, pady=20)
        
        self.lbl_django = ctk.CTkLabel(self.status_frame, text="Checking Server...", font=("Roboto", 16))
        self.lbl_django.grid(row=0, column=1, pady=20)

        # Log Console
        self.log_box = ctk.CTkTextbox(self, font=("Consolas", 12))
        self.log_box.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")
        self.log_box.insert("0.0", "--- System Ready ---\n")
        self.log_box.configure(state="disabled")

        # Control Buttons
        self.control_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="transparent")
        self.control_frame.grid(row=3, column=0, padx=20, pady=20, sticky="ew")
        self.control_frame.grid_columnconfigure((0, 1), weight=1)

        self.btn_start = ctk.CTkButton(self.control_frame, text="START SYSTEM", font=("Roboto", 14, "bold"), 
                                       fg_color="#2CC985", hover_color="#229966", height=40,
                                       command=self.start_system)
        self.btn_start.grid(row=0, column=0, padx=10, sticky="ew")

        self.btn_stop = ctk.CTkButton(self.control_frame, text="STOP SYSTEM", font=("Roboto", 14, "bold"),
                                      fg_color="#FF4D4D", hover_color="#CC0000", height=40,
                                      state="disabled", command=self.stop_all)
        self.btn_stop.grid(row=0, column=1, padx=10, sticky="ew") # Changed column to 1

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
        django_online = self.check_port(8000)

        # MySQL Check
        if mysql_online:
            self.lbl_mysql.configure(text="MySQL Database: ONLINE", text_color="green")
        else:
            self.lbl_mysql.configure(text="MySQL Database: OFFLINE", text_color="red")

        # Django Check
        if django_online:
            self.lbl_django.configure(text="Django Server: RUNNING", text_color="green")
            # If both running, disable start
            if mysql_online:
                 self.btn_start.configure(state="disabled")
                 self.btn_stop.configure(state="normal")
        else:
            self.lbl_django.configure(text="Django Server: STOPPED", text_color="red")
            self.btn_start.configure(state="normal")
            
            # If nothing running, disable stop
            if not mysql_online:
                self.btn_stop.configure(state="disabled")
            else:
                 self.btn_stop.configure(state="normal")

        self.after(2000, self.update_status_loop)

    def start_system(self):
        threading.Thread(target=self._start_sequence, daemon=True).start()

    def _start_sequence(self):
        # 1. Start MySQL if needed
        if not self.check_port(3306):
            self.log("Starting MySQL Database...")
            try:
                if os.path.exists(self.mysql_bin):
                    # Start mysqld directly with defaults
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    
                    self.mysql_process = subprocess.Popen(
                        [self.mysql_bin],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                        startupinfo=startupinfo
                    )
                    self.log("MySQL process launched.")
                    
                    # Wait for port 3306
                    attempts = 0
                    while not self.check_port(3306) and attempts < 10:
                        time.sleep(1)
                        attempts += 1
                        self.log("Waiting for MySQL...")
                        
                    if self.check_port(3306):
                        self.log("MySQL is ready.")
                    else:
                        self.log("TIMEOUT: MySQL did not respond on port 3306.")
                else:
                    self.log(f"ERROR: MySQL binary not found at {self.mysql_bin}")
            except Exception as e:
                self.log(f"Failed to start MySQL: {e}")
        else:
            self.log("MySQL is already running.")

        # 2. Start Django
        if not self.check_port(8000):
            self.start_django_server()
        else:
             self.log("Django Server is already running.")

    def start_django_server(self):
        # Kill any existing on port 8000 first just in case
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                for conn in proc.connections(kind='inet'):
                    if conn.laddr.port == 8000:
                        proc.terminate()
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass

        self.log("Starting Django Server...")
        manager_script = os.path.join(self.base_dir, "manage.py")
        waitress_script = os.path.join(self.base_dir, "run_waitress.py")
        
        start_cmd = []
        if os.path.exists(waitress_script):
            start_cmd = [self.venv_python, waitress_script]
            self.log("Mode: Production (Waitress)")
        else:
            start_cmd = [self.venv_python, manager_script, "runserver", "0.0.0.0:8000", "--noreload"]
            self.log("Mode: Development (manage.py)")

        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            self.server_process = subprocess.Popen(
                start_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                startupinfo=startupinfo,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            # Simple non-blocking read logic could be added here
            
        except Exception as e:
            self.log(f"Failed to start Django: {e}")

    def stop_all(self):
        self.log("Stopping System...")
        
        # Stop Django
        if self.server_process:
            self.log("Stopping Django...")
            subprocess.call(['taskkill', '/F', '/T', '/PID', str(self.server_process.pid)], creationflags=subprocess.CREATE_NO_WINDOW)
            self.server_process = None
            
        # Stop MySQL
        if self.mysql_process or self.check_port(3306):
             # We should rely on standard shutdown if possible, but taskill works for now
             # CAUTION: Hard killing MySQL can cause corruption. Better to use mysqladmin shutdown
             self.log("Stopping MySQL...")
             # Try clean shutdown
             try:
                 shutdown_cmd = r"C:\xampp\mysql\bin\mysqladmin.exe"
                 if os.path.exists(shutdown_cmd):
                      subprocess.run([shutdown_cmd, "-u", "root", "shutdown"], creationflags=subprocess.CREATE_NO_WINDOW)
                      self.log("Sent shutdown signal to MySQL.")
                 else:
                      # Force kill if admin tool missing
                      subprocess.call(['taskkill', '/F', '/IM', 'mysqld.exe'], creationflags=subprocess.CREATE_NO_WINDOW)
             except:
                  pass
             self.mysql_process = None

        self.log("System Stopped.")


    def open_browser(self):
        webbrowser.open("http://127.0.0.1:8000")

    # --- System Tray ---

    def minimize_to_tray(self):
        self.withdraw()
        
        image = Image.new('RGB', (64, 64), color=(0, 120, 215))
        d = ImageDraw.Draw(image)
        d.rectangle([20, 20, 44, 44], fill="white")
        
        menu = pystray.Menu(
            item('Show Dashboard', self.show_window),
            item('Open Browser', lambda i, item: self.open_browser()),
            item('Quit', self.quit_app)
        )
        self.tray_icon = pystray.Icon("HotelApp", image, "Hotel Manager", menu)
        self.tray_icon.run()

    def show_window(self, icon, item):
        self.tray_icon.stop()
        self.after(0, self.deiconify)

    def quit_app(self, icon=None, item=None):
        if self.tray_icon:
            self.tray_icon.stop()
        self.stop_all()
        self.destroy()
        sys.exit()

if __name__ == "__main__":
    app = HotelSystemLauncher()
    app.mainloop()
