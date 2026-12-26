"""Pilihan berbagi hanya di jaringan lokal yang dipercaya."""
import socket
import ipaddress
import os
from app import app

print("Bagikan MaintenanceHub di jaringan lokal melalui HTTP.")
print("Gunakan hanya di Wi-Fi pribadi yang dipercaya. Tekan Enter untuk batal.")
ips = sorted({ip for ip in socket.gethostbyname_ex(socket.gethostname())[2]
              if ipaddress.ip_address(ip).is_private and not ipaddress.ip_address(ip).is_loopback})
for ip in ips:
    print("Alamat tersedia", ip)
host = input("Ketik alamat IPv4 Wi-Fi komputer ini untuk melanjutkan > ").strip()
if not host:
    raise SystemExit(0)
addr=ipaddress.ip_address(host)
if addr.version!=4 or not addr.is_private or addr.is_loopback:
    raise SystemExit("Gunakan alamat IPv4 jaringan pribadi.")
port=int(os.getenv("MH_PORT","8765"))
app.config['TRUSTED_HOSTS']=[host]
print(f"Buka http://{host}:{port} pada perangkat yang terhubung ke Wi-Fi yang sama.")
app.run(host=host,port=port,debug=False)
