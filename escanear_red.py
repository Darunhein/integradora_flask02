"""
Escaneo / mapeo de red (versión Flask).

Propósito:
Descubrir hosts en la red local (de forma simulada o real) y registrar
los resultados en Inventario_Red.jsonl a través de Output.py.
Los datos se muestran en HTML, no en consola.
"""

import random
from datetime import datetime

from Output import guardar_en_inventario


def generar_host_simulado(indice):
    """
    Crea un diccionario con datos ficticios de un host de red.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    indice (int): Número de host dentro del escaneo actual.

    Salida:
    dict: Datos mínimos del host descubierto.
    """
    # TODO (alumno):
    # 1. Reemplazar esta IP ficticia por una generada a partir del
    #    prefijo de tu red local (ej. 192.168.1.X).
    # 2. Agregar campos: mac, hostname, puerto_abierto, latencia_ms.
    # 3. Usar random.choice para variar el estado (activo/inactivo).
    return {
        "timestamp": datetime.now().isoformat(),
        "tipo": "host_descubierto",
        "indice": indice,
        "ip": f"192.168.1.{random.randint(2, 254)}",
        "estado": "activo",
    }


def escanear_red(cantidad=3):
    """
    Simula el descubrimiento de hosts y guarda cada hallazgo.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    cantidad (int): Número de hosts a simular (viene del formulario HTML).

    Salida:
    list: Lista de hosts "descubiertos" en esta ejecución.
    """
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

    hosts = []
    for i in range(1, cantidad + 1):
        host = generar_host_simulado(i)
        hosts.append(host)
        guardar_en_inventario(host)

    return hosts
