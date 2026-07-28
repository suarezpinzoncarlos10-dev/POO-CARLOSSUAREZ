# Señas LSC Challenge

Versión modular del juego original, conservando su funcionamiento.

## Versión recomendada

Python 3.11 de 64 bits.

## Instalación en Windows

```powershell
py -3.11 -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Ejecución

```powershell
python main.py
```

## Estructura

- `main.py`: punto de entrada.
- `core/`: juego, tiempo y constantes.
- `detector/`: análisis, clasificación y detección de manos.
- `graphics/`: interfaz y partículas.
- `audio/`: generación de sonidos.
- `assets/`: recursos futuros.

## Controles

- `Espacio` o `Enter`: comenzar o volver a jugar.
- `Esc`: cerrar el juego.


## Rendimiento y pantalla

- El juego inicia en pantalla completa.
- `F11`: alterna entre pantalla completa y ventana.
- En modo ventana se puede cambiar el tamaño libremente.
- MediaPipe procesa internamente una imagen reducida para disminuir el uso de CPU.
- Se utiliza el modelo ligero de seguimiento de manos.
- La cámara solicita 640×480, 30 FPS y un búfer mínimo para reducir retraso.


## Rastreador estable estilo Magic Hands Spells

- Se mantiene una sola mano para no alterar el funcionamiento LSC.
- MediaPipe usa confianza 0.70 para detección y 0.50 para seguimiento.
- Los puntos y conexiones son pequeños y ligeros.
- La cámara continúa capturando a 640×480.
- El encuadre se muestra completo y centrado, con un margen para simular mayor distancia.
- El analizador y el clasificador de señas LSC no fueron modificados.

## Clasificación contextual y estable

- El clasificador recibe la seña objetivo de la ronda.
- Las rondas numéricas solo comparan números y las rondas alfabéticas solo letras.
- Las formas equivalentes, como 2/V, 3/W y 4/B, se resuelven usando el objetivo actual.
- Una respuesta se acepta con al menos 7 coincidencias dentro de los últimos 10 fotogramas.
- Un fotograma aislado incorrecto ya no reinicia la validación ni rompe la racha.
