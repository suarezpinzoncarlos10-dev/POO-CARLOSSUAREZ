import math
import numpy as np

from core.constants import *

class AnalizadorMano:
    """
    Convierte 21 landmarks 3D en rasgos para clasificar el abecedario
    y los números 0-10 de la LSC, según las dos imágenes de
    referencia (abecedario LSC + tabla de números "dado").

    Cambio importante respecto a la versión anterior: TODAS las señas
    ahora se reconocen como POSICIONES FIJAS de la mano (tal cual se
    ven en las fotos), sin necesidad de movimiento en el aire. Las
    letras que en la vida real llevan un gesto (G, H, J, Ñ, S, Z) se
    aproximan aquí con una postura estática equivalente (dedo
    horizontal, mano girada, etc.) en vez de exigir un trazo o
    sacudida — así el juego no depende de gestos raros ni de
    HistorialMovimiento.

    Se mantienen las mismas dos ideas clave de antes:

    1) Todas las distancias se normalizan contra `self.escala`
       (muñeca → nudillo medio), para que los umbrales no dependan
       de qué tan cerca/lejos esté la mano de la cámara.

    2) Cada dedo tiene TRES estados posibles: "extendido",
       "flexionado" o "cerrado". Esto sigue siendo indispensable
       para los números 6-9 (misma cantidad de dedos que 1-4, pero
       doblados hacia adelante).
    """

    def __init__(self, pts):
        """pts: lista de (x, y, z) normalizados [0..1]"""
        self.p = pts
        self.escala = max(self.dist(WRIST, MIDDLE_MCP), 1e-6)

    def _v(self, i):
        return np.array(self.p[i])

    def dist(self, a, b):
        return np.linalg.norm(self._v(a) - self._v(b))

    def dist_norm(self, a, b):
        """Distancia entre landmarks relativa al tamaño de la mano."""
        return self.dist(a, b) / self.escala

    def angulo(self, a, b, c):
        """Ángulo en 'b' formado por los segmentos b-a y b-c (grados)."""
        va = self._v(a) - self._v(b)
        vc = self._v(c) - self._v(b)
        cos_a = np.dot(va, vc) / (np.linalg.norm(va) * np.linalg.norm(vc) + 1e-9)
        return math.degrees(math.acos(np.clip(cos_a, -1, 1)))

    # ── estado de cada dedo: extendido / flexionado / cerrado ──
    def _estado_dedo(self, tip, pip, mcp):
        """
        - "extendido":  articulación PIP casi recta y punta lejos del
                        nudillo (dedo estirado).
        - "flexionado": el dedo está doblado hacia adelante pero la
                        punta sigue notoriamente separada de la palma
                        (estado de los números 6-9 y de letras como
                        G, X, C, E).
        - "cerrado":    el dedo está recogido casi por completo hacia
                        la palma (puño).
        """
        ang = self.angulo(mcp, pip, tip)
        d_tip_mcp = self.dist_norm(tip, mcp)
        if ang > 155 and d_tip_mcp > 1.0:
            return "extendido"
        elif ang > 85 and d_tip_mcp > 0.55:
            return "flexionado"
        else:
            return "cerrado"

    @property
    def estado_indice(self):  return self._estado_dedo(INDEX_TIP,  INDEX_PIP,  INDEX_MCP)
    @property
    def estado_medio(self):   return self._estado_dedo(MIDDLE_TIP, MIDDLE_PIP, MIDDLE_MCP)
    @property
    def estado_anular(self):  return self._estado_dedo(RING_TIP,   RING_PIP,   RING_MCP)
    @property
    def estado_menique(self): return self._estado_dedo(PINKY_TIP,  PINKY_PIP,  PINKY_MCP)

    @property
    def indice_ext(self):   return self.estado_indice == "extendido"
    @property
    def indice_flex(self):  return self.estado_indice == "flexionado"
    @property
    def indice_cerr(self):  return self.estado_indice == "cerrado"

    @property
    def medio_ext(self):    return self.estado_medio == "extendido"
    @property
    def medio_flex(self):   return self.estado_medio == "flexionado"
    @property
    def medio_cerr(self):   return self.estado_medio == "cerrado"

    @property
    def anular_ext(self):   return self.estado_anular == "extendido"
    @property
    def anular_flex(self):  return self.estado_anular == "flexionado"
    @property
    def anular_cerr(self):  return self.estado_anular == "cerrado"

    @property
    def menique_ext(self):  return self.estado_menique == "extendido"
    @property
    def menique_flex(self): return self.estado_menique == "flexionado"
    @property
    def menique_cerr(self): return self.estado_menique == "cerrado"

    # ── centro de la palma (referencia para la posición del pulgar) ──
    @property
    def palma_centro(self):
        return np.mean([self._v(i) for i in
                         (INDEX_MCP, MIDDLE_MCP, RING_MCP, PINKY_MCP)], axis=0)

    # ── pulgar ──
    @property
    def pulgar_ext(self):
        """Pulgar extendido y alejado de la palma (L, Y, 5, 10...)."""
        d_centro = np.linalg.norm(self._v(THUMB_TIP) - self.palma_centro) / self.escala
        return d_centro > 1.0

    @property
    def pulgar_doblado_palma(self):
        """Pulgar doblado hacia adentro, apoyado sobre la palma (B, 4)."""
        d_centro = np.linalg.norm(self._v(THUMB_TIP) - self.palma_centro) / self.escala
        return d_centro < 0.75

    @property
    def pulgar_toca_lateral_indice(self):
        """Pulgar apoyado contra el lateral del índice (A)."""
        return (self.dist_norm(THUMB_TIP, INDEX_PIP) < 0.5 or
                self.dist_norm(THUMB_TIP, INDEX_MCP) < 0.5)

    def pulgar_toca_punta(self, tip_dedo, umbral=0.45):
        """Punta del pulgar tocando la punta de otro dedo (D, F, O, T)."""
        return self.dist_norm(THUMB_TIP, tip_dedo) < umbral

    def pulgar_entre(self, tip_a, tip_b, umbral=0.55):
        """Punta del pulgar cerca del punto medio entre dos dedos (K)."""
        punto_medio = (self._v(tip_a) + self._v(tip_b)) / 2
        d = np.linalg.norm(self._v(THUMB_TIP) - punto_medio) / self.escala
        return d < umbral

    def puntas_juntas(self, a, b, umbral=0.45):
        """Dos puntas de dedos muy próximas entre sí (escala-invariante)."""
        return self.dist_norm(a, b) < umbral

    def pulgar_paralelo_indice(self, umbral_grados=40):
        """
        True si el pulgar apunta en una dirección parecida a la del
        índice (en vez de perpendicular). Se usa para distinguir la
        posición fija de G/Q (pulgar "acompañando" al índice) de L
        (pulgar en ángulo recto respecto al índice).
        """
        v_pulgar = self._v(THUMB_TIP) - self._v(THUMB_MCP)
        v_indice = self._v(INDEX_TIP) - self._v(INDEX_MCP)
        cos_a = np.dot(v_pulgar, v_indice) / (
            np.linalg.norm(v_pulgar) * np.linalg.norm(v_indice) + 1e-9
        )
        ang = math.degrees(math.acos(np.clip(cos_a, -1, 1)))
        return ang < umbral_grados

    # ── orientación aproximada de un dedo (para H, J, K, P, Q) ──
    def dedo_horizontal(self, tip, mcp):
        """True si el dedo apunta más hacia un lado que hacia arriba/abajo."""
        dx = abs(self.p[tip][0] - self.p[mcp][0])
        dy = abs(self.p[tip][1] - self.p[mcp][1])
        return dx > dy

    def dedo_apunta_abajo(self, tip, mcp):
        """True si la punta del dedo está más abajo que su base (P, Q)."""
        return self.p[tip][1] > self.p[mcp][1] + 0.02

    def palma_arriba(self):
        """Muñeca más baja que el nudo del medio → palma hacia arriba."""
        return self.p[WRIST][1] > self.p[MIDDLE_MCP][1]

    def mano_girada(self, umbral_grados=30):
        """
        Aproximación ESTÁTICA de una seña que en la vida real lleva
        movimiento (Ñ, Z): en vez de exigir una sacudida o un trazo,
        se reconoce la mano cuando está inclinada/girada respecto a
        la orientación vertical "neutra" (dedos hacia arriba). Es una
        convención práctica para el juego, no el movimiento real de
        la seña — así se puede sostener la posición frente a la
        cámara en lugar de tener que moverla.
        """
        vec = (self._v(MIDDLE_MCP) - self._v(WRIST))[:2]
        vertical = np.array([0.0, -1.0])
        cos_a = np.dot(vec, vertical) / (np.linalg.norm(vec) * np.linalg.norm(vertical) + 1e-9)
        ang = math.degrees(math.acos(np.clip(cos_a, -1, 1)))
        return ang > umbral_grados