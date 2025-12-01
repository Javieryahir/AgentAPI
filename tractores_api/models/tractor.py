"""
Modelo del Tractor - agente autónomo con Q-Learning
"""

import numpy as np
import random
from typing import List, Tuple, Set
from tractores_api.config import (
    Q_INIT,
    ALPHA,
    GAMMA,
    EPSILON,
    BONUS_NO_VISITADA,
    PENALIZACION_VISITAS,
    R_VECINO_LIBRE,
    R_COLISION,
)
from tractores_api.algorithms import a_star, distancia_manhattan
from .ambiente import Ambiente


class Tractor:
    """
    Tractor autónomo con Q-Learning.
    
    Características:
    - Mantiene tabla Q para aprendizaje
    - Planifica caminos con A*
    - Registra historial de movimientos
    - Detecta colisiones con otros tractores
    """
    
    def __init__(self, id: int, pos: Tuple[int, int], ambiente: Ambiente):
        """
        Inicializa un tractor.
        
        Args:
            id: Identificador único del tractor
            pos: Posición inicial (fila, columna)
            ambiente: Referencia al ambiente compartido
        """
        self.id = id
        self.pos = list(pos)
        self.pos_inicial = list(pos)  # Guardar posición inicial
        self.ambiente = ambiente
        self.energia = 0
        self.camino = []
        self.objetivo = None
        self.activo = True
        self.historial_movimientos = [tuple(pos)]  # Historial de posiciones

        # Q-tabla: [fila][columna][acción]
        # Acciones: 0=arriba, 1=abajo, 2=izquierda, 3=derecha
        self.Q = np.ones((ambiente.size, ambiente.size, 4), dtype=float) * Q_INIT

    def get_acciones_validas(self, pos: Tuple[int, int], bloqueados: Set) -> List[int]:
        """
        Obtiene acciones válidas desde una posición.
        
        Args:
            pos: Posición actual
            bloqueados: Conjunto de posiciones bloqueadas
        
        Returns:
            Lista de acciones válidas (índices)
        """
        f, c = pos
        direcciones = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        validas = []

        for a, (df, dc) in enumerate(direcciones):
            nf, nc = f + df, c + dc
            if 0 <= nf < self.ambiente.size and 0 <= nc < self.ambiente.size:
                if (nf, nc) not in self.ambiente.obstaculos and (nf, nc) not in bloqueados:
                    validas.append(a)

        return validas

    def encontrar_objetivo(self, otras_pos: Set, celdas_reservadas_otros: Set = None) -> Tuple[int, int]:
        """
        Selecciona un objetivo usando estrategia epsilon-greedy con heurísticos.
        
        Criterios de selección:
        - Exploración aleatoria (epsilon)
        - Valor Q máximo
        - Bonificación por celdas nuevas
        - Penalización por revisitas
        - Distancia a otros tractores
        - Celdas reservadas por otros
        
        Args:
            otras_pos: Posiciones de otros tractores
            celdas_reservadas_otros: Celdas reservadas por otros
        
        Returns:
            Coordenadas del objetivo o None si no hay celdas libres
        """
        if celdas_reservadas_otros is None:
            celdas_reservadas_otros = set()

        libres = self.ambiente.celdas_libres()
        libres_disponibles = [c for c in libres if c not in celdas_reservadas_otros]
        if not libres_disponibles:
            libres_disponibles = libres

        if not libres_disponibles:
            return None

        # Exploración aleatoria con probabilidad epsilon
        if random.random() < EPSILON:
            return random.choice(libres_disponibles)

        # Explotación: seleccionar mejor celda según heurísticos
        mejor_score = -float("inf")
        mejor_celda = None

        for celda in libres_disponibles:
            dist = distancia_manhattan(tuple(self.pos), celda)
            dist_otros = min(
                (distancia_manhattan(otra, celda) for otra in otras_pos),
                default=self.ambiente.size * 2,
            )

            q_val = np.max(self.Q[celda[0], celda[1], :])

            v = self.ambiente.visitas[celda[0], celda[1]]
            bonus_nueva = BONUS_NO_VISITADA if v == 0 else 0.0
            penal_visitas = PENALIZACION_VISITAS * max(0, v - 1)

            score = (
                q_val
                + bonus_nueva
                - penal_visitas
                + dist_otros * 2.0
                - dist * 0.5
            )

            if celda not in celdas_reservadas_otros:
                score += 3.0

            if score > mejor_score:
                mejor_score = score
                mejor_celda = celda

        return mejor_celda

    def planificar_camino(self, objetivo: Tuple[int, int], otras_pos: Set, 
                         reservas_otros: Set) -> bool:
        """
        Planifica un camino hacia el objetivo usando A*.
        
        Args:
            objetivo: Celda objetivo
            otras_pos: Posiciones de otros tractores
            reservas_otros: Celdas reservadas por otros
        
        Returns:
            True si se encontró camino, False en caso contrario
        """
        if objetivo is None:
            self.camino = []
            self.objetivo = None
            return False

        self.objetivo = objetivo
        self.camino = a_star(
            tuple(self.pos),
            objetivo,
            self.ambiente.obstaculos,
            self.ambiente.size,
            otras_pos,
            self.ambiente.cosechado,
            reservas_otros,
        )

        return self.camino is not None and len(self.camino) > 0

    def mover_un_paso(self, otras_pos: Set) -> Tuple[float, Tuple[int, int]]:
        """
        Ejecuta un paso de movimiento.
        
        Args:
            otras_pos: Posiciones actuales de otros tractores
        
        Returns:
            Tupla (recompensa, nueva_posición)
        """
        if not self.activo:
            return 0.0, tuple(self.pos)

        estado_ant = tuple(self.pos)

        if not self.camino or len(self.camino) <= 1:
            return 0.0, estado_ant

        self.camino.pop(0)
        siguiente = self.camino[0]

        # Detección de colisión
        if siguiente in otras_pos:
            self.camino = []
            self.aprender(estado_ant, 0, R_COLISION, estado_ant, otras_pos)
            return R_COLISION, estado_ant

        # Mover a la siguiente posición
        df = siguiente[0] - self.pos[0]
        dc = siguiente[1] - self.pos[1]
        accion = {(-1, 0): 0, (1, 0): 1, (0, -1): 2, (0, 1): 3}.get((df, dc), 0)

        self.pos = list(siguiente)
        self.energia += 1
        self.historial_movimientos.append(tuple(siguiente))

        # Calcular recompensa
        recompensa = self.ambiente.cosechar(siguiente)
        recompensa += self.ambiente.contar_vecinos_libres(siguiente) * R_VECINO_LIBRE

        self.aprender(estado_ant, accion, recompensa, siguiente, otras_pos)

        return recompensa, siguiente

    def aprender(self, estado_ant: Tuple[int, int], accion: int, recompensa: float,
                estado_nuevo: Tuple[int, int], bloqueados: Set):
        """
        Actualiza Q-tabla usando Q-Learning.
        
        Ecuación Q-Learning:
        Q(s,a) += alpha * (reward + gamma * max(Q(s',a')) - Q(s,a))
        
        Args:
            estado_ant: Estado anterior
            accion: Acción ejecutada
            recompensa: Recompensa obtenida
            estado_nuevo: Estado nuevo
            bloqueados: Posiciones bloqueadas
        """
        f_ant, c_ant = estado_ant
        f_new, c_new = estado_nuevo

        q_actual = self.Q[f_ant, c_ant, accion]

        acciones_nuevas = self.get_acciones_validas(estado_nuevo, bloqueados)
        if acciones_nuevas:
            max_q_sig = max(self.Q[f_new, c_new, a] for a in acciones_nuevas)
        else:
            max_q_sig = 0.0

        td_target = recompensa + GAMMA * max_q_sig
        self.Q[f_ant, c_ant, accion] += ALPHA * (td_target - q_actual)
