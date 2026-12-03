# Bug-Fix & Completion Checklist (`FIXES.md`)

A step-by-step checklist to fix every current bug/crash and finish the remaining `TODO (alumno)` requirements so the project runs cleanly at 100%.

Work through **Priority 1 → Priority 4** in order, checking off `- [x]` as you go.

---

## Quick Navigation

- [Priority 1 — Critical Crashes (Fix First)](#priority-1--critical-crashes-fix-first)
- [Priority 2 — Logic, Form & Data Bugs](#priority-2--logic-form--data-bugs)
- [Priority 3 — Unfinished TODO Logic](#priority-3--unfinished-todo-logic)
- [Priority 4 — Polish & Final Delivery](#priority-4--polish--final-delivery)
- [Final Verification Checklist](#final-verification-checklist)

---

## Priority 1 — Critical Crashes (Fix First)

These 5 bugs immediately raise exceptions (`UnboundLocalError`, `UndefinedError`, `AttributeError`) when visiting pages or submitting forms.

### 1. Fix `UnboundLocalError` for `data` + move device saving out of `GET`
**Files:** `MiDispositivo.py` (lines 31–73), `menu.py` (lines 77–80 & 136–137), `templates/dispositivos.html` (lines 308–323)

- [ ] **Step 1.1 (`MiDispositivo.py`):** Move the `if campos is not None:` block from lines 31–33 so it runs **after** `data = {...}` and **after** `if psutil: data.update(...)`, right before `guardar_jsonl(data, jsonl_file)`:
  ```python
      # (Build data = {...} and if psutil: data.update({...}) first)

      if campos is not None:
          permitidos = {EQUIVALENCIAS.get(c, c) for c in campos}
          data = {k: v for k, v in data.items() if k == "timestamp" or k in permitidos}

      guardar_jsonl(data, jsonl_file)
      return data
  ```
  > **Why:** Python cannot filter `data.items()` before `data` is created; placing the filter before `data = {...}` also caused `data` to be overwritten.

- [ ] **Step 1.2 (`menu.py`):**
  1. **Delete** lines 136–137 from the `GET` section of `vista_dispositivos()`:
     ```python
     # DELETE these two lines from the GET section:
     campos = request.form.getlist("campos")
     info_dispositivo = guardar_info_dispositivo(campos=campos)
     ```
  2. Move `campos = request.form.getlist("campos")` **inside** `if accion == "guardar_dispositivo":` (lines 77–80):
     ```python
     if accion == "guardar_dispositivo":
         campos = request.form.getlist("campos")
         info_dispositivo = guardar_info_dispositivo(campos=campos)
         guardar_comando_red()
         flash("Información del dispositivo guardada en Network_Logs.jsonl", "ok")
     ```
  > **Why:** Saving device info on `GET` ran every time you loaded `/dispositivos`, writing unwanted entries with an empty `campos=[]`.

- [ ] **Step 1.3 (`templates/dispositivos.html`, lines 308–323):** Move the `<form method="post">` tag so it wraps the checkboxes (or attach `form="form-dispositivo"` to each `<input type="checkbox">`):
  ```html
  <form method="post" style="margin-top: 0.85rem;">
    <input type="hidden" name="accion" value="guardar_dispositivo">
    <dl>
      {% for clave, valor in info_red.items() %}
        <dt>
          <label style="display: flex; align-items: center; gap: 0.4rem;">
            <input type="checkbox" name="campos" value="{{ clave }}" checked style="width: auto;">
            {{ clave }}
          </label>
        </dt>
        <dd>{{ valor }}</dd>
      {% endfor %}
    </dl>
    <button type="submit" style="margin-top: 0.85rem;">Guardar info en Network_Logs.jsonl</button>
  </form>
  ```
  > **Why:** Inputs outside `<form>` are never sent to Flask when you click the submit button. Wrapping `<dt>` around `<label>` also keeps `<dl>` semantically valid.

---

### 2. Fix `UndefinedError: 'datos' is undefined` in Reports
**File:** `templates/dispositivos.html` (lines 431–432)

- [ ] **Step 2.1:** Change the loop variable name from `cantidad` to `datos` (and optionally add `%` after `datos.porcentaje`):
  ```html
  {% for tipo, datos in reportes.tipos_logs.items() %}
    <li><strong>{{ tipo }}:</strong> {{ datos.cantidad }} ({{ datos.porcentaje }}%)</li>
  {% else %}
    <li class="muted">Sin datos aún.</li>
  {% endfor %}
  ```
  > **Why:** `resumen_por_tipo()` returns `{"cantidad": N, "porcentaje": P}` for each key, and the `<li>` reads `datos.cantidad`, so the `for` variable must be named `datos`.

---

### 3. Fix `UnboundLocalError: 'estado_actual'` in `/incidencias`
**File:** `menu.py` (`vista_incidencias`, lines 193–198)

- [ ] **Step 3.1:** Move `estado_actual` and `q_actual` **out** of `if request.method == "POST":` (unindent 4 spaces) and remove the duplicate `lista = consultar_incidencias()` on line 197:
  ```python
      if request.method == "POST":
          # ... existing validation, registrar_incidencia(), flash(), and:
          return redirect(url_for("vista_incidencias"))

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
  > **Why:** Lines 193–195 were after `return redirect(...)` inside `if POST`, making them unreachable and leaving `estado_actual` / `q_actual` undefined on `GET`.

---

### 4. Fix `random.randit` typo in `generar_host_simulado`
**File:** `escanear_red.py` (line 30)

- [ ] **Step 4.1:** Fix `randit` → `randint` (and add a space before `for`):
  ```python
  mac = ":".join(f"{random.randint(0, 255):02x}" for _ in range(6))
  ```

---

### 5. Fix `platform.system.lower()` missing `()` in `hacer_ping`
**File:** `escanear_red.py` (lines 52–53)

- [ ] **Step 5.1:** Add parentheses to `platform.system()` and use `-W` on Unix:
  ```python
  es_win = platform.system().lower() == "windows"
  cmd = ["ping", "-n", "1", "-w", "300", ip] if es_win else ["ping", "-c", "1", "-W", "1", ip]
  ```

---

## Priority 2 — Logic, Form & Data Bugs

These don't crash the app, so they are easy to miss—but they corrupt counts, leak records, or break filtering.

### 6. Remove duplicate `registros.append(json.loads(linea))` in `reportes.py`
**File:** `reportes.py` (lines 28–33)

- [ ] **Step 6.1:** Delete line 33 (`registros.append(json.loads(linea))`) right below the `try/except`:
  ```python
  try:
      registros.append(json.loads(linea))
  except json.JSONDecodeError:
      print("Error al decodificar JSON")
      continue
  ```
  > **Why:** Line 33 caused every valid log and inventory entry to be appended **twice**, doubling all report counts and making every single IP look duplicated.

---

### 7. Fix indentation & `"en proceso"` typo in `incidencias.py`
**File:** `incidencias.py` (line 24 and lines 79–84)

- [ ] **Step 7.1 (line 24):** Fix `"en proceso"` → `"en_proceso"` to match the HTML `<option>` value:
  ```python
  ESTADOS_VALIDOS = {"abierta", "en_proceso", "cerrada"}
  ```
- [ ] **Step 7.2 (lines 79–84):** Indent `encontradas.append(registro)` inside `if registro.get("tipo") == "incidencia":`:
  ```python
  if registro.get("tipo") == "incidencia":
      if estado and registro.get("estado") != estado:
          continue
      if q and q not in registro.get("titulo", "").lower():
          continue
      encontradas.append(registro)
  ```
  > **Why:** Unindented, every traffic log, device snapshot, and IP config record in `Network_Logs.jsonl` gets added to the incidents list.

---

### 8. Fix `<option value="...">` attribute bug in `incidencias.html`
**File:** `templates/incidencias.html` (lines 190–193)

- [ ] **Step 8.1:** Move `{% if ... %}selected{% endif %}` **outside** the `value="..."` quotes (and put *"Todos"* first so it's the default):
  ```html
  <select id="filtro_estado" name="estado">
    <option value="">Todos</option>
    <option value="abierta" {% if estado_actual == 'abierta' %}selected{% endif %}>abierta</option>
    <option value="en_proceso" {% if estado_actual == 'en_proceso' %}selected{% endif %}>en_proceso</option>
    <option value="cerrada" {% if estado_actual == 'cerrada' %}selected{% endif %}>cerrada</option>
  </select>
  ```
  > **Why:** Putting Jinja inside `value="..."` turns the submitted value into `"abierta  selected"`, breaking filtering.

---

### 9. Fix scan `cantidad` validation & remove redundant `try/except` in `menu.py`
**File:** `menu.py` (lines 82–93 and lines 111–121)

- [ ] **Step 9.1 (`elif accion == "escanear":`, lines 82–93):** Read `"cantidad"` (not `"cantidad_eventos"`), keep the validated `int`, and fix flash category casing (`"error"`):
  ```python
  elif accion == "escanear":
      try:
          cantidad = int(request.form.get("cantidad", "3"))
          if not (1 <= cantidad <= 500):
              raise ValueError
      except ValueError:
          flash("La cantidad de hosts debe estar entre 1 y 500.", "error")
          return redirect(url_for("vista_dispositivos"))
      rango = request.form.get("rango", "192.168.1.0/24")
      hosts = escanear_red(cantidad, rango)
      flash(f"Escaneo simulado: {len(hosts)} host(s) guardados.", "ok")
  ```
- [ ] **Step 9.2 (`elif accion == "simular_trafico":`, lines 111–121):** Delete the redundant second `try/except` block on lines 118–121 and use `"error"` (lowercase) in line 116.

---

### 10. Validate `mascara` properly & remove duplicate imports in `configurar_ip.py`
**File:** `configurar_ip.py` (lines 6, 9, 11–23, 67–69)

- [ ] **Step 10.1:** Remove unused `from ipaddress import IPv4Address` (line 6) and duplicate `guardar_jsonl` (line 9).
- [ ] **Step 10.2:** Simplify `_es_ipv4_valida(valor, es_mascara=False)` and pass `es_mascara=True` when checking `mascara`:
  ```python
  def _es_ipv4_valida(valor, es_mascara=False):
      try:
          if es_mascara:
              ipaddress.IPv4Network(f"0.0.0.0/{valor}", strict=False)
          else:
              ipaddress.IPv4Address(valor)
          return True
      except ValueError:
          return False
  ```
  And in `configurar_ip_simulada()`:
  ```python
  for name, valor, es_mask in [
      ("Nueva IP", nueva_ip, False),
      ("Máscara", mascara, True),
      ("Gateway", gateway, False),
  ]:
      if not _es_ipv4_valida(valor, es_mascara=es_mask):
          return {"Error": f"El campo '{name}' ({valor}) no tiene una IPv4 válida."}
  ```
- [ ] **Step 10.3 (Optional consistency):** Decide whether `ip_configurada` entries written by `configurar_ip.py` should appear in Section 3's inventory table or not. If you want them visible, update `inventario.py` line 45 to:
  ```python
  if registro.get("tipo") in {"host_descubierto", "ip_configurada"}:
  ```

---

### 11. Fix minor HTML attributes in `dispositivos.html` (Section 3)
**File:** `templates/dispositivos.html` (lines 389–393)

- [ ] **Step 11.1:** Fix the extra double quote `""` on `<form>`, remove the leading space in `for=" buscar_ip"`, place the search form above the table, and add a reset link when filtering:
  ```html
  <form method="get" style="margin-bottom: 0.85rem;">
    <label for="buscar_ip">Buscar por IP</label>
    <input id="buscar_ip" name="buscar_ip" value="{{ buscar_ip }}" placeholder="Ej. 192.168.1">
    <button type="submit">Buscar</button>
    {% if buscar_ip %}
      <a href="{{ url_for('vista_dispositivos') }}" style="font-size: 0.9rem;">Limpiar filtro</a>
    {% endif %}
  </form>
  ```

---

## Priority 3 — Unfinished TODO Logic

### 12. Wire real prefix, `rango`, and optional `ping` in `escanear_red.py`
**File:** `escanear_red.py` (lines 4, 16–35, 57–92)

- [ ] **Step 12.1:** Remove unused `from unittest import expectedFailure` (line 4).
- [ ] **Step 12.2:** Don't call `obtener_ip_local()` at import time in default parameters; default `rango=""` and `prefijo="192.168.1"`:
  ```python
  def generar_host_simulado(indice, prefijo="192.168.1"):
      # ...
      "ip": f"{prefijo}.{random.randint(2, 254)}",
  ```
- [ ] **Step 12.3:** Inside `escanear_red(cantidad=3, rango="")`:
  1. If `rango` is empty, compute it at call time:
     ```python
     if not (rango or "").strip():
         rango = ".".join(obtener_ip_local().split(".")[:3]) + ".0/24"
     ```
  2. Extract the prefix from the validated `red` and pass it into `generar_host_simulado(i, prefijo=prefijo)`:
     ```python
     prefijo = ".".join(str(red.network_address).split(".")[:3])
     for i in range(1, cantidad + 1):
         host = generar_host_simulado(i, prefijo=prefijo)
         hosts.append(host)
         guardar_en_inventario(host)
     ```
  3. *(Optional if authorized for real ping)*: Pick IPs from `list(red.hosts())[:cantidad]`, call `hacer_ping(str(ip))`, and only save hosts where it returns `True`.

- [ ] **Step 12.4 (Optional HTML display):** If you want to see `mac`, `hostname`, `puerto_abierto`, and `latencia_ms` in Section 3, add `<th>` and `<td>` columns for them in `templates/dispositivos.html` (using `.get(..., '—')` so older records still render).

---

### 13. Render `ultimos_5_inventario` in Section 6 (optional completeness)
**File:** `templates/dispositivos.html` (lines 453–458)

- [ ] **Step 13.1:** `reportes.py` already computes `ultimos_5_inventario`. Render it right below `ultimos_5_logs`:
  ```html
  {% if reportes.ultimos_5_inventario %}
    <p class="muted" style="margin-top: 0.85rem;">Últimos 5 del inventario:</p>
    {% for item in reportes.ultimos_5_inventario %}
      <pre>{{ item }}</pre>
    {% endfor %}
  {% endif %}
  ```

---

## Priority 4 — Polish & Final Delivery

### 14. Style error flash banners distinctly
**Files:** `menu.py`, `templates/dispositivos.html`, `templates/incidencias.html`

- [ ] **Step 14.1:** Standardize all error flashes in `menu.py` to lowercase `"error"` (`flash(..., "error")`).
- [ ] **Step 14.2:** In both HTML templates, pass `category` to each `<li>` inside `.flash` and add CSS for `.flash-error` (or `.flash li.error`):
  ```html
  {% for category, message in messages %}
    <li class="{{ category }}">{{ message }}</li>
  {% endfor %}
  ```
  ```css
  .flash li.error {
    color: #991b1b;
    font-weight: 600;
  }
  ```

---

### 15. Turn off `debug` before final submission
**File:** `main.py` (line 20)

- [ ] **Step 15.1:** Once all tests pass, change `debug=True` to `debug=False`:
  ```python
  app.run(debug=False, port=port)
  ```

---

## Final Verification Checklist

After applying the fixes above, run these tests from the project folder:

- [ ] **1. Render check (no crashes on `GET`):**
  ```powershell
  python -c "from menu import app; c = app.test_client(); assert c.get('/dispositivos').status_code == 200; assert c.get('/incidencias').status_code == 200; print('GET routes OK')"
  ```
- [ ] **2. Device checkboxes (`POST`):** Uncheck one field in Section 1, click **Guardar info**, and confirm only the checked fields (+ `timestamp`) appear in `Network_Logs.jsonl` under Section 6 (`Último log`).
- [ ] **3. Network scan (`POST`) + Inventory (`GET`):** Run a scan with `cantidad=3` and `rango=192.168.10.0/24`; verify 3 hosts appear sorted by IP, `Hosts activos` updates, and IP search + duplicate badges work.
- [ ] **4. Simulated IP (`POST`):** Test both an invalid IP (e.g. `999.1.1.1` → shows error flash, nothing saved) and a valid IP (`192.168.1.50` → succeeds).
- [ ] **5. Traffic simulation (`POST`) + Reports:** Generate 20 events and confirm `total_logs`, `bloqueados`, percentages (`100%` sum), and `Últimos 5 Logs` match the actual line count of `Network_Logs.jsonl`.
- [ ] **6. Incidents (`POST` + `GET` filter):** Create one `abierta` and one `en_proceso` incident, confirm both show their short UUID `id` and `prioridad`, and test filtering by `estado` and keyword `q`.
