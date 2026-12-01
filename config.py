"""Constantes del juego. Todos los umbrales están aquí para cambiarlos sin tocar la lógica."""
from pathlib import Path

# --- Rutas ---
CARPETA_BASE = Path(__file__).parent
CARPETA_ASSETS = CARPETA_BASE / "assets"
CARPETA_DATOS = CARPETA_BASE / "datos"
ARCHIVO_JSON = CARPETA_DATOS / "sesiones.json"
ARCHIVO_CSV = CARPETA_DATOS / "sesiones.csv"

# --- Pantalla (cada fotograma se ajusta a este tamaño) ---
ANCHO = 640
ALTO = 480

# --- Vida ---
VIDA_INICIAL = 100
DANO_POR_HEROE_PERDIDO = 30

# --- Calibración ---
SEGUNDOS_CALIBRACION = 3

# --- Héroes ---
# ESTRUCTURA DE DATOS #2: diccionario (catálogo nombre -> datos).
# Al atrapar un héroe se busca su valor directo por la clave, sin recorrer nada.
# "color" (BGR) solo se usa mientras no exista la imagen en assets/.
HEROES = {
    "spiderman": {"nombre": "Spiderman", "puntos": 10, "imagen": "spiderman.png", "color": (40, 40, 220)},
    "batman":    {"nombre": "Batman",    "puntos": 15, "imagen": "batman.png",    "color": (70, 70, 70)},
    "wolverine": {"nombre": "Wolverine", "puntos": 20, "imagen": "wolverine.png", "color": (0, 190, 255)},
    "hulk":      {"nombre": "Hulk",      "puntos": 25, "imagen": "hulk.png",      "color": (60, 160, 60)},
    "superman":  {"nombre": "Superman",  "puntos": 30, "imagen": "superman.png",  "color": (200, 90, 30)},
}
IMAGEN_CONTENEDOR = "contenedor.png"
TAM_HEROE = 70  # lado del héroe en píxeles

# --- Niveles ---
PUNTOS_POR_NIVEL = 200
NIVEL_MAXIMO = 6
# Velocidad de caída (píxeles por segundo) según el nivel. El 6 es el difícil.
VELOCIDAD_CAIDA = {1: 70, 2: 95, 3: 125, 4: 160, 5: 200, 6: 280}

# --- Aparición y movimiento lateral ---
MAX_HEROES_EN_PANTALLA = {1: 3, 2: 4, 3: 5, 4: 5, 5: 6, 6: 6}# Valores por nivel: niveles 1 y 2 iguales, desde el 3 van subiendo
SEGUNDOS_ENTRE_HEROES = {1: 1.5, 2: 1.5, 3: 1.3, 4: 0.8, 5: 0.3, 6: 0.3}
VEL_LATERAL = {  # (mínima, máxima) en px/s
    1: (40, 100), 2: (40, 100), 3: (60, 140), 4: (110, 200), 5: (150, 220), 6: (200, 200)
}
PROB_ATRAVESAR = {1: 0.3, 2: 0.3, 3: 0.4, 4: 0.5, 5: 0.6, 6: 0.7}

# --- Contenedor ---
ANCHO_CONTENEDOR = 130
ALTO_CONTENEDOR = 45
MARGEN_INFERIOR = 10    # distancia del contenedor al borde de abajo

# --- Tracking de la nariz ---
CONFIANZA_MIN_DETECCION = 0.5
VENTANA_SUAVIZADO = 5          # cuántas posiciones promedia el deque
RANGO_MOVIMIENTO = 0.6         # anchos de cara que se mueve la nariz para ir del centro al borde
ANCHO_CARA_POR_DEFECTO = 0.25  # se usa si la calibración no vio la cara
PUNTO_NARIZ = 2                # índice de la punta de la nariz en el detector de MediaPipe

# --- Modelo de MediaPipe (se descarga solo la primera vez) ---
URL_MODELO = ("https://storage.googleapis.com/mediapipe-models/face_detector/"
              "blaze_face_short_range/float16/1/blaze_face_short_range.tflite")
RUTA_MODELO = CARPETA_ASSETS / "blaze_face_short_range.tflite"

# --- Conexión de la cámara (WebRTC) ---
SERVIDORES_ICE = [{"urls": ["stun:stun.l.google.com:19302"]}]
# Si la cámara no arranca en una red bloqueada, agrega un servidor TURN:
# SERVIDORES_ICE.append({"urls": ["turn:SERVIDOR:3478"], "username": "USUARIO", "credential": "CLAVE"})
