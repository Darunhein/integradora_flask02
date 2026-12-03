"""
Inventario de dispositivos descubiertos (versión Flask).

Propósito:
Leer Inventario_Red.jsonl y devolver los datos para mostrarlos
en templates/dispositivos.html.
"""
from collections import Counter
import ipaddress
import json

# ARCHIVO_INVENTARIO es la ruta absoluta a Inventario_Red.jsonl,
# definida en Output.py para que todos los módulos usen el mismo archivo.
from Output import ARCHIVO_INVENTARIO

def _clave_ip(reg):
    try:
        return ipaddress.IPv4Address(reg.get("ip", "0.0.0.0"))
    except ValueError:
        return ipaddress.IPv4Address("0.0.0.0")

def leer_inventario(nombre_archivo=ARCHIVO_INVENTARIO):
    """
    Abre el archivo de inventario JSONL y convierte cada línea JSON en un
    dict Python, devolviendo todos los registros como una lista.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Se abre el archivo en modo lectura.
    2. Se itera línea por línea: cada línea es un registro JSON independiente.
    3. .strip() elimina el salto de línea "\\n" al final de cada línea.
    4. Las líneas en blanco se omiten (pueden quedar al final del archivo).
    5. json.loads() convierte la cadena JSON a un dict Python y lo agrega
       a la lista "registros".
    6. Si el archivo no existe (primera vez que se usa la app o no se ha
       escaneado nada aún), se devuelve una lista vacía sin lanzar error.
    7. Se devuelve la lista completa de registros.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    JSONL se lee línea a línea porque el archivo completo no es un JSON
    válido: es una secuencia de JSONs separados por saltos de línea.
    El valor por defecto del parámetro permite llamar a la función sin
    argumentos en el uso normal, pero también facilita pruebas con otro
    archivo (patrón de inyección de dependencia).

    Parámetros:
    nombre_archivo (str): Ruta del archivo Inventario_Red.jsonl.

    Salida:
    list: Lista de diccionarios (un registro por línea).
    """
    registros = []

    # TODO (alumno):
    # 1. Filtrar solo registros con tipo == "host_descubierto".
    # 2. Contar cuántos tienen estado "activo".
    # 3. Ordenar por IP antes de devolver la lista.

    try:
        # "r" = modo lectura. encoding="utf-8" es necesario para leer
        # correctamente los caracteres especiales guardados con guardar_jsonl.
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                # Elimina el salto de línea "\n" (y espacios extra) al final.
                linea = linea.strip()
                # Líneas en blanco se omiten para no pasar "" a json.loads().
                if not linea:
                    continue
                # json.loads() convierte la cadena JSON a dict Python.
                registro = json.loads(linea)
                if registro.get("tipo") == "host_descubierto":
                    registros.append(registro)
    except FileNotFoundError:
        # El archivo no existe aún: se devuelve lista vacía sin romper la app.
        return []

    registros.sort(key=_clave_ip)
    return registros

def contar_activos(registros): 
    return sum(1 for r in registros if r.get("estado") == "activo")

def ver_inventario(buscar_ip=""):
    """
    Interfaz pública que Flask (en menu.py) llama para obtener el inventario
    completo y pasarlo al template HTML como variable "inventario".

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Flask llama ver_inventario() en cada petición GET a /dispositivos.
    2. Esta función llama a leer_inventario() que hace el trabajo real.
    3. La lista de registros se devuelve a Flask.
    4. Flask la pasa al template como inventario=lista.
    5. El template la itera con {% for item in inventario %} y muestra
       cada host en una fila de la tabla HTML.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Tener ver_inventario() como función separada (en lugar de llamar
    leer_inventario() directamente desde menu.py) crea un punto de extensión:
    si en el futuro se quiere filtrar, ordenar o paginar, se modifica solo
    esta función sin tocar menu.py ni leer_inventario().

    Parámetros:
    Ninguno.

    Salida:
    list: Registros del inventario (lista de dicts).
    """
    # TODO (alumno):
    # 1. Agregar búsqueda por IP (parámetro opcional desde Flask).
    # 2. Marcar dispositivos duplicados (misma IP más de una vez).
    registros = leer_inventario()
    conteo_ips = Counter(r.get("ip", "") for r in registros)
    for r in registros:
        r["duplicado"] = conteo_ips.get(r.get("ip", ""), 0) > 1

    buscar_ip = (buscar_ip or "").strip()
    if buscar_ip:
        registros = [r for r in registros if buscar_ip in r.get("ip", "")]
    
    return registros
