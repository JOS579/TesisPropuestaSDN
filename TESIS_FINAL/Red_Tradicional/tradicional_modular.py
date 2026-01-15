
import os
from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import Node, OVSKernelSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.link import TCLink

# --- CLASES DE HARDWARE ---
class LinuxRouter(Node):
    def config(self, **params):
        super(LinuxRouter, self).config(**params)
        self.cmd('sysctl -w net.ipv4.ip_forward=1')
    def terminate(self):
        self.cmd('sysctl -w net.ipv4.ip_forward=0')
        super(LinuxRouter, self).terminate()

class ModularTopo(Topo):
    def build(self):
        # Switches L2
        s_internet = self.addSwitch('s_internet', dpid='10', failMode='standalone')
        s_users    = self.addSwitch('s_usr',      dpid='20', failMode='standalone')
        s_srv      = self.addSwitch('s_srv',      dpid='30', failMode='standalone')

        # Dispositivos L3
        edge = self.addHost('edge', cls=LinuxRouter, ip='192.168.100.2/24')
        fw   = self.addHost('fw',   cls=LinuxRouter, ip='10.0.0.2/30')
        core = self.addHost('core', cls=LinuxRouter, ip='10.0.0.6/30')
        lb   = self.addHost('lb',   cls=LinuxRouter, ip='192.168.10.1/24')

        # Hosts
        h1 = self.addHost('h1', ip='192.168.10.11/24', defaultRoute='via 192.168.10.1')
        h2 = self.addHost('h2', ip='192.168.10.12/24', defaultRoute='via 192.168.10.1')
        h3 = self.addHost('h3', ip='192.168.10.13/24', defaultRoute='via 192.168.10.1')
        h_admin = self.addHost('h_admin', ip='192.168.20.10/24', defaultRoute='via 192.168.20.1')
        h_caja  = self.addHost('h_caja',  ip='192.168.30.10/24', defaultRoute='via 192.168.30.1')
        h_oper  = self.addHost('h_oper',  ip='192.168.40.50/24', defaultRoute='via 192.168.40.1')

        # Conexiones
        self.addLink(s_internet, edge)
        self.addLink(edge, fw, intfName1='edge-eth1', intfName2='fw-eth0')
        self.addLink(fw, core, intfName1='fw-eth1',   intfName2='core-eth0')
        self.addLink(core, lb,      intfName1='core-eth1', intfName2='lb-eth0')
        self.addLink(core, s_users, intfName1='core-eth2')              
        self.addLink(lb, s_srv)
        for h in [h1, h2, h3]: self.addLink(s_srv, h)
        for h in [h_admin, h_caja, h_oper]: self.addLink(s_users, h)

# --- APLICACIONES MEJORADAS ---
def create_apps():
    # 1. DB SERVER con soporte para UPDATE
    with open('db_server.py', 'w') as f:
        f.write('''import socket, threading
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
''')

    # 2. WEB APP CON ESTILO CSS Y JS EDIT
    with open('web_app.py', 'w') as f:
        f.write('''from http.server import BaseHTTPRequestHandler, HTTPServer
import socket, cgi
MY_NAME = socket.gethostname()

# CSS Y HTML MEJORADO
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Inventario Corporativo</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f4f9; color: #333; margin: 0; padding: 20px; }
        .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        h1 { color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }
        .server-tag { font-size: 0.8em; color: #7f8c8d; float: right; margin-top: 10px; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #3498db; color: white; }
        tr:hover { background-color: #f1f1f1; }
        .btn { padding: 8px 12px; border: none; border-radius: 4px; cursor: pointer; color: white; font-weight: bold; }
        .btn-add { background-color: #27ae60; padding: 10px 20px; }
        .btn-del { background-color: #e74c3c; }
        .btn-edit { background-color: #f39c12; }
        input[type="text"] { padding: 10px; width: 70%; border: 1px solid #ccc; border-radius: 4px; }
        .form-add { margin-bottom: 30px; background: #ecf0f1; padding: 15px; border-radius: 5px; }
    </style>
    <script>
        function editItem(oldName) {
            let newName = prompt("Editar nombre del producto:", oldName);
            if (newName != null && newName != "" && newName != oldName) {
                document.getElementById('edit_old').value = oldName;
                document.getElementById('edit_new').value = newName;
                document.getElementById('edit_form').submit();
            }
        }
    </script>
</head>
<body>
    <div class="container">
        <span class="server-tag">Servidor: <strong>""" + MY_NAME + """</strong></span>
        <h1>Sistema de Inventario</h1>

        <div class="form-add">
            <form method="POST">
                <input type="text" name="i" placeholder="Nuevo Producto..." required>
                <button class="btn btn-add">AGREGAR PRODUCTO</button>
            </form>
        </div>

        <table>
            <thead>
                <tr>
                    <th>Nombre del Producto</th>
                    <th style="width: 150px;">Acciones</th>
                </tr>
            </thead>
            <tbody>
                ITEMS_PLACEHOLDER
            </tbody>
        </table>

        <form method="POST" id="edit_form" style="display:none;">
            <input type="hidden" name="old_val" id="edit_old">
            <input type="hidden" name="new_val" id="edit_new">
        </form>
    </div>
</body>
</html>
"""

def db(msg):
    try:
        s=socket.socket(); s.connect(('192.168.10.13', 3306)); s.send(msg.encode())
        return s.recv(4096).decode()
    except: return ""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        items = db("GET").split("|")
        rows = ""
        for i in items:
            if i:
                rows += f"""<tr>
                    <td>{i}</td>
                    <td>
                        <button class='btn btn-edit' onclick='editItem("{i}")'>Editar</button>
                        <form method='POST' style='display:inline'>
                            <input type='hidden' name='d' value='{i}'>
                            <button class='btn btn-del'>X</button>
                        </form>
                    </td>
                </tr>"""

        content = HTML_TEMPLATE.replace("ITEMS_PLACEHOLDER", rows)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))

    def do_POST(self):
        f = cgi.FieldStorage(fp=self.rfile, headers=self.headers, environ={'REQUEST_METHOD':'POST'})

        # Logica: Agregar, Borrar o Editar
        if "i" in f:
            db(f"ADD:{f.getvalue('i')}")
        elif "d" in f:
            db(f"DEL:{f.getvalue('d')}")
        elif "old_val" in f and "new_val" in f:
            db(f"UPD:{f.getvalue('old_val')}:{f.getvalue('new_val')}")

        self.send_response(303)
        self.send_header('Location','/')
        self.end_headers()

HTTPServer(('0.0.0.0', 80), H).serve_forever()
''')

# --- EJECUCION ---
def run():
    create_apps()
    net = Mininet(topo=ModularTopo(), switch=OVSKernelSwitch, link=TCLink)
    net.start()

    # 1. EDGE
    edge = net.get('edge')
    edge.cmd('ifconfig edge-eth0 192.168.100.1/24 up')
    edge.cmd('ifconfig edge-eth1 10.0.0.1/30 up')
    edge.cmd('ip route add 192.168.0.0/16 via 10.0.0.2')
    edge.cmd('iptables -t nat -A POSTROUTING -o edge-eth0 -j MASQUERADE')

    # 2. FIREWALL (Incluye FIX de ruta y Ping)
    fw = net.get('fw')
    fw.cmd('ifconfig fw-eth0 10.0.0.2/30 up')
    fw.cmd('ifconfig fw-eth1 10.0.0.5/30 up')
    fw.cmd('ip route add default via 10.0.0.1')
    fw.cmd('ip route add 192.168.100.0/24 via 10.0.0.1') # FIX RUTA RETORNO
    fw.cmd('ip route add 192.168.0.0/16 via 10.0.0.6')

    fw.cmd('iptables -P FORWARD DROP')
    fw.cmd('iptables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT')
    fw.cmd('iptables -A FORWARD -p icmp -j ACCEPT') # FIX PING
    fw.cmd('iptables -A FORWARD -d 192.168.10.100 -p tcp --dport 80 -j ACCEPT')
    fw.cmd('iptables -A FORWARD -s 192.168.10.0/24 -d 192.168.10.13 -p tcp --dport 3306 -j ACCEPT')
    fw.cmd('iptables -A FORWARD -s 192.168.20.0/24 -j ACCEPT')
    fw.cmd('iptables -A FORWARD -s 192.168.40.0/24 -d 192.168.10.12 -p tcp --dport 21 -j ACCEPT')

    # 3. CORE (Incluye ACLs seguridad interna)
    core = net.get('core')
    core.cmd('ifconfig core-eth0 10.0.0.6/30 up')
    core.cmd('ifconfig core-eth1 10.0.0.9/30 up')
    core.cmd('ip addr add 192.168.20.1/24 dev core-eth2')
    core.cmd('ip addr add 192.168.30.1/24 dev core-eth2')
    core.cmd('ip addr add 192.168.40.1/24 dev core-eth2')
    core.cmd('ip route add default via 10.0.0.5')
    core.cmd('ip route add 192.168.10.0/24 via 10.0.0.10')

    # ACLs
    core.cmd('iptables -A FORWARD -p icmp -j ACCEPT') # FIX PING
    core.cmd('iptables -A FORWARD -s 192.168.40.0/24 -d 192.168.10.12 -p tcp --dport 21 -j ACCEPT')
    core.cmd('iptables -A FORWARD -s 192.168.20.0/24 -d 192.168.10.0/24 -j ACCEPT')
    core.cmd('iptables -A FORWARD -m state --state ESTABLISHED,RELATED -j ACCEPT')
    core.cmd('iptables -A FORWARD -d 192.168.10.100 -p tcp --dport 80 -j ACCEPT')
    core.cmd('iptables -A FORWARD -d 192.168.10.0/24 -j DROP') # Bloqueo a Caja

    # 4. BALANCEADOR
    lb = net.get('lb')
    lb.cmd('ifconfig lb-eth0 10.0.0.10/30 up')
    lb.cmd('ip addr add 192.168.10.1/24 dev lb-eth1')
    lb.cmd('ip addr add 192.168.10.100/32 dev lb-eth0')
    lb.cmd('ip route add default via 10.0.0.9')
    lb.cmd('ipvsadm -C')
    lb.cmd('ipvsadm -A -t 192.168.10.100:80 -s rr')
    lb.cmd('ipvsadm -a -t 192.168.10.100:80 -r 192.168.10.11:80 -m')
    lb.cmd('ipvsadm -a -t 192.168.10.100:80 -r 192.168.10.12:80 -m')
    lb.cmd('sysctl -w net.ipv4.ip_forward=1')
    lb.cmd('iptables -t nat -A POSTROUTING -s 192.168.10.0/24 -o lb-eth0 -j MASQUERADE')

    info("*** Iniciando Apps...\n")
    net.get('h3').cmd('nohup python3 db_server.py > /dev/null 2>&1 &')
    net.get('h1').cmd('nohup python3 web_app.py > /dev/null 2>&1 &')
    net.get('h2').cmd('mkdir -p f && echo "Secreto" > f/x && nohup python3 -m pyftpdlib -p 21 -d f > /dev/null 2>&1 &')
    net.get('h2').cmd('nohup python3 web_app.py > /dev/null 2>&1 &')

    CLI(net)
    net.stop()

if __name__ == '__main__':
    setLogLevel('info')
    run()