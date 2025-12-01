

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle
from matplotlib.animation import FuncAnimation
from matplotlib.colors import LinearSegmentedColormap
import random
import heapq

# =============================================================================
# CONFIGURACIÓN
# =============================================================================
GRID_SIZE = 15
NUM_TRACTORES = 3
NUM_OBSTACULOS = 5
VELOCIDAD_MS = 500

# Hiperparámetros Q-Learning
ALPHA = 0.3          # Tasa de aprendizaje
GAMMA = 0.9          # Factor de descuento
EPSILON = 0.15       # Exploración

# Inicialización y modelado de Q
Q_INIT = 0.0               # Valor neutro: celdas sin experiencia ~ 0
BONUS_NO_VISITADA = 15.0   # Bonus explícito para celdas nunca visitadas
PENALIZACION_VISITAS = 6.0 # Penalización por visitas acumuladas (se usa en el score)

# =============================================================================
# RECOMPENSAS
# =============================================================================
# Nota: la "atractividad" fuerte de celdas nuevas se modela con el BONUS_NO_VISITADA
# en la función de selección de objetivo. Aquí mantenemos recompensas razonables,
# y castigamos fuerte el re-tráfico.
R_CELDA_NUEVA = 25.0
R_CELDA_VISITADA = -60.0
R_VECINO_LIBRE = 5.0
R_COLISION = -20.0

# Costos para A*
COSTO_CELDA_COSECHADA = 20
COSTO_CELDA_RESERVADA = 15  # costo por pasar por celda reservada por otro


# =============================================================================
# A* MODIFICADO - Evita celdas cosechadas Y reservadas
# =============================================================================
def distancia_manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def a_star(inicio, objetivo, obstaculos, size, bloqueados,
          cosechado_grid, reservas_otros=None):
    """
    A* que evita:
    - Obstáculos (bloqueado total)
    - Otros tractores (bloqueado total)
    - Celdas ya cosechadas (costo alto)
    - Celdas reservadas por otros tractores (costo alto)
    """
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

            # Costo de paso
            costo_paso = 1

            # Penalizar celdas ya cosechadas
            if cosechado_grid[vecino[0], vecino[1]] and vecino != objetivo:
                costo_paso = COSTO_CELDA_COSECHADA

            # Penalizar celdas reservadas por otros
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


# =============================================================================
# AMBIENTE CON SISTEMA DE INTENCIONES Y RESERVAS
# =============================================================================
class Ambiente:
    def __init__(self, size, num_obs):
        self.size = size
        self.cosechado = np.zeros((size, size), dtype=bool)
        self.visitas = np.zeros((size, size), dtype=int)

        # Obstáculos
        self.obstaculos = set()
        while len(self.obstaculos) < num_obs:
            pos = (random.randint(1, size - 2), random.randint(1, size - 2))
            self.obstaculos.add(pos)

        self.total_cosechable = size * size - len(self.obstaculos)

        # Sistema de coordinación
        self.intenciones = {}   # {tractor_id: (fila, col)}
        self.reservas = {}      # {tractor_id: (fila, col)}

    # ===== MÉTODOS DE COORDINACIÓN =====

    def limpiar_intenciones(self):
        self.intenciones.clear()

    def registrar_intencion(self, tractor_id, objetivo):
        if objetivo is not None:
            self.intenciones[tractor_id] = objetivo

    def resolver_intenciones(self):
        """
        Resuelve conflictos cuando varios tractores quieren la misma celda.
        Regla de desempate: gana el tractor con ID más bajo.
        """
        self.reservas.clear()

        # Agrupar por celda objetivo
        celdas_solicitadas = {}  # {celda: [lista de tractor_ids]}
        for tractor_id, celda in self.intenciones.items():
            celdas_solicitadas.setdefault(celda, []).append(tractor_id)

        # Asignar celdas resolviendo conflictos
        for celda, tractores in celdas_solicitadas.items():
            if len(tractores) == 1:
                self.reservas[tractores[0]] = celda
            else:
                ganador = min(tractores)
                self.reservas[ganador] = celda

    def get_celdas_reservadas_excepto(self, tractor_id):
        return {celda for tid, celda in self.reservas.items() if tid != tractor_id}

    def get_reserva(self, tractor_id):
        return self.reservas.get(tractor_id, None)

    # ===== MÉTODOS DEL CAMPO =====

    def cosechar(self, pos):
        f, c = pos
        self.visitas[f, c] += 1

        if not self.cosechado[f, c]:
            self.cosechado[f, c] = True
            return R_CELDA_NUEVA
        else:
            return R_CELDA_VISITADA

    def contar_vecinos_libres(self, pos):
        f, c = pos
        cuenta = 0
        for df, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nf, nc = f + df, c + dc
            if 0 <= nf < self.size and 0 <= nc < self.size:
                if not self.cosechado[nf, nc] and (nf, nc) not in self.obstaculos:
                    cuenta += 1
        return cuenta

    def celdas_libres(self):
        libres = []
        for i in range(self.size):
            for j in range(self.size):
                if not self.cosechado[i, j] and (i, j) not in self.obstaculos:
                    libres.append((i, j))
        return libres

    def porcentaje_cosechado(self):
        return 100 * np.sum(self.cosechado) / self.total_cosechable

    def completo(self):
        return np.sum(self.cosechado) >= self.total_cosechable

    def stats(self):
        pct_cos = self.porcentaje_cosechado()
        extras = np.sum(np.maximum(0, self.visitas - 1))
        total_vis = max(1, np.sum(self.visitas))
        pct_solap = 100 * extras / total_vis
        return pct_cos, pct_solap


# =============================================================================
# TRACTOR CON Q-LEARNING
# =============================================================================
class Tractor:
    def __init__(self, id, pos, ambiente):
        self.id = id
        self.pos = list(pos)
        self.ambiente = ambiente
        self.energia = 0
        self.camino = []
        self.objetivo = None
        self.activo = True

        # Q-tabla: Q[fila, col, acción]
        # Inicializamos en Q_INIT (neutro). Lo que hace atractiva una celda nueva
        # es el BONUS_NO_VISITADA dentro de encontrar_objetivo.
        self.Q = np.ones((ambiente.size, ambiente.size, 4), dtype=float) * Q_INIT

    def get_acciones_validas(self, pos, bloqueados):
        f, c = pos
        direcciones = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        validas = []

        for a, (df, dc) in enumerate(direcciones):
            nf, nc = f + df, c + dc
            if 0 <= nf < self.ambiente.size and 0 <= nc < self.ambiente.size:
                if (nf, nc) not in self.ambiente.obstaculos and (nf, nc) not in bloqueados:
                    validas.append(a)

        return validas

    def encontrar_objetivo(self, otras_pos, celdas_reservadas_otros=None):
        """
        Selecciona una celda objetivo entre las libres.

        Idea:
        - Celdas NUNCA visitadas reciben un bonus fuerte (BONUS_NO_VISITADA)
        - Celdas muy visitadas reciben una penalización proporcional a visitas
        - Q(s) se usa como "valor aprendido" adicional

        Así, visualmente:
            * Celdas nuevas (visitas=0) → muy atractivas
            * Celdas con muchas visitas → poco atractivas
        """
        if celdas_reservadas_otros is None:
            celdas_reservadas_otros = set()

        libres = self.ambiente.celdas_libres()

        # Filtrar celdas reservadas por otros
        libres_disponibles = [c for c in libres if c not in celdas_reservadas_otros]
        if not libres_disponibles:
            libres_disponibles = libres

        if not libres_disponibles:
            return None

        # ε-greedy: exploración a nivel de objetivo
        if random.random() < EPSILON:
            return random.choice(libres_disponibles)

        mejor_score = -float("inf")
        mejor_celda = None

        for celda in libres_disponibles:
            dist = distancia_manhattan(tuple(self.pos), celda)

            dist_otros = min(
                (distancia_manhattan(otra, celda) for otra in otras_pos),
                default=GRID_SIZE * 2,
            )

            q_val = np.max(self.Q[celda[0], celda[1], :])

            v = self.ambiente.visitas[celda[0], celda[1]]
            bonus_nueva = BONUS_NO_VISITADA if v == 0 else 0.0
            penal_visitas = PENALIZACION_VISITAS * max(0, v - 1)

            # Score final de la celda
            score = (
                q_val
                + bonus_nueva
                - penal_visitas
                + dist_otros * 2.0     # nos separamos de otros tractores
                - dist * 0.5           # preferimos no ir TAN lejos
            )

            if celda not in celdas_reservadas_otros:
                score += 3.0  # pequeño empujón por no estar reservada

            if score > mejor_score:
                mejor_score = score
                mejor_celda = celda

        return mejor_celda

    def planificar_camino(self, objetivo, otras_pos, reservas_otros):
        """
        Planifica el camino hacia un objetivo dado usando A*,
        considerando reservas de otros tractores.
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

    def mover_un_paso(self, otras_pos):
        """
        Mueve un paso siguiendo el camino actual (ya planificado).
        """
        if not self.activo:
            return 0.0, tuple(self.pos)

        estado_ant = tuple(self.pos)

        # Si no hay camino, no hacer nada
        if not self.camino or len(self.camino) <= 1:
            return 0.0, estado_ant

        # Siguiente paso
        self.camino.pop(0)
        siguiente = self.camino[0]

        # Verificar colisión
        if siguiente in otras_pos:
            self.camino = []
            # castigamos un poco la colisión
            self.aprender(estado_ant, 0, R_COLISION, estado_ant, otras_pos)
            return R_COLISION, estado_ant

        # Determinar acción
        df = siguiente[0] - self.pos[0]
        dc = siguiente[1] - self.pos[1]
        accion = {(-1, 0): 0, (1, 0): 1, (0, -1): 2, (0, 1): 3}.get((df, dc), 0)

        self.pos = list(siguiente)
        self.energia += 1

        # Recompensa
        recompensa = self.ambiente.cosechar(siguiente)
        recompensa += (
            self.ambiente.contar_vecinos_libres(siguiente) * R_VECINO_LIBRE
        )

        # Aprender
        self.aprender(estado_ant, accion, recompensa, siguiente, otras_pos)

        return recompensa, siguiente

    def aprender(self, estado_ant, accion, recompensa, estado_nuevo, bloqueados):
        """Actualización clásica de Q-Learning."""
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

    def get_v(self):
        """V(s) = max_a Q(s,a)"""
        return np.max(self.Q, axis=2)


# =============================================================================
# SIMULACIÓN CON COORDINACIÓN
# =============================================================================
class Simulacion:
    def __init__(self):
        self.ambiente = Ambiente(GRID_SIZE, NUM_OBSTACULOS)

        esquinas = [
            (0, 0),
            (0, GRID_SIZE - 1),
            (GRID_SIZE - 1, 0),
            (GRID_SIZE - 1, GRID_SIZE - 1),
        ]
        self.tractores = []

        for i in range(NUM_TRACTORES):
            pos = esquinas[i % len(esquinas)]
            while pos in self.ambiente.obstaculos:
                pos = (
                    random.randint(0, GRID_SIZE - 1),
                    random.randint(0, GRID_SIZE - 1),
                )
            self.tractores.append(Tractor(i, pos, self.ambiente))

        self.paso = 0
        self.hist_cos = []
        self.hist_sol = []
        self.terminado = False
        self.paso_completado = None

        # Layout
        self.fig = plt.figure(figsize=(14, 9))
        gs = self.fig.add_gridspec(
            2, 3, height_ratios=[1.2, 1.0], hspace=0.3, wspace=0.3
        )

        self.ax_campo = self.fig.add_subplot(gs[0, 0])
        self.ax_metricas = self.fig.add_subplot(gs[0, 1:])

        self.ax_q = []
        for i in range(min(NUM_TRACTORES, 3)):
            self.ax_q.append(self.fig.add_subplot(gs[1, i]))

        self.fig.suptitle(
            "Q-Learning + A*: Coordinación por Intenciones",
            fontsize=13,
            fontweight="bold",
        )

    # ---------------- DIBUJO ----------------
    def dibujar_campo(self):
        ax = self.ax_campo
        ax.clear()

        estado = "✓ COMPLETO" if self.terminado else f"Paso {self.paso}"
        ax.set_title(f"Campo ({estado})", fontsize=11)

        img = np.ones((GRID_SIZE, GRID_SIZE, 3)) * [0.96, 0.93, 0.85]

        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                if (i, j) in self.ambiente.obstaculos:
                    img[i, j] = [0.4, 0.4, 0.4]
                elif self.ambiente.cosechado[i, j]:
                    vis = self.ambiente.visitas[i, j]
                    if vis == 1:
                        img[i, j] = [0.7, 0.88, 0.7]
                    elif vis == 2:
                        img[i, j] = [0.55, 0.78, 0.55]
                    else:
                        img[i, j] = [0.45, 0.68, 0.45]

        ax.imshow(img)

        colores = ["#1976D2", "#388E3C", "#7B1FA2", "#F57C00"]

        # Objetivos / reservas
        for t in self.tractores:
            if t.activo and t.objetivo is not None:
                c = colores[t.id % len(colores)]
                rect = Rectangle(
                    (t.objetivo[1] - 0.45, t.objetivo[0] - 0.45),
                    0.9,
                    0.9,
                    linewidth=3,
                    edgecolor=c,
                    facecolor="none",
                    linestyle="--",
                    alpha=0.8,
                )
                ax.add_patch(rect)

                if len(t.camino) > 1:
                    for k in range(min(3, len(t.camino) - 1)):
                        p1 = t.camino[k]
                        p2 = t.camino[k + 1]
                        ax.plot(
                            [p1[1], p2[1]],
                            [p1[0], p2[0]],
                            color=c,
                            linewidth=2,
                            alpha=0.4,
                        )

        # Tractores
        for t in self.tractores:
            c = colores[t.id % len(colores)]
            alpha = 1.0 if t.activo else 0.4
            circ = plt.Circle(
                (t.pos[1], t.pos[0]),
                0.38,
                color=c,
                ec="white",
                lw=2.5,
                alpha=alpha,
            )
            ax.add_patch(circ)
            ax.text(
                t.pos[1],
                t.pos[0],
                str(t.id),
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
                fontsize=11,
                alpha=alpha,
            )

        for i in range(GRID_SIZE + 1):
            ax.axhline(i - 0.5, color="#666", lw=0.5, alpha=0.7)
            ax.axvline(i - 0.5, color="#666", lw=0.5, alpha=0.7)

        ax.set_xlim(-0.5, GRID_SIZE - 0.5)
        ax.set_ylim(GRID_SIZE - 0.5, -0.5)
        ax.set_xticks([])
        ax.set_yticks([])

        leg = [
            mpatches.Patch(
                color=[0.96, 0.93, 0.85], ec="black", label="Sin cosechar"
            ),
            mpatches.Patch(
                color=[0.7, 0.88, 0.7], ec="black", label="Cosechado (1x)"
            ),
            mpatches.Patch(
                color=[0.45, 0.68, 0.45], ec="black", label="Revisitado"
            ),
            mpatches.Patch(
                color=[0.4, 0.4, 0.4], ec="black", label="Obstáculo"
            ),
            mpatches.Patch(
                facecolor="none",
                ec="blue",
                linestyle="--",
                label="Objetivo reservado",
            ),
        ]
        ax.legend(
            handles=leg,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.02),
            ncol=3,
            fontsize=7,
        )

    def dibujar_metricas(self):
        ax = self.ax_metricas
        ax.clear()
        ax.set_title("Métricas de Eficiencia")

        if self.hist_cos:
            x = range(len(self.hist_cos))
            ax.plot(x, self.hist_cos, "g-", lw=2.5, label="% Cosechado")
            ax.plot(x, self.hist_sol, "r--", lw=2, label="% Solapamiento")
            ax.legend(loc="upper left")
            ax.set_ylim(0, 105)
            ax.set_xlabel("Pasos")
            ax.set_ylabel("Porcentaje")
            ax.grid(True, alpha=0.3)

            cos = self.hist_cos[-1]
            sol = self.hist_sol[-1]
            ene = sum(t.energia for t in self.tractores)

            if sol < 5:
                color_ef = "green"
            elif sol < 20:
                color_ef = "orange"
            else:
                color_ef = "red"

            txt = (
                f"Cosechado: {cos:.1f}%\n"
                f"Solapamiento: {sol:.1f}%\n"
                f"Energía: {ene}\n"
                f"Eficiencia: {max(0, cos - sol):.1f}%"
            )

            if self.terminado and self.paso_completado is not None:
                txt += f"\n\n✓ Completado en {self.paso_completado} pasos"

            ax.text(
                0.98,
                0.95,
                txt,
                transform=ax.transAxes,
                fontsize=11,
                va="top",
                ha="right",
                family="monospace",
                bbox=dict(
                    facecolor="lightyellow",
                    edgecolor=color_ef,
                    lw=2,
                    alpha=0.9,
                ),
            )

    def dibujar_qtables(self):
        colores_tractor = ["#1976D2", "#388E3C", "#7B1FA2", "#F57C00"]
        cmap = LinearSegmentedColormap.from_list(
            "rwg", ["#c62828", "#ffee58", "#2e7d32"]
        )

        for idx, t in enumerate(self.tractores):
            if idx >= len(self.ax_q):
                break

            ax = self.ax_q[idx]
            ax.clear()

            color_t = colores_tractor[idx % len(colores_tractor)]
            estado_t = "" if t.activo else " (done)"
            ax.set_title(
                f"Q-Table Tractor {idx}{estado_t}",
                color=color_t,
                fontweight="bold",
            )

            V = t.get_v()
            # Rango de valores pensado para:
            #   - revisitas fuertes: < -20
            #   - neutro sin experiencia: ~0
            #   - buenas rutas: > 20
            vmin, vmax = -50, 50

            ax.imshow(V, cmap=cmap, vmin=vmin, vmax=vmax)

            for i in range(GRID_SIZE):
                for j in range(GRID_SIZE):
                    val = V[i, j]
                    ax.text(
                        j,
                        i,
                        f"{val:.0f}",
                        ha="center",
                        va="center",
                        fontsize=6,
                        color="black",
                        fontweight="bold",
                    )

            ax.plot(
                t.pos[1],
                t.pos[0],
                "s",
                markersize=12,
                markerfacecolor="none",
                markeredgecolor=color_t,
                markeredgewidth=2.5,
            )

            if t.objetivo is not None:
                ax.plot(
                    t.objetivo[1],
                    t.objetivo[0],
                    "o",
                    markersize=10,
                    markerfacecolor="none",
                    markeredgecolor="white",
                    markeredgewidth=2,
                    linestyle="--",
                )

            for i in range(GRID_SIZE + 1):
                ax.axhline(i - 0.5, color="gray", lw=0.4)
                ax.axvline(i - 0.5, color="gray", lw=0.4)

            ax.set_xlim(-0.5, GRID_SIZE - 0.5)
            ax.set_ylim(GRID_SIZE - 0.5, -0.5)
            ax.set_xticks([])
            ax.set_yticks([])

            ax.text(
                0.5,
                -0.08,
                "Rojo<0 | Amarillo~0 | Verde>20 | □=pos ○=objetivo",
                transform=ax.transAxes,
                ha="center",
                fontsize=6,
            )

    # ---------------- LÓGICA DE SIMULACIÓN ----------------
    def paso_simulacion(self):
        """
        Dos fases por paso:
        1) Planificación de intenciones
        2) Resolución de reservas + movimiento
        """
        if self.terminado:
            return

        if self.ambiente.completo():
            self.terminado = True
            self.paso_completado = self.paso
            print(f"\n✓ ¡COMPLETADO en {self.paso} pasos!")
            cos, sol = self.ambiente.stats()
            print(f"  Cosechado: {cos:.1f}%")
            print(f"  Solapamiento: {sol:.1f}%")
            return

        posiciones = {tuple(t.pos) for t in self.tractores}

        # ---------- FASE A: PLANIFICACIÓN ----------
        self.ambiente.limpiar_intenciones()

        for t in self.tractores:
            if not t.activo:
                continue

            otras = posiciones - {tuple(t.pos)}
            reservas_actuales = self.ambiente.get_celdas_reservadas_excepto(t.id)

            # Si necesita nuevo objetivo
            if not t.camino or len(t.camino) <= 1 or t.objetivo is None:
                objetivo = t.encontrar_objetivo(otras, reservas_actuales)
                self.ambiente.registrar_intencion(t.id, objetivo)
            else:
                # Mantener objetivo actual
                self.ambiente.registrar_intencion(t.id, t.objetivo)

        # ---------- RESOLUCIÓN DE CONFLICTOS ----------
        self.ambiente.resolver_intenciones()

        # ---------- FASE B: MOVIMIENTO ----------
        for t in self.tractores:
            if not t.activo:
                continue

            otras = posiciones - {tuple(t.pos)}

            objetivo_asignado = self.ambiente.get_reserva(t.id)

            if objetivo_asignado is None:
                reservas_otros = self.ambiente.get_celdas_reservadas_excepto(t.id)
                objetivo_asignado = t.encontrar_objetivo(otras, reservas_otros)

            if objetivo_asignado is None:
                t.activo = False
                continue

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

            pos_ant = tuple(t.pos)
            _, pos_nueva = t.mover_un_paso(otras)

            posiciones.discard(pos_ant)
            posiciones.add(pos_nueva)

        cos, sol = self.ambiente.stats()
        self.hist_cos.append(cos)
        self.hist_sol.append(sol)
        self.paso += 1

    def update(self, frame):
        self.paso_simulacion()
        self.dibujar_campo()
        self.dibujar_metricas()
        self.dibujar_qtables()
        return []

    def run(self):
        print("=" * 60)
        print("  Q-LEARNING + A* CON COORDINACIÓN POR INTENCIONES")
        print("=" * 60)
        print(f"  Grid: {GRID_SIZE}x{GRID_SIZE}")
        print(f"  Tractores: {NUM_TRACTORES}")
        print("  Objetivo: 100% cosechado, mínimo solapamiento\n")
        print("  Hiperparámetros Q-Learning:")
        print(f"    α = {ALPHA} (tasa aprendizaje)")
        print(f"    γ = {GAMMA} (factor descuento)")
        print(f"    ε = {EPSILON} (exploración)")
        print("\n  Recompensas:")
        print(f"    Celda nueva:    +{R_CELDA_NUEVA}")
        print(f"    Revisitar:      {R_CELDA_VISITADA}")
        print(f"    Vecino libre:   +{R_VECINO_LIBRE}")
        print(f"    Colisión:       {R_COLISION}")
        print("\n  Modelado de Q:")
        print(f"    Q_INIT = {Q_INIT} (neutro, sin experiencia)")
        print(f"    BONUS_NO_VISITADA = {BONUS_NO_VISITADA}")
        print(f"    PENALIZACION_VISITAS = {PENALIZACION_VISITAS}")
        print("\n  Coordinación:")
        print("    - Fase A: Cada tractor propone objetivo (intención)")
        print("    - Resolución: Ambiente asigna sin conflictos (reservas)")
        print("    - Fase B: Tractores se mueven respetando reservas")
        print("=" * 60)
        print("\n  Se detendrá al llegar a 100%.\n")

        ani = FuncAnimation(
            self.fig,
            self.update,
            interval=VELOCIDAD_MS,
            blit=False,
            cache_frame_data=False,
        )
        plt.show()

        print("\n" + "=" * 60)
        print("  RESUMEN FINAL")
        print("=" * 60)
        c, s = self.ambiente.stats()
        print(f"  Pasos: {self.paso}")
        print(f"  Cosechado: {c:.1f}%")
        print(f"  Solapamiento: {s:.1f}%")
        print(f"  Eficiencia: {max(0, c - s):.1f}%")

        max_vis = np.max(self.ambiente.visitas)
        print(f"\n  Máximo visitas a una celda: {max_vis}")

        for v in range(1, int(max_vis) + 1):
            count = np.sum(self.ambiente.visitas == v)
            if count > 0:
                print(f"    Celdas con {v} visita(s): {count}")

        print("=" * 60)


# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    sim = Simulacion()
    sim.run()
