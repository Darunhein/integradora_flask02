"""
Network incident management (Flask version): registers and queries incidents in JSONL.
"""

from datetime import datetime
import json
import uuid

from Output import ARCHIVO_LOG, guardar_jsonl


def registrar_incidencia(titulo="", descripcion="", estado="abierta", ip_afectada="", prioridad="media"):
    """
    Cleans form inputs, builds an incident dict with a unique ID, and saves it to JSONL.

    Flow: form args -> strip/validate estado & prioridad -> build dict -> guardar_jsonl -> dict.
    Why: Tagging records with tipo="incidencia" lets all logs share Network_Logs.jsonl.
    """
    titulo = (titulo or "Sin título").strip()
    descripcion = (descripcion or "Sin descripción").strip()
    estado = (estado or "abierta").strip()
    ip_afectada = (ip_afectada or "").strip()
    
    ESTADOS_VALIDOS ={"abierta", "en_proceso", "cerrada"}
    PRIORIDADES_VALIDAS ={"baja", "media", "alta"}

    if estado not in ESTADOS_VALIDOS:
      estado = "abierta"
    if prioridad not in PRIORIDADES_VALIDAS:
      prioridad = "media"

    # TODO (alumno):
    # 1. Validar que 'estado' sea uno de: abierta, en_proceso, cerrada.
    # 2. Generar un id único (uuid.uuid4() o un contador).
    # 3. Mostrar el id en la página HTML después de guardar.
    # BEFORE: No estado/prioridad allowlist, no unique id, and id wasn't shown in HTML.
    # AFTER:  Validates estado/prioridad, generates uuid "id", and menu.py/incidencias.html display it.

    incidencia = {
        "timestamp": datetime.now().isoformat(),
        "tipo": "incidencia",
        "titulo": titulo,
        "descripcion": descripcion,
        "estado": estado,
        "ip_afectada": ip_afectada,
        "id": str(uuid.uuid4())[:8],
        "prioridad": prioridad,
    }

    guardar_jsonl(incidencia, ARCHIVO_LOG)

    return incidencia


def consultar_incidencias(estado="", q=""):
    """
    Reads Network_Logs.jsonl line by line and returns matching incident records.

    Flow: open log -> parse each JSON line -> filter by tipo, estado, and keyword -> list.
    Why: Reading line-by-line is required for JSONL since the whole file isn't one JSON array.
    """
    encontradas = []
    estado = (estado or "").strip()
    q = (q or "").strip().lower()

    # TODO (alumno):
    # 1. Filtrar por estado (solo abiertas, por ejemplo) desde un query param.
    # 2. Permitir buscar por palabra clave en el título.
    # BEFORE: Took no filter arguments and returned all records with tipo == "incidencia".
    # AFTER:  Accepts estado & q query params and filters inside the loop (note: append indentation bug pending).

    try:
        with open(ARCHIVO_LOG, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea:
                    continue
                try: 
                    registro = json.loads(linea)
                except json.JSONDecodeError:
                    continue
                if registro.get("tipo") == "incidencia":
                  if estado and registro.get("estado") != estado:
                     continue
                  if q and q not in registro.get("titulo", "").lower():
                     continue
                  encontradas.append(registro)
                
    except FileNotFoundError:
        return []

    return encontradas
