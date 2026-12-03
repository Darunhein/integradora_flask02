"""
File output module: centralizes JSONL creation and appending.
All other modules must use these helpers instead of writing .jsonl directly.
"""

import json
import os

# Project root path so log paths stay portable across working directories.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

ARCHIVO_LOG = os.path.join(BASE_DIR, "Network_Logs.jsonl")
ARCHIVO_INVENTARIO = os.path.join(BASE_DIR, "Inventario_Red.jsonl")


def guardar_jsonl(registro, nombre_archivo=ARCHIVO_LOG):
    """
    Serializes a dict to one JSON line and appends it to a .jsonl file.

    Flow: dict -> json.dumps(..., ensure_ascii=False) + "\\n" -> append to file -> bool.
    Why: JSONL lets each line stay an independent JSON record with O(1) appends.
    """
    try:
        with open(nombre_archivo, "a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        return True
    except Exception as e:
        print(f"Error al guardar el log: {e}")
        return False


def guardar_en_inventario(registro):
    """
    Appends a host/device dict to Inventario_Red.jsonl.

    Flow: dict -> guardar_jsonl(registro, ARCHIVO_INVENTARIO) -> bool.
    Why: Separates network inventory records from general event logs.
    """
    return guardar_jsonl(registro, ARCHIVO_INVENTARIO)
