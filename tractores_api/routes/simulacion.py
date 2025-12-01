"""
Rutas de la API FastAPI
"""

from fastapi import HTTPException
from fastapi.responses import JSONResponse
from tractores_api.models import Simulacion
from tractores_api.config import (
    GRID_SIZE,
    NUM_TRACTORES,
    NUM_OBSTACULOS,
    ALPHA,
    GAMMA,
    EPSILON,
    R_CELDA_NUEVA,
    R_CELDA_VISITADA,
    R_VECINO_LIBRE,
    R_COLISION,
    MAX_PASOS_ENTRENAMIENTO,
)


def registrar_rutas(app):
    """
    Registra todas las rutas de la API.
    
    Args:
        app: Instancia de FastAPI
    """

    @app.get("/entrenar", tags=["Simulación"])
    def entrenar_modelo():
        """
        Endpoint que entrena el modelo nuevamente cada vez que se llama.
        
        Retorna posiciones iniciales de tractores, obstáculos y rutas de movimiento.
        
        **Returns:**
        - `status`: Estado de la simulación (completed/paused)
        - `pasos_ejecutados`: Número de pasos de la simulación
        - `porcentaje_cosechado`: % del campo cosechado
        - `porcentaje_solapamiento`: % de solapamiento entre rutas
        - `eficiencia`: Métrica de eficiencia (cosechado - solapamiento)
        - `tractores`: Array con información de cada tractor
          - `id`: Identificador del tractor
          - `posicion_inicial`: Coordenadas iniciales
          - `posicion_actual`: Coordenadas finales
          - `movimientos`: Historial de todas las posiciones
          - `energia_consumida`: Pasos ejecutados
          - `activo`: Si está operativo
        - `obstaculos`: Array de coordenadas [fila, columna]
        - `grid_size`: Tamaño del grid
        - `ambiente_stats`: Estadísticas del ambiente
        
        **Ejemplo de respuesta:**
        ```json
        {
            "status": "completed",
            "pasos_ejecutados": 450,
            "porcentaje_cosechado": 95.5,
            "porcentaje_solapamiento": 12.3,
            "eficiencia": 83.2,
            "tractores": [
                {
                    "id": 0,
                    "posicion_inicial": [0, 0],
                    "posicion_actual": [7, 8],
                    "movimientos": [[0, 0], [1, 0], [1, 1], ...],
                    "energia_consumida": 145,
                    "activo": true
                }
            ],
            "obstaculos": [[5, 5], [10, 10], ...],
            "grid_size": 15,
            "ambiente_stats": {
                "total_cosechable": 220,
                "celdas_cosechadas": 210,
                "max_visitas_celda": 3
            }
        }
        ```
        """
        try:
            # Crear nueva simulación
            simulacion = Simulacion()
            
            # Entrenar
            resultados = simulacion.entrenar()
            
            return JSONResponse(
                status_code=200,
                content=resultados
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Error durante el entrenamiento: {str(e)}"
            )

    @app.get("/salud", tags=["Sistema"])
    def check_salud():
        """
        Verifica que la API esté en funcionamiento.
        
        **Returns:**
        - `status`: Estado del servidor
        - `mensaje`: Mensaje de confirmación
        """
        return {
            "status": "ok",
            "mensaje": "API de Tractores operacional"
        }

    @app.get("/config", tags=["Configuración"])
    def obtener_configuracion():
        """
        Retorna la configuración actual de la simulación.
        
        **Returns:**
        - `grid_size`: Tamaño del grid
        - `num_tractores`: Número de tractores
        - `num_obstaculos`: Número de obstáculos
        - `hiperparametros`: Parámetros de Q-Learning (alpha, gamma, epsilon)
        - `recompensas`: Valores de recompensa y penalización
        - `max_pasos_entrenamiento`: Límite de pasos por simulación
        """
        return {
            "grid_size": GRID_SIZE,
            "num_tractores": NUM_TRACTORES,
            "num_obstaculos": NUM_OBSTACULOS,
            "hiperparametros": {
                "alpha": ALPHA,
                "gamma": GAMMA,
                "epsilon": EPSILON
            },
            "recompensas": {
                "celda_nueva": R_CELDA_NUEVA,
                "revisita": R_CELDA_VISITADA,
                "vecino_libre": R_VECINO_LIBRE,
                "colision": R_COLISION
            },
            "max_pasos_entrenamiento": MAX_PASOS_ENTRENAMIENTO
        }

    @app.get("/", tags=["Sistema"])
    def raiz():
        """
        Endpoint raíz con información general de la API.
        
        **Returns:**
        - `nombre`: Nombre de la API
        - `version`: Versión
        - `endpoints`: Lista de endpoints disponibles
        """
        return {
            "nombre": "API Tractores Q-Learning",
            "version": "1.0.0",
            "endpoints": {
                "GET /entrenar": "Entrena nueva simulación",
                "GET /salud": "Verifica estado de la API",
                "GET /config": "Obtiene configuración actual",
                "GET /docs": "Documentación interactiva (Swagger)",
                "GET /redoc": "Documentación alternativa (ReDoc)"
            }
        }
