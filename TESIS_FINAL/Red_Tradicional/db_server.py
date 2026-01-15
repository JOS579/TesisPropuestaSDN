import socket, threading
DB_DATA = ["Laptop HP", "Monitor Dell", "Teclado Mecanico"]
def handle(c):
    try:
        req = c.recv(1024).decode()
        if req == "GET": c.send("|".join(DB_DATA).encode())
        elif req.startswith("ADD:"): DB_DATA.append(req.split(":",1)[1]); c.send(b"OK")
        elif req.startswith("DEL:"):
            item = req.split(":",1)[1]
            if item in DB_DATA: DB_DATA.remove(item)
            c.send(b"OK")
        elif req.startswith("UPD:"): # Nuevo comando UPD:viejo:nuevo
            parts = req.split(":", 2)
            if len(parts) == 3:
                old, new = parts[1], parts[2]
                if old in DB_DATA:
                    idx = DB_DATA.index(old)
                    DB_DATA[idx] = new
            c.send(b"OK")
    except: pass
    finally: c.close()
s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('0.0.0.0', 3306)); s.listen(5); print("DB UP")
while True: c,a=s.accept(); threading.Thread(target=handle, args=(c,)).start()