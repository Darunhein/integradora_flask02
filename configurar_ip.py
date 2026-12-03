"""
Simulated IP configuration module (never modifies real lab network settings).
"""
import ipaddress
from datetime import datetime
import socket

from Output import ARCHIVO_LOG, guardar_jsonl, guardar_en_inventario

def _es_ipv4_valida(valor, es_mascara="255.255.255.0"):
   """
   Validates an IPv4 address (and netmask) using Python's ipaddress module.

   Flow: string -> IPv4Address + IPv4Network check -> True/False.
   Why: ipaddress rejects out-of-range octets (e.g. 999.x.x.x) that simple regexes allow.
   """
   try:
        if es_mascara:
            ipaddress.IPv4Network(f"0.0.0.0/{valor}", strict=False)
        else:
            ipaddress.IPv4Address(valor)
        return True
   except ValueError:
      return False

def _ejemplo_cambio_real_comentado():
    """
    Commented reference showing the real Windows netsh command (never executed).

    Flow: No inputs, no side effects (body is commented out + pass).
    Why: Keeps the real command visible for study without risking lab connectivity.
    """
    # COMANDO REAL (NO DESCOMENTAR EN LABORATORIO):
    # import subprocess
    # subprocess.run([
    #     "netsh", "interface", "ip", "set", "address",
    #     f"name={interfaz}", "static", nueva_ip, mascara, gateway
    # ], check=True)
    pass


def configurar_ip_simulada(
    interfaz="Ethernet",
    nueva_ip="192.168.1.50",
    mascara="255.255.255.0",
    gateway="192.168.1.1",
):
    """
    Validates IP form fields, builds a simulated config log, and saves it to JSONL.

    Flow: form strings -> clean & validate -> build record dict -> save to log & inventory -> dict.
    Why: Logs simulated steps safely without running system network commands.
    """
    interfaz = (interfaz or "Ethernet").strip()
    nueva_ip = (nueva_ip or "192.168.1.50").strip()
    mascara = (mascara or "255.255.255.0").strip()
    gateway = (gateway or "192.168.1.1").strip()

    # TODO (alumno):
    # 1. Validar que nueva_ip, mascara y gateway tengan formato IPv4.
    # 2. Devolver un error amigable si la validación falla (para flash()).
    # 3. Agregar al registro el hostname actual (socket.gethostname()).
    # BEFORE: Inputs were unvalidated, no error dict was returned, and hostname was omitted.
    # AFTER:  _es_ipv4_valida() checks fields, returns {"Error": ...} on failure, and adds "hostname".

    _ejemplo_cambio_real_comentado()

    for name, valor,es_mask in [
        ("Nueva IP", nueva_ip, False), 
        ("Máscara", mascara, True), 
        ("Gateway", gateway, False)
    ]:
        if not _es_ipv4_valida(valor, es_mascara=es_mask):
            return {"Error": f"El campo '{name}' ({valor}) no tiene una IPv4 valida."}

    registro = {
        "timestamp": datetime.now().isoformat(),
        "tipo": "configuracion_ip_simulada",
        "interfaz": interfaz,
        "ip": nueva_ip,
        "mascara": mascara,
        "gateway": gateway,
        "resultado": "simulado",
        "aviso": "No ejecutar en equipos del laboratorio",
        "pasos": [
            f"Seleccionando interfaz: {interfaz}",
            f"Asignando IP estática: {nueva_ip}",
            f"Aplicando máscara: {mascara}",
            f"Configurando gateway: {gateway}",
        ],
        "hostname": socket.gethostname(),
    }

    guardar_jsonl(registro, ARCHIVO_LOG)

    # TODO (alumno): también guardar un resumen en Inventario_Red.jsonl.
    # BEFORE: Only wrote the simulated IP change to Network_Logs.jsonl.
    # AFTER:  Also writes an "ip_configurada" summary record via guardar_en_inventario().
    guardar_en_inventario({
      "timestamp": registro["timestamp"],
      "tipo": "ip_configurada",
      "interfaz": interfaz,
      "ip": nueva_ip,
      "estado": "simulado",
    })

    return registro
