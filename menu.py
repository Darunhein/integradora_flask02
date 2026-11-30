"""
Rutas Flask (equivalente al menú de consola).

Propósito:
Exponer en el navegador las mismas acciones del menú numerado,
usando formularios HTML en lugar de input()/print().

Solo hay 2 vistas HTML:
  - templates/dispositivos.html
  - templates/incidencias.html
"""

# pyrefly: ignore[missing-import]
from flask import Flask, flash, redirect, render_template, request, url_for

from MiDispositivo import guardar_comando_red, guardar_info_dispositivo
from configurar_ip import configurar_ip_simulada
from escanear_red import escanear_red
from generador_logs import (
    leer_logs_bloqueados,
    obtener_info_red,
    simular_trafico,
)
from incidencias import consultar_incidencias, registrar_incidencia
from inventario import ver_inventario
from reportes import obtener_reportes

app = Flask(__name__)
app.secret_key = "integradora-utez-cambiar-en-produccion"


def crear_app():
    """
    Devuelve la aplicación Flask configurada.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    Ninguno.

    Salida:
    Flask: Instancia de la aplicación.
    """
    return app


@app.route("/")
def index():
    """
    Redirige a la vista principal de dispositivos.

    Autor: Alumno
    Fecha de creación: 2026-11-23
    """
    return redirect(url_for("vista_dispositivos"))


@app.route("/dispositivos", methods=["GET", "POST"])
def vista_dispositivos():
    """
    Página HTML de dispositivos: info local, escaneo, inventario,
    configuración IP simulada, tráfico y reportes.

    Autor: Alumno
    Fecha de creación: 2026-11-23
    """
    mensaje = None
    info_red = obtener_info_red()
    info_dispositivo = None
    hosts = []
    resultado_ip = None
    bloqueados = []

    if request.method == "POST":
        accion = request.form.get("accion", "")

        # TODO (alumno): validar cada formulario antes de ejecutar la acción.
        if accion == "guardar_dispositivo":
            info_dispositivo = guardar_info_dispositivo()
            guardar_comando_red()
            flash("Información del dispositivo guardada en Network_Logs.jsonl", "ok")

        elif accion == "escanear":
            cantidad = request.form.get("cantidad", "3")
            hosts = escanear_red(cantidad)
            flash(f"Escaneo simulado: {len(hosts)} host(s) guardados.", "ok")

        elif accion == "configurar_ip":
            resultado_ip = configurar_ip_simulada(
                interfaz=request.form.get("interfaz", "Ethernet"),
                nueva_ip=request.form.get("nueva_ip", "192.168.1.50"),
                mascara=request.form.get("mascara", "255.255.255.0"),
                gateway=request.form.get("gateway", "192.168.1.1"),
            )
            flash("Simulación de IP completada (NO se cambió la red real).", "ok")

        elif accion == "simular_trafico":
            # TODO (alumno): pedir cantidad desde el formulario (ya está el campo).
            try:
                cantidad = int(request.form.get("cantidad_eventos", "50"))
            except ValueError:
                cantidad = 50
            simular_trafico(cantidad)
            bloqueados = leer_logs_bloqueados()
            flash(
                f"Se generaron {cantidad} eventos. Bloqueados visibles: {len(bloqueados)}.",
                "ok",
            )

        return redirect(url_for("vista_dispositivos"))

    inventario = ver_inventario()
    reportes = obtener_reportes()

    return render_template(
        "dispositivos.html",
        info_red=info_red,
        info_dispositivo=info_dispositivo,
        inventario=inventario,
        reportes=reportes,
        hosts=hosts,
        resultado_ip=resultado_ip,
        bloqueados=bloqueados,
        mensaje=mensaje,
    )


@app.route("/incidencias", methods=["GET", "POST"])
def vista_incidencias():
    """
    Página HTML de incidencias: registrar y listar.

    Autor: Alumno
    Fecha de creación: 2026-11-23
    """
    if request.method == "POST":
        # TODO (alumno): validar campos obligatorios y estado permitido.
        registrar_incidencia(
            titulo=request.form.get("titulo", ""),
            descripcion=request.form.get("descripcion", ""),
            estado=request.form.get("estado", "abierta"),
            ip_afectada=request.form.get("ip_afectada", ""),
        )
        flash("Incidencia guardada en Network_Logs.jsonl", "ok")
        return redirect(url_for("vista_incidencias"))

    lista = consultar_incidencias()
    return render_template("incidencias.html", incidencias=lista)
