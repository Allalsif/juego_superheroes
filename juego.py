"""Lógica del juego: héroes, contenedor, puntos, vida, niveles y dibujo en pantalla."""
import math
import random

import cv2
import numpy as np

import config

# Nota: cv2.putText no dibuja tildes ni ñ, por eso los textos en pantalla van sin ellas.
FUENTE = cv2.FONT_HERSHEY_SIMPLEX
BLANCO = (255, 255, 255)


# ---------- Utilidades de dibujo ----------

def cargar_png(nombre, ancho, alto):
    """Carga una imagen de assets/ con transparencia. Devuelve None si no existe."""
    ruta = config.CARPETA_ASSETS / nombre
    if not ruta.exists():
        return None
    img = cv2.imread(str(ruta), cv2.IMREAD_UNCHANGED)
    if img is None:
        return None
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGRA)
    elif img.shape[2] == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)

    # Recorta el espacio transparente de alrededor
    ys, xs = np.where(img[:, :, 3] > 10)
    if len(xs):
        img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

    # Ajusta la imagen dentro de (ancho x alto) SIN deformarla y la centra
    escala = min(ancho / img.shape[1], alto / img.shape[0])
    nuevo_w, nuevo_h = max(1, round(img.shape[1] * escala)), max(1, round(img.shape[0] * escala))
    img = cv2.resize(img, (nuevo_w, nuevo_h), interpolation=cv2.INTER_AREA)
    lienzo = np.zeros((alto, ancho, 4), np.uint8)  # transparente
    x0, y0 = (ancho - nuevo_w) // 2, (alto - nuevo_h) // 2
    lienzo[y0:y0 + nuevo_h, x0:x0 + nuevo_w] = img
    return lienzo


def pegar_png(fondo, img, x, y):
    """Pega una imagen con transparencia; recorta la parte que se sale de la pantalla."""
    h, w = img.shape[:2]
    x, y = int(x), int(y)
    x1, y1 = max(x, 0), max(y, 0)
    x2, y2 = min(x + w, fondo.shape[1]), min(y + h, fondo.shape[0])
    if x1 >= x2 or y1 >= y2:
        return
    recorte = img[y1 - y:y2 - y, x1 - x:x2 - x]
    alfa = recorte[:, :, 3:4] / 255.0
    zona = fondo[y1:y2, x1:x2]
    fondo[y1:y2, x1:x2] = (alfa * recorte[:, :, :3] + (1 - alfa) * zona).astype(np.uint8)


def texto(frame, msg, x, y, escala=0.7, color=BLANCO, grosor=2, centrado=False):
    """Texto con borde negro para que se lea sobre la cámara."""
    if centrado:
        ancho = cv2.getTextSize(msg, FUENTE, escala, grosor)[0][0]
        x = int(x - ancho / 2)
    cv2.putText(frame, msg, (x, y), FUENTE, escala, (0, 0, 0), grosor + 3, cv2.LINE_AA)
    cv2.putText(frame, msg, (x, y), FUENTE, escala, color, grosor, cv2.LINE_AA)


def oscurecer(frame, opacidad=0.55):
    """Capa oscura sobre toda la imagen (para calibración y fin del juego)."""
    frame[:] = (frame * (1 - opacidad)).astype(np.uint8)


# ---------- Juego ----------

class Juego:
    def __init__(self):
        self.estado = "calibrando"  # calibrando -> jugando -> terminado
        self.inicio_calibracion = None
        self.vida = config.VIDA_INICIAL
        self.puntaje = 0
        self.nivel = 1
        self.atrapados = 0

        # ESTRUCTURA DE DATOS #1: lista con los héroes que están cayendo.
        # Cambia de tamaño todo el tiempo (append al aparecer, remove al atraparlo o perderlo)
        # y en cada fotograma se recorre completa para moverlos y revisar choques.
        self.heroes = []
        self.ultimo_heroe = 0.0

        self.contenedor_x = (config.ANCHO - config.ANCHO_CONTENEDOR) / 2
        self.contenedor_y = config.ALTO - config.MARGEN_INFERIOR - config.ALTO_CONTENEDOR

        # Imágenes (None si aún no están en assets/: se dibuja una figura temporal)
        t = config.TAM_HEROE
        self.imagenes = {clave: cargar_png(datos["imagen"], t, t) for clave, datos in config.HEROES.items()}
        self.img_contenedor = cargar_png(config.IMAGEN_CONTENEDOR, config.ANCHO_CONTENEDOR, config.ALTO_CONTENEDOR)

    # --- Calibración ---

    def segundos_restantes(self, ahora):
        if self.inicio_calibracion is None:
            self.inicio_calibracion = ahora
        return config.SEGUNDOS_CALIBRACION - (ahora - self.inicio_calibracion)

    def empezar(self, ahora):
        self.estado = "jugando"
        self.ultimo_heroe = ahora

    # --- Movimiento ---

    def mover_contenedor(self, posicion):
        """posicion va de 0 (izquierda) a 1 (derecha). Solo cambia x, nunca y."""
        self.contenedor_x = posicion * (config.ANCHO - config.ANCHO_CONTENEDOR)

    def crear_heroe(self):
        clave = random.choice(list(config.HEROES))
        vel_min, vel_max = config.VEL_LATERAL[self.nivel]
        vx = random.uniform(vel_min, vel_max) * random.choice([-1, 1])
        modo = "atraviesa" if random.random() < config.PROB_ATRAVESAR[self.nivel] else "rebota"
        self.heroes.append({
            "clave": clave,
            "x": random.uniform(0, config.ANCHO - config.TAM_HEROE),
            "y": -config.TAM_HEROE,  # empieza justo arriba de la pantalla
            "vx": vx,
            "modo": modo,
        })

    def actualizar(self, dt, ahora):
        if self.estado != "jugando":
            return
        # Límite de dt: si la conexión se atrasa, el héroe no "salta" por encima del contenedor
        dt = min(dt, 0.1)
        t = config.TAM_HEROE

        # Aparece un héroe nuevo cada cierto tiempo, sin pasar del máximo
        if (len(self.heroes) < config.MAX_HEROES_EN_PANTALLA[self.nivel]
                and ahora - self.ultimo_heroe >= config.SEGUNDOS_ENTRE_HEROES[self.nivel]):
            self.crear_heroe()
            self.ultimo_heroe = ahora

        vy = config.VELOCIDAD_CAIDA[self.nivel]

        for heroe in self.heroes[:]:  # copia, porque se borran elementos dentro del ciclo
            heroe["y"] += vy * dt
            heroe["x"] += heroe["vx"] * dt

            # Bordes laterales
            if heroe["modo"] == "rebota":
                if heroe["x"] <= 0:
                    heroe["x"], heroe["vx"] = 0, abs(heroe["vx"])
                elif heroe["x"] >= config.ANCHO - t:
                    heroe["x"], heroe["vx"] = config.ANCHO - t, -abs(heroe["vx"])
            else:  # atraviesa: sale por un lado y entra por el otro
                if heroe["x"] > config.ANCHO:
                    heroe["x"] = -t
                elif heroe["x"] < -t:
                    heroe["x"] = config.ANCHO

            # ¿Lo atrapó el contenedor? (los dos rectángulos se tocan)
            toca_vertical = (heroe["y"] + t >= self.contenedor_y
                             and heroe["y"] <= self.contenedor_y + config.ALTO_CONTENEDOR)
            toca_horizontal = (heroe["x"] + t >= self.contenedor_x
                               and heroe["x"] <= self.contenedor_x + config.ANCHO_CONTENEDOR)
            if toca_vertical and toca_horizontal:
                self.puntaje += config.HEROES[heroe["clave"]]["puntos"]  # búsqueda directa en el diccionario
                self.atrapados += 1
                self.nivel = min(1 + self.puntaje // config.PUNTOS_POR_NIVEL, config.NIVEL_MAXIMO)
                self.heroes.remove(heroe)

            # ¿Llegó al fondo sin ser atrapado?
            elif heroe["y"] > config.ALTO:
                self.vida = max(self.vida - config.DANO_POR_HEROE_PERDIDO, 0)
                self.heroes.remove(heroe)
                if self.vida == 0:
                    self.estado = "terminado"
                    self.heroes.clear()
                    return

    # --- Métricas (solo números) ---

    def metricas(self):
        return {"puntaje_final": self.puntaje, "nivel": self.nivel, "heroes_atrapados": self.atrapados}

    # --- Dibujo ---

    def dibujar(self, frame, ahora, cara_detectada):
        if self.estado == "calibrando":
            oscurecer(frame)
            restante = max(1, math.ceil(self.segundos_restantes(ahora)))
            cx = config.ANCHO // 2
            texto(frame, "Calibrando...", cx, 150, 1.2, centrado=True)
            texto(frame, "Mira al frente", cx, 200, 0.9, centrado=True)
            texto(frame, str(restante), cx, 320, 3.5, (0, 220, 255), 6, centrado=True)
            return

        for heroe in self.heroes:
            self._dibujar_heroe(frame, heroe)
        self._dibujar_contenedor(frame)
        self._dibujar_hud(frame)

        if self.estado == "jugando" and not cara_detectada:
            texto(frame, "No se detecta tu rostro", config.ANCHO // 2, 95,
                  0.8, (60, 60, 255), centrado=True)

        if self.estado == "terminado":
            oscurecer(frame)
            cx = config.ANCHO // 2
            texto(frame, "Fin del juego", cx, 200, 1.5, (60, 60, 255), 3, centrado=True)
            texto(frame, f"Puntaje final: {self.puntaje}", cx, 260, 1.0, centrado=True)
            texto(frame, "Usa los botones de abajo", cx, 310, 0.7, centrado=True)

    def _dibujar_heroe(self, frame, heroe):
        x, y, t = int(heroe["x"]), int(heroe["y"]), config.TAM_HEROE
        img = self.imagenes[heroe["clave"]]
        if img is not None:
            pegar_png(frame, img, x, y)
        else:  # figura temporal
            datos = config.HEROES[heroe["clave"]]
            cv2.rectangle(frame, (x, y), (x + t, y + t), datos["color"], -1)
            cv2.rectangle(frame, (x, y), (x + t, y + t), BLANCO, 2)
            texto(frame, datos["nombre"], x + t // 2, y + t // 2 + 5, 0.4, grosor=1, centrado=True)

    def _dibujar_contenedor(self, frame):
        x, y = int(self.contenedor_x), int(self.contenedor_y)
        if self.img_contenedor is not None:
            pegar_png(frame, self.img_contenedor, x, y)
        else:  # figura temporal
            cv2.rectangle(frame, (x, y), (x + config.ANCHO_CONTENEDOR, y + config.ALTO_CONTENEDOR),
                          (50, 50, 50), -1)
            cv2.rectangle(frame, (x, y), (x + config.ANCHO_CONTENEDOR, y + config.ALTO_CONTENEDOR), BLANCO, 2)

    def _dibujar_hud(self, frame):
        # Barra de vida
        x1, y1, x2, y2 = 15, 12, config.ANCHO - 15, 32
        cv2.rectangle(frame, (x1, y1), (x2, y2), (40, 40, 40), -1)
        proporcion = self.vida / config.VIDA_INICIAL
        if proporcion > 0.6:
            color = (60, 190, 60)    # verde
        elif proporcion > 0.3:
            color = (0, 200, 255)    # amarillo
        else:
            color = (50, 50, 230)    # rojo
        cv2.rectangle(frame, (x1, y1), (x1 + int((x2 - x1) * proporcion), y2), color, -1)
        cv2.rectangle(frame, (x1, y1), (x2, y2), BLANCO, 1)

        texto(frame, f"Vida {self.vida}/{config.VIDA_INICIAL}", 15, 58, 0.6)
        texto(frame, f"Nivel {self.nivel}", config.ANCHO // 2, 58, 0.6, centrado=True)
        msg = f"Puntos {self.puntaje}"
        ancho = cv2.getTextSize(msg, FUENTE, 0.6, 2)[0][0]
        texto(frame, msg, config.ANCHO - 15 - ancho, 58, 0.6)