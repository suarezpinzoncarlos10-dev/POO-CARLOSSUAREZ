import cv2
import mediapipe as mp

from detector.analyzer import AnalizadorMano
from detector.classifier import ClasificadorLSC
from detector.movement import HistorialMovimiento


class DetectorManos:
    """
    Rastreador de una sola mano basado en Magic Hands Spells.

    Conserva intactos el analizador, el historial (ahora opcional) y
    el clasificador LSC. Solo sustituye la configuración y el dibujo
    de MediaPipe. El clasificador ya no necesita movimiento para
    ninguna seña, así que `self.historial` se sigue actualizando
    por compatibilidad, pero no es indispensable para reconocer nada.
    """

    def __init__(
        self,
        confianza_deteccion=0.70,
        confianza_seguimiento=0.50,
    ):
        self._mp_hands = mp.solutions.hands
        self._dibujo = mp.solutions.drawing_utils

        self.manos = self._mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=confianza_deteccion,
            min_tracking_confidence=confianza_seguimiento,
        )

        # Rastreador pequeño y limpio.
        self._estilo_puntos = self._dibujo.DrawingSpec(
            color=(0, 220, 170),
            thickness=1,
            circle_radius=2,
        )
        self._estilo_conexiones = self._dibujo.DrawingSpec(
            color=(70, 170, 235),
            thickness=1,
            circle_radius=1,
        )

        self.clasificador = ClasificadorLSC()
        self.historial = HistorialMovimiento()

    def procesar(self, frame_rgb, objetivo=None, categoria=None):
        """Devuelve (seña, confianza, frame_anotado)."""
        frame_rgb.flags.writeable = False
        resultado = self.manos.process(frame_rgb)
        frame_rgb.flags.writeable = True

        frame_out = frame_rgb.copy()
        seña, confianza = None, 0.0

        if resultado.multi_hand_landmarks:
            landmarks = resultado.multi_hand_landmarks[0]

            self._dibujo.draw_landmarks(
                frame_out,
                landmarks,
                self._mp_hands.HAND_CONNECTIONS,
                self._estilo_puntos,
                self._estilo_conexiones,
            )

            puntos = [(lm.x, lm.y, lm.z) for lm in landmarks.landmark]
            analizador = AnalizadorMano(puntos)
            self.historial.actualizar(analizador)
            seña, confianza = self.clasificador.clasificar(
                analizador,
                self.historial,
                objetivo=objetivo,
                categoria=categoria,
            )
        else:
            self.historial.limpiar()

        return seña, confianza, frame_out

    def liberar(self):
        self.manos.close()