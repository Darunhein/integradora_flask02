"""
Módulo de salida de archivos.

Propósito:
Centralizar la creación y escritura de archivos JSONL del proyecto.
Ningún otro script debe abrir/escribir .jsonl directamente: usa las
funciones de este módulo.
"""

import json
import os

# ==========================================
# Configuración Global
# ==========================================

# os.path.abspath(__file__) devuelve la ruta absoluta del archivo Output.py.
# os.path.dirname(...) quita el nombre del archivo y deja solo el directorio.
# BASE_DIR es entonces la carpeta raíz del proyecto, sin importar desde dónde
# se ejecute el script. Esto hace que las rutas sean portables.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# os.path.join une BASE_DIR con el nombre del archivo de forma segura en
# cualquier sistema operativo (usa \ en Windows y / en Linux/Mac).
ARCHIVO_LOG = os.path.join(BASE_DIR, "Network_Logs.jsonl")
ARCHIVO_INVENTARIO = os.path.join(BASE_DIR, "Inventario_Red.jsonl")


def guardar_jsonl(registro, nombre_archivo=ARCHIVO_LOG):
    """
    Convierte un diccionario Python en una línea JSON y la agrega al final
    del archivo indicado. Si el archivo no existe, Python lo crea solo.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Recibe un dict (p. ej. {"timestamp": "...", "tipo": "incidencia", ...}).
    2. json.dumps() lo serializa: convierte el dict a texto JSON en una sola
       línea, p. ej. '{"timestamp":"...","tipo":"incidencia"}'.
    3. Se abre el archivo en modo "a" (append = agregar al final).
       Nunca borra lo que ya estaba. Si no existe, lo crea vacío primero.
    4. Se escribe la línea JSON seguida de un salto de línea "\\n", de modo
       que cada registro queda en su propia línea → formato JSONL.
    5. Al salir del bloque "with", Python cierra el archivo automáticamente.
    6. Devuelve True si todo fue bien, o False si ocurrió algún error (p. ej.
       disco lleno, permiso denegado), imprimiendo el detalle del error.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    JSONL (JSON Lines) es ideal para logs: cada línea es un JSON completo
    e independiente. Se puede leer el archivo línea por línea sin cargar
    todo en memoria, y agregar registros es O(1) sin reescribir el archivo.

    Parámetros:
    registro (dict): Datos que se van a guardar.
    nombre_archivo (str): Ruta del archivo .jsonl de destino.

    Salida:
    bool: True si la escritura fue exitosa, False en caso de error.
    """
    try:
        # "a" = append: agrega al final sin borrar contenido previo.
        # encoding="utf-8" asegura que los caracteres especiales (tildes, ñ)
        # se guarden correctamente en cualquier sistema operativo.
        with open(nombre_archivo, "a", encoding="utf-8") as archivo:
            # ensure_ascii=False permite guardar caracteres no-ASCII (tildes,
            # ñ, etc.) tal cual, sin convertirlos a secuencias \uXXXX.
            archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        return True
    except Exception as e:
        # Captura cualquier error de E/S (disco lleno, sin permiso, etc.)
        # y lo imprime sin detener el programa.
        print(f"Error al guardar el log: {e}")
        return False


def guardar_en_inventario(registro):
    """
    Especialización de guardar_jsonl() para escribir en el archivo de
    inventario de red en lugar del log general.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Recibe un dict con datos de un host (ip, estado, timestamp...).
    2. Llama a guardar_jsonl() pasando ARCHIVO_INVENTARIO como destino.
    3. guardar_jsonl() hace todo el trabajo real de escritura.
    4. Devuelve el bool que guardar_jsonl() retorna.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Separar el inventario del log general permite consultar cada archivo de
    forma independiente: reportes.py lee el log, inventario.py lee el
    inventario, sin mezclar datos de tipos distintos en el mismo archivo.

    Parámetros:
    registro (dict): Datos del dispositivo o host descubierto.

    Salida:
    bool: True si la escritura fue exitosa, False en caso de error.
    """
    # Reutiliza guardar_jsonl() cambiando solo el archivo destino.
    return guardar_jsonl(registro, ARCHIVO_INVENTARIO)
