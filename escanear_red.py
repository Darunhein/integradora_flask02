"""
Escaneo / mapeo de red (versión Flask).

Propósito:
Descubrir hosts en la red local (de forma simulada o real) y registrar
los resultados en Inventario_Red.jsonl a través de Output.py.
Los datos se muestran en HTML, no en consola.
"""

from unittest import expectedFailure
from datetime import datetime
from generador_logs import obtener_ip_local
import random
import ipaddress
import re
import platform, subprocess

# guardar_en_inventario escribe en Inventario_Red.jsonl (no en el log general).
from Output import guardar_en_inventario


def generar_host_simulado(indice, prefijo=".".join(obtener_ip_local().split(".")[:3]) + ".0/24"):
    """
    Fabricates a dict with fictitious data of a network host
    Makes no real connection to the network; everything is invented with random.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Recibe un número entero "indice" (1, 2, 3...) que identifica la
       posición del host dentro del escaneo actual.
    2. Genera una IP aleatoria en el rango 192.168.1.2 - 192.168.1.254
       usando random.randint(2, 254). Se excluye .0 (red) y .1 (gateway).
    3. Fija el estado como "activo" (en una versión real dependería del ping).
    4. Agrega un timestamp con la hora exacta de creación.
    5. Devuelve el dict sin guardarlo aún (eso lo hace escanear_red).

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Separar la CREACIÓN del host (esta función) del GUARDADO (escanear_red)
    sigue el principio de responsabilidad única: si mañana se quiere hacer
    un ping real, solo se modifica esta función; el guardado no cambia.

    Parámetros:
    indice (int): Número de host dentro del escaneo actual.

    Salida:
    dict: Datos mínimos del host descubierto (simulado).
    """
    # TODO (alumno):
    # 1. Reemplazar esta IP ficticia por una generada a partir del
    #    prefijo de tu red local (ej. 192.168.1.X).
    # 2. Agregar campos: mac, hostname, puerto_abierto, latencia_ms.
    # 3. Usar random.choice para variar el estado (activo/inactivo).
    mac = ":".join(f"{random.randit(0, 255):02x}"for _ in range(6))
    return {
        # Hora actual en formato ISO 8601, p. ej. "2026-11-23T14:05:30.123456".
        "timestamp": datetime.now().isoformat(),
        # Etiqueta fija que permite filtrar este tipo de registro en el inventario.
        "tipo": "host_descubierto",
        # Número de orden del host en este escaneo (1, 2, 3...).
        "indice": indice,
        # IP aleatoria en el rango privado 192.168.1.2 – 192.168.1.254.
        # random.randint(a, b) incluye ambos extremos.
        "ip": f"192.168.1.{random.randint(2, 254)}",

        "mac": mac,
        "hostname": f"host-{indice}.local",
        "puerto_abierto": random.choice([22, 80, 443, 445, 3389]),
        "latencia_ms": round(random.uniform(0.5, 45.0), 2),
        # En un escaneo real este campo dependería de si el host respondió al ping.
        "estado": random.choice(["activo","inactivo"]),
    }


def hacer_ping(ip):
    es_win = platform.system.lower() == "windows"
    cmd = ["ping", "-n", "1", "-w", "300", ip] if es_win else ["ping", "-c", "1", "-w", "1", ip]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return res.returncode == 0

def escanear_red(cantidad=3, rango=".".join(obtener_ip_local().split(".")[:3]) + ".0/24"):

    """
    Coordina la generación de N hosts simulados y su persistencia en
    Inventario_Red.jsonl. Devuelve la lista de hosts para mostrarla en HTML.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Flask llama esta función con el número de hosts que el usuario
       escribió en el formulario HTML (campo "cantidad").
    2. Se convierte "cantidad" a entero porque viene como texto desde el form.
       Si la conversión falla (texto no numérico) o es menor que 1,
       se usa el valor seguro por defecto.
    3. Se itera de 1 a cantidad (inclusive) generando un host por iteración.
    4. Cada host se agrega a la lista "hosts" Y se guarda inmediatamente en
       Inventario_Red.jsonl con guardar_en_inventario().
    5. Al terminar se devuelve la lista completa para que Flask la pase al
       template HTML y la muestre en pantalla.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Guardar cada host dentro del bucle (y no al final) garantiza que si
    ocurre un error en la iteración N, los hosts 1..N-1 ya quedaron
    persistidos y no se pierden. La conversión defensiva de "cantidad" es
    necesaria porque los datos de formularios HTML siempre llegan como str.

    Parámetros:
    cantidad (int | str): Número de hosts a simular (viene del formulario HTML).

    Salida:
    list: Lista de dicts de hosts "descubiertos" en esta ejecución.
    """

    if not re.match(r"^(\d{1,3}\.){3}\d{1,3}/(3[0-2]|[12]?\d)$", rango.strip()):
        return []
    try:
        red = ipaddress.ip_network(rango.strip(), strict=False)
    except ValueError:
        return []

    # El valor viene del formulario como cadena (p. ej. "3").
    # int() lo convierte; si es inválido (p. ej. "abc"), usamos 3 por defecto.
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        cantidad = 3

    # Mínimo un host para que el escaneo tenga sentido.
    if cantidad < 1:
        cantidad = 1

    # TODO (alumno):
    # 1. Recibir también el rango de red desde el formulario HTML.
    # 2. Validar el formato del rango con expresiones regulares (re).
    # 3. Investigar ping real con subprocess (solo con autorización).
    # 4. Solo guardar hosts que respondan al ping.

    hosts = []
    # range(1, cantidad + 1) genera los índices 1, 2, 3, ..., cantidad.
    for i in range(1, cantidad + 1):
        # Genera el dict del host con datos aleatorios.
        host = generar_host_simulado(i)
        # Agrega el host a la lista de retorno para mostrarlo en HTML.
        hosts.append(host)
        # Persiste el host en Inventario_Red.jsonl inmediatamente.
        guardar_en_inventario(host)

    # Devuelve la lista para que Flask la pase al template como variable.
    return hosts
