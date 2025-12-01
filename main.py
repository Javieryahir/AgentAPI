"""
Aplicación principal de FastAPI
Punto de entrada para la API de Tractores
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from tractores_api.config import (
    API_TITLE,
    API_DESCRIPTION,
    API_VERSION,
    API_HOST,
    API_PORT,
)
from tractores_api.routes import registrar_rutas
import uvicorn


def crear_aplicacion() -> FastAPI:
    """
    Crea y configura la aplicación FastAPI.
    
    Returns:
        Instancia configurada de FastAPI
    """
    app = FastAPI(
        title=API_TITLE,
        description=API_DESCRIPTION,
        version=API_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # Agregar CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Registrar rutas
    registrar_rutas(app)

    return app


# Crear instancia de la aplicación
app = crear_aplicacion()


if __name__ == "__main__":
    print("\n" + "="*70)
    print("  API TRACTORES CON Q-LEARNING + A*".center(70))
    print("="*70)
    print("\n  📡 Iniciando servidor...")
    print(f"  🌐 URL local: http://{API_HOST}:{API_PORT}")
    print(f"  📚 Documentación: http://{API_HOST}:{API_PORT}/docs")
    print(f"  📖 ReDoc: http://{API_HOST}:{API_PORT}/redoc")
    print("\n  Endpoints disponibles:")
    print("    GET /               - Información general")
    print("    GET /entrenar       - Entrena el modelo")
    print("    GET /salud          - Verifica estado")
    print("    GET /config         - Configuración actual")
    print("\n" + "="*70 + "\n")
    
    uvicorn.run(
        app,
        host=API_HOST,
        port=API_PORT,
        log_level="info"
    )
