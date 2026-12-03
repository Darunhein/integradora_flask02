"""
Discovered-device inventory module (Flask version); reads Inventario_Red.jsonl.
"""
from collections import Counter
import ipaddress
import json

from Output import ARCHIVO_INVENTARIO

def _clave_ip(reg):
    """
    Converts a record's IP string into an IPv4Address sort key.

    Flow: record dict -> ipaddress.IPv4Address(ip) -> sortable object (0.0.0.0 on error).
    Why: Numeric IP sorting puts 192.168.1.2 before 192.168.1.10 (unlike string sort).
    """
    try:
        return ipaddress.IPv4Address(reg.get("ip", "0.0.0.0"))
    except ValueError:
        return ipaddress.IPv4Address("0.0.0.0")

def leer_inventario(nombre_archivo=ARCHIVO_INVENTARIO):
    """
    Reads Inventario_Red.jsonl line by line, filters hosts, and sorts by IPv4.

    Flow: open file -> parse JSON lines -> keep tipo=="host_descubierto" -> sort -> list.
    Why: JSONL requires line-by-line parsing; sorting happens once before returning.
    """
    registros = []

    # TODO (alumno):
    # 1. Filtrar solo registros con tipo == "host_descubierto".
    # 2. Contar cuántos tienen estado "activo".
    # 3. Ordenar por IP antes de devolver la lista.
    # BEFORE: Returned all records unsorted with no active-host counter.
    # AFTER:  Filters tipo == "host_descubierto", sorts by _clave_ip(), and adds contar_activos().

    try:
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea:
                    continue
                try: 
                    registro = json.loads(linea)
                except json.JSONDecodeError:
                    continue
                if registro.get("tipo") in {"host_descubierto", "ip_configurada"}:
                    registros.append(registro)
    except FileNotFoundError:
        return []

    registros.sort(key=_clave_ip)
    return registros

def contar_activos(registros): 
    """
    Counts how many inventory records have estado == "activo".

    Flow: list of dicts -> generator sum over matching records -> int.
    Why: Keeps leer_inventario() returning a plain list while providing the active count.
    """
    return sum(1 for r in registros if r.get("estado") == "activo")

def ver_inventario(buscar_ip=""):
    """
    Loads inventory, marks duplicate IPs, and optionally filters by IP substring.

    Flow: leer_inventario() -> Counter on IPs -> tag "duplicado" -> filter by buscar_ip -> list.
    Why: Marking duplicates before filtering ensures a filtered IP still shows as duplicated.
    """
    # TODO (alumno):
    # 1. Agregar búsqueda por IP (parámetro opcional desde Flask).
    # 2. Marcar dispositivos duplicados (misma IP más de una vez).
    # BEFORE: Simply returned leer_inventario() with no search or duplicate detection.
    # AFTER:  Flags item["duplicado"] via Counter and filters by buscar_ip when provided.
    registros = leer_inventario()
    conteo_ips = Counter(r.get("ip", "") for r in registros)
    for r in registros:
        r["duplicado"] = conteo_ips.get(r.get("ip", ""), 0) > 1

    buscar_ip = (buscar_ip or "").strip()
    if buscar_ip:
        registros = [r for r in registros if buscar_ip in r.get("ip", "")]
    
    return registros
