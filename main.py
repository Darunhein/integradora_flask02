from menu import crear_app


def main():
    """
    Punto de entrada del proyecto Flask. Solo importa y arranca la app.

    Autor: Alumno
    Fecha de creación: 2026-11-23

    Parámetros:
    Ninguno.

    Salida:
    None
    """
    app = crear_app()
    # TODO (alumno): cambiar el puerto o desactivar debug en entrega final.
    app.run(debug=True, port=5000)


if __name__ == "__main__":
    main()
