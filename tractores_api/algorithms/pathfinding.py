"""
Algoritmos de búsqueda y utilidades
"""

import heapq
from typing import List, Tuple, Set
import numpy as np


def distancia_manhattan(a: Tuple[int, int], b: Tuple[int, int]) -> int:
    """
    Calcula la distancia Manhattan entre dos puntos.
    
    Args:
        a: Primer punto (fila, columna)
        b: Segundo punto (fila, columna)
    
    Returns:
        Distancia Manhattan
    """
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def a_star(inicio: Tuple[int, int], objetivo: Tuple[int, int], obstaculos: Set,
           size: int, bloqueados: Set, cosechado_grid: np.ndarray, 
           reservas_otros: Set = None) -> List[Tuple[int, int]]:
    """
    Algoritmo A* para encontrar el camino más óptimo.
    
    Evita:
    - Obstáculos del campo
    - Otros tractores
    - Celdas cosechadas (con costo aumentado)
    - Celdas reservadas (con costo aumentado)
    
    Args:
        inicio: Posición inicial (fila, columna)
        objetivo: Posición objetivo (fila, columna)
        obstaculos: Conjunto de posiciones con obstáculos
        size: Tamaño del grid
        bloqueados: Conjunto de posiciones bloqueadas por otros tractores
        cosechado_grid: Matrix con celdas cosechadas
        reservas_otros: Conjunto de celdas reservadas por otros tractores
    
    Returns:
        Lista de coordenadas del camino, o None si no hay camino disponible
    """
    from tractores_api.config import COSTO_CELDA_COSECHADA, COSTO_CELDA_RESERVADA
    
    if reservas_otros is None:
        reservas_otros = set()

    if inicio == objetivo:
        return [inicio]

    todos_bloqueados = obstaculos | bloqueados
    contador = 0
    cola = [
        (distancia_manhattan(inicio, objetivo), contador, inicio, [inicio], 0)
    ]
    visitados = {inicio: 0}

    while cola:
        _, _, actual, camino, g_actual = heapq.heappop(cola)

        if actual == objetivo:
            return camino

        for df, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            vecino = (actual[0] + df, actual[1] + dc)

            if not (0 <= vecino[0] < size and 0 <= vecino[1] < size):
                continue
            if vecino in todos_bloqueados:
                continue

            costo_paso = 1

            if cosechado_grid[vecino[0], vecino[1]] and vecino != objetivo:
                costo_paso = COSTO_CELDA_COSECHADA

            if vecino in reservas_otros and vecino != objetivo:
                costo_paso = max(costo_paso, COSTO_CELDA_RESERVADA)

            g_nuevo = g_actual + costo_paso

            if vecino not in visitados or g_nuevo < visitados[vecino]:
                visitados[vecino] = g_nuevo
                f = g_nuevo + distancia_manhattan(vecino, objetivo)
                contador += 1
                heapq.heappush(
                    cola,
                    (f, contador, vecino, camino + [vecino], g_nuevo),
                )

    return None
