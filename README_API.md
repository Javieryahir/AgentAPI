# API Tractores con Q-Learning + A\*

API FastAPI para entrenar y simular tractores autónomos que utilizan Q-Learning y algoritmo A\* para navegar y cosechar un campo de forma coordinada.

## 📋 Descripción

La API proporciona un endpoint GET que:

- **Entrena el modelo** nuevamente cada vez que se llama
- **Retorna coordenadas** de tractores en su posición inicial
- **Incluye información** de obstáculos y sus posiciones
- **Proporciona rutas completas** de movimiento de cada tractor

## 🚀 Instalación

### 1. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 2. Ejecutar la API

```bash
python api_tractores.py
```

La API estará disponible en: `http://localhost:8000`

## 📡 Endpoints

### 1. **GET /entrenar** - Entrenar modelo

Entrena el modelo nuevamente y retorna resultados completos.

**URL:** `http://localhost:8000/entrenar`

**Respuesta exitosa (200):**

```json
{
  "status": "completed",
  "pasos_ejecutados": 145,
  "porcentaje_cosechado": 100.0,
  "porcentaje_solapamiento": 12.5,
  "eficiencia": 87.5,
  "tractores": [
    {
      "id": 0,
      "posicion_inicial": [0, 0],
      "posicion_actual": [7, 8],
      "movimientos": [
        [0, 0],
        [0, 1],
        [1, 1],
        ...
      ],
      "energia_consumida": 145,
      "activo": true
    }
  ],
  "obstaculos": [
    [3, 5],
    [7, 2],
    [5, 10],
    ...
  ],
  "grid_size": 15,
  "ambiente_stats": {
    "total_cosechable": 220,
    "celdas_cosechadas": 220,
    "max_visitas_celda": 3
  }
}
```

### 2. **GET /salud** - Verificar estado

Verifica que la API esté funcionando correctamente.

**URL:** `http://localhost:8000/salud`

**Respuesta:**

```json
{
  "status": "ok",
  "mensaje": "API de Tractores operacional"
}
```

### 3. **GET /config** - Obtener configuración

Retorna la configuración actual de la simulación.

**URL:** `http://localhost:8000/config`

**Respuesta:**

```json
{
  "grid_size": 15,
  "num_tractores": 3,
  "num_obstaculos": 5,
  "hiperparametros": {
    "alpha": 0.3,
    "gamma": 0.9,
    "epsilon": 0.15
  },
  "recompensas": {
    "celda_nueva": 25.0,
    "revisita": -60.0,
    "vecino_libre": 5.0,
    "colision": -20.0
  },
  "max_pasos_entrenamiento": 500
}
```

## 📚 Documentación interactiva

Una vez que la API esté corriendo, accede a:

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

## 🔧 Configuración

Edita los valores al inicio de `api_tractores.py` para cambiar:

```python
GRID_SIZE = 15              # Tamaño del campo (15x15)
NUM_TRACTORES = 3           # Número de tractores
NUM_OBSTACULOS = 5          # Número de obstáculos

ALPHA = 0.3                 # Tasa de aprendizaje Q-Learning
GAMMA = 0.9                 # Factor de descuento
EPSILON = 0.15              # Factor de exploración

R_CELDA_NUEVA = 25.0        # Recompensa por celda nueva
R_CELDA_VISITADA = -60.0    # Penalización por revisita
R_VECINO_LIBRE = 5.0        # Bonus por vecino libre
R_COLISION = -20.0          # Penalización por colisión

MAX_PASOS_ENTRENAMIENTO = 500  # Pasos máximos de simulación
```

## 📊 Estructura de respuesta

### Objeto Tractor:

```json
{
  "id": 0,
  "posicion_inicial": [0, 0],           // Posición donde comenzó
  "posicion_actual": [7, 8],            // Posición al finalizar
  "movimientos": [[0,0], [0,1], ...],   // Todas las coordenadas del recorrido
  "energia_consumida": 145,              // Pasos dados
  "activo": true                         // Si sigue activo
}
```

### Métricas:

- **porcentaje_cosechado**: % del campo cosechado correctamente
- **porcentaje_solapamiento**: % de celdas visitadas múltiples veces
- **eficiencia**: Métrica combinada (cosechado - solapamiento)

## 🎯 Ejemplo de uso con cURL

```bash
# Entrenar modelo
curl http://localhost:8000/entrenar

# Verificar salud
curl http://localhost:8000/salud

# Obtener configuración
curl http://localhost:8000/config
```

## 🎯 Ejemplo en Python

```python
import requests
import json

# Entrenar modelo
response = requests.get('http://localhost:8000/entrenar')
datos = response.json()

print(f"Eficiencia: {datos['eficiencia']}%")
print(f"Tractores: {len(datos['tractores'])}")
print(f"Obstáculos: {len(datos['obstaculos'])}")

# Acceder a datos específicos
for tractor in datos['tractores']:
    print(f"Tractor {tractor['id']}: {len(tractor['movimientos'])} movimientos")
```

## 🌟 Características

✅ **Q-Learning**: Aprendizaje por refuerzo con Q-tabla
✅ **A\* Search**: Planificación de ruta óptima
✅ **Coordinación**: Sistema de intenciones y reservas
✅ **Multi-agente**: 3 tractores actuando simultáneamente
✅ **Evitación de colisiones**: Coordinación para evitar conflictos
✅ **API RESTful**: Fácil de integrar
✅ **Documentación interactiva**: Swagger UI incluida

## ⚙️ Requisitos

- Python 3.8+
- FastAPI
- Uvicorn
- NumPy

## 📝 Notas

- Cada vez que se llama a `/entrenar`, se crea una **nueva simulación** completamente independiente
- El modelo se **entrena desde cero** en cada llamada
- Los tractores se colocan en **esquinas diferentes** del campo
- Los obstáculos se generan de forma **aleatoria** cada simulación
- La simulación se detiene cuando se alcanza el **100% cosechado** o se alcanzan **500 pasos máximos**

## 📞 Soporte

Para más información sobre Q-Learning y A\*, consulta:

- Q-Learning: https://en.wikipedia.org/wiki/Q-learning
- A* Algorithm: https://en.wikipedia.org/wiki/A*\_search_algorithm
