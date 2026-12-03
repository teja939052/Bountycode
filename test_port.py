import socket
s = socket.socket()
result = s.connect_ex(('127.0.0.1', 8000))
print(f'Port 8000: {"open" if result == 0 else "closed"}')
s.close()