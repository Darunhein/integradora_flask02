import json
import random
import re
import socket
import subprocess
import platform
from datetime import datetime

# Importa la ruta del archivo de log y la función de escritura JSONL.
from Output import ARCHIVO_LOG, guardar_jsonl


def obtener_ip_local():
    """
    Obtiene la IP local activa del equipo haciendo un "truco de socket":
    abre un socket UDP hacia Google DNS (8.8.8.8) sin enviar datos,
    y el sistema operativo asigna automáticamente la IP de salida correcta.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Se crea un socket UDP (AF_INET = IPv4, SOCK_DGRAM = UDP).
    2. s.connect(("8.8.8.8", 80)) NO envía ningún paquete real (UDP no
       tiene handshake). Solo le pide al SO que decida qué interfaz usaría
       para llegar a 8.8.8.8, y el SO asigna la IP de esa interfaz al socket.
    3. s.getsockname()[0] lee esa IP asignada (índice [0] = IP, [1] = puerto).
    4. El bloque "with" cierra el socket automáticamente al salir.
    5. Si falla (sin red), el primer except intenta socket.gethostbyname()
       como alternativa.
    6. Si eso también falla, se devuelve "127.0.0.1" (loopback, siempre existe).

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    socket.gethostbyname(socket.gethostname()) a veces devuelve 127.0.0.1
    en equipos con configuración de hosts mal hecha. El truco UDP es más
    confiable porque fuerza al SO a elegir la interfaz de red activa real.

    Parámetros:
    Ninguno.

    Salida:
    str: Dirección IPv4 local activa del equipo (p. ej. "192.168.1.50").
    """
    try:
        # Crea un socket UDP; "with" lo cierra automáticamente al terminar.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            # connect() en UDP no envía nada; solo pide al SO la ruta de salida.
            s.connect(("8.8.8.8", 80))
            # getsockname() devuelve (ip_local, puerto_local); [0] es la IP.
            return s.getsockname()[0]
    except Exception:
        try:
            # Alternativa: resolver el hostname del equipo a su IP.
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            # Último recurso: loopback, siempre disponible.
            return "127.0.0.1"


def obtener_gateway_red():
    """
    Detecta el sistema operativo y ejecuta el comando adecuado para obtener
    la dirección IP del gateway (puerta de enlace) predeterminado.
    Usa expresiones regulares para extraer la IP del texto de salida.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. platform.system().lower() devuelve "windows", "linux" o "darwin".
    2. Según el sistema, se ejecuta el comando de red correspondiente:
       - macOS:   "route -n get default"
       - Linux:   "ip route show default" o "route -n" (prueba los dos)
       - Windows: "ipconfig" (que incluye "Puerta de enlace predeterminada")
    3. subprocess.check_output() ejecuta el comando y devuelve su salida
       como cadena de texto.
    4. re.search() busca un patrón de IP ([0-9.]+) en el texto usando una
       expresión regular específica para cada sistema.
    5. Si encuentra una coincidencia, .group(1) extrae el primer grupo de
       captura (la IP del gateway).
    6. Si nada funciona (sin red, sin comando, sin coincidencia), devuelve
       la cadena "No disponible".

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    No existe una librería estándar de Python que lea el gateway de forma
    directa en todos los sistemas. Por eso se recurre a los comandos del SO
    y se parsea su salida con regex. Cada SO tiene un formato distinto,
    de ahí el bloque if/elif/elif por sistema.

    Parámetros:
    Ninguno.

    Salida:
    str: Dirección IP del gateway (p. ej. "192.168.1.1") o "No disponible".
    """
    # platform.system().lower() convierte a minúsculas para comparaciones seguras.
    sistema = platform.system().lower()

    try:
        if sistema == "darwin":
            # macOS: "route -n get default" muestra la ruta por defecto.
            # stderr=subprocess.STDOUT mezcla stderr con stdout en la captura.
            salida = subprocess.check_output(
                ["route", "-n", "get", "default"],
                text=True,
                stderr=subprocess.STDOUT,
            )
            # Busca "gateway: X.X.X.X" en la salida. \\s+ = uno o más espacios.
            # ([0-9.]+) = grupo de captura de dígitos y puntos = la IP.
            coincidencia = re.search(r"gateway:\s+([0-9.]+)", salida)
            if coincidencia:
                return coincidencia.group(1)  # Devuelve solo la IP capturada.

        elif sistema == "linux":
            # Linux tiene dos herramientas posibles: "ip" (moderna) o "route" (clásica).
            # Se prueban en orden; si la primera falla, se intenta la segunda.
            for comando in (["ip", "route", "show", "default"], ["route", "-n"]):
                try:
                    salida = subprocess.check_output(
                        comando, text=True, stderr=subprocess.STDOUT
                    )
                    # (?:default|0\.0\.0\.0) = no-captura: "default" o "0.0.0.0".
                    # \\s+ = espacio(s). ([0-9.]+) = captura la IP siguiente.
                    coincidencia = re.search(
                        r"(?:default|0\.0\.0\.0)\s+([0-9.]+)", salida
                    )
                    if coincidencia:
                        return coincidencia.group(1)
                except Exception:
                    continue  # Si este comando falla, prueba el siguiente.

        elif sistema == "windows":
            # ipconfig muestra "Puerta de enlace predeterminada . . . : X.X.X.X"
            salida = subprocess.check_output(
                ["ipconfig"], text=True, stderr=subprocess.STDOUT
            )
            # "Predeterminado.*?:" captura variaciones del texto del campo.
            # re.IGNORECASE ignora mayúsculas/minúsculas para robustez.
            coincidencia = re.search(
                r"Predeterminado.*?:\s*([0-9.]+)", salida, re.IGNORECASE
            )
            if coincidencia:
                return coincidencia.group(1)
    except Exception:
        # Captura cualquier error inesperado y cae al valor por defecto.
        pass

    # Si ninguna estrategia funcionó, se devuelve este texto de fallback.
    return "No disponible"


def obtener_mac_red():
    """
    Detecta el sistema operativo y ejecuta el comando apropiado para obtener
    la dirección MAC de la interfaz de red principal, parseando la salida
    con una expresión regular.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. platform.system().lower() identifica el SO.
    2. Se ejecuta el comando de red del sistema:
       - macOS:   "ifconfig -a" → busca "ether XX:XX:XX:XX:XX:XX"
       - Linux:   "ip link"     → busca "link/ether XX:XX:XX:XX:XX:XX"
       - Windows: "ipconfig /all" → busca "Dirección física . . . : XX-XX-..."
    3. re.search() extrae la MAC con un patrón de captura específico.
    4. Si encuentra coincidencia, devuelve el texto capturado.
    5. Si algo falla, devuelve "No disponible".

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Similar a obtener_gateway_red(): no hay API estándar de Python para la
    MAC en todos los sistemas sin librerías externas. Los comandos del SO son
    la forma más confiable. Cada sistema tiene un formato de salida distinto
    para la dirección física, de ahí los patrones regex diferentes.

    Parámetros:
    Ninguno.

    Salida:
    str: Dirección MAC (p. ej. "AA:BB:CC:DD:EE:FF") o "No disponible".
    """
    sistema = platform.system().lower()

    try:
        if sistema == "darwin":
            # ifconfig -a muestra todas las interfaces; "ether" precede a la MAC.
            salida = subprocess.check_output(
                ["ifconfig", "-a"], text=True, stderr=subprocess.STDOUT
            )
            # ([0-9A-Fa-f:]+) captura la MAC en formato AA:BB:CC:DD:EE:FF.
            coincidencia = re.search(r"ether\s+([0-9A-Fa-f:]+)", salida)
            if coincidencia:
                return coincidencia.group(1)

        elif sistema == "linux":
            # "ip link" muestra interfaces de red; "link/ether" precede a la MAC.
            salida = subprocess.check_output(
                ["ip", "link"], text=True, stderr=subprocess.STDOUT
            )
            coincidencia = re.search(r"link/ether\s+([0-9A-Fa-f:]+)", salida)
            if coincidencia:
                return coincidencia.group(1)

        elif sistema == "windows":
            # "ipconfig /all" incluye "Dirección física . . . . . : AA-BB-CC-DD-EE-FF".
            salida = subprocess.check_output(
                ["ipconfig", "/all"], text=True, stderr=subprocess.STDOUT
            )
            # Direcci[oó]n y f[ií]sica manejan posibles variantes de codificación
            # donde la vocal acentuada puede aparecer de distintas formas.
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
    Reúne los datos más relevantes de la red del equipo llamando a las tres
    funciones auxiliares y devuelve todo en un único diccionario.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. socket.gethostname() obtiene el nombre del equipo.
    2. obtener_ip_local() obtiene la IP de la interfaz activa.
    3. obtener_gateway_red() obtiene la IP del router/gateway.
    4. obtener_mac_red() obtiene la dirección MAC.
    5. platform.system() devuelve "Windows", "Linux" o "Darwin".
    6. platform.release() devuelve la versión del SO ("11", "10.0.19045"...).
    7. Todo se empaqueta en un dict y se devuelve.
    8. Flask (en menu.py) llama esta función y pasa el dict al template HTML
       como la variable "info_red".
    9. El template lo muestra en la lista de definición <dl>/<dt>/<dd>.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Centralizar la información de red en un solo dict facilita tanto la
    presentación en HTML (un solo for loop) como el guardado en JSONL
    (el mismo dict se pasa a guardar_jsonl directamente). La separación
    en funciones pequeñas (ip, gateway, mac) permite actualizar cada
    pieza sin romper las demás.

    Parámetros:
    Ninguno.

    Salida:
    dict: Hostname, IP local, gateway, MAC, sistema operativo y versión.
    """
    return {
        "hostname": socket.gethostname(),
        "ip_local": obtener_ip_local(),       # IP de la interfaz activa real.
        "gateway": obtener_gateway_red(),     # IP del router/gateway.
        "mac_address": obtener_mac_red(),     # Dirección física de la tarjeta de red.
        "sistema_operativo": platform.system(),  # "Windows", "Linux", "Darwin".
        "version_sistema": platform.release(),   # "11", "10.15.7", "5.15.0", etc.
    }


def mostrar_info_red():
    """
    Versión de consola de obtener_info_red(): obtiene el dict de red y lo
    imprime en la terminal con un formato legible. Solo se usa en la versión
    de consola del proyecto (no en la web Flask).

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Llama a obtener_info_red() para obtener el dict.
    2. Imprime una cabecera "=== INFORMACIÓN DE RED ===".
    3. Itera los pares (clave, valor) del dict e imprime cada uno.
    4. Devuelve el dict por si el llamador lo quiere usar programáticamente.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Separar "obtener" de "mostrar" sigue el principio de responsabilidad
    única. La versión Flask nunca llama mostrar_info_red(); usa directamente
    obtener_info_red() y pasa el resultado al template HTML.

    Parámetros:
    Ninguno.

    Salida:
    dict: Mismo dict que devuelve obtener_info_red().
    """
    info = obtener_info_red()
    print("=== INFORMACIÓN DE RED ===")
    # .items() devuelve pares (clave, valor); el for los desempaqueta.
    for clave, valor in info.items():
        print(f"{clave}: {valor}")
    return info


def generar_ip():
    """
    Genera una dirección IPv4 aleatoria y ficticia usando cuatro enteros
    aleatorios en los rangos válidos de cada octeto.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. random.randint(1, 223) genera el primer octeto (1–223 evita rangos
       reservados: 0 = red, 224–255 = multicast/reservado).
    2. Los octetos 2 y 3 van de 0 a 255.
    3. El octeto 4 va de 1 a 254 (0 = dirección de red, 255 = broadcast).
    4. Se unen con "." usando f-string y se devuelve la cadena "X.X.X.X".

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Se usa para generar IPs de origen aleatorias en simular_trafico(),
    imitando el comportamiento de distintas máquinas en la red. Los rangos
    se eligieron para evitar valores que nunca serían IPs de host válidas.

    Parámetros:
    Ninguno.

    Salida:
    str: Dirección IPv4 ficticia en formato "X.X.X.X".
    """
    return (
        f"{random.randint(1, 223)}.{random.randint(0, 255)}."
        f"{random.randint(0, 255)}.{random.randint(1, 254)}"
    )


def crear_evento_red(ip_origen, ip_destino):
    """
    Construye un diccionario que representa un evento de tráfico de red
    simulado, con todos los campos aleatorios excepto las IPs que recibe.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Recibe la IP de origen y la de destino como parámetros.
    2. Define listas de posibles valores para puerto, estado y protocolo.
    3. random.choice() selecciona un elemento al azar de cada lista.
    4. random.randint(64, 4096) genera el tamaño del paquete en bytes.
       64 bytes es el tamaño mínimo de un frame Ethernet; 4096 es un
       valor razonable para tráfico típico.
    5. Se devuelve el dict sin guardarlo aún (simular_trafico lo guarda).

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Separar la creación del evento (esta función) del guardado (simular_trafico)
    facilita las pruebas: se puede crear eventos sin escribir al disco.
    Los puertos elegidos (80, 443, 22, 53, 8080) son los más comunes en
    redes reales, haciendo el simulador más realista.

    Parámetros:
    ip_origen (str): IP de la máquina que envía los datos.
    ip_destino (str): IP del servidor o equipo receptor.

    Salida:
    dict: Evento de red con timestamp, IPs, puerto, protocolo, bytes y estado.
    """
    # Listas de valores posibles para los campos aleatorios del evento.
    puertos_comunes = [80, 443, 22, 53, 8080]  # HTTP, HTTPS, SSH, DNS, HTTP-alt.
    estados = ["PERMITIDO", "BLOQUEADO", "SOSPECHOSO"]  # Estados del firewall simulado.
    protocolos = ["TCP", "UDP"]  # Los dos protocolos de transporte más usados.

    evento = {
        # Hora exacta del evento simulado en formato ISO 8601.
        "timestamp": datetime.now().isoformat(),
        "ip_origen": ip_origen,
        "ip_destino": ip_destino,
        # random.choice() selecciona un elemento al azar de la lista.
        "puerto_destino": random.choice(puertos_comunes),
        "protocolo": random.choice(protocolos),
        # random.randint(a, b) incluye ambos extremos. 64 bytes = frame mínimo.
        "bytes_enviados": random.randint(64, 4096),
        # Estado que un firewall real asignaría al paquete.
        "estado": random.choice(estados),
    }
    return evento


def guardar_log_jsonl(evento, nombre_archivo=ARCHIVO_LOG):
    """
    Thin wrapper (envoltura delgada) sobre guardar_jsonl() de Output.py.
    Existe para que el nombre de la función en este módulo sea descriptivo
    del dominio ("log de red") en lugar de genérico ("jsonl").

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Recibe el dict del evento y la ruta del archivo (opcional).
    2. Delega directamente en guardar_jsonl() de Output.py.
    3. Devuelve el bool que guardar_jsonl() retorna (True/False).

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    "Wrapper" es un patrón común: se expone una función con nombre de
    dominio específico pero se reutiliza la implementación de bajo nivel.
    Si en el futuro se quiere añadir lógica de log (p. ej. validación del
    evento antes de guardar), se modifica solo esta función.

    Parámetros:
    evento (dict): Diccionario con el evento a registrar.
    nombre_archivo (str): Ruta del archivo .jsonl donde se guardará.

    Salida:
    bool: True si la escritura fue exitosa, False en caso de error.
    """
    # Delega completamente en guardar_jsonl() de Output.py.
    return guardar_jsonl(evento, nombre_archivo)


def simular_trafico(cantidad_eventos):
    """
    Coordina la generación y persistencia de N eventos de tráfico de red
    simulado. Es el orquestador principal del módulo de tráfico.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Flask llama esta función con el número de eventos del formulario HTML.
    2. Se imprime un mensaje de inicio en la terminal del servidor.
    3. Se itera cantidad_eventos veces (el guión bajo _ indica que el índice
       del bucle no se usa dentro del cuerpo).
    4. En cada iteración:
       a. generar_ip() crea una IP de origen aleatoria.
       b. ip_dst es fija: "192.168.1.1" (simula el router/gateway).
       c. crear_evento_red() construye el dict del evento.
       d. guardar_log_jsonl() lo escribe en Network_Logs.jsonl.
    5. Se imprime un mensaje de fin con el nombre del archivo.
    6. No devuelve nada (None implícito). Flask obtiene los bloqueados
       llamando después a leer_logs_bloqueados() si lo necesita.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Usar _ como variable de bucle es convención de Python para indicar
    "no me importa este valor". Fijar el destino a 192.168.1.1 simula
    tráfico hacia el gateway, el escenario más común en una red local.
    Cada evento se guarda inmediatamente en el bucle para no perder datos
    si ocurre un error a mitad de la simulación.

    Parámetros:
    cantidad_eventos (int): Número de eventos de tráfico a generar.

    Salida:
    None
    """
    print(f"Iniciando simulación de {cantidad_eventos} eventos de red...")

    # El guión bajo _ es convención: el índice de iteración no se usa.
    for _ in range(cantidad_eventos):
        # IP de origen aleatoria (simula distintas máquinas de la red).
        ip_src = generar_ip()
        # IP destino fija: simula el tráfico hacia el router.
        ip_dst = "192.168.1.1"

        # Crea el dict del evento con todos los campos aleatorios.
        evento = crear_evento_red(ip_src, ip_dst)
        # Persiste el evento en Network_Logs.jsonl.
        guardar_log_jsonl(evento)

    print(f"¡Simulación completada! Se guardaron los registros en '{ARCHIVO_LOG}'.")


def leer_logs_bloqueados(nombre_archivo=ARCHIVO_LOG):
    """
    Lee el archivo de log y devuelve solo los eventos cuyo campo "estado"
    es exactamente "BLOQUEADO" (en mayúsculas, como los genera crear_evento_red).

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Se abre el archivo de log en modo lectura.
    2. Se itera línea por línea: cada línea es un JSON independiente.
    3. .strip() elimina el salto de línea final.
    4. Las líneas en blanco se omiten.
    5. json.loads() convierte la cadena JSON a dict Python.
    6. evento.get("estado") == "BLOQUEADO" filtra solo los bloqueados.
    7. Los eventos filtrados se acumulan en la lista "registros_bloqueados".
    8. Se imprime el resumen en consola (para la versión terminal del proyecto).
    9. Si el archivo no existe, se imprime un mensaje y se devuelve lista vacía.
    10. Se devuelve la lista de eventos bloqueados para que Flask la use.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Leer solo los BLOQUEADOS (en lugar de todos los eventos) evita cargar
    datos innecesarios en memoria cuando el log es grande. .get("estado")
    es más seguro que ["estado"] porque devuelve None en lugar de KeyError
    si el campo no existe en un registro de otro tipo (incidencia, dispositivo).

    Parámetros:
    nombre_archivo (str): Ruta del archivo .jsonl a revisar.

    Salida:
    list: Lista de dicts de eventos con estado "BLOQUEADO".
    """
    registros_bloqueados = []

    try:
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                # Omitir líneas vacías para no causar error en json.loads.
                if not linea:
                    continue
                # Convierte la línea JSON a dict Python.
                evento = json.loads(linea)
                # Filtra solo los eventos marcados como BLOQUEADO.
                # .get() devuelve None si "estado" no existe, evitando KeyError.
                if evento.get("estado") == "BLOQUEADO":
                    registros_bloqueados.append(evento)
    except FileNotFoundError:
        # El archivo no existe aún: informa en consola y devuelve lista vacía.
        print(f"El archivo '{nombre_archivo}' no existe todavía.")
        return []

    # Imprime el resumen en consola (modo terminal del proyecto).
    print("=== EVENTOS BLOQUEADOS ===")
    if not registros_bloqueados:
        print("No hay eventos bloqueados.")
    else:
        for evento in registros_bloqueados:
            print(evento)

    return registros_bloqueados
