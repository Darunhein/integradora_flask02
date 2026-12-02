# Integradora Flask — Gestión y Simulación de Red

Aplicación web en **Flask** para consultar información del dispositivo local, simular escaneos e inventario de red, generar tráfico simulado, registrar incidencias y visualizar reportes usando archivos **JSONL** como almacenamiento ligero.

> [!NOTE]
> Este README incluye además la **explicación completa línea por línea** del proyecto: qué hace cada módulo, por qué está diseñado así y cómo fluye la información. Si estás completando los ejercicios pendientes, revisa la guía paso a paso en [`TODO.md`](TODO.md).

---

## Cómo ejecutar el proyecto

1. **Requisitos**: Python 3.10+ y `flask` (opcionalmente `psutil` para métricas de hardware en `MiDispositivo.py`).
   ```bash
   pip install flask psutil
   ```
2. **Arrancar el servidor**:
   ```bash
   python main.py
   ```
3. **Abrir en el navegador**:
   - Vista principal (Dispositivos y red): `http://127.0.0.1:5000/dispositivos`
   - Vista de Incidencias: `http://127.0.0.1:5000/incidencias`

---

## Índice de la explicación técnica

1. [Arquitectura general](#1-arquitectura-general)
2. [Cómo arranca el servidor](#2-cómo-arranca-el-servidor)
3. [Output.py — el guardián de los archivos](#3-outputpy--el-guardián-de-los-archivos)
4. [generador_logs.py — obtener info de red y simular tráfico](#4-generador_logspy--obtener-info-de-red-y-simular-tráfico)
5. [MiDispositivo.py — datos profundos del equipo local](#5-midispositivopy--datos-profundos-del-equipo-local)
6. [escanear_red.py — simular un escaneo de red](#6-escanear_redpy--simular-un-escaneo-de-red)
7. [inventario.py — leer el inventario](#7-inventariopy--leer-el-inventario)
8. [incidencias.py — registrar y consultar incidencias](#8-incidenciaspy--registrar-y-consultar-incidencias)
9. [configurar_ip.py — simular un cambio de IP](#9-configurar_ippy--simular-un-cambio-de-ip)
10. [reportes.py — estadísticas del log](#10-reportespy--estadísticas-del-log)
11. [menu.py — el controlador Flask (rutas)](#11-menupy--el-controlador-flask-rutas)
12. [dispositivos.html — la página principal](#12-dispositivoshtml--la-página-principal)
13. [incidencias.html — la página de incidencias](#13-incidenciashtml--la-página-de-incidencias)
14. [Flujo completo de una acción: de clic a archivo](#14-flujo-completo-de-una-acción-de-clic-a-archivo)
15. [Formato JSONL explicado](#15-formato-jsonl-explicado)

---

## 1. Arquitectura general

```mermaid
flowchart TD
    U([Navegador]) -->|GET / POST HTTP| M[menu.py\nControlador Flask]
    M -->|render_template| D[dispositivos.html]
    M -->|render_template| I[incidencias.html]
    M --> GEN[generador_logs.py]
    M --> DIS[MiDispositivo.py]
    M --> ESC[escanear_red.py]
    M --> INV[inventario.py]
    M --> INC[incidencias.py]
    M --> CFG[configurar_ip.py]
    M --> REP[reportes.py]
    GEN --> OUT[Output.py]
    DIS --> OUT
    ESC --> OUT
    INC --> OUT
    CFG --> OUT
    OUT -->|append| NL[Network_Logs.jsonl]
    OUT -->|append| IR[Inventario_Red.jsonl]
    INV -->|read| IR
    REP -->|read| NL
    REP -->|read| IR
```

El proyecto sigue el patrón **MVC simplificado**:
- **Modelo**: los archivos JSONL (`Network_Logs.jsonl`, `Inventario_Red.jsonl`).
- **Vista**: los templates HTML (`templates/dispositivos.html`, `templates/incidencias.html`).
- **Controlador**: `menu.py` (recibe peticiones, llama a módulos, responde).

Cada módulo Python tiene **una sola responsabilidad**:

| Archivo | Responsabilidad |
|---|---|
| `Output.py` | Escribir en archivos JSONL |
| `generador_logs.py` | Obtener info de red y simular tráfico |
| `MiDispositivo.py` | Capturar datos profundos del hardware |
| `escanear_red.py` | Simular descubrimiento de hosts |
| `inventario.py` | Leer el inventario de hosts |
| `incidencias.py` | Registrar y consultar incidencias |
| `configurar_ip.py` | Simular cambio de IP |
| `reportes.py` | Leer y resumir los JSONL |
| `menu.py` | Rutas HTTP + orquestador |
| `main.py` | Punto de entrada único |

---

## 2. Cómo arranca el servidor

**`main.py`**

```python
from menu import crear_app          # (1)

def main():
    app = crear_app()               # (2)
    app.run(debug=True, port=5000)  # (3)

if __name__ == "__main__":
    main()                          # (4)
```

| Línea | Qué hace | Por qué |
|---|---|---|
| `(1)` | Importa la fábrica de Flask de `menu.py` | Separar el arranque de la configuración |
| `(2)` | Llama a `crear_app()` que devuelve el objeto Flask con rutas registradas | Patrón Application Factory |
| `(3)` | `debug=True` recarga el servidor al guardar código; `port=5000` = `http://127.0.0.1:5000` | Comodidad en desarrollo |
| `(4)` | Solo se ejecuta si el archivo es el punto de entrada, NO al ser importado | Evita que el servidor arranque al hacer `import main` |

---

## 3. Output.py — el guardián de los archivos

Este módulo es el **único autorizado** para escribir en archivos JSONL. Todos los demás módulos lo usan.

### Constantes globales

```python
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_LOG = os.path.join(BASE_DIR, "Network_Logs.jsonl")
ARCHIVO_INVENTARIO = os.path.join(BASE_DIR, "Inventario_Red.jsonl")
```

| Expresión | Qué devuelve | Por qué |
|---|---|---|
| `os.path.abspath(__file__)` | Ruta absoluta de `Output.py`, p. ej. `C:\...\Output.py` | Ruta completa sin importar desde dónde se ejecuta |
| `os.path.dirname(...)` | Solo el directorio: `C:\...\integradora_flask` | Referencia a la carpeta raíz del proyecto |
| `os.path.join(BASE_DIR, "Network_Logs.jsonl")` | `C:\...\integradora_flask\Network_Logs.jsonl` | Ruta portable (funciona en Windows, Mac y Linux) |

### `guardar_jsonl(registro, nombre_archivo)`

```python
with open(nombre_archivo, "a", encoding="utf-8") as archivo:
    archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
```

| Fragmento | Qué hace |
|---|---|
| `open(..., "a", ...)` | Abre el archivo en modo **append** (agrega al final). Si no existe, lo crea. |
| `encoding="utf-8"` | Garantiza que tildes y caracteres especiales se guarden correctamente. |
| `json.dumps(registro, ...)` | Convierte el dict Python `{"clave": "valor"}` al texto JSON `{"clave":"valor"}`. |
| `ensure_ascii=False` | Permite guardar caracteres no-ASCII (ñ, tildes) tal cual, sin convertirlos a `\uXXXX`. |
| `+ "\n"` | Agrega un salto de línea para que cada registro quede en su propia línea → formato JSONL. |

> [!TIP]
> JSONL (JSON Lines) es perfecto para logs: cada línea es un JSON completo e independiente. No hay que cargar el archivo entero para leer un registro. Agregar registros nunca reescribe el archivo.

---

## 4. generador_logs.py — obtener info de red y simular tráfico

### `obtener_ip_local()` — el truco UDP

```python
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.connect(("8.8.8.8", 80))
    return s.getsockname()[0]
```

| Fragmento | Qué hace |
|---|---|
| `socket.AF_INET` | Familia de direcciones IPv4 |
| `socket.SOCK_DGRAM` | Tipo UDP (sin conexión real) |
| `s.connect(("8.8.8.8", 80))` | No envía datos. Solo le dice al SO "¿qué interfaz usarías para llegar a 8.8.8.8?" |
| `s.getsockname()[0]` | El SO ya asignó la IP de salida al socket. Esta línea la lee. `[0]` = la IP, `[1]` = el puerto. |

> [!NOTE]
> UDP no establece conexión real (a diferencia de TCP). `connect()` en UDP es una operación puramente local: el SO decide qué interfaz usar pero no envía ningún paquete a la red. Es el método más confiable para saber tu IP real.

### `obtener_gateway_red()` — expresiones regulares

El texto de salida de `ipconfig` en Windows se ve así:
```text
   Puerta de enlace predeterminada . . . : 192.168.1.1
```

La expresión regular usada es: `r"Predeterminado.*?:\s*([0-9.]+)"`

| Fragmento regex | Significado |
|---|---|
| `Predeterminado` | Busca esta palabra exacta en el texto |
| `.*?` | Cualquier carácter (`.`), cero o más veces (`*`), modo no-greedy (`?`) |
| `:` | El carácter dos puntos literal |
| `\s*` | Cero o más espacios en blanco |
| `([0-9.]+)` | **Grupo de captura**: uno o más dígitos o puntos → la IP del gateway |

### `generar_ip()` — IPs aleatorias

```python
f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
```

- Octeto 1: 1–223 (evita 0 = red base, 224–255 = multicast/reservado)
- Octetos 2 y 3: 0–255 (rango completo)
- Octeto 4: 1–254 (evita 0 = dirección de red, 255 = broadcast)

### `crear_evento_red(ip_origen, ip_destino)` — simulando un firewall

```python
puertos_comunes = [80, 443, 22, 53, 8080]
estados = ["PERMITIDO", "BLOQUEADO", "SOSPECHOSO"]
protocolos = ["TCP", "UDP"]
```

`random.choice(lista)` elige un elemento al azar de la lista cada vez. Resultado: cada evento tiene puerto, estado y protocolo distintos, simulando tráfico de red real.

### `simular_trafico(cantidad_eventos)` — el bucle principal

```python
for _ in range(cantidad_eventos):
    ip_src = generar_ip()       # IP origen aleatoria
    ip_dst = "192.168.1.1"      # IP destino fija (el router)
    evento = crear_evento_red(ip_src, ip_dst)
    guardar_log_jsonl(evento)
```

El guión bajo `_` es convención Python para "no me importa el valor del índice". Se guarda cada evento inmediatamente dentro del bucle para no perder datos si ocurre un error a mitad.

---

## 5. MiDispositivo.py — datos profundos del equipo local

### `guardar_info_dispositivo()` — la construcción de la MAC

```python
"mac": ":".join(
    f"{(uuid.getnode() >> ele) & 0xff:02x}"
    for ele in range(40, -1, -8)
)
```

`uuid.getnode()` devuelve la MAC como un **entero de 48 bits**. Por ejemplo:
- MAC real: `AA:BB:CC:DD:EE:FF`
- Como entero: `0xAABBCCDDEEFF = 187723572702975`

`range(40, -1, -8)` genera: `40, 32, 24, 16, 8, 0` (6 valores, uno por byte).

Para cada valor:
- `uuid.getnode() >> 40` desplaza bits a la derecha 40 posiciones → extrae el byte más significativo (`AA`).
- `& 0xFF` enmascara para quedarse solo con los 8 bits del byte actual.
- `f"{...:02x}"` formatea el número como hexadecimal de 2 dígitos en minúscula.
- `":".join(...)` une los 6 bytes con `:` → `"aa:bb:cc:dd:ee:ff"`.

### `guardar_comando_red()` — subprocess

```python
resultado = subprocess.run(
    ["ipconfig", "/all"],
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="ignore",
)
salida = resultado.stdout
```

| Argumento | Qué hace |
|---|---|
| `["ipconfig", "/all"]` | Lista de comando y argumentos. Nunca usar cadena única (riesgo de inyección). |
| `capture_output=True` | Captura stdout y stderr en lugar de imprimirlos en la terminal. |
| `text=True` | Devuelve cadenas de texto, no bytes crudos. |
| `encoding="utf-8"` | Decodifica la salida con UTF-8. |
| `errors="ignore"` | Descarta bytes que no se puedan decodificar sin lanzar error. |
| `resultado.stdout` | El texto completo que el comando habría impreso en pantalla. |

---

## 6. escanear_red.py — simular un escaneo de red

### `generar_host_simulado(indice)`

```python
return {
    "timestamp": datetime.now().isoformat(),
    "tipo": "host_descubierto",
    "indice": indice,
    "ip": f"192.168.1.{random.randint(2, 254)}",
    "estado": "activo",
}
```

El campo `"tipo": "host_descubierto"` es una **etiqueta** que permite distinguir este registro de otros dentro del mismo archivo JSONL. Es el equivalente a un tag o categoría.

### `escanear_red(cantidad=3)`

```python
try:
    cantidad = int(cantidad)
except (TypeError, ValueError):
    cantidad = 3
```

Los datos de formularios HTML siempre llegan como **cadenas de texto** (`str`). `int()` los convierte a entero. Si el usuario escribió `"abc"` en el campo, `int("abc")` lanza `ValueError`; el `except` captura ese error y usa el valor por defecto `3` para que la app no se rompa.

---

## 7. inventario.py — leer el inventario

### `leer_inventario()` — lectura línea por línea de JSONL

```python
with open(nombre_archivo, "r", encoding="utf-8") as archivo:
    for linea in archivo:
        linea = linea.strip()
        if not linea:
            continue
        registros.append(json.loads(linea))
```

| Paso | Detalle |
|---|---|
| `for linea in archivo` | Python itera el archivo línea por línea sin cargarlo todo en memoria. |
| `linea.strip()` | Elimina el `\n` al final y espacios sobrantes. |
| `if not linea: continue` | Omite líneas vacías (la última línea de un JSONL suele estar vacía). |
| `json.loads(linea)` | Convierte el texto JSON `'{"ip":"192.168.1.5"}'` al dict Python `{"ip":"192.168.1.5"}`. |

---

## 8. incidencias.py — registrar y consultar incidencias

### `registrar_incidencia()` — limpieza de datos

```python
titulo = (titulo or "Sin título").strip()
```

Esta línea hace dos cosas en una:
1. `(titulo or "Sin título")`: si `titulo` es `None`, `""` o cualquier valor falsy, usa `"Sin título"` como reemplazo.
2. `.strip()`: elimina espacios en blanco al inicio y al final del resultado.

### `consultar_incidencias()` — filtrado por tipo

```python
registro = json.loads(linea)
if registro.get("tipo") == "incidencia":
    encontradas.append(registro)
```

`registro.get("tipo")` es más seguro que `registro["tipo"]` porque si el campo no existe en el dict, `.get()` devuelve `None` en lugar de lanzar `KeyError`. Esto es importante porque el mismo archivo `Network_Logs.jsonl` contiene registros de tipos distintos (tráfico, dispositivos, etc.).

---

## 9. configurar_ip.py — simular un cambio de IP

### El campo `"pasos"` como lista

```python
"pasos": [
    f"Seleccionando interfaz: {interfaz}",
    f"Asignando IP estática: {nueva_ip}",
    f"Aplicando máscara: {mascara}",
    f"Configurando gateway: {gateway}",
],
```

JSON soporta listas (`[]`) como valor de un campo. Esto permite guardar una secuencia ordenada de pasos pedagógicos en un solo campo del registro, en lugar de crear 4 campos separados (`paso1`, `paso2`, etc.).

---

## 10. reportes.py — estadísticas del log

### `resumen_por_tipo()` — contar con un dict

```python
conteo = {}
for registro in registros:
    tipo = registro.get("tipo", registro.get("estado", "sin_tipo"))
    conteo[tipo] = conteo.get(tipo, 0) + 1
```

Paso a paso:
1. `conteo = {}` → dict vacío al inicio.
2. `registro.get("tipo", registro.get("estado", "sin_tipo"))` → fallback encadenado:
   - Si tiene `"tipo"` → lo usa.
   - Si no tiene `"tipo"` pero sí `"estado"` → usa `"estado"`.
   - Si no tiene ninguno → usa `"sin_tipo"`.
3. `conteo.get(tipo, 0)` → lee el conteo actual para ese tipo (0 si aún no existe).
4. `+ 1` → incrementa en 1.
5. `conteo[tipo] = ...` → guarda el nuevo valor.

Resultado final: `{"incidencia": 2, "BLOQUEADO": 7, "host_descubierto": 5}`.

### `obtener_reportes()` — list comprehension para filtrar

```python
bloqueados = [r for r in logs if r.get("estado") == "BLOQUEADO"]
```

Esto es equivalente a:
```python
bloqueados = []
for r in logs:
    if r.get("estado") == "BLOQUEADO":
        bloqueados.append(r)
```

La list comprehension es más concisa y pythónica. `r.get("estado")` es seguro (no lanza KeyError si el campo no existe).

```python
"ultimo_log": logs[-1] if logs else None,
```

`logs[-1]` accede al **último elemento** de la lista (Python acepta índices negativos desde el final). La condición `if logs` evita `IndexError` cuando la lista está vacía.

---

## 11. menu.py — el controlador Flask (rutas)

### Cómo funciona `@app.route()`

```python
@app.route("/dispositivos", methods=["GET", "POST"])
def vista_dispositivos():
    ...
```

El decorador `@app.route()` **registra** la función en el mapa de rutas de Flask. Cuando el navegador hace una petición a `/dispositivos`, Flask ejecuta la función `vista_dispositivos()` y devuelve lo que retorna como respuesta HTTP.

`methods=["GET", "POST"]` indica que esta URL acepta ambos tipos de petición:
- **GET**: el navegador pide ver la página (carga inicial, navegar a ella).
- **POST**: el navegador envía datos de un formulario.

### El patrón POST→Redirect→GET (PRG)

```mermaid
sequenceDiagram
    participant B as Navegador
    participant F as Flask
    B->>F: POST /dispositivos (datos del formulario)
    F->>F: Ejecuta la acción (guarda en JSONL)
    F->>F: flash("Acción completada")
    F-->>B: HTTP 302 → Location: /dispositivos
    B->>F: GET /dispositivos
    F-->>B: HTML con el mensaje flash
```

Sin este patrón, si el usuario recarga la página después de un POST, el navegador pregunta "¿Reenviar datos?" y la acción se repetiría (doble guardado). El redirect convierte el POST en un GET antes de mostrar la página.

### El campo hidden `accion`

Cada formulario tiene esta línea oculta:
```html
<input type="hidden" name="accion" value="escanear">
```

Permite que un **único endpoint** (`/dispositivos`) maneje 4 formularios distintos. Flask no ve cuál botón se pulsó, pero sí lee el campo `accion` del formulario:

```python
accion = request.form.get("accion", "")
if accion == "guardar_dispositivo": ...
elif accion == "escanear": ...
elif accion == "configurar_ip": ...
elif accion == "simular_trafico": ...
```

### `flash()` y `get_flashed_messages()`

```python
# En menu.py:
flash("Escaneo simulado: 3 host(s) guardados.", "ok")

# En el template HTML:
{% with messages = get_flashed_messages(with_categories=true) %}
  {% for category, message in messages %}
    <li>{{ message }}</li>
  {% endfor %}
{% endwith %}
```

`flash()` guarda el mensaje en la **sesión de Flask** (una cookie firmada en el navegador). La próxima vez que se renderice cualquier template, `get_flashed_messages()` extrae los mensajes de la sesión y los borra. Los mensajes solo se muestran una vez.

---

## 12. dispositivos.html — la página principal

### La sintaxis Jinja2

Flask usa **Jinja2** como motor de templates. Extiende el HTML con:

| Sintaxis | Qué hace |
|---|---|
| `{{ variable }}` | Imprime el valor de una variable Python en el HTML. |
| `{% if condición %}...{% endif %}` | Bloque condicional. |
| `{% for item in lista %}...{% endfor %}` | Bucle. |
| `{% with ... %}...{% endwith %}` | Crea un bloque con variables locales. |
| `{{ url_for('nombre_función') }}` | Genera la URL de una ruta Flask de forma dinámica. |

### El `<head>` — configuración de la página

```html
<!DOCTYPE html>
```
Le dice al navegador que el documento usa HTML5 (el estándar moderno).

```html
<html lang="es">
```
El atributo `lang="es"` le indica al navegador y a los lectores de pantalla que el contenido está en español. Afecta a la ortografía automática del navegador.

```html
<meta charset="UTF-8">
```
Define la codificación de caracteres del archivo. UTF-8 incluye tildes, ñ y caracteres de todos los idiomas.

```html
<meta name="viewport" content="width=device-width, initial-scale=1.0">
```
Hace que la página se adapte al ancho del dispositivo (diseño responsive). Sin esto, los móviles mostrarían la versión de escritorio en miniatura.

### Las CSS variables `:root`

```css
:root {
  --bg: #f4f6f8;
  --accent: #0b6e4f;
  --warn: #9a3412;
  /* ... */
}
```

`:root` es el selector del elemento raíz del documento (equivalente a `html`). Las variables CSS (`--nombre`) se definen aquí una sola vez y se usan en toda la hoja de estilo con `var(--nombre)`. Si quieres cambiar el color de acento, solo cambias `--accent` aquí y se actualiza en todos los elementos.

### `* { box-sizing: border-box; }`

Por defecto (`box-sizing: content-box`), cuando un elemento tiene `width: 100px` y `padding: 10px`, su ancho total es `120px` (100 de contenido + 10+10 de padding). Con `border-box`, el ancho total sigue siendo `100px`, y el padding se resta del espacio interior. Esto hace los cálculos de layout mucho más intuitivos.

### `html, body { overflow-x: hidden; }`

Evita el scroll horizontal. Si algún elemento hijo se sale del ancho del viewport, en lugar de que aparezca la barra de scroll horizontal, simplemente se recorta.

### El layout con CSS Grid

```css
main {
  max-width: 900px;
  margin: 1.25rem auto 2rem;
  display: grid;
  gap: 1rem;
}
```

| Propiedad | Efecto |
|---|---|
| `max-width: 900px` | El contenido nunca superará 900px de ancho, aunque la pantalla sea más grande. |
| `margin: auto` (en el eje horizontal) | Centra el elemento horizontalmente en la página. |
| `display: grid` | Activa CSS Grid Layout. Los hijos directos se colocan en celdas de la cuadrícula. |
| `gap: 1rem` | Espacio de 1rem entre cada hijo (sección). |

```css
.grid-2 {
  display: grid;
  gap: 1rem;
}
@media (min-width: 800px) {
  .grid-2 { grid-template-columns: 1fr 1fr; }
}
```

En pantallas menores de 800px: las secciones 2 y 7 se apilan verticalmente (una debajo de la otra).  
En pantallas de 800px o más: `1fr 1fr` divide el espacio disponible en dos columnas iguales (`fr` = fracción del espacio libre).

### El header y la navegación

```html
<header>
  <h1>Integradora Flask — Dispositivos y red</h1>
  <p>Mapeo, inventario, simulación de IP y reportes (sin consola).</p>
  <nav>
    <a class="active" href="{{ url_for('vista_dispositivos') }}">Dispositivos</a>
    <a href="{{ url_for('vista_incidencias') }}">Incidencias</a>
  </nav>
</header>
```

| Elemento | Por qué |
|---|---|
| `<header>` | Elemento semántico HTML5: identifica la cabecera de la página. |
| `<nav>` | Elemento semántico: identifica la navegación principal. |
| `class="active"` | La clase CSS `active` resalta visualmente el enlace de la página actual. |
| `url_for('vista_dispositivos')` | Jinja2 genera `/dispositivos` a partir del nombre de la función Python. |

### Los mensajes flash

```html
{% with messages = get_flashed_messages(with_categories=true) %}
  {% if messages %}
    <ul class="flash">
      {% for category, message in messages %}
        <li>{{ message }}</li>
      {% endfor %}
    </ul>
  {% endif %}
{% endwith %}
```

| Paso | Qué ocurre |
|---|---|
| `{% with messages = ... %}` | Llama a `get_flashed_messages()` y guarda el resultado en `messages`. |
| `with_categories=true` | Devuelve pares `(categoría, mensaje)` en lugar de solo el mensaje. |
| `{% if messages %}` | Solo muestra el `<ul>` si hay mensajes que mostrar. |
| `{% for category, message in messages %}` | Desempaqueta cada par en dos variables. |
| `{{ message }}` | Imprime el texto del mensaje en el HTML. |

### La tabla de datos con `<dl>/<dt>/<dd>`

```html
<dl>
  {% for clave, valor in info_red.items() %}
    <dt>{{ clave }}</dt>
    <dd>{{ valor }}</dd>
  {% endfor %}
</dl>
```

`<dl>` = Definition List (lista de definición). `<dt>` = término (la clave). `<dd>` = descripción (el valor). Es la estructura semántica correcta para pares clave-valor.

`info_red.items()` devuelve los pares `(clave, valor)` del dict Python. Jinja2 los desempaqueta en las variables `clave` y `valor` directamente en el `{% for %}`.

### Los formularios y el campo hidden

```html
<form method="post">
  <input type="hidden" name="accion" value="escanear">
  <label for="cantidad">Cantidad de hosts</label>
  <input id="cantidad" name="cantidad" type="number" min="1" value="3">
  <button type="submit">Ejecutar escaneo simulado</button>
</form>
```

| Atributo | Significado |
|---|---|
| `method="post"` | El formulario envía datos con HTTP POST (en el cuerpo de la petición, no en la URL). |
| `type="hidden"` | El campo no se muestra al usuario pero sí se envía con el formulario. |
| `name="accion"` | El nombre del campo que Flask lee con `request.form.get("accion")`. |
| `value="escanear"` | El valor fijo que identifica este formulario de entre los 4 existentes. |
| `for="cantidad"` | Vincula el `<label>` con el `<input>` de `id="cantidad"`. Clic en el label enfoca el input. |
| `type="number"` | El navegador valida que solo se escriban números. |
| `min="1"` | El navegador no permite enviar un valor menor que 1. |

---

## 13. incidencias.html — la página de incidencias

### El `<textarea>`

```html
<textarea id="descripcion" name="descripcion" required placeholder="Describe el problema..."></textarea>
```

A diferencia de `<input>`, `<textarea>` permite texto multilínea. `required` hace que el navegador impida enviar el formulario si está vacío (validación del lado del cliente). `placeholder` muestra un texto gris de ayuda cuando el campo está vacío.

### El `<select>` para estado

```html
<select id="estado" name="estado">
  <option value="abierta">abierta</option>
  <option value="en_proceso">en_proceso</option>
  <option value="cerrada">cerrada</option>
</select>
```

`<select>` crea una lista desplegable. `value` es lo que se envía a Flask; el texto entre `<option>` y `</option>` es lo que ve el usuario. Flask recibe `request.form.get("estado")` = `"abierta"`, `"en_proceso"` o `"cerrada"`.

### La tabla de incidencias con `.estado` pill

```html
<td><span class="estado">{{ item.get('estado', 'N/D') }}</span></td>
```

`item.get('estado', 'N/D')` → lee el campo `estado` del dict de la incidencia. Si no existe, usa `'N/D'` (No Disponible) como fallback.

```css
.estado {
  display: inline-block;
  padding: 0.1rem 0.45rem;
  border-radius: 999px;
  background: #e0fcff;
  color: #0e7490;
  font-size: 0.8rem;
}
```

`border-radius: 999px` hace que las esquinas sean completamente redondeadas (el valor 999 es mayor que cualquier dimensión real del elemento), creando la forma de "píldora" (pill badge).

---

## 14. Flujo completo de una acción: de clic a archivo

Ejemplo: el usuario escribe `5` en "Cantidad de hosts" y hace clic en "Ejecutar escaneo simulado".

```mermaid
sequenceDiagram
    participant B as Navegador
    participant F as Flask / menu.py
    participant E as escanear_red.py
    participant O as Output.py
    participant JSONL as Inventario_Red.jsonl

    B->>F: POST /dispositivos\naccion=escanear, cantidad=5
    F->>F: accion = "escanear"
    F->>E: escanear_red("5")
    E->>E: int("5") = 5
    loop 5 veces
        E->>E: generar_host_simulado(i)
        E->>O: guardar_en_inventario(host)
        O->>JSONL: append {"ip":"192.168.1.X",...}\n
    end
    E-->>F: [host1, host2, ..., host5]
    F->>F: flash("Escaneo simulado: 5 host(s) guardados.")
    F-->>B: HTTP 302 → /dispositivos
    B->>F: GET /dispositivos
    F->>F: ver_inventario() → lee Inventario_Red.jsonl
    F-->>B: HTML con tabla de 5 hosts
```

---

## 15. Formato JSONL explicado

Un archivo JSONL (`Network_Logs.jsonl`) se ve así:

```jsonl
{"timestamp":"2026-11-23T09:01:50","tipo":"incidencia","titulo":"Prueba","estado":"abierta"}
{"timestamp":"2026-11-23T10:15:00","ip_origen":"45.1.2.3","ip_destino":"192.168.1.1","estado":"BLOQUEADO"}
{"timestamp":"2026-11-23T11:30:00","tipo":"configuracion_ip_simulada","ip":"192.168.1.50"}
```

- Cada **línea** = un registro JSON completo.
- El archivo completo **NO** es un JSON válido (no hay `[]` ni `,` entre líneas).
- Para leerlo: línea por línea, `json.loads()` en cada una.
- Para escribir: `json.dumps(dict) + "\n"` en modo append.
- **Ventaja**: añadir registros es O(1). No hay que reescribir el archivo.
- **Ventaja**: se puede leer con cualquier editor de texto.
- **Ventaja**: si el archivo es enorme, se puede procesar línea por línea sin cargar todo en RAM.
