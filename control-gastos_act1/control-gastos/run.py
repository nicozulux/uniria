from app import create_app

app = create_app()

if __name__ == "__main__":
    # Solo para desarrollo local: no usar debug=True en producción.
    app.run(debug=True)
