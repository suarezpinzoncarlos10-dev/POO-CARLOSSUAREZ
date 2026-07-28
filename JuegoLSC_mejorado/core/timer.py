import pygame

class GestorTiempo:
    """
    Cronómetro por ronda: cada seña dispone de `duracion_ms` (30 s
    por defecto) para acertar. Ya no acumula tiempo extra por racha:
    cada acierto simplemente REINICIA el contador a esos mismos 30 s,
    así el jugador nunca tiene más ni menos que esa ventana fija.
    """

    def __init__(self, duracion_ms=30_000):
        self.duracion = duracion_ms
        self.reiniciar()

    def reiniciar(self):
        """Vuelve a dar el tiempo completo de la ronda (30 s)."""
        self.limite = pygame.time.get_ticks() + self.duracion
        self.activo = True

    def segundos(self):
        r = self.limite - pygame.time.get_ticks()
        if r <= 0:
            self.activo = False
            return 0
        return r // 1000

    def porcentaje(self):
        r = max(0, self.limite - pygame.time.get_ticks())
        return r / self.duracion