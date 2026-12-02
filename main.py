"""
Módulo de salida / punto de entrada del proyecto.

Propósito:
Importar la fábrica de Flask de menu.py, crear la instancia de la app
y arrancar el servidor de desarrollo. Es el único archivo que se ejecuta
directamente con "python main.py".
"""

# Importa la función crear_app() del archivo menu.py.
# crear_app() devuelve el objeto Flask ya configurado con rutas y clave secreta.
from menu import crear_app


def main():
    """
    Punto de entrada único del proyecto. Crea la app Flask y la arranca.

    ── FLUJO DE INFORMACIÓN ──────────────────────────────────────────────
    1. Se llama a crear_app(), que devuelve la instancia global de Flask
       definida en menu.py (con todas las rutas ya registradas).
    2. app.run() inicia el servidor web de desarrollo de Flask.
       - debug=True: recarga el servidor automáticamente al guardar cambios
         en el código y muestra errores detallados en el navegador.
       - port=5000: el servidor escucha en http://127.0.0.1:5000/
    3. Flask entra en un bucle infinito esperando peticiones HTTP hasta que
       el usuario presiona Ctrl+C en la terminal.

    ── POR QUÉ ASÍ ──────────────────────────────────────────────────────
    Separar el arranque (main.py) de la configuración de rutas (menu.py)
    sigue el patrón "Application Factory": permite importar la app en tests
    o en otros scripts sin que el servidor arranque automáticamente.
    El bloque "if __name__ == '__main__'" garantiza que main() solo se ejecute
    cuando el archivo se corre directamente, no cuando se importa.

    Parámetros:
    Ninguno.

    Salida:
    None — el servidor corre hasta que el usuario lo detiene.
    """
    # crear_app() está en menu.py y devuelve el objeto Flask configurado.
    app = crear_app()

    # debug=True activa el recargador automático y el depurador interactivo.
    # En producción esto DEBE ser False para no exponer información sensible.
    # port=5000 es el puerto HTTP en el que el servidor escucha peticiones.
    app.run(debug=True, port=5000)


# Este bloque solo se ejecuta si el archivo se corre directamente.
# Si otro archivo importa main.py, este bloque se omite.
if __name__ == "__main__":
    main()
