import math
import random

import pygame
import pygame.gfxdraw

from core.constants import C_ACENTO

class Particula:
    __slots__ = ['x','y','vx','vy','vida','vida_max','radio','color']

    def __init__(self, x, y, color):
        ang   = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2.5, 8)
        self.x = x; self.y = y
        self.vx = math.cos(ang) * speed
        self.vy = math.sin(ang) * speed
        self.vida = self.vida_max = random.randint(22, 48)
        self.radio = random.randint(3, 7)
        self.color = color

class SistemaParticulas:

    def __init__(self):
        self._particulas = []
        self._surf = None

    def preparar(self, ancho, alto):
        self._surf = pygame.Surface((ancho, alto), pygame.SRCALPHA)

    def explotar(self, x, y, color=C_ACENTO, n=30):
        for _ in range(n):
            self._particulas.append(Particula(x, y, color))

    def actualizar(self, pantalla):
        if self._surf is None:
            return
        self._surf.fill((0, 0, 0, 0))
        vivas = []
        for p in self._particulas:
            p.x  += p.vx
            p.y  += p.vy
            p.vy += 0.28
            p.vida -= 1
            if p.vida > 0:
                alfa  = int(255 * p.vida / p.vida_max)
                radio = max(1, int(p.radio * p.vida / p.vida_max))
                try:
                    pygame.gfxdraw.filled_circle(
                        self._surf, int(p.x), int(p.y), radio,
                        (*p.color, alfa))
                except Exception:
                    pass
                vivas.append(p)
        self._particulas = vivas
        pantalla.blit(self._surf, (0, 0))
