"""
Modelo del Ambiente - gestiona el estado del campo
"""

import numpy as np
import random
from typing import List, Tuple, Set
from tractores_api.config import (
    R_CELDA_NUEVA,
    R_CELDA_VISITADA,
)


class Ambiente:
    """
    Ambiente del campo con obstáculos y sistema de coordinación.
    
    Responsabilidades:
    - Gestionar celdas cosechadas y visitadas
    - Posicionar obstáculos
    - Resolver conflictos de intenciones entre tractores
    - Calcular estadísticas
    """
    
    def __init__(self, size: int, num_obs: int):
        """
        Inicializa el ambiente.
        
        Args:
            size: Tamaño del grid cuadrado
            num_obs: Número de obstáculos a generar
        """
        self.size = size
        self.cosechado = np.zeros((size, size), dtype=bool)
        self.visitas = np.zeros((size, size), dtype=int)

        # Generación de obstáculos aleatorios
        self.obstaculos = set()
        while len(self.obstaculos) < num_obs:
            pos = (random.randint(1, size - 2), random.randint(1, size - 2))
            self.obstaculos.add(pos)

        self.total_cosechable = size * size - len(self.obstaculos)

        # Sistema de coordinación entre tractores
        self.intenciones = {}  # Intenciones de cada tractor
        self.reservas = {}     # Reservas asignadas

    def limpiar_intenciones(self):
        """Limpia el registro de intenciones."""
        self.intenciones.clear()

    def registrar_intencion(self, tractor_id: int, objetivo: Tuple[int, int]):
        """
        Registra la intención de un tractor.
        
        Args:
            tractor_id: ID del tractor
            objetivo: Celda objetivo solicitada
        """
        if objetivo is not None:
            self.intenciones[tractor_id] = objetivo

    def resolver_intenciones(self):
        """
        Resuelve conflictos cuando múltiples tractores desean la misma celda.
        
        Estrategia: El tractor con ID menor obtiene la reserva.
        """
        self.reservas.clear()

        celdas_solicitadas = {}
        for tractor_id, celda in self.intenciones.items():
            celdas_solicitadas.setdefault(celda, []).append(tractor_id)

        for celda, tractores in celdas_solicitadas.items():
            if len(tractores) == 1:
                self.reservas[tractores[0]] = celda
            else:
                ganador = min(tractores)  # Tractor con menor ID gana
                self.reservas[ganador] = celda

    def get_celdas_reservadas_excepto(self, tractor_id: int) -> Set:
        """
        Obtiene celdas reservadas por otros tractores.
        
        Args:
            tractor_id: ID del tractor que consulta
        
        Returns:
            Conjunto de celdas reservadas por otros tractores
        """
        return {celda for tid, celda in self.reservas.items() if tid != tractor_id}

    def get_reserva(self, tractor_id: int) -> Tuple[int, int]:
        """
        Obtiene la celda reservada para un tractor.
        
        Args:
            tractor_id: ID del tractor
        
        Returns:
            Celda reservada o None
        """
        return self.reservas.get(tractor_id, None)

    def cosechar(self, pos: Tuple[int, int]) -> float:
        """
        Cosecha una celda.
        
        Args:
            pos: Posición a cosechar
        
        Returns:
            Recompensa obtenida (nueva o revisita)
        """
        f, c = pos
        self.visitas[f, c] += 1

        if not self.cosechado[f, c]:
            self.cosechado[f, c] = True
            return R_CELDA_NUEVA
        else:
            return R_CELDA_VISITADA

    def contar_vecinos_libres(self, pos: Tuple[int, int]) -> int:
        """
        Cuenta celdas libres adyacentes (no cosechadas ni obstáculos).
        
        Args:
            pos: Posición a consultar
        
        Returns:
            Número de vecinos libres
        """
        f, c = pos
        cuenta = 0
        for df, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nf, nc = f + df, c + dc
            if 0 <= nf < self.size and 0 <= nc < self.size:
                if not self.cosechado[nf, nc] and (nf, nc) not in self.obstaculos:
                    cuenta += 1
        return cuenta

    def celdas_libres(self) -> List[Tuple[int, int]]:
        """
        Obtiene todas las celdas no cosechadas (libres).
        
        Returns:
            Lista de coordenadas de celdas libres
        """
        libres = []
        for i in range(self.size):
            for j in range(self.size):
                if not self.cosechado[i, j] and (i, j) not in self.obstaculos:
                    libres.append((i, j))
        return libres

    def porcentaje_cosechado(self) -> float:
        """Retorna el porcentaje del campo cosechado."""
        return 100 * np.sum(self.cosechado) / self.total_cosechable

    def completo(self) -> bool:
        """Verifica si toda el área cosechable ha sido cubierta."""
        return np.sum(self.cosechado) >= self.total_cosechable

    def stats(self) -> Tuple[float, float]:
        """
        Calcula estadísticas de la simulación.
        
        Returns:
            Tupla (porcentaje_cosechado, porcentaje_solapamiento)
        """
        pct_cos = self.porcentaje_cosechado()
        extras = np.sum(np.maximum(0, self.visitas - 1))
        total_vis = max(1, np.sum(self.visitas))
        pct_solap = 100 * extras / total_vis
        return pct_cos, pct_solap
