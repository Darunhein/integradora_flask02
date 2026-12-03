import json
import random
import re
import socket
import subprocess
import platform
from datetime import datetime

from Output import ARCHIVO_LOG, guardar_jsonl


def obtener_ip_local():
    """
    Gets the active local IPv4 address using a non-sending UDP socket trick.

    Flow: UDP connect(8.8.8.8:80) -> getsockname()[0] -> fallback hostname -> 127.0.0.1.
    Why: Forces the OS routing table to pick the real active interface without sending packets.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"


def obtener_gateway_red():
    """
    Parses the OS network command output to find the default gateway IP.

    Flow: detect OS -> run route/ip/ipconfig -> regex match IP -> str or "No disponible".
    Why: Python's stdlib has no cross-platform gateway API, so OS CLI output is parsed.
    """
    sistema = platform.system().lower()

    try:
        if sistema == "darwin":
            salida = subprocess.check_output(
                ["route", "-n", "get", "default"],
                text=True,
                stderr=subprocess.STDOUT,
            )
            coincidencia = re.search(r"gateway:\s+([0-9.]+)", salida)
            if coincidencia:
                return coincidencia.group(1)

        elif sistema == "linux":
            for comando in (["ip", "route", "show", "default"], ["route", "-n"]):
                try:
                    salida = subprocess.check_output(
                        comando, text=True, stderr=subprocess.STDOUT
                    )
                    coincidencia = re.search(
                        r"(?:default|0\.0\.0\.0)\s+([0-9.]+)", salida
                    )
                    if coincidencia:
                        return coincidencia.group(1)
                except Exception:
                    continue

        elif sistema == "windows":
            salida = subprocess.check_output(
                ["ipconfig"], text=True, stderr=subprocess.STDOUT
            )
            coincidencia = re.search(
                r"Predeterminado.*?:\s*([0-9.]+)", salida, re.IGNORECASE
            )
            if coincidencia:
                return coincidencia.group(1)
    except Exception:
        pass

    return "No disponible"


def obtener_mac_red():
    """
    Parses OS network command output to find the primary interface MAC address.

    Flow: detect OS -> run ifconfig/ip/ipconfig -> regex match MAC -> str or "No disponible".
    Why: Each OS formats physical addresses differently, requiring per-OS regex patterns.
    """
    sistema = platform.system().lower()

    try:
        if sistema == "darwin":
            salida = subprocess.check_output(
                ["ifconfig", "-a"], text=True, stderr=subprocess.STDOUT
            )
            coincidencia = re.search(r"ether\s+([0-9A-Fa-f:]+)", salida)
            if coincidencia:
                return coincidencia.group(1)

        elif sistema == "linux":
            salida = subprocess.check_output(
                ["ip", "link"], text=True, stderr=subprocess.STDOUT
            )
            coincidencia = re.search(r"link/ether\s+([0-9A-Fa-f:]+)", salida)
            if coincidencia:
                return coincidencia.group(1)

        elif sistema == "windows":
            salida = subprocess.check_output(
                ["ipconfig", "/all"], text=True, stderr=subprocess.STDOUT
            )
            coincidencia = re.search(
                r"Direcci[oó]n\s+f[ií]sica.*?:\s*([0-9A-Fa-f-]+)", salida
            )
            if coincidencia:
                return coincidencia.group(1)
    except Exception:
        pass

    return "No disponible"


def obtener_info_red():
    """
    Collects hostname, local IP, gateway, MAC, OS, and OS release into one dict.

    Flow: socket + platform + helper calls -> dict passed to Jinja2 template.
    Why: Centralizing network info in one dict makes HTML rendering and logging trivial.
    """
    return {
        "hostname": socket.gethostname(),
        "ip_local": obtener_ip_local(),
        "gateway": obtener_gateway_red(),
        "mac_address": obtener_mac_red(),
        "sistema_operativo": platform.system(),
        "version_sistema": platform.release(),
    }


def mostrar_info_red():
    """
    Console-mode helper that prints obtener_info_red() to stdout.

    Flow: obtener_info_red() -> print each key/value -> return dict.
    Why: Keeps CLI printing separate from data collection (unused by Flask routes).
    """
    info = obtener_info_red()
    print("=== INFORMACIÓN DE RED ===")
    for clave, valor in info.items():
        print(f"{clave}: {valor}")
    return info


def generar_ip():
    """
    Generates a random plausible IPv4 host address string.

    Flow: random octets (1-223, 0-255, 0-255, 1-254) -> "X.X.X.X" string.
    Why: Avoids reserved 0/multicast/broadcast ranges for realistic traffic simulation.
    """
    return (
        f"{random.randint(1, 223)}.{random.randint(0, 255)}."
        f"{random.randint(0, 255)}.{random.randint(1, 254)}"
    )


def crear_evento_red(ip_origen, ip_destino):
    """
    Creates one simulated network traffic event dictionary.

    Flow: source/dest IPs + random port/protocol/bytes/state -> event dict.
    Why: Decouples event creation from disk writes for easier testing.
    """
    puertos_comunes = [80, 443, 22, 53, 8080]
    estados = ["PERMITIDO", "BLOQUEADO", "SOSPECHOSO"]
    protocolos = ["TCP", "UDP"]

    evento = {
        "timestamp": datetime.now().isoformat(),
        "ip_origen": ip_origen,
        "ip_destino": ip_destino,
        "puerto_destino": random.choice(puertos_comunes),
        "protocolo": random.choice(protocolos),
        "bytes_enviados": random.randint(64, 4096),
        "estado": random.choice(estados),
    }
    return evento


def guardar_log_jsonl(evento, nombre_archivo=ARCHIVO_LOG):
    """
    Domain-named wrapper around guardar_jsonl() for saving traffic events.

    Flow: event dict -> Output.guardar_jsonl() -> bool.
    Why: Gives a clear domain name while reusing centralized file-write logic.
    """
    return guardar_jsonl(evento, nombre_archivo)


def simular_trafico(cantidad_eventos):
    """
    Generates and appends N simulated network traffic events to Network_Logs.jsonl.

    Flow: loop N times -> generar_ip() -> crear_evento_red(src, 192.168.1.1) -> guardar_log_jsonl().
    Why: Writes inside the loop so generated logs persist immediately per event.
    """
    print(f"Iniciando simulación de {cantidad_eventos} eventos de red...")

    for _ in range(cantidad_eventos):
        ip_src = generar_ip()
        ip_dst = "192.168.1.1"

        evento = crear_evento_red(ip_src, ip_dst)
        guardar_log_jsonl(evento)

    print(f"¡Simulación completada! Se guardaron los registros en '{ARCHIVO_LOG}'.")


def leer_logs_bloqueados(nombre_archivo=ARCHIVO_LOG):
    """
    Reads Network_Logs.jsonl and returns only events with estado == "BLOQUEADO".

    Flow: read lines -> json.loads() -> filter estado=="BLOQUEADO" -> print & return list.
    Why: Uses .get("estado") safely so non-traffic records without "estado" never raise KeyError.
    """
    registros_bloqueados = []

    try:
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea:
                    continue
                evento = json.loads(linea)
                if evento.get("estado") == "BLOQUEADO":
                    registros_bloqueados.append(evento)
    except FileNotFoundError:
        print(f"El archivo '{nombre_archivo}' no existe todavía.")
        return []

    print("=== EVENTOS BLOQUEADOS ===")
    if not registros_bloqueados:
        print("No hay eventos bloqueados.")
    else:
        for evento in registros_bloqueados:
            print(evento)

    return registros_bloqueados
