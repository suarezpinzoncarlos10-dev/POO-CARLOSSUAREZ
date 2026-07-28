import math
from collections import deque

import numpy as np

from detector.analyzer import AnalizadorMano
from core.constants import WRIST, INDEX_TIP

class HistorialMovimiento:
    """
    NOTA: desde que las señas se redefinieron a partir de las
    imágenes de referencia (abecedario LSC + tabla de números), el
    `ClasificadorLSC` ya NO requiere movimiento para ninguna seña —
    todas se reconocen como posiciones fijas de la mano (G, H, J, Ñ,
    S, Z, 10 incluidos). Esta clase se deja aquí solo como utilidad
    opcional, por si en el futuro quieres volver a exigir gestos
    dinámicos para alguna seña; `hands.py` puede seguir
    actualizándola sin que afecte la clasificación actual.

    Guarda un historial corto (deque) de posiciones de la muñeca y
    de la punta del índice, útil para detectar desplazamientos,
    rotaciones o trazos si algún día se necesitan de nuevo.
    """

    def __init__(self, tam_max=15):
        self.tam_max = tam_max
        self.muñeca = deque(maxlen=tam_max)
        self.indice_tip = deque(maxlen=tam_max)

    def actualizar(self, m: "AnalizadorMano"):
        self.muñeca.append(np.array(m.p[WRIST][:2]))
        self.indice_tip.append(np.array(m.p[INDEX_TIP][:2]))

    def limpiar(self):
        self.muñeca.clear()
        self.indice_tip.clear()

    @property
    def listo(self):
        return len(self.muñeca) >= max(6, self.tam_max // 2)

    def _serie(self, serie, eje):
        return np.array([pt[eje] for pt in serie])

    def desplazamiento_horizontal(self, umbral=0.10):
        """Traslación neta de la muñeca hacia un lado, sin subir/bajar."""
        if not self.listo:
            return False
        xs = self._serie(self.muñeca, 0)
        ys = self._serie(self.muñeca, 1)
        return abs(xs[-1] - xs[0]) > umbral and np.std(ys) < umbral * 0.7

    def rotacion(self, umbral_grados=22):
        """Cambio de ángulo del vector muñeca→índice entre inicio y fin."""
        if not self.listo:
            return False
        ini = self.indice_tip[0] - self.muñeca[0]
        fin = self.indice_tip[-1] - self.muñeca[-1]
        cos_a = np.dot(ini, fin) / (np.linalg.norm(ini) * np.linalg.norm(fin) + 1e-9)
        ang = math.degrees(math.acos(np.clip(cos_a, -1, 1)))
        return ang > umbral_grados

    def trayectoria_descendente_curva(self, umbral=0.08):
        """El índice baja y además se desplaza lateralmente."""
        if not self.listo:
            return False
        ys = self._serie(self.indice_tip, 1)
        xs = self._serie(self.indice_tip, 0)
        baja = (ys[-1] - ys[0]) > umbral
        curva = (xs.max() - xs.min()) > umbral * 0.5
        return baja and curva

    def sacudida_lateral(self, umbral=0.015, cambios_min=3):
        """La muñeca oscila de lado a lado varias veces."""
        if not self.listo:
            return False
        xs = self._serie(self.muñeca, 0)
        diffs = np.diff(xs)
        significativos = diffs[np.abs(diffs) > umbral]
        if len(significativos) < 2:
            return False
        signos = np.sign(significativos)
        cambios = np.sum(np.diff(signos) != 0)
        return cambios >= cambios_min

    def trazo_en_zigzag(self, umbral_mov=0.35, cambios_min=2):
        """
        Aproximación de un trazo dibujado en el aire: bastante
        movimiento acumulado del índice con varios cambios de
        dirección, a diferencia de un gesto estático quieto.
        """
        if not self.listo:
            return False
        xs = self._serie(self.indice_tip, 0)
        ys = self._serie(self.indice_tip, 1)
        mov_total = np.sum(np.abs(np.diff(xs))) + np.sum(np.abs(np.diff(ys)))
        dxs = np.diff(xs)
        significativos = dxs[np.abs(dxs) > 0.01]
        cambios = np.sum(np.diff(np.sign(significativos)) != 0) if len(significativos) > 1 else 0
        return mov_total > umbral_mov and cambios >= cambios_min