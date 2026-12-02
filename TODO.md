# Guía paso a paso para completar todos los `TODO (alumno)`

Lista completa y ordenada de cada `TODO (alumno)` del proyecto con sus pasos exactos, ejemplos de código y detalles clave. Puedes ir marcando las casillas `- [x]` conforme los termines.

---

## Índice rápido

- [1. Configuración de IP (`configurar_ip.py` + `dispositivos.html` + `menu.py`)](#1-configuración-de-ip)
- [2. Escaneo de red (`escanear_red.py` + `dispositivos.html` + `menu.py`)](#2-escaneo-de-red)
- [3. Incidencias (`incidencias.py` + `incidencias.html` + `menu.py`)](#3-incidencias)
- [4. Inventario (`inventario.py` + `dispositivos.html` + `menu.py`)](#4-inventario)
- [5. Selección de campos con checkbox y validación de formularios (`dispositivos.html` + `menu.py` + `MiDispositivo.py`)](#5-selección-de-campos-con-checkbox-y-validación-de-formularios)
- [6. Reportes (`reportes.py` + `dispositivos.html`)](#6-reportes)
- [7. Preparación para entrega final (`main.py` + `menu.py`)](#7-preparación-para-entrega-final)

---

## 1. Configuración de IP

**Ubicaciones:**
- `configurar_ip.py` (líneas 127–130 y línea 162)
- `templates/dispositivos.html` (línea 347)
- `menu.py` (líneas 173–185)

### Checklist
- [ ] **Paso 1.1:** Importar `ipaddress` y `socket` al inicio de `configurar_ip.py`.
- [ ] **Paso 1.2:** Crear una función auxiliar `_es_ipv4_valida(valor)` usando `ipaddress.IPv4Address(valor)`:
  ```python
  def _es_ipv4_valida(valor):
      try:
          ipaddress.IPv4Address(valor)
          return True
      except ValueError:
          return False
  ```
  > **¿Por qué `ipaddress` y no solo regex?** Una expresión regular simple como `\d+\.\d+\.\d+\.\d+` acepta IPs imposibles como `999.999.999.999`. `ipaddress.IPv4Address` valida que cada octeto esté entre `0` y `255`.
  > *(Opcional para `mascara`: `ipaddress.IPv4Network(f"0.0.0.0/{mascara}", strict=False)` verifica también que sea una máscara de subred continua válida).*

- [ ] **Paso 1.3:** Validar `nueva_ip`, `mascara` y `gateway` al inicio de `configurar_ip_simulada()` y devolver un error amigable si alguno falla:
  ```python
  for nombre, valor in [("Nueva IP", nueva_ip), ("Máscara", mascara), ("Gateway", gateway)]:
      if not _es_ipv4_valida(valor):
          return {"error": f"El campo '{nombre}' ({valor}) no tiene un formato IPv4 válido."}
  ```

- [ ] **Paso 1.4:** Agregar el hostname actual al diccionario `registro`:
  ```python
  "hostname": socket.gethostname(),
  ```

- [ ] **Paso 1.5:** Guardar también un resumen en `Inventario_Red.jsonl`:
  1. En `configurar_ip.py` (línea 28), importar `guardar_en_inventario`:
     ```python
     from Output import ARCHIVO_LOG, guardar_en_inventario, guardar_jsonl
     ```
  2. Justo después de `guardar_jsonl(registro, ARCHIVO_LOG)`, agregar:
     ```python
     guardar_en_inventario({
         "timestamp": registro["timestamp"],
         "tipo": "ip_configurada",
         "interfaz": interfaz,
         "ip": nueva_ip,
         "estado": "simulado",
     })
     ```
     > **Nota:** En `templates/dispositivos.html`, la tabla de inventario espera los campos `tipo`, `ip`, `estado` y `timestamp`. Con esa estructura se mostrará sin problemas (si en el punto 4 filtras `leer_inventario()` solo por `tipo == "host_descubierto"`, ten en cuenta que este tipo `"ip_configurada"` quedará oculto a menos que también lo permitas).

- [ ] **Paso 1.6:** Mostrar el error con `flash()` en `menu.py` (`elif accion == "configurar_ip":`):
  ```python
  if "error" in resultado_ip:
      flash(resultado_ip["error"], "error")
  else:
      flash("Simulación de IP completada (NO se cambió la red real).", "ok")
  ```
  *(Opcional en `dispositivos.html`)*: usa `<li class="{{ category }}">{{ message }}</li>` dentro de `<ul class="flash">` y agrega una regla CSS `.flash li.error` para que los mensajes de error salgan en color rojo/naranja.

---

## 2. Escaneo de red

**Ubicaciones:**
- `escanear_red.py` (líneas 42–46 y líneas 102–106)
- `templates/dispositivos.html` (línea 282)
- `menu.py` (líneas 168–172)

### Checklist
- [ ] **Paso 2.1:** Agregar el campo `rango` al formulario en `templates/dispositivos.html` (antes del botón en sección 2):
  ```html
  <label for="rango">Rango de red</label>
  <input id="rango" name="rango" value="192.168.1.0/24" placeholder="192.168.1.0/24">
  ```

- [ ] **Paso 2.2:** Leer `rango` en `menu.py` (`elif accion == "escanear":`) y pasarlo a `escanear_red`:
  ```python
  rango = request.form.get("rango", "192.168.1.0/24")
  hosts = escanear_red(cantidad, rango)
  ```

- [ ] **Paso 2.3:** Validar el rango CIDR en `escanear_red.py` usando `re` e `ipaddress`:
  1. Importar `re`, `ipaddress` y `obtener_ip_local` (desde `generador_logs`).
  2. Cambiar firma: `def escanear_red(cantidad=3, rango=""):`
  3. Si `rango` viene vacío, usar el prefijo real del equipo: `".".join(obtener_ip_local().split(".")[:3]) + ".0/24"`.
  4. Validar formato con regex y luego con `ipaddress`:
     ```python
     if not re.match(r"^(\d{1,3}\.){3}\d{1,3}/(3[0-2]|[12]?\d)$", rango.strip()):
         return []  # o devolver mensaje de error para flash()
     try:
         red = ipaddress.ip_network(rango.strip(), strict=False)
     except ValueError:
         return []
     ```

- [ ] **Paso 2.4:** Mejorar `generar_host_simulado(indice, prefijo="192.168.1")` en `escanear_red.py`:
  1. Usar el prefijo de tu red local (por ejemplo `".".join(str(red.network_address).split(".")[:3])` o tomando una IP al azar de `list(red.hosts())`).
  2. Agregar `mac`, `hostname`, `puerto_abierto`, `latencia_ms` y variar `estado` con `random.choice`:
     ```python
     mac = ":".join(f"{random.randint(0, 255):02x}" for _ in range(6))
     return {
         "timestamp": datetime.now().isoformat(),
         "tipo": "host_descubierto",
         "indice": indice,
         "ip": f"{prefijo}.{random.randint(2, 254)}",
         "mac": mac,
         "hostname": f"host-{indice}.local",
         "puerto_abierto": random.choice([22, 80, 443, 445, 3389]),
         "latencia_ms": round(random.uniform(0.5, 45.0), 2),
         "estado": random.choice(["activo", "inactivo"]),
     }
     ```
  3. *(Opcional)* Mostrar `mac`, `hostname`, `puerto_abierto` y `latencia_ms` agregando columnas `<th>` y `<td>` en `templates/dispositivos.html`.

- [ ] **Paso 2.5 (Avanzado / Solo con autorización):** Implementar `ping` real con `subprocess`:
  ```python
  import platform, subprocess

  def hacer_ping(ip):
      es_win = platform.system().lower() == "windows"
      cmd = ["ping", "-n", "1", "-w", "300", ip] if es_win else ["ping", "-c", "1", "-W", "1", ip]
      res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
      return res.returncode == 0
  ```
  Luego, solo llamar a `guardar_en_inventario(host)` si `hacer_ping(ip)` devuelve `True`.
  > **Cuidado:** Hacer 254 pings uno tras otro dentro de una petición web puede tardar minutos y trabar la pestaña. Limita la cantidad (p. ej. máximo 20 hosts) o usa `concurrent.futures.ThreadPoolExecutor`.

---

## 3. Incidencias

**Ubicaciones:**
- `incidencias.py` (líneas 58–61 y líneas 114–116)
- `templates/incidencias.html` (línea 171 y línea 207)
- `menu.py` (línea 262)

### Checklist
- [ ] **Paso 3.1:** Agregar el campo `prioridad` al formulario en `templates/incidencias.html` (línea 171):
  ```html
  <label for="prioridad">Prioridad</label>
  <select id="prioridad" name="prioridad">
    <option value="baja">baja</option>
    <option value="media" selected>media</option>
    <option value="alta">alta</option>
  </select>
  ```

- [ ] **Paso 3.2:** Validar `estado` y `prioridad`, y generar un `id` único en `incidencias.py` (`registrar_incidencia`):
  1. Importar `uuid` al inicio de `incidencias.py`.
  2. Actualizar firma: `def registrar_incidencia(titulo="", descripcion="", estado="abierta", ip_afectada="", prioridad="media"):`
  3. Validar valores permitidos:
     ```python
     ESTADOS_VALIDOS = {"abierta", "en_proceso", "cerrada"}
     PRIORIDADES_VALIDAS = {"baja", "media", "alta"}
     if estado not in ESTADOS_VALIDOS:
         estado = "abierta"
     if prioridad not in PRIORIDADES_VALIDAS:
         prioridad = "media"
     ```
  4. Agregar al diccionario `incidencia`:
     ```python
     "id": str(uuid.uuid4())[:8],
     "prioridad": prioridad,
     ```

- [ ] **Paso 3.3:** Validar campos obligatorios y mostrar el `id` después de guardar en `menu.py` (`vista_incidencias`):
  ```python
  if request.method == "POST":
      titulo = request.form.get("titulo", "").strip()
      descripcion = request.form.get("descripcion", "").strip()
      estado = request.form.get("estado", "abierta").strip()
      prioridad = request.form.get("prioridad", "media").strip()

      if not titulo or not descripcion:
          flash("Título y descripción son obligatorios.", "error")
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
  ```
  > **¿Por qué validar en backend si HTML ya tiene `required`?** Cualquier usuario puede quitar `required` desde DevTools o enviar un POST directo con `curl`. El servidor nunca debe confiar solo en el navegador.

- [ ] **Paso 3.4:** Mostrar `ID` y `Prioridad` en la tabla de `templates/incidencias.html`:
  Agrega `<th>ID</th>` y `<th>Prioridad</th>` en `<thead>` y `<td>{{ item.get('id', '—') }}</td>` / `<td>{{ item.get('prioridad', 'media') }}</td>` en `<tbody>` (el valor por defecto protege incidencias antiguas que no tenían esos campos).

- [ ] **Paso 3.5:** Filtrar por `estado` y buscar por palabra clave (`q`) con **query string** (`GET`):
  1. En `templates/incidencias.html` (arriba de la tabla de incidencias registradas), agregar un formulario `method="get"`:
     ```html
     <form method="get" style="margin-bottom: 1rem;">
       <label for="filtro_estado">Filtrar por estado</label>
       <select id="filtro_estado" name="estado">
         <option value="">Todos</option>
         <option value="abierta" {% if estado_actual == 'abierta' %}selected{% endif %}>abierta</option>
         <option value="en_proceso" {% if estado_actual == 'en_proceso' %}selected{% endif %}>en_proceso</option>
         <option value="cerrada" {% if estado_actual == 'cerrada' %}selected{% endif %}>cerrada</option>
       </select>
       <label for="q">Buscar en título</label>
       <input id="q" name="q" value="{{ q_actual }}" placeholder="Palabra clave...">
       <button type="submit">Filtrar</button>
     </form>
     ```
  2. En `incidencias.py`, actualizar `consultar_incidencias(estado="", q="")`:
     ```python
     estado = (estado or "").strip()
     q = (q or "").strip().lower()
     ```
     Dentro del bucle `if registro.get("tipo") == "incidencia":`:
     ```python
     if estado and registro.get("estado") != estado:
         continue
     if q and q not in registro.get("titulo", "").lower():
         continue
     encontradas.append(registro)
     ```
  3. En `menu.py` (`vista_incidencias`), leer los query params con `request.args` (no `request.form`):
     ```python
     estado_actual = request.args.get("estado", "")
     q_actual = request.args.get("q", "")
     lista = consultar_incidencias(estado=estado_actual, q=q_actual)
     return render_template(
         "incidencias.html",
         incidencias=lista,
         estado_actual=estado_actual,
         q_actual=q_actual,
     )
     ```

---

## 4. Inventario

**Ubicaciones:**
- `inventario.py` (líneas 47–50 y líneas 96–98)
- `menu.py` (línea 209)
- `templates/dispositivos.html` (líneas 299–329)

### Checklist
- [ ] **Paso 4.1:** En `inventario.py` (`leer_inventario()`), filtrar solo registros con `tipo == "host_descubierto"`:
  ```python
  registro = json.loads(linea)
  if registro.get("tipo") == "host_descubierto":
      registros.append(registro)
  ```

- [ ] **Paso 4.2:** Ordenar por IP numéricamente antes de devolver `registros`:
  Importar `ipaddress` al inicio de `inventario.py` y ordenar así:
  ```python
  def _clave_ip(reg):
      try:
          return ipaddress.IPv4Address(reg.get("ip", "0.0.0.0"))
      except ValueError:
          return ipaddress.IPv4Address("0.0.0.0")

  registros.sort(key=_clave_ip)
  ```
  > **¿Por qué no `registros.sort(key=lambda r: r.get("ip", ""))`?** Ordenar como texto coloca `"192.168.1.10"` antes que `"192.168.1.2"` (orden alfabético, no numérico).

- [ ] **Paso 4.3:** Contar cuántos hosts tienen `estado == "activo"`:
  Crea un helper `contar_activos(registros)` en `inventario.py`:
  ```python
  def contar_activos(registros):
      return sum(1 for r in registros if r.get("estado") == "activo")
  ```
  > **Importante:** No cambies el tipo de retorno de `leer_inventario()` (debe seguir devolviendo una `list`) para no romper el bucle `{% for item in inventario %}` en `dispositivos.html`. En `menu.py`, calcula `activos = contar_activos(inventario)` y pásalo a `render_template(..., activos=activos)` para mostrarlo en la sección 3.

- [ ] **Paso 4.4:** Marcar dispositivos con IP duplicada y agregar búsqueda por IP en `ver_inventario(buscar_ip="")`:
  1. Importar `Counter` desde `collections`.
  2. En `ver_inventario(buscar_ip="")`:
     ```python
     registros = leer_inventario()
     conteo_ips = Counter(r.get("ip", "") for r in registros)
     for r in registros:
         r["duplicado"] = conteo_ips.get(r.get("ip", ""), 0) > 1

     buscar_ip = (buscar_ip or "").strip()
     if buscar_ip:
         registros = [r for r in registros if buscar_ip in r.get("ip", "")]
     return registros
     ```
     *(Se marcan los duplicados **antes** de filtrar por búsqueda para saber si una IP está repetida en todo el archivo).*
  3. En `menu.py`:
     ```python
     buscar_ip = request.args.get("buscar_ip", "")
     inventario = ver_inventario(buscar_ip=buscar_ip)
     ```
     Pasar `buscar_ip=buscar_ip` a `render_template`.
  4. En `templates/dispositivos.html` (sección 3), agregar el formulario de búsqueda `method="get"` y mostrar una etiqueta cuando `item.get('duplicado')` sea verdadero:
     ```html
     <form method="get" style="margin-bottom: 0.85rem;">
       <label for="buscar_ip">Buscar por IP</label>
       <input id="buscar_ip" name="buscar_ip" value="{{ buscar_ip }}" placeholder="Ej. 192.168.1">
       <button type="submit">Buscar</button>
     </form>
     ```
     Y en la celda de IP:
     ```html
     <td>
       {{ item.get('ip', 'N/D') }}
       {% if item.get('duplicado') %}<span class="estado">Duplicado</span>{% endif %}
     </td>
     ```

---

## 5. Selección de campos con checkbox y validación de formularios

**Ubicaciones:**
- `templates/dispositivos.html` (línea 269)
- `menu.py` (línea 160 y líneas 190–195)
- `MiDispositivo.py` (línea 15)

### Checklist
- [ ] **Paso 5.1:** Agregar checkboxes en `templates/dispositivos.html` (sección 1, línea 269):
  ```html
  {% for clave in info_red.keys() %}
    <label style="display:flex; align-items:center; gap:0.4rem;">
      <input type="checkbox" name="campos" value="{{ clave }}" checked style="width:auto;">
      {{ clave }}
    </label>
  {% endfor %}
  ```

- [ ] **Paso 5.2:** Leer la lista completa de checkboxes en `menu.py` usando `.getlist()`:
  ```python
  campos = request.form.getlist("campos")
  info_dispositivo = guardar_info_dispositivo(campos=campos)
  ```
  > **Detalle clave de Flask:** Si usas `request.form.get("campos")`, Flask solo te da el **primer** checkbox marcado. Para obtener todos los marcados en una lista de Python, debes usar `request.form.getlist("campos")`.

- [ ] **Paso 5.3:** Filtrar los campos en `MiDispositivo.py` (`guardar_info_dispositivo`):
  1. Cambiar firma: `def guardar_info_dispositivo(jsonl_file=ARCHIVO_LOG, campos=None):`
  2. Ten en cuenta que `info_red` (en `generador_logs.py`) usa nombres en español (`ip_local`, `sistema_operativo`, `version_sistema`, `mac_address`, `hostname`) y `MiDispositivo.py` usa nombres en inglés (`ip`, `system`, `release`, `mac`, `hostname`). Usa un diccionario de equivalencias:
     ```python
     EQUIVALENCIAS = {
         "ip_local": "ip",
         "mac_address": "mac",
         "sistema_operativo": "system",
         "version_sistema": "release",
         "hostname": "hostname",
     }
     if campos is not None:
         permitidos = {EQUIVALENCIAS.get(c, c) for c in campos}
         data = {k: v for k, v in data.items() if k == "timestamp" or k in permitidos}
     ```
     Con `k == "timestamp"` te aseguras de conservar siempre la fecha del registro.

- [ ] **Paso 5.4:** Validar todos los formularios en `menu.py` (línea 160 y línea 190):
  1. Verificar que `accion` sea una de las 4 válidas:
     ```python
     ACCIONES_VALIDAS = {"guardar_dispositivo", "escanear", "configurar_ip", "simular_trafico"}
     if accion not in ACCIONES_VALIDAS:
         flash("Acción no reconocida.", "error")
         return redirect(url_for("vista_dispositivos"))
     ```
  2. En `simular_trafico` (el campo `cantidad_eventos` ya se lee del formulario, así que falta validar límites y errores):
     ```python
     try:
         cantidad = int(request.form.get("cantidad_eventos", "50"))
         if not (1 <= cantidad <= 5000):
             raise ValueError
     except ValueError:
         flash("La cantidad de eventos debe estar entre 1 y 5000.", "error")
         return redirect(url_for("vista_dispositivos"))
     ```
  3. Hacer la misma validación de rango (p. ej. `1 <= cantidad <= 500`) en `elif accion == "escanear":` para evitar que alguien envíe `9999999` y sature el disco.

---

## 6. Reportes

**Ubicaciones:**
- `reportes.py` (línea 50, línea 93 y líneas 143–145)
- `templates/dispositivos.html` (línea 374)

### Checklist
- [ ] **Paso 6.1:** Proteger `leer_jsonl()` contra líneas corruptas en `reportes.py` (línea 50):
  ```python
  try:
      registros.append(json.loads(linea))
  except json.JSONDecodeError:
      continue
  ```
  > **¿Por qué?** Si alguien edita el `.jsonl` manualmente o se corta la luz mientras se escribía una línea, sin este `try/except` toda la página `/dispositivos` lanzará error 500.

- [ ] **Paso 6.2:** Ordenar de mayor a menor y calcular porcentajes en `resumen_por_tipo()` (`reportes.py`, línea 93):
  ```python
  total = len(registros)
  ordenado = sorted(conteo.items(), key=lambda par: par[1], reverse=True)
  return {
      tipo: {
          "cantidad": cantidad,
          "porcentaje": round((cantidad / total) * 100, 1) if total > 0 else 0.0,
      }
      for tipo, cantidad in ordenado
  }
  ```
  **¡Ojo con el template!** Como cada entrada pasa a ser un diccionario `{"cantidad": X, "porcentaje": Y}`, actualiza `templates/dispositivos.html` (líneas 364–366):
  ```html
  {% for tipo, datos in reportes.tipos_logs.items() %}
    <li><strong>{{ tipo }}:</strong> {{ datos.cantidad }} ({{ datos.porcentaje }}%)</li>
  {% else %}
    <li class="muted">Sin datos aún.</li>
  {% endfor %}
  ```

- [ ] **Paso 6.3:** Incluir los últimos 5 registros y detectar IPs repetidas en `obtener_reportes()` (`reportes.py`, líneas 143–157):
  ```python
  from collections import Counter

  conteo_ips = Counter(r.get("ip") for r in inventario if r.get("ip"))
  ips_repetidas = {ip: cnt for ip, cnt in conteo_ips.items() if cnt > 1}
  ```
  Y en el `return` de `obtener_reportes()`:
  ```python
  "ultimos_5_logs": logs[-5:][::-1],
  "ultimos_5_inventario": inventario[-5:][::-1],
  "ips_repetidas": ips_repetidas,
  ```
  > `logs[-5:]` nunca falla aunque haya 0, 1 o 3 elementos (a diferencia de `logs[-1]`), y `[::-1]` los invierte para que el más reciente quede arriba.

- [ ] **Paso 6.4:** Mostrar los últimos 5 registros y las IPs repetidas en `templates/dispositivos.html` (línea 374):
  ```html
  <p class="muted" style="margin-top: 0.85rem;">IPs repetidas en inventario:</p>
  <ul class="report-list">
    {% for ip, cantidad in reportes.ips_repetidas.items() %}
      <li><strong>{{ ip }}:</strong> {{ cantidad }} veces</li>
    {% else %}
      <li class="muted">Sin IPs repetidas.</li>
    {% endfor %}
  </ul>

  {% if reportes.ultimos_5_logs %}
    <p class="muted" style="margin-top: 0.85rem;">Últimos 5 logs:</p>
    {% for log in reportes.ultimos_5_logs %}
      <pre>{{ log }}</pre>
    {% endfor %}
  {% endif %}
  ```

---

## 7. Preparación para entrega final

**Ubicaciones:**
- `main.py` (líneas 45–48)
- `menu.py` (línea 43)

### Checklist
- [ ] **Paso 7.1:** Desactivar `debug` y configurar el puerto en `main.py` antes de entregar:
  ```python
  import os
  port = int(os.environ.get("PORT", 5000))
  app.run(debug=False, port=port)
  ```
  > **¿Por qué?** Con `debug=True`, si ocurre un error y alguien externo tiene acceso a tu red/puerto, la consola interactiva de Werkzeug permite ejecutar código Python arbitrario en tu computadora.
- [ ] **Paso 7.2:** En `menu.py`, mover `app.secret_key` a una variable de entorno (con un valor por defecto solo para desarrollo local):
  ```python
  import os
  app.secret_key = os.environ.get("FLASK_SECRET_KEY", "integradora-utez-cambiar-en-produccion")
  ```
