import random
import sys
from collections import deque

import cv2
import numpy as np
import pygame

from audio.sound import GeneradorSonido
from core.constants import ANCHO, ALTO
from core.timer import GestorTiempo
from detector.classifier import ClasificadorLSC
from detector.hands import DetectorManos
from graphics.ui import RenderizadorUI, FONDO_JUEGO

class JuegoLSC:
    """Clase principal. Orquesta todos los subsistemas."""

    SEÑAS_JUGABLES = [
        "A","B","C","D","E","F","G","H","I","J",
        "K","L","M","N","Ñ","O","P","Q","R","S","T","U","V","W","X","Y","Z",
        "0","1","2","3","4","5","6","7","8","9","10",
    ]

    # Duración fija de cada ronda: el jugador siempre tiene 30 s para
    # acertar la seña mostrada, sin importar la racha.
    DURACION_RONDA_MS = 30_000

    def __init__(self):
        pygame.init()
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

        self.modo_pantalla_completa = True
        self.W, self.H = self._obtener_resolucion_escritorio()
        self.pantalla = pygame.display.set_mode(
            (self.W, self.H),
            pygame.FULLSCREEN | pygame.DOUBLEBUF,
        )
        pygame.display.set_caption("Señas LSC Challenge")
        self.reloj = pygame.time.Clock()

        # Subsistemas
        self.detector   = DetectorManos()
        self.cronometro = GestorTiempo(duracion_ms=self.DURACION_RONDA_MS)
        self.ui         = RenderizadorUI(self.pantalla, self.W, self.H)
        self.sonidos    = GeneradorSonido()

        # Estado
        self.estado     = "inicio"
        self.puntaje    = 0
        self.record     = 0
        self.racha      = 0
        self.objetivo   = random.choice(self.SEÑAS_JUGABLES)
        self._ultimo_s  = -1
        # Ventana temporal tolerante a pequeños errores de MediaPipe.
        self._historial_detecciones = deque(maxlen=10)
        self._MIN_COINCIDENCIAS = 7

        # Cámara
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0)

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if not self.cap.isOpened():
            print("❌ No se pudo abrir la cámara.")
            sys.exit()

        print("✅ Señas LSC Challenge iniciado.")
        print("   Señas disponibles:", self.SEÑAS_JUGABLES)

    def _obtener_resolucion_escritorio(self):
        """Obtiene la resolución actual del monitor principal."""
        info = pygame.display.Info()
        return max(info.current_w, ANCHO), max(info.current_h, ALTO)

    def _alternar_pantalla(self):
        """Alterna entre pantalla completa y una ventana centrada."""
        self.modo_pantalla_completa = not self.modo_pantalla_completa

        if self.modo_pantalla_completa:
            self.W, self.H = self._obtener_resolucion_escritorio()
            flags = pygame.FULLSCREEN | pygame.DOUBLEBUF
        else:
            self.W, self.H = ANCHO, ALTO
            flags = pygame.RESIZABLE | pygame.DOUBLEBUF

        self.pantalla = pygame.display.set_mode((self.W, self.H), flags)
        self.ui = RenderizadorUI(self.pantalla, self.W, self.H)

    # ── eventos ──
    def _manejar_eventos(self):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self._salir()
            if e.type == pygame.VIDEORESIZE and not self.modo_pantalla_completa:
                self.W = max(e.w, ANCHO)
                self.H = max(e.h, ALTO)
                self.pantalla = pygame.display.set_mode(
                    (self.W, self.H),
                    pygame.RESIZABLE | pygame.DOUBLEBUF,
                )
                self.ui = RenderizadorUI(self.pantalla, self.W, self.H)

            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    self._salir()
                if e.key == pygame.K_F11:
                    self._alternar_pantalla()
                if e.key in (pygame.K_SPACE, pygame.K_RETURN):
                    if self.estado in ("inicio", "gameover"):
                        self._iniciar()

    def _iniciar(self):
        self.puntaje         = 0
        self.racha           = 0
        self._historial_detecciones.clear()
        self.objetivo        = random.choice(self.SEÑAS_JUGABLES)
        self.cronometro.reiniciar()
        self.estado          = "jugando"
        self.sonidos.inicio.play()

    def _siguiente_seña(self):
        opciones = [s for s in self.SEÑAS_JUGABLES if s != self.objetivo]
        self.objetivo = random.choice(opciones)
        self._historial_detecciones.clear()

    def _salir(self):
        self.detector.liberar()
        self.cap.release()
        pygame.quit()
        sys.exit()

    # ── frame de cámara → superficie pygame ──
    def _frame_a_superficie(self, frame_rgb, target_h):
        """
        Muestra el encuadre completo de la cámara sin recortarlo.

        El factor 0.88 agrega aire alrededor de la imagen para que la persona
        parezca estar más alejada, mientras el detector sigue procesando el
        frame original de 640x480.
        """
        alto_original, ancho_original = frame_rgb.shape[:2]
        factor_distancia = 0.88

        escala_ajuste = min(
            self.W / ancho_original,
            target_h / alto_original,
        )
        escala = escala_ajuste * factor_distancia

        nuevo_ancho = max(1, int(ancho_original * escala))
        nuevo_alto = max(1, int(alto_original * escala))
        frame_escalado = cv2.resize(
            frame_rgb,
            (nuevo_ancho, nuevo_alto),
            interpolation=cv2.INTER_LINEAR,
        )

        canvas = np.zeros((target_h, self.W, 3), dtype=np.uint8)
        canvas[:] = FONDO_JUEGO

        x = max(0, (self.W - nuevo_ancho) // 2)
        y = max(0, (target_h - nuevo_alto) // 2)
        canvas[y:y + nuevo_alto, x:x + nuevo_ancho] = frame_escalado

        return pygame.surfarray.make_surface(canvas.transpose(1, 0, 2))

    # ── loop de juego ──
    def _actualizar_juego(self):
        segs = self.cronometro.segundos()

        if not self.cronometro.activo:
            if self.estado == "jugando":
                self.record = max(self.record, self.puntaje)
                self.estado = "gameover"
                self.sonidos.gameover.play()
            return

        # Tick de reloj en últimos 10 segundos (la ronda ya es corta: 30s).
        if segs != self._ultimo_s:
            self._ultimo_s = segs
            if 0 < segs <= 10:
                self.sonidos.tick.play()

        # Leer cámara
        ret, frame = self.cap.read()
        if not ret:
            return
        frame = cv2.flip(frame, 1)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Detectar. La categoría evita conflictos como 2/V, 3/W y 4/B.
        categoria = "numeros" if self.objetivo.isdigit() else "letras"
        seña, conf, frame_anotado = self.detector.procesar(
            frame_rgb,
            objetivo=self.objetivo,
            categoria=categoria,
        )

        # Renderizar cámara (ocupa de y=74 a y=H-130)
        alto_cam = self.H - 74 - 130
        surf_cam = self._frame_a_superficie(frame_anotado, alto_cam)
        self.pantalla.fill(FONDO_JUEGO)
        self.pantalla.blit(surf_cam, (0, 74))

        # Etiqueta de detección
        self.ui.dibujar_etiqueta(seña, conf)

        # HUD
        hint = ClasificadorLSC.HINTS.get(self.objetivo, "")
        self.ui.dibujar_hud(
            segs, self.cronometro.porcentaje(),
            self.puntaje, self.racha,
            self.objetivo, seña, conf, hint,
        )
        self.ui.dibujar_flash()
        self.ui.particulas.actualizar(self.pantalla)

        # Verificar acierto usando 7 coincidencias dentro de 10 frames.
        # Un único frame inestable ya no cancela la detección ni la racha.
        coincide = seña == self.objetivo and conf > 0.55
        self._historial_detecciones.append(coincide)

        if sum(self._historial_detecciones) >= self._MIN_COINCIDENCIAS:
            self.puntaje += 1
            self.racha   += 1
            # Cada acierto reinicia la ronda: siempre 30 s completos,
            # nunca se acumula tiempo extra por racha.
            self.cronometro.reiniciar()
            self.ui.disparar_acierto()
            self.sonidos.acierto.play()
            print(f"✅ {self.objetivo}  | Puntaje: {self.puntaje}  Racha: {self.racha}")
            self._siguiente_seña()

    # ── bucle principal ──
    def jugar(self):
        t0 = pygame.time.get_ticks()
        while True:
            self._manejar_eventos()
            t = (pygame.time.get_ticks() - t0) / 1000

            if self.estado == "inicio":
                self.ui.dibujar_inicio(t)

            elif self.estado == "jugando":
                self._actualizar_juego()

            elif self.estado == "gameover":
                self.ui.dibujar_gameover(self.puntaje, self.record)
                self.ui.particulas.actualizar(self.pantalla)

            pygame.display.flip()
            self.reloj.tick(30)