"""
Modelo de Simulación - orquesta la ejecución
"""

import random
from typing import Dict, List, Tuple
import numpy as np
from tractores_api.config import (
    GRID_SIZE,
    NUM_TRACTORES,
    NUM_OBSTACULOS,
    MAX_PASOS_ENTRENAMIENTO,
)
from .ambiente import Ambiente
from .tractor import Tractor


class Simulacion:
    """
    Controlador principal de la simulación.
    
    Responsabilidades:
    - Orquestar pasos de simulación
    - Coordinar tractores
    - Recopilar resultados
    """
    
    def __init__(self):
        """Inicializa una nueva simulación."""
        self.ambiente = Ambiente(GRID_SIZE, NUM_OBSTACULOS)

        # Posicionar tractores en esquinas
        esquinas = [
            (0, 0),
            (0, GRID_SIZE - 1),
            (GRID_SIZE - 1, 0),
            (GRID_SIZE - 1, GRID_SIZE - 1),
        ]
        self.tractores = []

        for i in range(NUM_TRACTORES):
            pos = esquinas[i % len(esquinas)]
            # Reasignar posición si está en un obstáculo
            while pos in self.ambiente.obstaculos:
                pos = (
                    random.randint(0, GRID_SIZE - 1),
                    random.randint(0, GRID_SIZE - 1),
                )
            self.tractores.append(Tractor(i, pos, self.ambiente))

        self.paso = 0
        self.terminado = False

    def paso_simulacion(self):
        """
        Ejecuta un paso completo de simulación.
        
        Fases:
        1. PLANIFICACIÓN: Cada tractor registra su intención
        2. RESOLUCIÓN: Se resuelven conflictos
        3. MOVIMIENTO: Los tractores se mueven
        """
        if self.terminado:
            return

        # Verificar si la simulación completó
        if self.ambiente.completo():
            self.terminado = True
            return

        posiciones = {tuple(t.pos) for t in self.tractores}

        # =====================================================================
        # FASE A: PLANIFICACIÓN
        # =====================================================================
        self.ambiente.limpiar_intenciones()

        for t in self.tractores:
            if not t.activo:
                continue

            otras = posiciones - {tuple(t.pos)}
            reservas_actuales = self.ambiente.get_celdas_reservadas_excepto(t.id)

            # Si no tiene camino o es corto, buscar nuevo objetivo
            if not t.camino or len(t.camino) <= 1 or t.objetivo is None:
                objetivo = t.encontrar_objetivo(otras, reservas_actuales)
                self.ambiente.registrar_intencion(t.id, objetivo)
            else:
                self.ambiente.registrar_intencion(t.id, t.objetivo)

        # =====================================================================
        # RESOLUCIÓN DE CONFLICTOS
        # =====================================================================
        self.ambiente.resolver_intenciones()

        # =====================================================================
        # FASE B: MOVIMIENTO
        # =====================================================================
        for t in self.tractores:
            if not t.activo:
                continue

            otras = posiciones - {tuple(t.pos)}

            # Obtener objetivo reservado
            objetivo_asignado = self.ambiente.get_reserva(t.id)

            if objetivo_asignado is None:
                reservas_otros = self.ambiente.get_celdas_reservadas_excepto(t.id)
                objetivo_asignado = t.encontrar_objetivo(otras, reservas_otros)

            if objetivo_asignado is None:
                t.activo = False
                continue

            # Planificar camino si es necesario
            if (
                t.objetivo != objetivo_asignado
                or not t.camino
                or len(t.camino) <= 1
            ):
                reservas_otros = self.ambiente.get_celdas_reservadas_excepto(t.id)
                exito = t.planificar_camino(
                    objetivo_asignado, otras, reservas_otros
                )

                if not exito:
                    t.activo = False
                    continue

            # Ejecutar movimiento
            pos_ant = tuple(t.pos)
            _, pos_nueva = t.mover_un_paso(otras)

            posiciones.discard(pos_ant)
            posiciones.add(pos_nueva)

        self.paso += 1

    def entrenar(self, max_pasos: int = MAX_PASOS_ENTRENAMIENTO) -> Dict:
        """
        Ejecuta la simulación hasta completar o alcanzar max_pasos.
        
        Args:
            max_pasos: Número máximo de pasos de simulación
        
        Returns:
            Diccionario con resultados de la simulación
        """
        while not self.terminado and self.paso < max_pasos:
            self.paso_simulacion()

        return self.obtener_resultados()

    def obtener_resultados(self) -> Dict:
        """
        Compila los resultados de la simulación en formato JSON.
        
        Returns:
            Diccionario con:
            - status: Estado final (completed/paused)
            - pasos_ejecutados: Número de pasos
            - porcentaje_cosechado: % del campo cosechado
            - porcentaje_solapamiento: % de solapamiento
            - eficiencia: Métrica de eficiencia
            - tractores: Info de cada tractor
            - obstaculos: Posiciones de obstáculos
            - ambiente_stats: Estadísticas adicionales
        """
        cos, sol = self.ambiente.stats()

        tractores_info = []
        for t in self.tractores:
            tractores_info.append({
                "id": t.id,
                "posicion_inicial": list(t.pos_inicial),
                "posicion_actual": list(t.pos),
                "movimientos": [list(pos) for pos in t.historial_movimientos],
                "energia_consumida": t.energia,
                "activo": t.activo
            })

        obstaculos_info = [list(obs) for obs in self.ambiente.obstaculos]

        return {
            "status": "completed" if self.terminado else "paused",
            "pasos_ejecutados": self.paso,
            "porcentaje_cosechado": round(cos, 2),
            "porcentaje_solapamiento": round(sol, 2),
            "eficiencia": round(max(0, cos - sol), 2),
            "tractores": tractores_info,
            "obstaculos": obstaculos_info,
            "grid_size": GRID_SIZE,
            "ambiente_stats": {
                "total_cosechable": self.ambiente.total_cosechable,
                "celdas_cosechadas": int(np.sum(self.ambiente.cosechado)),
                "max_visitas_celda": int(np.max(self.ambiente.visitas))
            }
        }
