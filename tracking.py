"""Detección de la nariz con MediaPipe, calibración y suavizado."""
import urllib.request
from collections import deque

import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision

import config


def descargar_modelo_si_falta():
    """Descarga el modelo de detección de rostro si no está en assets/."""
    if not config.RUTA_MODELO.exists():
        config.RUTA_MODELO.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(config.URL_MODELO, config.RUTA_MODELO)


class RastreadorNariz:
    def __init__(self):
        opciones = vision.FaceDetectorOptions(
            base_options=mp_tasks.BaseOptions(model_asset_path=str(config.RUTA_MODELO)),
            running_mode=vision.RunningMode.IMAGE,
            min_detection_confidence=config.CONFIANZA_MIN_DETECCION,
        )
        self.detector = vision.FaceDetector.create_from_options(opciones)

        # ESTRUCTURA DE DATOS #3: deque con tamaño máximo.
        # Guarda solo las últimas posiciones de la nariz: al entrar una nueva,
        # la más vieja sale sola en O(1). Se promedian para que el contenedor no tiemble.
        self.ultimas_x = deque(maxlen=config.VENTANA_SUAVIZADO)

        # Muestras tomadas durante la calibración
        self.muestras_x = deque()
        self.muestras_ancho = deque()

        # Resultado de la calibración (valores por defecto hasta calibrar)
        self.centro_x = 0.5
        self.ancho_cara = config.ANCHO_CARA_POR_DEFECTO

    def detectar(self, frame_bgr):
        """Devuelve (x_nariz, ancho_cara) entre 0 y 1, o None si no hay rostro."""
        rgb = np.ascontiguousarray(frame_bgr[:, :, ::-1])
        imagen = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        resultado = self.detector.detect(imagen)
        if not resultado.detections:
            return None
        # Si hay varias caras, se usa la más grande (la más cercana)
        cara = max(resultado.detections, key=lambda d: d.bounding_box.width)
        x_nariz = cara.keypoints[config.PUNTO_NARIZ].x
        ancho = cara.bounding_box.width / frame_bgr.shape[1]
        return x_nariz, ancho

    def agregar_muestra(self, x_nariz, ancho):
        self.muestras_x.append(x_nariz)
        self.muestras_ancho.append(ancho)

    def terminar_calibracion(self):
        """Promedia las muestras: centro de la nariz y tamaño de la cara de esta persona."""
        if self.muestras_x:
            self.centro_x = sum(self.muestras_x) / len(self.muestras_x)
            self.ancho_cara = sum(self.muestras_ancho) / len(self.muestras_ancho)

    def posicion_contenedor(self, x_nariz):
        """Convierte la x de la nariz en la posición del contenedor (0 = izquierda, 1 = derecha)."""
        self.ultimas_x.append(x_nariz)
        x_suave = sum(self.ultimas_x) / len(self.ultimas_x)
        # Se mide en "anchos de cara": así funciona igual de cerca o de lejos
        desplazamiento = (x_suave - self.centro_x) / self.ancho_cara
        posicion = 0.5 + desplazamiento / (2 * config.RANGO_MOVIMIENTO)
        return min(max(posicion, 0.0), 1.0)

    def cerrar(self):
        self.detector.close()
