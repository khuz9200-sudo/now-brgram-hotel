INSTRUCTIONS FOR CLIENT PC (DEVICE WITH SCANNER)
==================================================

1. Copy the entire 'scanner_agent' folder to the computer that has the scanner connected.

2. Make sure Python is installed on that computer.
   - If not, download and install Python from https://www.python.org/downloads/
   - During installation, check the box "Add Python to PATH".

3. Open the 'config.json' file with Notepad.
   - Check "server_url": It should match your server IP (e.g., http://192.168.1.90:8000).
   - Check "mdb_path": It should be the path where Plustek saves the Result.mdb file.
     Default is usually: C:\Users\Public\Documents\Plustek-SecureScan\Result.mdb

4. Double click 'install_and_run.bat'.

5. The black window should stay open. Whenever you scan a card, it will automatically send data to the server.
