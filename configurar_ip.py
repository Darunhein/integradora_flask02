"""
Configuración de IP del dispositivo (versión Flask).

Propósito:
Permitir practicar el flujo de cambio de dirección IP.
IMPORTANTE: en este proyecto SOLO se SIMULA el cambio.
Los datos se capturan desde un formulario HTML.

==============================================================================
ADVERTENCIA DE SEGURIDAD / LABORATORIO
------------------------------------------------------------------------------
NO ejecutes comandos reales de cambio de IP, máscara o gateway en las
computadoras del laboratorio. Eso puede romper la conectividad del aula,
afectar a otros alumnos y violar las políticas institucionales.

Este módulo SOLO puede usarse con cambios REALES en:
  - Tu propia computadora personal
  - Una máquina virtual de práctica que TÚ controles
  - Un entorno autorizado explícitamente por el docente

En clase: usa únicamente la función configurar_ip_simulada().
==============================================================================
"""

from datetime import datetime

from Output import ARCHIVO_LOG, guardar_jsonl


def _ejemplo_cambio_real_comentado():
    """
    Referencia COMENTADA de cómo se cambiaría la IP en Windows.

    Autor: Alumno
    Fecha de creación: 2026-11-23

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
    # ----------------------------------------------------------------------
    pass


def configurar_ip_simulada(
    interfaz="Ethernet",
    nueva_ip="192.168.1.50",
    mascara="255.255.255.0",
    gateway="192.168.1.1",
):
    """
    Simula el proceso de cambiar la IP con datos del formulario HTML
    y registra el intento en Network_Logs.jsonl.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    interfaz (str): Nombre del adaptador de red.
    nueva_ip (str): Dirección IP simulada.
    mascara (str): Máscara de subred.
    gateway (str): Puerta de enlace.

    Salida:
    dict: Registro del cambio simulado.
    """
    interfaz = (interfaz or "Ethernet").strip()
    nueva_ip = (nueva_ip or "192.168.1.50").strip()
    mascara = (mascara or "255.255.255.0").strip()
    gateway = (gateway or "192.168.1.1").strip()

    # TODO (alumno):
    # 1. Validar que nueva_ip, mascara y gateway tengan formato IPv4.
    # 2. Devolver un error amigable si la validación falla (para flash()).
    # 3. Agregar al registro el hostname actual (socket.gethostname()).

    _ejemplo_cambio_real_comentado()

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
    }

    guardar_jsonl(registro, ARCHIVO_LOG)

    # TODO (alumno): también guardar un resumen en Inventario_Red.jsonl.
    return registro
