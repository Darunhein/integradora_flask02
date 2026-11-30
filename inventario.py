"""
Inventario de dispositivos descubiertos (versión Flask).

Propósito:
Leer Inventario_Red.jsonl y devolver los datos para mostrarlos
en templates/dispositivos.html.
"""

import json

from Output import ARCHIVO_INVENTARIO


def leer_inventario(nombre_archivo=ARCHIVO_INVENTARIO):
    """
    Lee línea por línea el archivo de inventario JSONL.

    Autor: Alumno
    Fecha de creación: 2026-11-23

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
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea:
                    continue
                registros.append(json.loads(linea))
    except FileNotFoundError:
        return []

    return registros


def ver_inventario():
    """
    Obtiene el inventario para mostrarlo en la vista HTML.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    Ninguno.

    Salida:
    list: Registros del inventario.
    """
    # TODO (alumno):
    # 1. Agregar búsqueda por IP (parámetro opcional desde Flask).
    # 2. Marcar dispositivos duplicados (misma IP más de una vez).
    return leer_inventario()
