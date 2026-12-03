"""
Flask routes (web equivalent of the console menu).
Serves two templates: templates/dispositivos.html and templates/incidencias.html.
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
from inventario import ver_inventario, contar_activos
from reportes import obtener_reportes
import os

app = Flask(__name__)

# Secret key signs session cookies used by flash() messages.
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "integradora-utez-cambiar-en-produccion")


def crear_app():
    """
    Application factory returning the configured Flask instance.

    Flow: main.py calls crear_app() -> returns app with registered routes.
    Why: Lets tests/scripts import app without auto-starting the dev server.
    """
    return app


@app.route("/")
def index():
    """
    Root route "/"; redirects immediately to /dispositivos.

    Flow: GET / -> url_for("vista_dispositivos") -> HTTP 302 redirect.
    Why: url_for() avoids hardcoding URLs if route paths ever change.
    """
    return redirect(url_for("vista_dispositivos"))


@app.route("/dispositivos", methods=["GET", "POST"])
def vista_dispositivos():
    """
    Main dashboard route: runs form actions on POST, renders device/report view on GET.

    Flow:
    - POST: read hidden "accion" -> run handler -> flash() -> redirect GET (PRG pattern).
    - GET: load info_red, inventario, activos, reportes -> render dispositivos.html.
    Why: PRG (Post/Redirect/Get) prevents duplicate submissions on browser refresh.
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
        # BEFORE: No allowlist check on "accion" and minimal input bounds validation.
        # AFTER:  Checks ACCIONES_VALIDAS and adds range validation (note: escanear reads wrong field/overwrites).
        ACCIONES_VALIDAS = {"guardar_dispositivo", "escanear", "configurar_ip", "simular_trafico"}
        if accion not in ACCIONES_VALIDAS:
            flash("Acción no reconocida.", "error")
            return redirect(url_for("vista_dispositivos"))

        if accion == "guardar_dispositivo":
            info_dispositivo = guardar_info_dispositivo()
            guardar_comando_red()
            flash("Información del dispositivo guardada en Network_Logs.jsonl", "ok")

        elif accion == "escanear":
            try:
                cantidad = int(request.form.get("cantidad_eventos", "50"))
                if not (1 <= cantidad <= 500):
                    raise ValueError
            except:
                flash("La cantidad de eventos deve estar entre 1 y 500.", "Error")
                return redirect(url_for("vista_dispositivos"))
            cantidad = request.form.get("cantidad", "3")
            rango= request.form.get("rango", "192.168.1.0/24")
            hosts = escanear_red(cantidad, rango)
            flash(f"Escaneo simulado: {len(hosts)} host(s) guardados.", "ok")

        elif accion == "configurar_ip":
            resultado_ip = configurar_ip_simulada(
                interfaz=request.form.get("interfaz", "Ethernet"),
                nueva_ip=request.form.get("nueva_ip", "192.168.1.50"),
                mascara=request.form.get("mascara", "255.255.255.0"),
                gateway=request.form.get("gateway", "192.168.1.1"),
            )
            if "Error" in resultado_ip:
                flash(resultado_ip["Error"], "Error")
            else:
                flash("Simulación de IP completada (NO se cambió la red real).", "ok")

        elif accion == "simular_trafico":
            # TODO (alumno): pedir cantidad desde el formulario (ya está el campo).
            # BEFORE: Read cantidad_eventos with silent fallback to 50 on ValueError.
            # AFTER:  Validates 1..5000 with error flash (redundant second try/except still below).
            try:
                cantidad = int(request.form.get("cantidad_eventos", "50"))
                if not (1 <= cantidad <= 5000):
                    raise ValueError
            except:
                flash("La cantidad de eventos deve estar entre 1 y 5000.", "Error")
                return redirect(url_for("vista_dispositivos"))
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
    activos = contar_activos(inventario)
    reportes = obtener_reportes()
    buscar_ip = request.args.get("buscar_ip", "")
    inventario = ver_inventario(buscar_ip=buscar_ip)
    campos = request.form.getlist("campos")
    info_dispositivo = guardar_info_dispositivo(campos=campos)

    return render_template(
        "dispositivos.html",
        info_red=info_red,
        info_dispositivo=info_dispositivo,
        inventario=inventario,
        activos=activos,
        buscar_ip=buscar_ip,
        reportes=reportes,
        hosts=hosts,
        resultado_ip=resultado_ip,
        bloqueados=bloqueados,
        mensaje=mensaje,
    )


@app.route("/incidencias", methods=["GET", "POST"])
def vista_incidencias():
    """
    Incidents route: validates and saves an incident on POST; lists incidents on GET.

    Flow:
    - POST: validate fields -> registrar_incidencia() -> flash ID -> redirect GET.
    - GET: query incidents -> render incidencias.html.
    Why: Follows the PRG pattern to prevent duplicate incident creation on refresh.
    """
    if request.method == "POST":
        # TODO (alumno): validar campos obligatorios y estado permitido.
        # BEFORE: Passed raw form strings directly to registrar_incidencia().
        # AFTER:  Validates non-empty titulo/descripcion and estado allowlist; flashes new ID.

        titulo = request.form.get("titulo", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        prioridad = request.form.get("prioridad", "media").strip()
        estado = request.form.get("estado", "abierta").strip()

        if not titulo or not descripcion:
            flash("Titulo y descripción son obligatorios.", "error")
            return redirect(url_for("vista_incidencias"))

        if estado not in {"abierta", "en_proceso", "cerrada"}:
            flash("Estado no válido.", "error") 
            return redirect(url_for("vista_incidencias"))

        nueva = registrar_incidencia(
            titulo=titulo,
            descripcion=descripcion,
            estado=estado,
            ip_afectada=request.form.get("ip_afectada", ""),
            prioridad=prioridad,
        )

        flash(f"Incidencia #{nueva['id']} guardada en Network_Logs.jsonl", "ok")
        return redirect(url_for("vista_incidencias"))

        estado_actual = request.args.get("estado", "")
        q_actual = request.args.get("q", "")
        lista = consultar_incidencias(estado=estado_actual, q=q_actual)

    lista = consultar_incidencias()
    return render_template("incidencias.html", incidencias=lista, estado_actual=estado_actual, q_actual=q_actual)
