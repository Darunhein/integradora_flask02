"""
Entry point of the Flask project; imports the app factory and starts the server.
"""

from menu import crear_app
import os


def main():
    """
    Creates the Flask app and runs the development server.

    Flow: crear_app() -> read PORT env var -> app.run().
    Why: Separating startup from menu.py follows the Application Factory pattern.
    """
    app = crear_app()

    # TODO (alumno): cambiar el puerto o desactivar debug en entrega final.
    # BEFORE: app.run(debug=True, port=5000) used a hardcoded port and debug=True.
    # AFTER:  Port now reads from PORT env var (Step 7.1 partial); debug=True is still enabled.
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, port=port)


if __name__ == "__main__":
    main()
