import sys
sys.path.insert(0, 'backend')
import os
import signal
import subprocess

result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq python.exe', '/FO', 'CSV'], capture_output=True, text=True)
for line in result.stdout.splitlines()[1:]:
    parts = line.split(',')
    if len(parts) > 1:
        pid = parts[1].strip('"')
        try:
            os.kill(int(pid), signal.SIGTERM)
            print(f'Killed PID {pid}')
        except:
            pass
print('Done killing processes')