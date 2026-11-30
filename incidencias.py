"""
Gestión de incidencias de red (versión Flask).

Propósito:
Registrar y consultar incidencias. La captura de datos se hace en
templates/incidencias.html (ya no se usa XML).
"""

import json
from datetime import datetime

from Output import ARCHIVO_LOG, guardar_jsonl


def registrar_incidencia(titulo="", descripcion="", estado="abierta", ip_afectada=""):
    """
    Guarda una incidencia con datos provenientes del formulario HTML.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    titulo (str): Título corto de la incidencia.
    descripcion (str): Detalle de lo ocurrido.
    estado (str): abierta | en_proceso | cerrada.
    ip_afectada (str): IP del equipo relacionado.

    Salida:
    dict: Incidencia registrada.
    """
    titulo = (titulo or "Sin título").strip()
    descripcion = (descripcion or "Sin descripción").strip()
    estado = (estado or "abierta").strip()
    ip_afectada = (ip_afectada or "").strip()

    # TODO (alumno):
    # 1. Validar que 'estado' sea uno de: abierta, en_proceso, cerrada.
    # 2. Generar un id único (uuid.uuid4() o un contador).
    # 3. Mostrar el id en la página HTML después de guardar.

    incidencia = {
        "timestamp": datetime.now().isoformat(),
        "tipo": "incidencia",
        "titulo": titulo,
        "descripcion": descripcion,
        "estado": estado,
        "ip_afectada": ip_afectada,
    }

    guardar_jsonl(incidencia, ARCHIVO_LOG)
    return incidencia


def consultar_incidencias():
    """
    Lee Network_Logs.jsonl y devuelve solo registros tipo incidencia.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    Ninguno.

    Salida:
    list: Incidencias encontradas.
    """
    encontradas = []

    # TODO (alumno):
    # 1. Filtrar por estado (solo abiertas, por ejemplo) desde un query param.
    # 2. Permitir buscar por palabra clave en el título.
    try:
        with open(ARCHIVO_LOG, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea:
                    continue
                registro = json.loads(linea)
                if registro.get("tipo") == "incidencia":
                    encontradas.append(registro)
    except FileNotFoundError:
        return []

    return encontradas
