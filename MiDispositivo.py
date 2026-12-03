import platform
import socket
import subprocess
import uuid
from datetime import datetime

# Importa la ruta del archivo de log y la función de escritura JSONL.
from Output import ARCHIVO_LOG, guardar_jsonl

# Intenta importar psutil (librería de sistema: CPU, RAM, discos, red).
# Si no está instalada, se asigna None y el código la omite más adelante.
try:
    import psutil
except ImportError:
    psutil = None


def guardar_info_dispositivo(jsonl_file=ARCHIVO_LOG, campos=None):
    """
    Recopila información técnica detallada del equipo local usando librerías
    estándar de Python (socket, platform, uuid) y opcionalmente psutil,
    luego persiste todos los datos en Network_Logs.jsonl.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Se construye el dict "data" con los campos base de la máquina:
       - timestamp: hora UTC de la captura (datetime.utcnow()).
       - hostname: nombre del equipo en la red (socket.gethostname()).
       - fqdn: nombre completamente cualificado (Fully Qualified Domain Name).
       - ip: IP del equipo obtenida a partir de su hostname.
       - mac: dirección MAC reconstruida desde el entero que devuelve uuid.getnode().
       - system/release/version/machine/processor/python_version: datos del SO.
    2. Si psutil está disponible, se añaden datos de hardware más detallados:
       - Número de núcleos de CPU (lógicos y físicos).
       - Memoria RAM total y disponible (en bytes).
       - Lista de particiones de disco (dispositivo, punto de montaje, tipo).
       - Diccionario de interfaces de red con sus direcciones.
    3. Se llama a guardar_jsonl() para escribir el dict en el archivo JSONL.
    4. Se devuelve el dict para que Flask pueda usarlo si quiere mostrarlo.

    ── DETALLE TÉCNICO: construcción de la MAC ───────────────────────────
    uuid.getnode() devuelve la MAC como un entero de 48 bits.
    Por ejemplo: 0xAABBCCDDEEFF = 187723572702975.
    El loop range(40, -1, -8) genera los valores 40, 32, 24, 16, 8, 0.
    Cada valor es el desplazamiento de bits para extraer un byte:
      (entero >> 40) & 0xFF → byte más significativo (AA)
      (entero >> 32) & 0xFF → siguiente byte (BB)
      ... hasta (entero >> 0) & 0xFF → byte menos significativo (FF)
    ":".join(...) une los 6 bytes con ":" → "aa:bb:cc:dd:ee:ff".
    f"{...:02x}" formatea cada byte como hexadecimal de 2 dígitos en minúscula.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Se usa datetime.utcnow() (hora universal) para que el timestamp sea
    consistente en equipos con distintas zonas horarias. psutil se importa
    con try/except para que el módulo funcione aunque no esté instalado:
    simplemente omite los campos de hardware avanzados.

    Parámetros:
    jsonl_file (str): Ruta del archivo JSONL donde guardar (por defecto el log).

    Salida:
    dict: Todos los datos recopilados del dispositivo.
    """
    EQUIVALENCIAS = {
        "ip_local": "ip",
        "mac_address": "mac",
        "sistema_operativo": "system",
        "version_sistema": "release",
        "hostname": "hostname",
    }

    if campos is not None:
        permitidos = {EQUIVALENCIAS.get(c, c) for c in campos}
        data = {k: v for k, v in data.items() if k =="timestamp" or k in permitidos}
        
    # Bloque de datos base obtenidos con librerías estándar de Python.
    data = {
        # datetime.utcnow() devuelve la hora actual en UTC (sin zona horaria).
        # .isoformat() la convierte a cadena "2026-11-23T20:05:30.123456".
        "timestamp": datetime.utcnow().isoformat(),
        # Nombre del equipo en la red local (p. ej. "ASUSVivBookD").
        "hostname": socket.gethostname(),
        # Nombre completamente cualificado: "ASUSVivBookD.local" o similar.
        "fqdn": socket.getfqdn(),
        # Resuelve la IP del equipo usando su propio hostname como consulta.
        "ip": socket.gethostbyname(socket.gethostname()),
        # Reconstruye la dirección MAC desde el entero de 48 bits de uuid.getnode().
        # Ver detalle técnico en el docstring de arriba.
        "mac": ":".join(
            f"{(uuid.getnode() >> ele) & 0xff:02x}"
            for ele in range(40, -1, -8)
        ),
        # Nombre del sistema operativo: "Windows", "Linux" o "Darwin" (macOS).
        "system": platform.system(),
        # Versión del kernel o del SO: "11", "10.0.19045", etc.
        "release": platform.release(),
        # Cadena completa de versión con número de build.
        "version": platform.version(),
        # Arquitectura del procesador: "AMD64", "x86_64", "arm64", etc.
        "machine": platform.machine(),
        # Descripción textual del procesador.
        "processor": platform.processor(),
        # Versión de Python en ejecución: "3.11.5", etc.
        "python_version": platform.python_version(),
    }

    # Solo se ejecuta si psutil está instalado (import no falló al inicio).
    if psutil:
        # data.update() agrega nuevas claves al dict sin borrar las existentes.
        data.update({
            # Número total de hilos lógicos de CPU (incluye hyperthreading).
            "cpu_count_logical": psutil.cpu_count(),
            # Número de núcleos físicos reales (sin hyperthreading).
            "cpu_count_physical": psutil.cpu_count(logical=False),
            # Total de RAM instalada en bytes (p. ej. 8589934592 = 8 GB).
            "memory_total": psutil.virtual_memory().total,
            # RAM libre disponible en bytes en este momento.
            "memory_available": psutil.virtual_memory().available,
            # List comprehension: crea un dict por cada partición de disco.
            # psutil.disk_partitions() devuelve una lista de namedtuples.
            "disk_partitions": [
                {
                    "device": p.device,       # Nombre del dispositivo: "C:\\", "/dev/sda1"
                    "mountpoint": p.mountpoint, # Dónde está montado: "C:\\", "/"
                    "fstype": p.fstype,         # Sistema de archivos: "NTFS", "ext4"
                }
                for p in psutil.disk_partitions()
            ],
            # Dict comprehension: {nombre_interfaz: [lista_de_direcciones]}.
            # psutil.net_if_addrs() devuelve un dict de {interfaz: [namedtuples]}.
            # str(addr.address) convierte cada dirección (IP, MAC, IPv6) a cadena.
            "network_interfaces": {
                k: [str(addr.address) for addr in v]
                for k, v in psutil.net_if_addrs().items()
            },
        })

    # Convierte el dict a JSON y lo agrega al final del archivo JSONL.
    guardar_jsonl(data, jsonl_file)
    # Devuelve el dict para uso del llamador (p. ej. mostrarlo en HTML).
    return data


def guardar_comando_red(jsonl_file=ARCHIVO_LOG):
    """
    Detecta el sistema operativo y ejecuta el comando de diagnóstico de red
    correspondiente (ipconfig /all en Windows, ifconfig en Unix/Mac), captura
    su salida de texto y la guarda en Network_Logs.jsonl.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. platform.system() devuelve "Windows", "Linux" o "Darwin".
    2. Se ejecuta el comando apropiado con subprocess.run():
       - capture_output=True: captura stdout y stderr en lugar de mostrarlos.
       - text=True: devuelve la salida como cadena (no bytes).
       - encoding="utf-8", errors="ignore": maneja caracteres especiales
         de Windows sin lanzar error si hay bytes inválidos.
    3. La salida completa del comando (texto multilínea) se guarda en "salida".
    4. Se construye el dict con timestamp, nombre del comando y la salida.
    5. guardar_jsonl() lo persiste en el archivo JSONL.
    6. Se devuelve el dict.
    7. Si ocurre cualquier error (comando no encontrado, sin permiso, etc.),
       se captura la excepción, se guarda un registro de error y se devuelve.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    subprocess.run() es la forma moderna y segura de ejecutar comandos del
    sistema desde Python. capture_output=True evita que la salida del comando
    se imprima directamente en la terminal mezclada con la salida del servidor.
    El bloque try/except cubre el caso de equipos sin ipconfig/ifconfig o
    con permisos restringidos.

    Parámetros:
    jsonl_file (str): Ruta del archivo JSONL donde guardar (por defecto el log).

    Salida:
    dict: Registro con la salida del comando, o registro de error si falló.
    """
    # Detecta el sistema operativo para elegir el comando correcto.
    sistema = platform.system()

    try:
        if sistema == "Windows":
            # "ipconfig /all" muestra todas las interfaces de red con detalles.
            # capture_output=True evita que se imprima en la terminal del servidor.
            # errors="ignore" descarta bytes que no se puedan decodificar en UTF-8.
            resultado = subprocess.run(
                ["ipconfig", "/all"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
            )
            salida = resultado.stdout  # El texto completo que imprimiría en pantalla.
            comando = "ipconfig /all"
        else:
            # "ifconfig" es el equivalente en Linux y macOS.
            resultado = subprocess.run(
                ["ifconfig"],
                capture_output=True,
                text=True,
            )
            salida = resultado.stdout
            comando = "ifconfig"

        # Se construye el registro con la salida del comando.
        data = {
            "timestamp": datetime.utcnow().isoformat(),
            "command": comando,      # Nombre del comando ejecutado.
            "output": salida,        # Texto completo de salida (puede ser largo).
        }

        # Persiste el registro en el archivo JSONL.
        guardar_jsonl(data, jsonl_file)
        return data

    except Exception as e:
        # Si el comando falla (p. ej. no existe "ifconfig" en este equipo),
        # se guarda un registro de error en lugar de dejar la app sin respuesta.
        error = {
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e),  # str(e) convierte la excepción a texto legible.
        }
        guardar_jsonl(error, jsonl_file)
        return error
