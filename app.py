"""Interfaz en Streamlit: cámara, pantalla de fin y botones."""
import time
import uuid

import av
import cv2
import streamlit as st
from streamlit_webrtc import VideoProcessorBase, WebRtcMode, webrtc_streamer

import config
from juego import Juego
from metricas import crear_zip, guardar_sesion
from tracking import RastreadorNariz, descargar_modelo_si_falta

st.set_page_config(page_title="Atrapa a los superhéroes", layout="wide")


class ProcesadorJuego(VideoProcessorBase):
    """Recibe cada fotograma de la cámara, lo procesa y lo devuelve dibujado.
    streamlit-webrtc lo ejecuta en un hilo aparte."""

    def __init__(self):
        self.id_sesion = uuid.uuid4().hex
        self.rastreador = RastreadorNariz()
        self.juego = Juego()
        self.tiempo_anterior = time.time()

    def recv(self, frame):
        img = frame.to_ndarray(format="bgr24")
        img = cv2.flip(img, 1)  # efecto espejo
        img = cv2.resize(img, (config.ANCHO, config.ALTO))

        ahora = time.time()
        dt = ahora - self.tiempo_anterior
        self.tiempo_anterior = ahora

        dato = None
        if self.juego.estado != "terminado":
            dato = self.rastreador.detectar(img)  # (x_nariz, ancho_cara) o None

        if self.juego.estado == "calibrando":
            if dato:
                self.rastreador.agregar_muestra(*dato)
            if self.juego.segundos_restantes(ahora) <= 0:
                self.rastreador.terminar_calibracion()
                self.juego.empezar(ahora)

        elif self.juego.estado == "jugando":
            if dato:  # sin rostro, el contenedor se queda quieto
                self.juego.mover_contenedor(self.rastreador.posicion_contenedor(dato[0]))
            self.juego.actualizar(dt, ahora)

        self.juego.dibujar(img, ahora, cara_detectada=dato is not None)
        return av.VideoFrame.from_ndarray(img, format="bgr24")


@st.cache_resource
def preparar_modelo():
    descargar_modelo_si_falta()
    return True


# ---------- Página ----------

st.title("Atrapa a los superhéroes")

# Pantalla de cierre (después de "Finalizar")
if st.session_state.get("finalizado"):
    m = st.session_state.get("metricas", {})
    st.success(f"Gracias por jugar. Puntaje final: {m.get('puntaje_final', 0)}")
    st.caption("Para jugar otra vez, recarga la página.")
    st.stop()  # no se dibuja la cámara, así se apaga

with st.spinner("Preparando el detector de rostro..."):
    preparar_modelo()

st.write("Presiona **START**, permite el acceso a la cámara y mira al frente durante la calibración.")

_, centro, _ = st.columns([1, 3, 1])  # columnas a los lados = bordes alrededor de la cámara
with centro:
    ctx = webrtc_streamer(
        key="juego",
        mode=WebRtcMode.SENDRECV,
        video_processor_factory=ProcesadorJuego,
        rtc_configuration={"iceServers": config.SERVIDORES_ICE},
        media_stream_constraints={"video": {"width": config.ANCHO, "height": config.ALTO}, "audio": False},
        video_html_attrs={"style": {"width": "100%"}, "autoPlay": True, "controls": False, "muted": True},
        async_processing=True,
    )

    # Espera a que el juego termine (el juego corre en otro hilo)
    procesador = None
    while ctx.state.playing:
        procesador = ctx.video_processor
        if procesador and procesador.juego.estado == "terminado":
            break
        time.sleep(0.5)

    if procesador and procesador.juego.estado == "terminado":
        metricas = procesador.juego.metricas()
        st.session_state.metricas = metricas

        # Guardar una sola vez por partida (los botones recargan la página)
        if st.session_state.get("sesion_guardada") != procesador.id_sesion:
            guardar_sesion(metricas)
            st.session_state.sesion_guardada = procesador.id_sesion

        st.subheader(f"Puntaje final: {metricas['puntaje_final']}")
        col1, col2 = st.columns(2)
        col1.download_button("Descargar puntaje", data=crear_zip(metricas),
                             file_name="puntaje_superheroes.zip", mime="application/zip")
        if col2.button("Finalizar"):
            st.session_state.finalizado = True
            st.rerun()
