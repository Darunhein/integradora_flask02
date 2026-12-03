"""
Reportes a partir de archivos JSONL (versión Flask).

Propósito:
Leer Network_Logs.jsonl e Inventario_Red.jsonl y devolver resúmenes
para mostrarlos en la página HTML de dispositivos.
"""

import json

# Se importan las rutas de ambos archivos JSONL desde Output.py.
from Output import ARCHIVO_INVENTARIO, ARCHIVO_LOG
from collections import Counter


def leer_jsonl(nombre_archivo):
    """
    Lee cualquier archivo JSONL línea por línea y devuelve su contenido
    completo como una lista de diccionarios Python.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Se abre el archivo en modo lectura.
    2. Se itera línea por línea: cada línea es un JSON independiente.
    3. .strip() elimina el salto de línea "\\n" al final.
    4. Las líneas en blanco (última línea vacía típica) se omiten.
    5. json.loads() convierte cada cadena JSON a un dict Python.
    6. El dict se agrega a la lista "registros".
    7. Si el archivo no existe, se devuelve lista vacía (primera ejecución).
    8. Se devuelve la lista completa.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Esta función es idéntica en concepto a leer_inventario() de inventario.py,
    pero genérica (acepta cualquier archivo JSONL). Se usa aquí para leer
    tanto el log como el inventario con el mismo código. La separación del
    módulo reportes.py evita que la lógica de reportes contamine otros módulos.

    Parámetros:
    nombre_archivo (str): Ruta del archivo .jsonl a leer.

    Salida:
    list: Lista de dicts (uno por línea). Lista vacía si no existe el archivo.
    """
    registros = []
    try:
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                # Omitir líneas vacías para no provocar error en json.loads("").
                if not linea:
                    continue
                # TODO (alumno): envolver json.loads en try/except por línea corrupta.
                try: 
                    registros.append(json.loads(linea))
                except json.JSONDecodeError:
                    print("Error al decodificar JSON")
                    continue
                registros.append(json.loads(linea))
    except FileNotFoundError:
        # El archivo todavía no existe: se devuelve lista vacía sin crashear.
        return []
    return registros


def resumen_por_tipo(registros):
    """
    Recorre una lista de registros y cuenta cuántos hay de cada "tipo",
    devolviendo un diccionario con el conteo por tipo.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Recibe la lista completa de registros (dicts) ya leída del archivo.
    2. Por cada registro, intenta leer el campo "tipo".
       Si no tiene "tipo", intenta "estado" como alternativa.
       Si tampoco tiene "estado", usa el texto "sin_tipo".
    3. Usa conteo.get(tipo, 0) para leer el valor actual del tipo
       (0 si aún no existe en el dict) y le suma 1.
    4. Al final "conteo" tiene p. ej. {"incidencia": 3, "BLOQUEADO": 7}.
    5. Se devuelve ese dict para mostrarlo en la sección de reportes HTML.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    registro.get("tipo", registro.get("estado", "sin_tipo")) es una cadena
    de fallbacks: primero busca "tipo", si no existe busca "estado", si
    tampoco existe usa "sin_tipo". Esto permite que registros de diferentes
    módulos (que usan campos distintos) sean contados correctamente.

    Parámetros:
    registros (list): Lista de diccionarios leídos del JSONL.

    Salida:
    dict: Mapa {tipo: cantidad}, p. ej. {"incidencia": 2, "host_descubierto": 5}.
    """
    conteo = {}
    for registro in registros:
        # Fallback encadenado: "tipo" → "estado" → "sin_tipo".
        tipo = registro.get("tipo", registro.get("estado", "sin_tipo"))
        # conteo.get(tipo, 0) devuelve 0 la primera vez que aparece ese tipo.
        # Luego suma 1 y lo guarda de vuelta en el dict.
        conteo[tipo] = conteo.get(tipo, 0) + 1
    # TODO (alumno): ordenar de mayor a menor y calcular porcentajes.
    total = len(registros)
    ordenado = sorted(conteo.items(), key = lambda par: par[1], reverse=True)
    return {
        tipo: {
            "cantidad": cantidad,
            "porcentaje": round((cantidad / total) * 100, 1) if total > 0 else 0.0,
        }
        for tipo, cantidad in ordenado
    }

def obtener_reportes():
    """
    Lee ambos archivos JSONL y construye un diccionario de resumen que
    Flask pasa al template HTML como la variable "reportes".

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. leer_jsonl(ARCHIVO_LOG) carga todos los registros del log general
       (incidencias, tráfico, dispositivos guardados...).
    2. leer_jsonl(ARCHIVO_INVENTARIO) carga todos los hosts escaneados.
    3. Se filtra la lista de logs para quedarse solo con los BLOQUEADOS
       (eventos de tráfico cuyo estado == "BLOQUEADO").
    4. Se llama a resumen_por_tipo() para contar registros por categoría.
    5. Se construye el dict de retorno con:
       - total_logs: número total de líneas en el log.
       - tipos_logs: conteo por tipo {"incidencia": N, "BLOQUEADO": M, ...}.
       - bloqueados: cuántos eventos de tráfico fueron bloqueados.
       - total_inventario: cuántos hosts hay en el inventario.
       - tipos_inventario: conteo por tipo en el inventario.
       - ultimo_log: el último registro del log (logs[-1]) o None si está vacío.
       - ultimo_inventario: el último registro del inventario o None.
    6. Flask recibe ese dict y el template accede a él con
       {{ reportes.total_logs }}, {{ reportes.bloqueados }}, etc.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Centralizar la lectura y el cálculo en obtener_reportes() mantiene
    menu.py limpio: solo llama esta función y pasa el resultado al template.
    logs[-1] es un acceso O(1) al último elemento de la lista (Python guarda
    los índices negativos desde el final). La condición "if logs" evita el
    IndexError cuando la lista está vacía.

    Parámetros:
    Ninguno.

    Salida:
    dict: Resumen con conteos, bloqueados y últimos registros.
    """
    # Carga todos los registros del log general (N líneas → N dicts).
    logs = leer_jsonl(ARCHIVO_LOG)
    # Carga todos los registros del inventario de red.
    inventario = leer_jsonl(ARCHIVO_INVENTARIO)
    conteo_ips = Counter(r.get("ip") for r in inventario if r.get("ip"))
    ips_repetidas = {ip: cnt for ip, cnt in conteo_ips.items() if cnt > 1}

    # List comprehension: filtra solo los eventos con estado "BLOQUEADO".
    # r.get("estado") devuelve None si el campo no existe, así que la
    # comparación es segura sin KeyError.
    bloqueados = [r for r in logs if r.get("estado") == "BLOQUEADO"]

    # TODO (alumno):
    # 1. Incluir los últimos 5 registros de cada archivo.
    # 2. Detectar IPs repetidas en el inventario.

    return {
        # len() cuenta los elementos de la lista (= número de líneas leídas).
        "total_logs": len(logs),
        # Conteo agrupado por tipo/estado de cada registro del log.
        "tipos_logs": resumen_por_tipo(logs),
        # Número de eventos de tráfico marcados como BLOQUEADO.
        "bloqueados": len(bloqueados),
        # Número total de hosts en el inventario.
        "total_inventario": len(inventario),
        # Conteo agrupado por tipo en el inventario.
        "tipos_inventario": resumen_por_tipo(inventario),
        # logs[-1] = último elemento. "if logs" evita IndexError con lista vacía.
        "ultimo_log": logs[-1] if logs else None,
        # Ídem para el inventario.
        "ultimo_inventario": inventario[-1] if inventario else None,
        "ultimos_5_logs": logs[-5:][::-1],
        "ultimos_5_inventario": inventario[-5:][::-1],
        "ips_repetidas": ips_repetidas,
    }
