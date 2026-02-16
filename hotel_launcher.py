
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

        # State
        self.server_process = None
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
        self.control_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.btn_start = ctk.CTkButton(self.control_frame, text="START SERVER", font=("Roboto", 14, "bold"), 
                                       fg_color="#2CC985", hover_color="#229966", height=40,
                                       command=self.start_server_thread)
        self.btn_start.grid(row=0, column=0, padx=10, sticky="ew")

        self.btn_stop = ctk.CTkButton(self.control_frame, text="STOP SERVER", font=("Roboto", 14, "bold"),
                                      fg_color="#FF4D4D", hover_color="#CC0000", height=40,
                                      state="disabled", command=self.stop_server_action)
        self.btn_stop.grid(row=0, column=1, padx=10, sticky="ew")

        self.btn_browser = ctk.CTkButton(self.control_frame, text="OPEN BROWSER", font=("Roboto", 14, "bold"),
                                         height=40, command=self.open_browser)
        self.btn_browser.grid(row=0, column=2, padx=10, sticky="ew")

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
        # MySQL Check
        if self.check_port(3306):
            self.lbl_mysql.configure(text="MySQL Database: ONLINE", text_color="green")
        else:
            self.lbl_mysql.configure(text="MySQL Database: OFFLINE", text_color="red")

        # Django Check
        if self.check_port(8000):
            self.lbl_django.configure(text="Django Server: RUNNING", text_color="green")
            self.btn_start.configure(state="disabled")
            self.btn_stop.configure(state="normal")
        else:
            self.lbl_django.configure(text="Django Server: STOPPED", text_color="red")
            self.btn_start.configure(state="normal")
            self.btn_stop.configure(state="disabled")
            
        self.after(2000, self.update_status_loop)

    def start_server_thread(self):
        if not self.check_port(3306):
            self.log("ERROR: MySQL is offline. Please start XAMPP first.")
            return
        
        # Kill any existing on port 8000 first just in case
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                for conn in proc.connections(kind='inet'):
                    if conn.laddr.port == 8000:
                        proc.terminate()
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass

        threading.Thread(target=self.run_server, daemon=True).start()

    def run_server(self):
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
            
            for line in self.server_process.stdout:
                # print(line.strip()) # Debug
                pass # Just consume output
                
        except Exception as e:
            self.log(f"Failed to start: {e}")

    def stop_server_action(self):
        self.log("Stopping server...")
        # Use taskkill to cleanly end tree
        if self.server_process:
            subprocess.call(['taskkill', '/F', '/T', '/PID', str(self.server_process.pid)], creationflags=subprocess.CREATE_NO_WINDOW)
            self.server_process = None
        
        # Backup: Ensure port 8000 is free
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                for conn in proc.connections(kind='inet'):
                    if conn.laddr.port == 8000:
                        proc.terminate()
            except: pass
            
        self.log("Server stopped.")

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
        self.stop_server_action()
        self.quit()
        sys.exit()

if __name__ == "__main__":
    app = HotelSystemLauncher()
    app.mainloop()
