"""
Reportes a partir de archivos JSONL (versión Flask).

Propósito:
Leer Network_Logs.jsonl e Inventario_Red.jsonl y devolver resúmenes
para mostrarlos en la página HTML de dispositivos.
"""

import json

from Output import ARCHIVO_INVENTARIO, ARCHIVO_LOG


def leer_jsonl(nombre_archivo):
    """
    Lee un archivo JSONL completo y devuelve una lista de dicts.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    nombre_archivo (str): Ruta del archivo .jsonl.

    Salida:
    list: Registros leídos (lista vacía si el archivo no existe).
    """
    registros = []
    try:
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea:
                    continue
                # TODO (alumno): envolver json.loads en try/except por línea corrupta.
                registros.append(json.loads(linea))
    except FileNotFoundError:
        return []
    return registros


def resumen_por_tipo(registros):
    """
    Cuenta cuántos registros hay de cada 'tipo'.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    registros (list): Lista de diccionarios leídos del JSONL.

    Salida:
    dict: Mapa {tipo: cantidad}.
    """
    conteo = {}
    for registro in registros:
        tipo = registro.get("tipo", registro.get("estado", "sin_tipo"))
        conteo[tipo] = conteo.get(tipo, 0) + 1

    # TODO (alumno): ordenar de mayor a menor y calcular porcentajes.
    return conteo


def obtener_reportes():
    """
    Genera un diccionario con resúmenes para la vista HTML.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    Ninguno.

    Salida:
    dict: Conteos, bloqueados y últimos registros.
    """
    logs = leer_jsonl(ARCHIVO_LOG)
    inventario = leer_jsonl(ARCHIVO_INVENTARIO)
    bloqueados = [r for r in logs if r.get("estado") == "BLOQUEADO"]

    # TODO (alumno):
    # 1. Incluir los últimos 5 registros de cada archivo.
    # 2. Detectar IPs repetidas en el inventario.

    return {
        "total_logs": len(logs),
        "tipos_logs": resumen_por_tipo(logs),
        "bloqueados": len(bloqueados),
        "total_inventario": len(inventario),
        "tipos_inventario": resumen_por_tipo(inventario),
        "ultimo_log": logs[-1] if logs else None,
        "ultimo_inventario": inventario[-1] if inventario else None,
    }
