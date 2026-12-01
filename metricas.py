"""Métricas de cada sesión en DataFrame y JSON. Solo números: nunca video ni fotos."""
import io
import json
import zipfile

import pandas as pd

import config


def leer_sesiones():
    """Lista de todas las sesiones guardadas en el JSON."""
    if config.ARCHIVO_JSON.exists():
        return json.loads(config.ARCHIVO_JSON.read_text(encoding="utf-8"))
    return []


def guardar_sesion(metricas):
    """Agrega la sesión al historial (JSON) y guarda todas las sesiones en un DataFrame (CSV)."""
    sesiones = leer_sesiones()
    sesiones.append(metricas)
    config.CARPETA_DATOS.mkdir(exist_ok=True)
    config.ARCHIVO_JSON.write_text(json.dumps(sesiones, indent=2), encoding="utf-8")

    df = pd.DataFrame(sesiones)
    df.index = range(1, len(df) + 1)  # sesiones numeradas desde 1
    df.index.name = "sesion"
    df.to_csv(config.ARCHIVO_CSV)
    return df


def crear_zip(metricas):
    """ZIP para el botón de descarga: la sesión actual en CSV (DataFrame) y en JSON."""
    df = pd.DataFrame([metricas])
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("metricas.csv", df.to_csv(index=False))
        z.writestr("metricas.json", json.dumps(metricas, indent=2))
    return buffer.getvalue()
