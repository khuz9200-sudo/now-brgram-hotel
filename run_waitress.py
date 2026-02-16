import os
import sys
import datetime
import traceback
import signal
from waitress import serve
from hotel_management.wsgi import application

# Add project directory to python path
project_path = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_path)

# Redirect stdout and stderr to log file for debugging background service
log_file = os.path.join(project_path, 'server_log.txt')

class Logger(object):
    def __init__(self, filename):
        self.terminal = sys.stdout
        self.log = open(filename, "a", encoding='utf-8')

    def write(self, message):
        # Write to file
        try:
            self.log.write(message)
            self.log.flush()
        except Exception:
            pass
        # Write to terminal (if any)
        try:
            if hasattr(self.terminal, 'buffer'):
                self.terminal.buffer.write(message.encode('utf-8'))
            else:
                self.terminal.write(message)
            self.terminal.flush()
        except Exception:
            pass

    def flush(self):
        try:
            self.log.flush()
        except Exception:
            pass
        try:
            self.terminal.flush()
        except Exception:
            pass

# Set up logging
sys.stdout = Logger(log_file)
sys.stderr = sys.stdout

def handle_exit(signum, frame):
    print(f"\nReceived signal {signum}. Shutting down gracefully...")
    sys.exit(0)

signal.signal(signal.SIGINT, handle_exit)
signal.signal(signal.SIGTERM, handle_exit)

if __name__ == '__main__':
    print(f"\n{'='*50}")
    print(f"Server starting at {datetime.datetime.now()}")
    print(f"Project path: {project_path}")
    print("Serving on 0.0.0.0:8000 using Waitress...")
    try:
        serve(application, host='0.0.0.0', port=8000, threads=16)
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        traceback.print_exc()

