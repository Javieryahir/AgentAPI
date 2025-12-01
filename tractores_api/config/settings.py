"""
Configuración centralizada para la API de Tractores
"""

# =============================================================================
# PARÁMETROS DEL GRID
# =============================================================================
GRID_SIZE = 15
NUM_TRACTORES = 3
NUM_OBSTACULOS = 5

# =============================================================================
# HIPERPARÁMETROS Q-LEARNING
# =============================================================================
ALPHA = 0.3              # Tasa de aprendizaje
GAMMA = 0.9              # Factor de descuento
EPSILON = 0.15           # Exploración vs Explotación

# =============================================================================
# INICIALIZACIÓN Q-TABLA
# =============================================================================
Q_INIT = 0.0
BONUS_NO_VISITADA = 15.0
PENALIZACION_VISITAS = 6.0

# =============================================================================
# RECOMPENSAS
# =============================================================================
R_CELDA_NUEVA = 25.0              # Recompensa por cosechar celda nueva
R_CELDA_VISITADA = -60.0          # Penalización por revisita
R_VECINO_LIBRE = 5.0              # Bonificación por vecinos libres
R_COLISION = -20.0                # Penalización por colisión

# =============================================================================
# COSTOS A*
# =============================================================================
COSTO_CELDA_COSECHADA = 20        # Costo de pasar por celda cosechada
COSTO_CELDA_RESERVADA = 15        # Costo de pasar por celda reservada

# =============================================================================
# PASOS MÁXIMOS
# =============================================================================
MAX_PASOS_ENTRENAMIENTO = 500

# =============================================================================
# CONFIGURACIÓN API
# =============================================================================
API_HOST = "127.0.0.1"
API_PORT = 8000
API_TITLE = "API Tractores Q-Learning"
API_DESCRIPTION = "API para entrenamiento y simulación de tractores autónomos con Q-Learning"
API_VERSION = "1.0.0"
