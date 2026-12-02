"""
Changes done are simulated only
"""
import ipaddress
from datetime import datetime
from ipaddress import IPv4Address
import socket

# We import the route of the file and the funct that writes on it.
from Output import ARCHIVO_LOG, guardar_jsonl, guardar_en_inventario, guardar_jsonl

def _es_ipv4_valida(valor, mask="255.255.255.0"):
   """
   # 1. Validar que nueva_ip, mascara y gateway tengan formato IPv4.

   Author: Darius
   
   This function is for valitading IPs and masks in ipv4
   """
   try:
      ipaddress.IPv4Address(valor)
      ipaddress.IPv4Network(f"0.0.0.0/{mask}", strict=False)
      return True
   except ValueError:
      return False

def _ejemplo_cambio_real_comentado():
    """
    Referencia COMENTADA de cómo se cambiaría la IP en Windows con netsh.
    La función existe solo con propósito educativo: documenta el comando
    real sin ejecutarlo. El guión bajo al inicio del nombre indica que es
    "privada" (no está pensada para usarse desde fuera de este módulo).

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. No recibe datos, no devuelve nada, no ejecuta nada.
    2. Solo contiene el código comentado como documentación.
    3. Es llamada por configurar_ip_simulada() pero como el cuerpo es "pass",
       no tiene ningún efecto en tiempo de ejecución.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Mantener el comando real comentado dentro del código permite que el
    alumno lo vea, lo entienda y lo adapte en un entorno propio, sin el
    riesgo de ejecutarlo accidentalmente en el laboratorio.

    Parámetros:
    Ninguno.

    Salida:
    None
    """
    # ----------------------------------------------------------------------
    # COMANDO REAL (NO DESCOMENTAR EN LABORATORIO)
    # Solo para equipos propios / VM personal.
    #
    # import subprocess
    #
    # interfaz = "Ethernet"
    # nueva_ip = "192.168.1.50"
    # mascara = "255.255.255.0"
    # gateway = "192.168.1.1"
    #
    # subprocess.run([
    #     "netsh", "interface", "ip", "set", "address",
    #     f"name={interfaz}", "static", nueva_ip, mascara, gateway
    # ], check=True)
    #
    # "netsh" es la herramienta de configuración de red de Windows.
    # check=True hace que Python lance un error si netsh falla.
    # ----------------------------------------------------------------------
    pass  # "pass" significa "no hacer nada" – el cuerpo real está comentado.


def configurar_ip_simulada(
    interfaz="Ethernet",
    nueva_ip="192.168.1.50",
    mascara="255.255.255.0",
    gateway="192.168.1.1",
):
    """
    Auth: Darius

    Recieves the params of the net from the html form, 
    buils a detailed regis of the "simulated network"
    and writes it en Network_Logs.jsonl
    (doesnt modify the real network from the device in any moment).

    Params:
    interfaz (str): Nombre del adaptador de red (p. ej. "Ethernet", "Wi-Fi").
    nueva_ip (str): Dirección IP simulada (p. ej. "192.168.1.50").
    mascara (str): Máscara de subred (p. ej. "255.255.255.0").
    gateway (str): Puerta de enlace (p. ej. "192.168.1.1").

    Salida:
    dict: Registro completo del cambio simulado tal como se guardó en el log.
    """
    # Limpieza defensiva: "or valor_default" cubre el caso None y cadena vacía.
    # .strip() elimina espacios en blanco que el usuario pudo escribir por error.
    interfaz = (interfaz or "Ethernet").strip()
    nueva_ip = (nueva_ip or "192.168.1.50").strip()
    mascara = (mascara or "255.255.255.0").strip()
    gateway = (gateway or "192.168.1.1").strip()

    # TODO (alumno): DONE
    
    # Llama a la función de referencia comentada (no hace nada en ejecución).
    _ejemplo_cambio_real_comentado()

    #This bit validates before building the regis # 2. Devolver un error amigable si la validación falla (para flash()).
    for name, valor in [("Nueva IP", nueva_ip), ("Mascara", mascara), ("Gateway", gateway)]:
      if not _es_ipv4_valida(valor):
         return{"Error": f"El campo '{name}' ({valor}) no tiene una IPv4 valida."}

    # Se construye el registro completo con todos los datos del cambio simulado.
    registro = {
        # Hora exacta en formato ISO 8601 para poder ordenar por fecha después.
        "timestamp": datetime.now().isoformat(),
        # Etiqueta para distinguir este tipo de registro de incidencias o tráfico.
        "tipo": "configuracion_ip_simulada",
        "interfaz": interfaz,
        "ip": nueva_ip,
        "mascara": mascara,
        "gateway": gateway,
        # Deja constancia explícita de que fue una simulación.
        "resultado": "simulado",
        # Advertencia embebida en el propio log para quien lo revise después.
        "aviso": "No ejecutar en equipos del laboratorio",
        # Lista de pasos pedagógicos que describen el flujo de un cambio real.
        # Las f-strings insertan los valores reales del formulario en cada paso.
        "pasos": [
            f"Seleccionando interfaz: {interfaz}",
            f"Asignando IP estática: {nueva_ip}",
            f"Aplicando máscara: {mascara}",
            f"Configurando gateway: {gateway}",
        ],
        "hostname": socket.gethostname(),
    }

    # Convierte el dict a JSON y lo agrega al final de Network_Logs.jsonl.
    guardar_jsonl(registro, ARCHIVO_LOG)

    # 3. Agregar al registro el hostname actual (socket.gethostname()).
    guardar_en_inventario({
      "timestamp": registro["timestamp"],
      "tipo": "ip_configurada",
      "interfaz": interfaz,
      "ip": nueva_ip,
      "estado": "simulado",
    })


    # TODO (alumno): también guardar un resumen en Inventario_Red.jsonl.

    # Se devuelve el registro para que Flask pueda mostrarlo en pantalla si quiere.
    return registro
