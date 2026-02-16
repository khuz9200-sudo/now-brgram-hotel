import time
import os
import sys
import json
import urllib.request
import urllib.parse
from datetime import datetime

# --- NO EXTERNAL DEPENDENCIES NEEDED ---
# We use standard urllib instead of requests to avoid installation issues

# Default Configuration
CONFIG = {
    "server_url": "http://192.168.1.90:8000",
    "mdb_path": r"C:\Users\Public\Documents\Plustek-SecureScan\Result.mdb",
    "poll_interval": 3
}

CONFIG_FILE = "config.json"
LOG_FILE = "agent_log.txt"

def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted_msg = f"[{timestamp}] {msg}"
    print(formatted_msg)
    try:
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(formatted_msg + "\n")
    except:
        pass

def load_config():
    global CONFIG
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                saved_config = json.load(f)
                CONFIG.update(saved_config)
            log("Configuration loaded from file.")
        except Exception as e:
            log(f"Error loading config file: {e}")
            
    log("-" * 50)
    log(f"Server URL: {CONFIG['server_url']}")
    log(f"MDB Path:   {CONFIG['mdb_path']}")
    log("-" * 50)

def upload_file():
    target_url = f"{CONFIG['server_url']}/en/reservations/scan/import/"
    filepath = CONFIG['mdb_path']
    
    if not os.path.exists(filepath):
        log(f"[ERROR] File not found: {filepath}")
        return

    log(f"Change detected! Uploading...")
    
    try:
        # We need to copy the file to a temp location first because access might lock it
        import shutil
        import tempfile
        import uuid
        import glob
        
        temp_dir = tempfile.mkdtemp()
        temp_path = os.path.join(temp_dir, "upload.mdb")
        
        try:
            shutil.copy2(filepath, temp_path)
        except PermissionError:
            log("File is locked by Scanner, retrying in 1s...")
            time.sleep(1)
            try:
                shutil.copy2(filepath, temp_path)
            except Exception as e:
                log(f"Could not copy file (Locked?): {e}")
                return

        # --- FIND IMAGES ---
        # Look for images in the 'Image' subfolder or similar relative to MDB
        mdb_dir = os.path.dirname(filepath)
        # Try both "Image" folder and current folder
        possible_img_dirs = [
             os.path.join(mdb_dir, 'Image'),
             mdb_dir
        ]
        
        found_images = []
        for d in possible_img_dirs:
            if os.path.exists(d):
                # Get all JPGs
                jpgs = glob.glob(os.path.join(d, "*.jpg"))
                # Filter recent ones (modified in last 2 minutes) if possible?
                # Or simply sort by time desc and take top 2
                jpgs.sort(key=os.path.getmtime, reverse=True)
                if jpgs:
                    found_images.extend(jpgs[:4]) # Take top 4 candidates
        
        # Sort all candidates by time desc
        found_images.sort(key=os.path.getmtime, reverse=True)
        
        # Take the top 2 distinct images (assuming one is front, one is back)
        to_upload_imgs = []
        seen_paths = set()
        for p in found_images:
            if p not in seen_paths and len(to_upload_imgs) < 2:
                # Check age - must be very recent (e.g. < 2 mins old)
                age = time.time() - os.path.getmtime(p)
                if age < 120:
                     to_upload_imgs.append(p)
                     seen_paths.add(p)

        # Prepare multipart upload manually using urllib
        boundary = '----WebKitFormBoundary' + uuid.uuid4().hex
        
        with open(temp_path, 'rb') as f:
            file_content = f.read()

        lines = []
        # File part (MDB)
        lines.append(f'--{boundary}'.encode('utf-8'))
        lines.append(f'Content-Disposition: form-data; name="mdb_file"; filename="Result.mdb"'.encode('utf-8'))
        lines.append(f'Content-Type: application/x-msaccess'.encode('utf-8'))
        lines.append(b'')
        lines.append(file_content)
        
        # Images
        if len(to_upload_imgs) > 0:
            log(f"Found related images: {to_upload_imgs}")
            # Front image (newest)
            fname = os.path.basename(to_upload_imgs[0])
            with open(to_upload_imgs[0], 'rb') as imgf:
                 img_bytes = imgf.read()
                 lines.append(f'--{boundary}'.encode('utf-8'))
                 lines.append(f'Content-Disposition: form-data; name="front_image"; filename="{fname}"'.encode('utf-8'))
                 lines.append(b'Content-Type: image/jpeg')
                 lines.append(b'')
                 lines.append(img_bytes)
            
            # Back image (second newest, if exists)
            if len(to_upload_imgs) > 1:
                fname2 = os.path.basename(to_upload_imgs[1])
                with open(to_upload_imgs[1], 'rb') as imgf2:
                     img_bytes2 = imgf2.read()
                     lines.append(f'--{boundary}'.encode('utf-8'))
                     lines.append(f'Content-Disposition: form-data; name="back_image"; filename="{fname2}"'.encode('utf-8'))
                     lines.append(b'Content-Type: image/jpeg')
                     lines.append(b'')
                     lines.append(img_bytes2)

        # Source part
        lines.append(f'--{boundary}'.encode('utf-8'))
        lines.append(f'Content-Disposition: form-data; name="source"'.encode('utf-8'))
        lines.append(b'')
        lines.append(b'agent')
        
        lines.append(f'--{boundary}--'.encode('utf-8'))
        lines.append(b'')
        
        body = b'\r\n'.join(lines)
        
        headers = {
            'Content-Type': f'multipart/form-data; boundary={boundary}',
            'Content-Length': str(len(body))
        }
        
        req = urllib.request.Request(target_url, data=body, headers=headers, method='POST')
        
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                response_text = response.read().decode('utf-8')
                if response.status == 200:
                    log(f"Upload Success! Server says: {response_text}")
                else:
                    log(f"Server returned error: {response.status} - {response_text}")
                
        except urllib.error.URLError as e:
            log(f"Connection error to {target_url}: {e}")
        except Exception as e:
            log(f"Upload error: {e}")
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)
            
    except Exception as general_e:
        log(f"General error: {general_e}")

def main():
    log("Hotel Scanner Agent Started (No Dependencies Version)...")
    load_config()
    
    if not os.path.exists(CONFIG['mdb_path']):
        log(f"WARNING: The file {CONFIG['mdb_path']} does not exist yet.")
        log("Waiting for file...")
    
    last_mtime = 0
    
    # Initial check
    if os.path.exists(CONFIG['mdb_path']):
        last_mtime = os.path.getmtime(CONFIG['mdb_path'])
        log("Initial file found. Monitoring for changes...")
    
    while True:
        try:
            if os.path.exists(CONFIG['mdb_path']):
                current_mtime = os.path.getmtime(CONFIG['mdb_path'])
                
                # If file modified
                if current_mtime > last_mtime:
                    # Debounce - wait a bit for write to finish
                    time.sleep(1.5)
                    
                    # Double check it hasn't changed again rapidly
                    new_mtime = os.path.getmtime(CONFIG['mdb_path'])
                    if new_mtime > current_mtime:
                        continue 
                        
                    upload_file()
                    last_mtime = new_mtime
            else:
                # Reset mtime if file deleted
                last_mtime = 0
                
            time.sleep(CONFIG['poll_interval'])
            
        except KeyboardInterrupt:
            log("\nStopping Agent...")
            break
        except Exception as e:
            log(f"Error in monitor loop: {e}")
            time.sleep(5)

if __name__ == "__main__":
    main()
