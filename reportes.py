"""
JSONL reporting module: summarizes Network_Logs.jsonl and Inventario_Red.jsonl for HTML.
"""

import json

from Output import ARCHIVO_INVENTARIO, ARCHIVO_LOG
from collections import Counter


def leer_jsonl(nombre_archivo):
    """
    Reads any JSONL file line by line into a list of dicts.

    Flow: open file -> strip lines -> json.loads() -> append to list (or [] if missing).
    Why: Generic reader shared across both log and inventory reports.
    """
    registros = []
    try:
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea:
                    continue
                # TODO (alumno): envolver json.loads en try/except por línea corrupta.
                # BEFORE: json.loads(linea) ran unguarded and crashed on malformed lines.
                # AFTER:  Wrapped in try/except JSONDecodeError (note: duplicate append remains below).
                try: 
                    registros.append(json.loads(linea))
                except json.JSONDecodeError:
                    print("Error al decodificar JSON")
                    continue
                registros.append(json.loads(linea))
    except FileNotFoundError:
        return []
    return registros


def resumen_por_tipo(registros):
    """
    Counts records by category, sorts descending, and computes percentages.

    Flow: list -> count by tipo/estado -> sort descending -> {tipo: {cantidad, porcentaje}}.
    Why: Fallback chain ("tipo" -> "estado" -> "sin_tipo") handles mixed record schemas.
    """
    conteo = {}
    for registro in registros:
        tipo = registro.get("tipo", registro.get("estado", "sin_tipo"))
        conteo[tipo] = conteo.get(tipo, 0) + 1
    # TODO (alumno): ordenar de mayor a menor y calcular porcentajes.
    # BEFORE: Returned an unsorted {tipo: count} dict without percentages.
    # AFTER:  Sorted descending and returns {"cantidad": N, "porcentaje": P} per type.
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
    Aggregates log/inventory totals, blocked events, last 5 entries, and duplicate IPs.

    Flow: read logs & inventory -> compute counts, Counter IPs, slices -> summary dict.
    Why: Keeps statistical aggregation out of menu.py so the route stays clean.
    """
    logs = leer_jsonl(ARCHIVO_LOG)
    inventario = leer_jsonl(ARCHIVO_INVENTARIO)
    conteo_ips = Counter(r.get("ip") for r in inventario if r.get("ip"))
    ips_repetidas = {ip: cnt for ip, cnt in conteo_ips.items() if cnt > 1}

    bloqueados = [r for r in logs if r.get("estado") == "BLOQUEADO"]

    # TODO (alumno):
    # 1. Incluir los últimos 5 registros de cada archivo.
    # 2. Detectar IPs repetidas en el inventario.
    # BEFORE: Only returned totals, tipo counts, bloqueados, and the single last item.
    # AFTER:  Added ultimos_5_logs, ultimos_5_inventario (newest first), and ips_repetidas.

    return {
        "total_logs": len(logs),
        "tipos_logs": resumen_por_tipo(logs),
        "bloqueados": len(bloqueados),
        "total_inventario": len(inventario),
        "tipos_inventario": resumen_por_tipo(inventario),
        "ultimo_log": logs[-1] if logs else None,
        "ultimo_inventario": inventario[-1] if inventario else None,
        "ultimos_5_logs": logs[-5:][::-1],
        "ultimos_5_inventario": inventario[-5:][::-1],
        "ips_repetidas": ips_repetidas,
    }
