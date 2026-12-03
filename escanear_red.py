"""
Network scan/mapping module (Flask version); writes discovered hosts to Inventario_Red.jsonl.
"""
from datetime import datetime
from generador_logs import obtener_ip_local
import random
import ipaddress
import re
import platform, subprocess

from Output import guardar_en_inventario


def generar_host_simulado(indice, prefijo="192.168.1"):
    """
    Builds a dict representing one simulated network host.

    Flow: indice -> random IP, MAC, port, latency, state -> host dict (not saved yet).
    Why: Separating host generation from saving lets real pings replace this later.
    """
    # TODO (alumno):
    # 1. Reemplazar esta IP ficticia por una generada a partir del
    #    prefijo de tu red local (ej. 192.168.1.X).
    # 2. Agregar campos: mac, hostname, puerto_abierto, latencia_ms.
    # 3. Usar random.choice para variar el estado (activo/inactivo).
    # BEFORE: Only included timestamp, tipo, indice, fixed 192.168.1.X IP, and estado="activo".
    # AFTER:  Added mac, hostname, puerto_abierto, latencia_ms, random estado, and prefijo param (IP still hardcoded).
    mac = ":".join(f"{random.randint(0, 255):02x}" for _ in range(6))
    return {
        "timestamp": datetime.now().isoformat(),
        "tipo": "host_descubierto",
        "indice": indice,
        "ip": f"{prefijo}.{random.randint(2, 254)}",
        "mac": mac,
        "hostname": f"host-{indice}.local",
        "puerto_abierto": random.choice([22, 80, 443, 445, 3389]),
        "latencia_ms": round(random.uniform(0.5, 45.0), 2),
        "estado": random.choice(["activo","inactivo"]),
    }


def hacer_ping(ip):
    """
    Sends a single ICMP ping to an IP and returns whether it responded.

    Flow: ip -> OS-specific ping subprocess -> returncode == 0 -> bool.
    Why: Avoids shell=True and adapts flags between Windows (-n/-w) and Unix (-c/-w).
    """
    es_win = platform.system().lower() == "windows"
    cmd = ["ping", "-n", "1", "-w", "300", ip] if es_win else ["ping", "-c", "1", "-W", "1", ip]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return res.returncode == 0

def escanear_red(cantidad=3, rango=""):
    """
    Validates scan parameters, generates N simulated hosts, and saves each to inventory.

    Flow: cantidad + rango -> regex/CIDR check -> loop generar_host_simulado + save -> list.
    Why: Saving per iteration keeps partial results even if a later step fails.
    """
    if not (rango or "").strip():
        rango = ".".join(obtener_ip_local().split(".")[:3]) + ".0/24"

    if not re.match(r"^(\d{1,3}\.){3}\d{1,3}/(3[0-2]|[12]?\d)$", rango.strip()):
        return []
    try:
        red = ipaddress.ip_network(rango.strip(), strict=False)
    except ValueError:
        return []

    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        cantidad = 3

    if cantidad < 1:
        cantidad = 1

    # TODO (alumno):
    # 1. Recibir también el rango de red desde el formulario HTML.
    # 2. Validar el formato del rango con expresiones regulares (re).
    # 3. Investigar ping real con subprocess (solo con autorización).
    # 4. Solo guardar hosts que respondan al ping.
    # BEFORE: Only took cantidad and saved simulated hosts without CIDR validation or ping.
    # AFTER:  Validates rango with regex + ipaddress and adds hacer_ping(); loop still saves simulated hosts.

    hosts = []
    prefijo_red = ".".join(str(red.network_address).split(".")[:3])
    for i in range(1, cantidad + 1):
        host = generar_host_simulado(i, prefijo=prefijo_red)
        hosts.append(host)
        guardar_en_inventario(host)

    return hosts
