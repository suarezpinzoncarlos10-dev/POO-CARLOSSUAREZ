import math
import random

import pygame

# ── Paleta retro (estilo arcade de 8/16 bits) ──
# FONDO_JUEGO se define AQUÍ (no en core.constants) para que el color de
# las márgenes/fondo del juego dependa de un solo lugar: este archivo.
# Es oscuro a propósito, para que el texto blanco/claro del HUD se lea bien.
FONDO_JUEGO = (16, 16, 26)

NEGRO       = (10, 10, 16)
PANEL       = (24, 24, 40)
PANEL_CLARO = (40, 40, 64)
BORDE       = (240, 240, 245)
SOMBRA      = (0, 0, 0)
VERDE       = (60, 235, 110)
VERDE_OSC   = (25, 120, 60)
CIAN        = (70, 220, 235)
AMARILLO    = (250, 220, 70)
ROJO        = (235, 70, 90)
MORADO      = (170, 100, 235)
BLANCO      = (245, 245, 250)
GRIS        = (140, 140, 160)


class Particulas:
    """Explosión de cuadraditos de píxeles al acertar una seña."""

    def __init__(self):
        self._activas = []

    def emitir(self, x, y, color=VERDE, cantidad=26):
        for _ in range(cantidad):
            ang = random.uniform(0, math.tau)
            vel = random.uniform(2.5, 7.5)
            self._activas.append({
                "x": x, "y": y,
                "vx": math.cos(ang) * vel,
                "vy": math.sin(ang) * vel - 2,
                "vida": random.randint(22, 40),
                "vida_max": 40,
                "tam": random.choice([3, 4, 5, 6]),
                "color": color,
            })

    def actualizar(self, pantalla):
        vivas = []
        for p in self._activas:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.28  # gravedad discreta
            p["vida"] -= 1
            if p["vida"] > 0:
                vivas.append(p)
                alpha = max(0, int(255 * (p["vida"] / p["vida_max"])))
                surf = pygame.Surface((p["tam"], p["tam"]), pygame.SRCALPHA)
                surf.fill((*p["color"], alpha))
                pantalla.blit(surf, (int(p["x"]), int(p["y"])))
        self._activas = vivas


class RenderizadorUI:
    """
    HUD estilo arcade/pixel art. Zonas fijas:
      - Barra superior (0..74 px): título + puntaje/racha + barra de tiempo.
      - Área central: feed de cámara (la dibuja JuegoLSC).
      - Barra inferior (H-130..H): seña objetivo, pista, y detección actual.
    """

    def __init__(self, pantalla, ancho, alto):
        self.pantalla = pantalla
        self.W = ancho
        self.H = alto
        self.particulas = Particulas()
        self._t_flash = 0
        self._flash_alpha = 0  # intensidad del destello verde de pantalla completa

        self._fuente_titulo = self._cargar_fuente(30)
        self._fuente_grande = self._cargar_fuente(22)
        self._fuente_media  = self._cargar_fuente(15)
        self._fuente_chica  = self._cargar_fuente(11)

    # ── fuente "pixel" (usa una fuente arcade si existe, si no cae a monospace sin antialias) ──
    def _cargar_fuente(self, tam):
        rutas = [
            "assets/fonts/PressStart2P-Regular.ttf",
            "assets/fonts/pixel.ttf",
        ]
        for ruta in rutas:
            try:
                return pygame.font.Font(ruta, tam)
            except (FileNotFoundError, OSError):
                continue
        return pygame.font.SysFont("couriernew", tam + 4, bold=True)

    def _texto(self, texto, fuente, color, sombra=True):
        """Renderiza sin antialias (bordes duros = look pixelado)."""
        if sombra:
            capa_sombra = fuente.render(str(texto), False, SOMBRA)
        capa = fuente.render(str(texto), False, color)
        if sombra:
            combinado = pygame.Surface(
                (capa.get_width() + 3, capa.get_height() + 3), pygame.SRCALPHA
            )
            combinado.blit(capa_sombra, (3, 3))
            combinado.blit(capa, (0, 0))
            return combinado
        return capa

    def _panel(self, rect, color=PANEL, borde=BORDE, grosor=3):
        """Caja rectangular de esquinas duras con borde grueso, look 'ventana retro'."""
        pygame.draw.rect(self.pantalla, color, rect)
        pygame.draw.rect(self.pantalla, borde, rect, grosor)

    # ── etiqueta flotante de detección (sobre el video) ──
    def dibujar_etiqueta(self, seña, conf):
        if not seña:
            return
        texto = self._texto(f"{seña}", self._fuente_grande, AMARILLO)
        caja_w, caja_h = texto.get_width() + 24, texto.get_height() + 16
        x = (self.W - caja_w) // 2
        y = 84
        self._panel((x, y, caja_w, caja_h), color=PANEL_CLARO, borde=AMARILLO)
        self.pantalla.blit(texto, (x + 12, y + 8))

        # barrita de confianza chiquita debajo
        barra_w = 90
        bx, by = (self.W - barra_w) // 2, y + caja_h + 6
        pygame.draw.rect(self.pantalla, NEGRO, (bx, by, barra_w, 6))
        relleno = int(barra_w * max(0, min(1, conf)))
        color_c = VERDE if conf > 0.55 else (AMARILLO if conf > 0.3 else ROJO)
        pygame.draw.rect(self.pantalla, color_c, (bx, by, relleno, 6))
        pygame.draw.rect(self.pantalla, BORDE, (bx, by, barra_w, 6), 1)

    # ── HUD principal ──
    def dibujar_hud(self, segs, porcentaje, puntaje, racha, objetivo, seña, conf, hint):
        self._dibujar_barra_superior(segs, porcentaje, puntaje, racha)
        self._dibujar_panel_inferior(objetivo, seña, conf, hint)

    def _dibujar_barra_superior(self, segs, porcentaje, puntaje, racha):
        self._panel((0, 0, self.W, 74), color=PANEL, borde=BORDE, grosor=0)
        pygame.draw.line(self.pantalla, BORDE, (0, 74), (self.W, 74), 3)

        titulo = self._texto("SEÑAS LSC CHALLENGE", self._fuente_media, CIAN)
        self.pantalla.blit(titulo, (18, 10))

        puntaje_txt = self._texto(f"PUNTOS {puntaje:03d}", self._fuente_media, BLANCO)
        self.pantalla.blit(puntaje_txt, (18, 36))

        racha_txt = self._texto(f"RACHA x{racha}", self._fuente_media, AMARILLO)
        self.pantalla.blit(racha_txt, (self.W // 2 - racha_txt.get_width() // 2, 36))

        # ── barra de tiempo en bloques (30 segmentos ~ 30s de ronda) ──
        n_bloques = 30
        activos = max(0, min(n_bloques, round(n_bloques * porcentaje)))
        barra_w = 260
        bloque_w = barra_w / n_bloques
        bx = self.W - barra_w - 20
        by = 14

        if segs <= 5:
            self._t_flash += 1
            parpadeo = (self._t_flash // 6) % 2 == 0
        else:
            parpadeo = False

        color_tiempo = ROJO if segs <= 10 else (AMARILLO if segs <= 20 else VERDE)
        if parpadeo:
            color_tiempo = BLANCO

        for i in range(n_bloques):
            rx = bx + i * bloque_w
            col = color_tiempo if i < activos else PANEL_CLARO
            pygame.draw.rect(self.pantalla, col, (rx + 1, by, bloque_w - 2, 14))
        pygame.draw.rect(self.pantalla, BORDE, (bx, by, barra_w, 14), 2)

        seg_txt = self._texto(f"{segs:02d}s", self._fuente_media, color_tiempo)
        self.pantalla.blit(seg_txt, (bx + barra_w // 2 - seg_txt.get_width() // 2, by + 18))

    def _dibujar_panel_inferior(self, objetivo, seña, conf, hint):
        y0 = self.H - 130
        self._panel((0, y0, self.W, 130), color=PANEL, borde=BORDE, grosor=0)
        pygame.draw.line(self.pantalla, BORDE, (0, y0), (self.W, y0), 3)

        # caja de la seña objetivo (a la izquierda, tipo "carta")
        caja = pygame.Rect(24, y0 + 16, 100, 98)
        self._panel(caja, color=PANEL_CLARO, borde=MORADO, grosor=3)
        obj_txt = self._texto(objetivo, self._fuente_titulo, MORADO)
        self.pantalla.blit(
            obj_txt,
            (caja.centerx - obj_txt.get_width() // 2, caja.centery - obj_txt.get_height() // 2),
        )
        etiqueta = self._texto("HAZ ESTA SEÑA", self._fuente_chica, GRIS)
        self.pantalla.blit(etiqueta, (caja.centerx - etiqueta.get_width() // 2, caja.top - 18))

        # pista de texto
        pista_x = caja.right + 24
        pista_titulo = self._texto("PISTA", self._fuente_chica, CIAN)
        self.pantalla.blit(pista_titulo, (pista_x, y0 + 20))
        pista_txt = self._texto(hint, self._fuente_media, BLANCO)
        self.pantalla.blit(pista_txt, (pista_x, y0 + 40))

        # estado de detección actual (a la derecha)
        det_x = self.W - 260
        det_titulo = self._texto("DETECTANDO", self._fuente_chica, CIAN)
        self.pantalla.blit(det_titulo, (det_x, y0 + 20))
        color_det = VERDE if (seña == objetivo and conf > 0.55) else (AMARILLO if seña else GRIS)
        det_val = self._texto(seña if seña else "---", self._fuente_grande, color_det)
        self.pantalla.blit(det_val, (det_x, y0 + 40))

    # ── pantalla de inicio ──
    def dibujar_inicio(self, t):
        self.pantalla.fill(NEGRO)
        self._dibujar_scanlines()

        offset = int(math.sin(t * 2.2) * 6)
        titulo = self._texto("SEÑAS LSC", self._fuente_titulo, VERDE)
        self.pantalla.blit(
            titulo,
            (self.W // 2 - titulo.get_width() // 2, self.H // 2 - 120 + offset),
        )
        subt = self._texto("CHALLENGE", self._fuente_grande, CIAN)
        self.pantalla.blit(
            subt, (self.W // 2 - subt.get_width() // 2, self.H // 2 - 60 + offset)
        )

        if int(t * 2) % 2 == 0:
            aviso = self._texto("PRESIONA ESPACIO PARA JUGAR", self._fuente_media, AMARILLO)
            self.pantalla.blit(
                aviso, (self.W // 2 - aviso.get_width() // 2, self.H // 2 + 40)
            )

        instr = self._texto(
            "30s por seña · abecedario y números LSC · F11 pantalla completa",
            self._fuente_chica, GRIS,
        )
        self.pantalla.blit(instr, (self.W // 2 - instr.get_width() // 2, self.H - 50))

    # ── pantalla de fin de juego ──
    def dibujar_gameover(self, puntaje, record):
        self.pantalla.fill(NEGRO)
        self._dibujar_scanlines()

        go = self._texto("GAME OVER", self._fuente_titulo, ROJO)
        self.pantalla.blit(go, (self.W // 2 - go.get_width() // 2, self.H // 2 - 110))

        pts = self._texto(f"PUNTAJE: {puntaje:03d}", self._fuente_grande, BLANCO)
        self.pantalla.blit(pts, (self.W // 2 - pts.get_width() // 2, self.H // 2 - 40))

        rec = self._texto(f"RECORD: {record:03d}", self._fuente_media, AMARILLO)
        self.pantalla.blit(rec, (self.W // 2 - rec.get_width() // 2, self.H // 2))

        aviso = self._texto("ESPACIO PARA REINTENTAR", self._fuente_media, CIAN)
        self.pantalla.blit(
            aviso, (self.W // 2 - aviso.get_width() // 2, self.H // 2 + 60)
        )

    # ── efectos ──
    def disparar_acierto(self):
        cx, cy = self.W // 2, self.H // 2
        self.particulas.emitir(cx, cy, color=random.choice([VERDE, CIAN, AMARILLO]))
        self._flash_alpha = 170  # arranca el destello verde de pantalla completa

    def dibujar_flash(self):
        """
        Tiñe toda la pantalla de verde por un instante cuando el jugador
        acierta, y se va apagando solo. Llamar una vez por frame mientras
        se está jugando (después de dibujar cámara + HUD).
        """
        if self._flash_alpha <= 0:
            return
        overlay = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        overlay.fill((*VERDE, self._flash_alpha))
        self.pantalla.blit(overlay, (0, 0))
        self._flash_alpha = max(0, self._flash_alpha - 14)

    def _dibujar_scanlines(self):
        """Líneas horizontales tenues cada 4px, look de tubo CRT retro."""
        overlay = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        for y in range(0, self.H, 4):
            pygame.draw.line(overlay, (0, 0, 0, 40), (0, y), (self.W, y))
        self.pantalla.blit(overlay, (0, 0))