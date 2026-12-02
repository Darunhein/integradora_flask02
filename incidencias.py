"""
Gestión de incidencias de red (versión Flask).

Propósito:
Registrar y consultar incidencias. La captura de datos se hace en
templates/incidencias.html (ya no se usa XML).
"""

from datetime import datetime
import json
import uuid

# Importa la ruta del archivo de log y la función que escribe en él.
from Output import ARCHIVO_LOG, guardar_jsonl


def registrar_incidencia(titulo="", descripcion="", estado="abierta", ip_afectada="", prioridad="media"):
    """
    Construye un diccionario de incidencia con los datos del formulario HTML
    y lo persiste como una línea JSON en Network_Logs.jsonl.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Flask (en menu.py) llama esta función con los valores que el usuario
       escribió en el formulario HTML de /incidencias.
    2. Cada parámetro se limpia: si llega vacío se asigna un valor por
       defecto; .strip() elimina espacios en blanco al inicio y al final.
    3. Se construye el dict "incidencia" con:
       - timestamp: fecha/hora exacta del momento del registro (ISO 8601).
       - tipo: etiqueta fija "incidencia" para poder filtrar después.
       - los 4 campos que vienen del formulario.
    4. Se llama a guardar_jsonl() que convierte el dict a JSON y lo agrega
       al final de Network_Logs.jsonl.
    5. Se devuelve el mismo dict para que el llamador pueda usarlo si quiere
       (por ejemplo, mostrar el id en pantalla).

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Al añadir "tipo": "incidencia" se puede compartir un único archivo de
    log con otros tipos de registro (tráfico, dispositivo...) y filtrarlos
    con una simple comparación de cadenas al leer. datetime.now() captura
    la hora local del servidor, que es más útil que UTC para el contexto
    escolar.

    Parámetros:
    titulo (str): Título corto de la incidencia.
    descripcion (str): Detalle de lo ocurrido.
    estado (str): abierta | en_proceso | cerrada.
    ip_afectada (str): IP del equipo relacionado.

    Salida:
    dict: Incidencia completa tal como se guardó.
    """
    # Limpieza defensiva: si el parámetro llega como None o cadena vacía,
    # se sustituye por un texto por defecto antes de llamar a .strip().
    titulo = (titulo or "Sin título").strip()
    descripcion = (descripcion or "Sin descripción").strip()
    estado = (estado or "abierta").strip()
    ip_afectada = (ip_afectada or "").strip()
    
    ESTADOS_VALIDOS ={"abierta", "en proceso", "cerrada"}
    PRIORIDADES_VALIDAS ={"baja", "media", "alta"}

    if estado not in ESTADOS_VALIDOS:
      estado = "abierta"
    if prioridad not in PRIORIDADES_VALIDAS:
      prioridad = "media"

    # TODO (alumno):
    # 1. Validar que 'estado' sea uno de: abierta, en_proceso, cerrada.
    # 2. Generar un id único (uuid.uuid4() o un contador).
    # 3. Mostrar el id en la página HTML después de guardar.

    # Se construye el registro completo como un diccionario Python.
    # datetime.now().isoformat() produce algo como "2026-11-23T14:05:30.123456".
    incidencia = {
        "timestamp": datetime.now().isoformat(),
        # "tipo" sirve como etiqueta para distinguir este registro de otros
        # (tráfico, dispositivo...) dentro del mismo archivo de log compartido.
        "tipo": "incidencia",
        "titulo": titulo,
        "descripcion": descripcion,
        "estado": estado,
        "ip_afectada": ip_afectada,
        "id": str(uuid.uuid4())[:8],
        "prioridad": prioridad,
    }

    # guardar_jsonl convierte el dict a JSON y lo escribe en Network_Logs.jsonl.
    guardar_jsonl(incidencia, ARCHIVO_LOG)

    # Se devuelve el dict por si el llamador quiere mostrar el resultado.
    return incidencia


def consultar_incidencias(estado="", q=""):
    """
    Abre Network_Logs.jsonl, lo lee línea por línea y devuelve únicamente
    los registros cuyo campo "tipo" sea "incidencia".

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Se abre Network_Logs.jsonl en modo lectura.
    2. Se itera línea por línea: cada línea es un JSON independiente.
    3. .strip() elimina el salto de línea "\\n" al final.
       Las líneas en blanco se omiten (pueden quedar al final del archivo).
    4. json.loads() convierte la cadena JSON de vuelta a un dict Python.
    5. Se revisa si el dict tiene "tipo" == "incidencia". Si es así, se
       agrega a la lista de resultados.
    6. Si el archivo no existe (FileNotFoundError), se devuelve lista vacía
       sin lanzar error —esto ocurre la primera vez que se usa la app.
    7. Se devuelve la lista de incidencias encontradas.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Leer línea a línea (en lugar de json.load()) es la forma correcta de
    manejar JSONL: el archivo completo no es un JSON válido (es una secuencia
    de JSONs separados por saltos de línea). El filtro por "tipo" permite
    compartir el archivo con otros módulos sin mezclar sus registros.

    Parámetros:
    Ninguno.

    Salida:
    list: Lista de dicts, uno por incidencia registrada.
    """
    encontradas = []
    estado = (estado or "").strip()
    q = (q or "").strip().lower()

    # TODO (alumno):
    # 1. Filtrar por estado (solo abiertas, por ejemplo) desde un query param.
    # 2. Permitir buscar por palabra clave en el título.

    try:
        # Se abre en modo "r" (lectura). encoding="utf-8" es obligatorio para
        # leer correctamente tildes y caracteres especiales guardados antes.
        with open(ARCHIVO_LOG, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                # Elimina espacios y el salto de línea al final de cada línea.
                linea = linea.strip()
                # Si la línea quedó vacía (p. ej. la última línea del archivo),
                # se salta para no intentar parsear una cadena vacía.
                if not linea:
                    continue
                # json.loads() convierte la cadena JSON a un dict Python.
                registro = json.loads(linea)
                # Solo se incluyen los registros que son incidencias.
                if registro.get("tipo") == "incidencia":
                  if estado and registro.get("estado") != estado:
                     continue
                  if q and q not in registro.get("titulo", "").lower():
                     continue
                encontradas.append(registro)
                
    except FileNotFoundError:
        # Si el archivo no existe aún, se devuelve una lista vacía
        # en lugar de lanzar un error que rompa la página.
        return []

    return encontradas
