import socket
import time
import sys

# Configuración
DB_IP = '192.168.10.13'
DB_PORT = 3306
NUM_REQUESTS = 100

print(f"--- Iniciando prueba de DB: {NUM_REQUESTS} peticiones ---")
start_global = time.time()
latencies = []

for i in range(NUM_REQUESTS):
    start_req = time.time()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2) # 2 segundos timeout
        s.connect((DB_IP, DB_PORT))
        s.send(b"GET")
        data = s.recv(1024)
        s.close()
        latencies.append(time.time() - start_req)
    except Exception as e:
        print(f"Fallo en peticion {i}: {e}")

total_time = time.time() - start_global
avg_latency = (sum(latencies) / len(latencies)) * 1000 if latencies else 0

print(f"Resultados:")
print(f"Tiempo Total: {total_time:.4f} s")
print(f"Latencia Promedio: {avg_latency:.2f} ms")
print(f"Peticiones Exitosas: {len(latencies)}/{NUM_REQUESTS}")