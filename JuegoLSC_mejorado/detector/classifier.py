from detector.analyzer import AnalizadorMano
from detector.movement import HistorialMovimiento
from core.constants import *

class ClasificadorLSC:
    """
    Clasifica el abecedario y los números 0-10 de la LSC según las
    dos imágenes de referencia: el cartel del abecedario LSC ("dado
    diseño para todos") y la tabla de números.

    CAMBIO PRINCIPAL respecto a la versión anterior: ya NO se exige
    movimiento para ninguna seña. Las letras que en la vida real se
    hacen con un gesto (G, H, J, Ñ, S, Z) se reconocen aquí a partir
    de una POSICIÓN FIJA equivalente (dedo horizontal, mano girada,
    etc.), tal como se ve en la foto, en vez de requerir un trazo o
    una sacudida en el aire. `HistorialMovimiento` ya no es necesario
    para clasificar, pero se deja como parámetro opcional por si en
    el futuro se quiere volver a usar movimiento.

    El número 10 ahora es simplemente "pulgar hacia arriba, resto
    cerrado" (como pediste), y no comparte forma con la letra A.

    Limitaciones conocidas (inherentes a clasificar solo con
    geometría de landmarks, no con la seña real):
    - B y 4 comparten la misma forma exacta (4 dedos juntos y
      extendidos, pulgar sobre la palma).
    - W y 3 también comparten forma (índice+medio+anular extendidos).
    - V y 2, U/juntos también se solapan con letras/números vecinos.
    - O y 0 comparten la misma forma (círculo con el pulgar).
    - C y E son parecidas; se diferencian por la posición del pulgar
      (alejado en C, cruzando el frente de los dedos en E), pero es
      una distinción sutil.
    - Ñ y Z se aproximan con la mano "girada" en vez del movimiento
      real (sacudida / trazo en zigzag); es una convención práctica
      del juego, no la seña real.
    - S se aproxima como un puño con el pulgar cruzado por delante
      (no como el trazo real de una S en el aire).
    """

    SEÑAS_SOPORTADAS = (
        list("ABCDEFGHIJKLMNÑOPQRSTUVWXYZ") +
        [str(n) for n in range(0, 11)]
    )

    HINTS = {
        "A": "Puño cerrado, pulgar contra el lateral del índice",
        "B": "4 dedos juntos y extendidos, pulgar sobre la palma",
        "C": "Dedos curvados imitando la forma de una C, pulgar alejado",
        "D": "Índice extendido, resto toca la punta del pulgar",
        "E": "Dedos curvados hacia la palma, pulgar cruza el frente",
        "F": "Pulgar e índice unidos en círculo, resto extendido",
        "G": "Puño con índice horizontal, pulgar paralelo al índice",
        "H": "Índice y medio extendidos y horizontales, juntos",
        "I": "Puño cerrado, solo el meñique extendido (hacia arriba)",
        "J": "Como la I, pero el meñique apunta hacia un lado",
        "K": "Índice y medio en V horizontal, pulgar entre ambos",
        "L": "Índice y pulgar en ángulo recto, resto cerrado",
        "M": "Índice+medio+anular doblados cubriendo el pulgar",
        "N": "Índice+medio doblados cubriendo el pulgar",
        "Ñ": "Como la N, con la mano girada/inclinada",
        "O": "Las 4 puntas tocan el pulgar formando un círculo",
        "P": "Índice apunta hacia abajo, medio cruzado encima",
        "Q": "Índice apunta hacia abajo, pulgar paralelo al índice",
        "R": "Índice y medio extendidos y cruzados",
        "S": "Puño cerrado, pulgar cruzado por delante de los dedos",
        "T": "Índice y pulgar se tocan, resto doblado en la palma",
        "U": "Índice y medio juntos, extendidos hacia arriba",
        "V": "Índice y medio extendidos y separados",
        "W": "Índice, medio y anular extendidos y separados",
        "X": "Puño cerrado, índice en gancho, pulgar escondido",
        "Y": "Índice+medio+anular doblados, pulgar y meñique extendidos",
        "Z": "Índice y medio juntos y extendidos, mano girada/inclinada",
        "0": "Las 4 puntas tocan el pulgar formando un círculo (como la O)",
        "1": "Solo el índice extendido",
        "2": "Índice y medio extendidos y separados",
        "3": "Índice, medio y anular extendidos y separados",
        "4": "4 dedos extendidos juntos, pulgar sobre la palma",
        "5": "Los 5 dedos extendidos y separados",
        "6": "Como el 1, pero con el índice doblado hacia adelante",
        "7": "Como el 2, con ambos dedos doblados hacia adelante",
        "8": "Como el 3, con los tres dedos doblados hacia adelante",
        "9": "Como el 4, con los cuatro dedos doblados hacia adelante",
        "10": "Puño cerrado, solo el pulgar extendido hacia arriba",
    }

    def clasificar(
        self,
        m: AnalizadorMano,
        historial: "HistorialMovimiento | None" = None,
        objetivo: str | None = None,
        categoria: str | None = None,
    ) -> tuple[str | None, float]:
        """
        Devuelve (seña, confianza) o (None, 0).

        `historial` ya no es necesario (ninguna seña depende de
        movimiento), pero se acepta para no romper la firma ni el
        resto del pipeline (hands.py sigue pudiendo pasarlo).

        Cuando se proporciona ``objetivo``, el clasificador valida primero
        esa seña concreta. Esto evita que formas equivalentes como 2/V,
        3/W, 4/B u O/0 compitan únicamente por una confianza prefijada.

        ``categoria`` puede ser ``"numeros"`` o ``"letras"`` para impedir
        que una ronda numérica devuelva letras y viceversa.
        """
        candidatos = []

        i_e, i_f, i_c = m.indice_ext, m.indice_flex, m.indice_cerr
        me_e, me_f, me_c = m.medio_ext, m.medio_flex, m.medio_cerr
        a_e, a_f, a_c = m.anular_ext, m.anular_flex, m.anular_cerr
        mn_e, mn_f, mn_c = m.menique_ext, m.menique_flex, m.menique_cerr
        p_ext = m.pulgar_ext

        # ── NÚMEROS 1-5 (dedos rectos o cerrados, sin flexión parcial) ──
        if i_e and me_c and a_c and mn_c:
            candidatos.append(("1", 0.85))

        if i_e and me_e and a_c and mn_c:
            sep = m.dist_norm(INDEX_TIP, MIDDLE_TIP)
            if sep > 0.35:
                candidatos.append(("V", 0.82))
                candidatos.append(("2", 0.78))
            else:
                candidatos.append(("U", 0.80))
                candidatos.append(("2", 0.74))

        if i_e and me_e and a_e and mn_c:
            candidatos.append(("W", 0.80))
            candidatos.append(("3", 0.78))

        if i_e and me_e and a_e and mn_e and m.pulgar_doblado_palma:
            candidatos.append(("B", 0.80))
            candidatos.append(("4", 0.82))

        if i_e and me_e and a_e and mn_e and p_ext:
            candidatos.append(("5", 0.88))

        # ── NÚMEROS 6-9 (misma cantidad de dedos que 1-4, pero
        #    doblados hacia adelante en vez de rectos o cerrados) ──
        if i_f and me_c and a_c and mn_c:
            candidatos.append(("6", 0.76))

        if i_f and me_f and a_c and mn_c:
            candidatos.append(("7", 0.76))

        if i_f and me_f and a_f and mn_c:
            candidatos.append(("8", 0.76))

        if i_f and me_f and a_f and mn_f:
            candidatos.append(("9", 0.76))

        # ── 10 (pulgar arriba, resto cerrado — ya NO comparte forma con A) ──
        if i_c and me_c and a_c and mn_c and p_ext:
            candidatos.append(("10", 0.87))

        # ── A (puño cerrado, pulgar contra el lateral del índice) ──
        if (i_c and me_c and a_c and mn_c and
                m.pulgar_toca_lateral_indice and not m.pulgar_doblado_palma):
            candidatos.append(("A", 0.80))

        # ── C / E (dedos curvados; se diferencian por el pulgar) ──
        if i_f and me_f and a_f and mn_f:
            if not m.pulgar_doblado_palma and not m.pulgar_toca_punta(INDEX_TIP, umbral=0.5):
                candidatos.append(("C", 0.70))
            if m.pulgar_doblado_palma or m.dist_norm(THUMB_TIP, MIDDLE_PIP) < 0.5:
                candidatos.append(("E", 0.66))

        # ── D (índice extendido; resto toca la punta del pulgar) ──
        if i_e and not me_e and not a_e:
            if m.pulgar_toca_punta(MIDDLE_TIP) or m.pulgar_toca_punta(RING_TIP):
                candidatos.append(("D", 0.80))

        # ── F (pulgar+índice en círculo; resto extendido) ──
        if not i_e and me_e and a_e and mn_e and m.pulgar_toca_punta(INDEX_TIP):
            candidatos.append(("F", 0.83))

        # ── G / Q (puño, índice horizontal o hacia abajo, pulgar
        #    paralelo al índice — posición fija, sin desplazar la mano) ──
        if i_e and me_c and a_c and mn_c and m.pulgar_paralelo_indice():
            if m.dedo_horizontal(INDEX_TIP, INDEX_MCP):
                candidatos.append(("G", 0.80))
            elif m.dedo_apunta_abajo(INDEX_TIP, INDEX_MCP):
                candidatos.append(("Q", 0.75))

        # ── H / K (índice+medio horizontales; K además con el
        #    pulgar metido entre ambos) ──
        if i_e and me_e and not a_e and not mn_e and m.dedo_horizontal(INDEX_TIP, INDEX_MCP):
            if m.pulgar_entre(INDEX_PIP, MIDDLE_PIP):
                candidatos.append(("K", 0.83))
            else:
                candidatos.append(("H", 0.80))

        # ── I / J (solo meñique extendido; J con el meñique de lado) ──
        if mn_e and not i_e and not me_e and not a_e:
            if m.dedo_horizontal(PINKY_TIP, PINKY_MCP):
                candidatos.append(("J", 0.78))
            else:
                candidatos.append(("I", 0.85))

        # ── L (índice+pulgar en ángulo recto, resto cerrado) ──
        if (i_e and not me_e and not a_e and not mn_e and p_ext and
                not m.dedo_horizontal(INDEX_TIP, INDEX_MCP)):
            candidatos.append(("L", 0.82))

        # ── M / N / Ñ (pulgar escondido bajo 3 o 2 dedos doblados;
        #    Ñ es la N con la mano girada) ──
        pulgar_bajo_3 = (m.dist_norm(THUMB_TIP, RING_PIP) < 0.6 and
                          not i_e and not me_e and not a_e)
        pulgar_bajo_2 = (m.dist_norm(THUMB_TIP, MIDDLE_PIP) < 0.6 and
                          not pulgar_bajo_3 and not i_e and not me_e)
        if pulgar_bajo_3:
            candidatos.append(("M", 0.78))
        elif pulgar_bajo_2:
            candidatos.append(("N", 0.76))
            if m.mano_girada():
                candidatos.append(("Ñ", 0.80))

        # ── O / 0 (las 4 puntas tocan el pulgar en círculo) ──
        d_o = sum(m.dist_norm(t, THUMB_TIP) for t in
                  (INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP)) / 4
        if d_o < 0.5 and not i_e and not me_e and not a_e and not mn_e:
            candidatos.append(("O", 0.80))
            candidatos.append(("0", 0.78))

        # ── P (índice apunta hacia abajo; medio cruzado encima) ──
        if (m.dedo_apunta_abajo(INDEX_TIP, INDEX_MCP) and
                (m.dist_norm(MIDDLE_TIP, INDEX_PIP) < 0.45 or
                 m.dist_norm(MIDDLE_TIP, INDEX_MCP) < 0.45)):
            candidatos.append(("P", 0.72))

        # ── R (índice+medio extendidos y cruzados) ──
        if i_e and me_e and not a_e and not mn_e:
            if m.dist_norm(INDEX_TIP, MIDDLE_TIP) < 0.22:
                candidatos.append(("R", 0.78))

        # ── S (puño cerrado, pulgar cruzado por delante de los dedos) ──
        if (i_c and me_c and a_c and mn_c and
                m.dist_norm(THUMB_TIP, INDEX_PIP) < 0.5 and
                m.pulgar_toca_lateral_indice and
                m.pulgar_toca_punta(INDEX_TIP)):
            candidatos.append(("S", 0.65))

        # ── T (índice+pulgar juntos; resto doblado en la palma) ──
        if not i_e and me_c and a_c and mn_c and m.pulgar_toca_punta(INDEX_TIP):
            candidatos.append(("T", 0.78))

        # ── X (índice en gancho, pulgar escondido, resto cerrado) ──
        if (i_f and me_c and a_c and mn_c and
                not p_ext and not m.pulgar_toca_lateral_indice):
            candidatos.append(("X", 0.68))

        # ── Y (índice+medio+anular doblados; pulgar+meñique extendidos) ──
        if not i_e and not me_e and not a_e and mn_e and p_ext:
            candidatos.append(("Y", 0.85))

        # ── Z (índice+medio juntos y extendidos, mano girada/inclinada) ──
        if i_e and me_e and not a_e and not mn_e:
            if m.dist_norm(INDEX_TIP, MIDDLE_TIP) < 0.3 and m.mano_girada():
                candidatos.append(("Z", 0.65))

        if categoria == "numeros":
            candidatos = [c for c in candidatos if c[0].isdigit()]
        elif categoria == "letras":
            candidatos = [c for c in candidatos if not c[0].isdigit()]

        if not candidatos:
            return None, 0.0

        # El objetivo actual tiene prioridad cuando su geometría coincide.
        # Así se resuelven las señas visualmente equivalentes según la ronda.
        if objetivo is not None:
            coincidencias = [c for c in candidatos if c[0] == objetivo]
            if coincidencias:
                return max(coincidencias, key=lambda x: x[1])

        candidatos.sort(key=lambda x: x[1], reverse=True)
        return candidatos[0]