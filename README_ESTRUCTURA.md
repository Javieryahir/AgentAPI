# 📋 Estructura del Proyecto Modularizado

## Resumen

El proyecto ha sido reorganizado en una **estructura modular** para mejorar legibilidad, mantenibilidad y escalabilidad. El código monolítico ha sido dividido en carpetas temáticas.

## 📁 Estructura de carpetas

```
apiAgents/
├── tractores_api/                 # Paquete principal
│   ├── __init__.py               # Exportaciones del paquete
│   ├── config/                   # ⚙️ Configuración
│   │   ├── __init__.py
│   │   └── settings.py           # Todos los parámetros (grid, hyperparams, recompensas)
│   │
│   ├── algorithms/               # 🔍 Algoritmos de búsqueda
│   │   ├── __init__.py
│   │   └── pathfinding.py        # A* y distancia Manhattan
│   │
│   ├── models/                   # 🤖 Modelos principales
│   │   ├── __init__.py
│   │   ├── ambiente.py           # Clase Ambiente (grid, obstáculos, coordinación)
│   │   ├── tractor.py            # Clase Tractor (Q-Learning, movimiento)
│   │   └── simulacion.py         # Clase Simulacion (orquestación)
│   │
│   └── routes/                   # 🌐 Rutas de la API
│       ├── __init__.py
│       └── simulacion.py         # Endpoints: /entrenar, /salud, /config
│
├── main.py                       # 🚀 Punto de entrada (FastAPI)
├── requirements.txt              # 📦 Dependencias
└── README_ESTRUCTURA.md          # 📖 Este archivo
```

## 📝 Descripción de módulos

### 1. **config/** - Configuración centralizada

**Archivos:**

- `settings.py`: Todos los parámetros en un solo lugar

**Contenido:**

```python
# Parámetros del grid
GRID_SIZE = 15
NUM_TRACTORES = 3

# Hiperparámetros Q-Learning
ALPHA = 0.3
GAMMA = 0.9
EPSILON = 0.15

# Recompensas
R_CELDA_NUEVA = 25.0
R_CELDA_VISITADA = -60.0

# Etc...
```

**Ventaja:** Cambiar cualquier parámetro es fácil sin tocar el código lógico.

---

### 2. **algorithms/** - Algoritmos de búsqueda

**Archivos:**

- `pathfinding.py`: A\* y funciones auxiliares

**Funciones principales:**

- `distancia_manhattan(a, b)`: Calcula distancia entre dos puntos
- `a_star(inicio, objetivo, obstaculos, ...)`: Algoritmo A\* para pathfinding

**Ventaja:** Reutilizable en otros proyectos, fácil de testear.

---

### 3. **models/** - Modelos y lógica principal

#### 3.1 `ambiente.py` - Clase Ambiente

Gestiona:

- Grid con celdas cosechadas y visitadas
- Posiciones de obstáculos
- Sistema de coordinación entre tractores
- Estadísticas

```python
class Ambiente:
    def __init__(self, size, num_obs)
    def registrar_intencion(tractor_id, objetivo)
    def resolver_intenciones()           # Resuelve conflictos
    def cosechar(pos) -> recompensa
    def stats() -> (pct_cosechado, pct_solapamiento)
```

#### 3.2 `tractor.py` - Clase Tractor

Agente autónomo con:

- Tabla Q-Learning
- Planificación de caminos (A\*)
- Detección de colisiones
- Historial de movimientos

```python
class Tractor:
    def __init__(id, pos, ambiente)
    def encontrar_objetivo(...) -> coordenadas
    def planificar_camino(objetivo, ...) -> bool
    def mover_un_paso(otras_pos) -> (recompensa, nueva_pos)
    def aprender(...)                    # Q-Learning update
```

#### 3.3 `simulacion.py` - Clase Simulacion

Orquesta toda la ejecución:

- Coordina múltiples tractores
- Ejecuta pasos de simulación (planificación → resolución → movimiento)
- Compila resultados

```python
class Simulacion:
    def __init__()
    def paso_simulacion()                # Ejecuta un paso completo
    def entrenar(max_pasos) -> resultados
    def obtener_resultados() -> dict JSON
```

---

### 4. **routes/** - API REST

**Archivos:**

- `simulacion.py`: Define todos los endpoints

**Endpoints:**

| Método | Ruta        | Descripción            |
| ------ | ----------- | ---------------------- |
| GET    | `/`         | Info general de la API |
| GET    | `/entrenar` | **Ejecuta simulación** |
| GET    | `/salud`    | Verifica estado        |
| GET    | `/config`   | Configuración actual   |

**Ventaja:** Fácil agregar nuevos endpoints o cambiar rutas sin tocar lógica.

---

### 5. **main.py** - Punto de entrada

```python
from fastapi import FastAPI
from tractores_api.routes import registrar_rutas

app = FastAPI(...)
registrar_rutas(app)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
```

**Función:** Crea la aplicación FastAPI y la inicia.

---

## 🚀 Cómo usar

### Opción 1: Ejecutar API

```bash
cd c:\Users\JAVIER YAHIR\Documents\apiAgents
python main.py
```

Luego acceder a:

- **API**: http://localhost:8000
- **Documentación interactiva**: http://localhost:8000/docs

### Opción 2: Importar como librería

```python
from tractores_api import Simulacion

sim = Simulacion()
resultados = sim.entrenar()
print(resultados)
```

### Opción 3: Llamar desde curl

```bash
curl http://localhost:8000/entrenar
```

---

## 📊 Ejemplo de respuesta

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
  "obstaculos": [[5, 5], [10, 10]],
  "grid_size": 15
}
```

---

## ✅ Ventajas de esta estructura

| Aspecto            | Ventaja                                    |
| ------------------ | ------------------------------------------ |
| **Mantenibilidad** | Cada módulo tiene responsabilidad única    |
| **Legibilidad**    | Código bien organizado y documentado       |
| **Escalabilidad**  | Fácil agregar nuevas features              |
| **Testing**        | Módulos independientes, fáciles de testear |
| **Reutilización**  | `Simulacion` puede usarse sin FastAPI      |
| **Configuración**  | Un solo lugar para todos los parámetros    |

---

## 🔧 Cambios comunes

### Cambiar parámetros de simulación

Editar `tractores_api/config/settings.py`

### Agregar nuevo endpoint

1. Crear función en `tractores_api/routes/simulacion.py`
2. Usar decorador `@app.get()` o `@app.post()`

### Modificar lógica de tractor

Editar métodos en `tractores_api/models/tractor.py`

### Cambiar algoritmo de pathfinding

Editar `tractores_api/algorithms/pathfinding.py`

---

## 📚 Archivos originales

- **Antes:** `api_tractores.py` (500+ líneas en un archivo)
- **Ahora:** Dividido en ~10 archivos temáticos

---

## 🎯 Próximas mejoras posibles

- [ ] Agregar tests unitarios
- [ ] Caching de simulaciones
- [ ] Exportar resultados a JSON/CSV
- [ ] Dashboard web para visualizar simulaciones
- [ ] Base de datos para historial
- [ ] Parámetros configurables por endpoint
