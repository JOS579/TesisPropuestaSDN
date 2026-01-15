from http.server import BaseHTTPRequestHandler, HTTPServer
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