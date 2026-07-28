import numpy as np
import pygame

class GeneradorSonido:

    def __init__(self):
        self._rate = 44100
        self.acierto  = self._arpegio([523, 659, 784, 1047], 0.10, 0.45)
        self.tick     = self._tono(880, 0.04, 0.12)
        self.gameover = self._arpegio([400, 320, 250, 180], 0.18, 0.80, descendente=True)
        self.inicio   = self._arpegio([392, 494, 587, 784], 0.12, 0.55)
        self.casi     = self._tono(660, 0.06, 0.08)   # cuando racha aumenta

    def _buffer(self, n):
        return np.zeros(n, dtype=np.float64)

    def _tono(self, freq, dur, vol):
        n = int(self._rate * dur)
        t = np.linspace(0, dur, n)
        onda = np.sin(2 * np.pi * freq * t) * vol
        fade = np.linspace(1, 0, n) ** 2
        datos = (onda * fade * 32767).astype(np.int16)
        return pygame.sndarray.make_sound(np.column_stack([datos, datos]))

    def _arpegio(self, freqs, dur_nota, dur_total, descendente=False):
        n = int(self._rate * dur_total)
        buf = self._buffer(n)
        paso = dur_nota * 0.88
        for idx, f in enumerate(freqs):
            ini = int(idx * paso * self._rate)
            nn  = int(self._rate * dur_nota)
            fin = min(ini + nn, n)
            t   = np.linspace(0, dur_nota, fin - ini)
            onda = np.sin(2 * np.pi * f * t) * 0.36
            if descendente:
                onda += 0.15 * np.sign(np.sin(2 * np.pi * f * t))
            fade = np.linspace(1, 0, fin - ini) ** 1.5
            buf[ini:fin] += onda * fade
        datos = (np.clip(buf, -1, 1) * 32767).astype(np.int16)
        return pygame.sndarray.make_sound(np.column_stack([datos, datos]))
