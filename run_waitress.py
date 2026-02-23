import os
import sys
import datetime
import traceback
import signal
import logging
from waitress import serve
from hotel_management.wsgi import application

# Add project directory to python path
project_path = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_path)

# Configure logging properly
log_file = os.path.join(project_path, 'server_log.txt')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def handle_exit(signum, frame):
    logger.info(f"Received signal {signum}. Shutting down gracefully...")
    sys.exit(0)

signal.signal(signal.SIGINT, handle_exit)
signal.signal(signal.SIGTERM, handle_exit)

if __name__ == '__main__':
    # Force unbuffered stdout for launcher compatibility
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    
    logger.info('='*50)
    logger.info(f"Server starting at {datetime.datetime.now()}")
    logger.info(f"Project path: {project_path}")
    logger.info("Serving on 0.0.0.0:8001 using Waitress...")
    
    # Critical flush to ensure launcher sees the startup message immediately
    sys.stdout.flush()
    for handler in logging.getLogger().handlers:
        handler.flush()

    try:
        serve(application, host='0.0.0.0', port=8001, threads=16)
    except Exception as e:
        logger.critical(f"CRITICAL ERROR: {e}")
        logger.error(traceback.format_exc())
        sys.exit(1)
