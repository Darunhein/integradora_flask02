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

# Flask: micro-framework web de Python.
# - Flask: clase principal que representa la aplicación web.
# - flash: guarda un mensaje temporal en la sesión para mostrarlo en HTML.
# - redirect: devuelve una respuesta HTTP 302 que redirige al navegador.
# - render_template: busca el archivo HTML en /templates y lo renderiza con Jinja2.
# - request: objeto que contiene todos los datos de la petición HTTP actual.
# - url_for: genera la URL de una función de vista a partir de su nombre.
from flask import Flask, flash, redirect, render_template, request, url_for

# Se importan las funciones de cada módulo del proyecto.
# Separar en módulos permite que cada archivo tenga una sola responsabilidad.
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

# Se crea la instancia global de Flask.
# __name__ le indica a Flask dónde está el paquete para buscar templates y archivos.
app = Flask(__name__)

# Clave secreta usada para firmar la cookie de sesión (donde se guardan los flash).
# IMPORTANTE: en producción debe ser una cadena larga y aleatoria, nunca hardcodeada.
app.secret_key = "integradora-utez-cambiar-en-produccion"


def crear_app():
    """
    Fábrica de aplicación (Application Factory Pattern): devuelve la instancia
    de Flask ya configurada con todas sus rutas registradas.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. main.py llama crear_app() al arrancar el servidor.
    2. Esta función simplemente devuelve el objeto "app" global que ya fue
       creado y decorado con @app.route() en las líneas de arriba.
    3. main.py llama app.run() sobre lo que esta función devuelve.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    El patrón Application Factory es una buena práctica de Flask: permite
    importar la app en scripts de prueba o en otros módulos sin que el
    servidor arranque automáticamente al hacer "import menu".

    Parámetros:
    Ninguno.

    Salida:
    Flask: La instancia de la app lista para correr.
    """
    # En este proyecto la app ya está construida globalmente; solo se devuelve.
    return app


@app.route("/")
def index():
    """
    Vista de la ruta raíz "/". Solo redirige al usuario a la página principal
    de dispositivos para que nunca vea una URL vacía.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. El usuario abre http://127.0.0.1:5000/ en el navegador.
    2. Flask recibe la petición GET y ejecuta esta función.
    3. url_for("vista_dispositivos") genera la URL "/dispositivos" a partir
       del nombre de la función (no hardcodeando la URL como "/dispositivos").
    4. redirect() devuelve una respuesta HTTP 302 con esa URL como destino.
    5. El navegador sigue el redirect y hace una nueva petición GET a /dispositivos.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Usar url_for() en lugar de "/dispositivos" como cadena literal hace que
    si el nombre de la ruta cambia, el redirect sigue funcionando sin editar
    este archivo. Los redirects desde "/" son buenas prácticas en web apps.

    Parámetros:
    Ninguno (Flask inyecta el contexto de la petición automáticamente).

    Salida:
    Response: Respuesta HTTP 302 (redirección) hacia /dispositivos.
    """
    # url_for("vista_dispositivos") busca la función llamada "vista_dispositivos"
    # y genera su URL ("/dispositivos") de forma dinámica.
    return redirect(url_for("vista_dispositivos"))


@app.route("/dispositivos", methods=["GET", "POST"])
def vista_dispositivos():
    """
    Vista principal del proyecto. Maneja dos tipos de petición:
    - GET: lee datos de los archivos JSONL y renderiza el template HTML.
    - POST: ejecuta la acción indicada por el formulario, luego redirige.

    ── FLUJO DE INFORMACIÓN (GET) ────────────────────────────────────────
    1. El navegador hace GET a /dispositivos (carga inicial o tras redirect).
    2. Se inicializan variables locales con valores vacíos por defecto.
    3. obtener_info_red() lee hostname, IP, gateway y MAC del equipo actual.
    4. ver_inventario() lee Inventario_Red.jsonl y devuelve la lista de hosts.
    5. obtener_reportes() lee ambos JSONL y devuelve resúmenes estadísticos.
    6. render_template("dispositivos.html", ...) busca el archivo en /templates,
       lo procesa con Jinja2 (reemplaza {{ variable }} con valores reales)
       y devuelve el HTML final al navegador.

    ── FLUJO DE INFORMACIÓN (POST) ───────────────────────────────────────
    1. El usuario hace clic en un botón de formulario.
    2. El navegador envía POST a /dispositivos con los datos del form.
    3. request.form.get("accion") lee el campo hidden "accion" del formulario
       para saber cuál de las 4 acciones ejecutar.
    4. Según la acción:
       a. "guardar_dispositivo": guarda info del equipo en JSONL.
       b. "escanear": genera y guarda N hosts simulados en el inventario.
       c. "configurar_ip": simula un cambio de IP y lo guarda en el log.
       d. "simular_trafico": genera N eventos de tráfico aleatorios en el log.
    5. flash() guarda un mensaje de confirmación en la sesión (cookie firmada).
    6. redirect(url_for("vista_dispositivos")) redirige de vuelta a GET.
       Este patrón POST→redirect→GET evita que recargar la página repita el POST.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    methods=["GET", "POST"] es necesario porque la misma URL atiende ambos
    tipos de petición. El campo hidden "accion" en cada formulario permite
    que un único endpoint maneje múltiples operaciones. El redirect tras POST
    (patrón PRG: Post/Redirect/Get) es estándar en web para evitar duplicados.

    Parámetros:
    Ninguno (Flask inyecta request automáticamente).

    Salida:
    Response: HTML renderizado (GET) o redirección 302 (POST).
    """
    # Variables de contexto para el template. Se inicializan aquí para que
    # siempre existan incluso cuando no se ejecuta ninguna acción POST.
    mensaje = None           # Reservado para mensajes de error (no flash).
    info_red = obtener_info_red()   # Dict con hostname, IP, gateway, MAC, SO.
    info_dispositivo = None  # Resultado de guardar_info_dispositivo() si se usa.
    hosts = []               # Lista de hosts del escaneo actual.
    resultado_ip = None      # Dict del cambio de IP simulado.
    bloqueados = []          # Lista de eventos BLOQUEADOS del tráfico generado.

    if request.method == "POST":
        # request.form es un dict inmutable con los datos del formulario.
        # .get("accion", "") devuelve "" si el campo no existe (seguro, sin KeyError).
        accion = request.form.get("accion", "")

        # TODO (alumno): validar cada formulario antes de ejecutar la acción.
        ACCIONES_VALIDAS = {"guardar_dispositivo", "escanear", "configurar_ip", "simular_trafico"}
        if accion not in ACCIONES_VALIDAS:
            flash("Acción no reconocida.", "error")
            return redirect(url_for("vista_dispositivos"))

        if accion == "guardar_dispositivo":
            # Recopila datos del equipo local y los guarda en Network_Logs.jsonl.
            info_dispositivo = guardar_info_dispositivo()
            # También guarda la salida de ipconfig/ifconfig.
            guardar_comando_red()
            # flash() guarda el mensaje en la sesión (cookie). Se muestra en
            # el próximo render del template con get_flashed_messages().
            flash("Información del dispositivo guardada en Network_Logs.jsonl", "ok")

        elif accion == "escanear":
            try:
                cantidad = int(request.form.get("cantidad_eventos", "50"))
                if not (1 <= cantidad <= 500):
                    raise ValueError
            except:
                flash("La cantidad de eventos deve estar entre 1 y 500.", "Error")
                return redirect(url_for("vista_dispositivos"))
            # Obtiene el número de hosts del campo del formulario.
            cantidad = request.form.get("cantidad", "3")
            #Gains the rango of the network from the form, for Scanning
            rango= request.form.get("rango", "192.168.1.0/24")
            # escanear_red() genera los hosts y los guarda en el inventario.
            hosts = escanear_red(cantidad, rango)
            flash(f"Escaneo simulado: {len(hosts)} host(s) guardados.", "ok")

        elif accion == "configurar_ip":
            # Extrae los 4 campos del formulario de configuración de IP.
            # El segundo argumento de .get() es el valor por defecto si falta.
            resultado_ip = configurar_ip_simulada(
                interfaz=request.form.get("interfaz", "Ethernet"),
                nueva_ip=request.form.get("nueva_ip", "192.168.1.50"),
                mascara=request.form.get("mascara", "255.255.255.0"),
                gateway=request.form.get("gateway", "192.168.1.1"),
            )
            # 2. Devolver un error amigable si la validación falla (para flash()).
            if "Error" in resultado_ip:
                flash(resultado_ip["Error"], "Error")
            else:
                flash("Simulación de IP completada (NO se cambió la red real).", "ok")

        elif accion == "simular_trafico":
            # TODO (alumno): pedir cantidad desde el formulario (ya está el campo).
            try:
                cantidad = int(request.form.get("cantidad_eventos", "50"))
                if not (1 <= cantidad <= 5000):
                    raise ValueError
            except:
                flash("La cantidad de eventos deve estar entre 1 y 5000.", "Error")
                return redirect(url_for("vista_dispositivos"))
            try:
                # int() puede lanzar ValueError si el campo no es un número.
                cantidad = int(request.form.get("cantidad_eventos", "50"))
            except ValueError:
                # Si el usuario escribió texto no numérico, se usa 50 por defecto.
                cantidad = 50
            # Genera los eventos y los guarda en Network_Logs.jsonl.
            simular_trafico(cantidad)
            # Después de generar, se leen los bloqueados para incluirlos en el flash.
            bloqueados = leer_logs_bloqueados()
            flash(
                f"Se generaron {cantidad} eventos. Bloqueados visibles: {len(bloqueados)}.",
                "ok",
            )

        # POST → redirect → GET: evita que recargar la página repita el POST.
        # Patrón PRG (Post/Redirect/Get), estándar en formularios web.
        return redirect(url_for("vista_dispositivos"))

    # Solo se ejecuta en peticiones GET (el POST ya retornó arriba).
    # Se leen los datos de archivo para pasarlos al template.
    inventario = ver_inventario()
    activos = contar_activos(inventario)     # Lista de hosts del inventario JSONL.
    reportes = obtener_reportes()     # Dict con estadísticas del log y el inventario.
    buscar_ip = request.args.get("buscar_ip", "")
    inventario = ver_inventario(buscar_ip=buscar_ip)
    campos = request.form.getlist("campos")
    info_dispositivo = guardar_info_dispositivo(campos=campos)

    # render_template busca "dispositivos.html" en la carpeta /templates,
    # lo procesa con Jinja2 reemplazando {{ variable }} con los valores reales,
    # y devuelve el HTML final como respuesta HTTP.
    return render_template(
        "dispositivos.html",
        info_red=info_red,              # Dict → muestra en la tabla de info.
        info_dispositivo=info_dispositivo,  # None o dict → no se usa en el template actual.
        inventario=inventario,          # List → se muestra en la tabla de inventario.
        activos=activos,
        buscar_ip=buscar_ip,
        reportes=reportes,              # Dict → se muestra en la sección de reportes.
        hosts=hosts,                    # List → disponible pero no se usa en la vista actual.
        resultado_ip=resultado_ip,      # None o dict → disponible para mostrar.
        bloqueados=bloqueados,          # List → disponible para mostrar.
        mensaje=mensaje,                # None o str → para mensajes de error extra.
    )


@app.route("/incidencias", methods=["GET", "POST"])
def vista_incidencias():
    """
    Vista de la página de incidencias. Maneja registro (POST) y consulta (GET).

    ── FLUJO DE INFORMACIÓN (POST) ───────────────────────────────────────
    1. El usuario llena el formulario de incidencia y hace clic en "Guardar".
    2. El navegador envía POST a /incidencias con los campos del formulario.
    3. request.form.get() lee cada campo: titulo, descripcion, estado, ip_afectada.
    4. registrar_incidencia() construye el dict y lo guarda en Network_Logs.jsonl.
    5. flash() guarda el mensaje de confirmación en la sesión.
    6. redirect() redirige a GET /incidencias para mostrar la página actualizada.

    ── FLUJO DE INFORMACIÓN (GET) ────────────────────────────────────────
    1. El navegador hace GET a /incidencias (carga inicial o tras redirect POST).
    2. consultar_incidencias() lee Network_Logs.jsonl y filtra solo incidencias.
    3. render_template() renderiza incidencias.html pasando la lista como
       la variable "incidencias".
    4. El template muestra las incidencias en una tabla HTML con {% for %}.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Mismo patrón POST→redirect→GET que vista_dispositivos(). La simplicidad
    de esta vista (una sola acción POST) no necesita el campo hidden "accion".

    Parámetros:
    Ninguno.

    Salida:
    Response: HTML renderizado (GET) o redirección 302 (POST).
    """
    if request.method == "POST":
        # TODO (alumno): validar campos obligatorios y estado permitido.

        # Lee los 4 campos del formulario de incidencias.
        # El segundo argumento de .get() es el valor si el campo no existe.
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

        # Mensaje de confirmación que se mostrará en la siguiente petición GET.
        flash(f"Incidencia #{nueva['id']} guardada en Network_Logs.jsonl", "ok")
        # Redirige a GET /incidencias para mostrar la lista actualizada.
        return redirect(url_for("vista_incidencias"))

        estado_actual = request.args.get("estado", "")
        q_actual = request.args.get("q", "")
        lista = consultar_incidencias(estado=estado_actual, q=q_actual)

    # Solo llega aquí en GET. Lee todas las incidencias del archivo.
    lista = consultar_incidencias()
    # Renderiza el template pasando la lista como variable "incidencias".
    return render_template("incidencias.html", incidencias=lista, estado_actual=estado_actual, q_actual=q_actual)
