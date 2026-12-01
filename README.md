# Atrapa a los superhéroes

Juego en Python con MediaPipe (detección de rostro). El contenedor de abajo se mueve a la izquierda y a la derecha siguiendo la nariz.

## Estructura

```
juego_superheroes/
├── app.py            Pantallas de Streamlit, cámara y botones
├── config.py         Todas las constantes (umbrales, vida, daño, niveles, velocidades, puntos)
├── tracking.py       MediaPipe: detectar la nariz, calibración y suavizado con deque
├── juego.py          Lógica: héroes (lista), choques, puntos, vida, niveles y dibujo
├── metricas.py       DataFrame, JSON y ZIP de descarga
├── assets/           Imágenes de los héroes y del contenedor (ver LEEME.txt)
├── requirements.txt  Librerías de Python
└── packages.txt      Librería del sistema que necesita Streamlit Cloud
```

## Estructuras de datos

| Estructura | Dónde | Para qué |
|---|---|---|
| Lista | `juego.py` → `self.heroes` | Héroes en pantalla: cambia de tamaño y se recorre completa en cada fotograma |
| Diccionario | `config.py` → `HEROES` | Catálogo de héroes: el valor se busca directo por nombre al atrapar uno |
| deque | `tracking.py` → `self.ultimas_x` | Últimas 5 posiciones de la nariz para suavizar; la más vieja sale sola en O(1) |

## Ejecutar en tu PC (VS Code)

Usa Python 3.11 (MediaPipe aún no tiene soporte para todas las versiones nuevas).

```bash
python -m venv venv
venv\Scripts\activate          # Windows  (en Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

La primera vez necesita internet para descargar el modelo de MediaPipe a `assets/`.

## Subir a Streamlit Cloud

1. Sube la carpeta a un repositorio de GitHub.
2. En Streamlit Cloud: **Create app** → elige el repositorio → archivo principal `app.py`.
3. En **Advanced settings** elige **Python 3.11**.
4. Si la cámara se queda cargando en alguna red, agrega un servidor TURN en `SERVIDORES_ICE` (`config.py`).

## Métricas

Al terminar cada partida se guardan solo números (`puntaje_final`, `nivel`, `heroes_atrapados`):

- `datos/sesiones.json` y `datos/sesiones.csv` (DataFrame) con el historial de sesiones.
- El botón **Descargar puntaje** baja un ZIP con `metricas.csv` y `metricas.json` de la partida.

En Streamlit Cloud la carpeta `datos/` se borra cuando la app se reinicia; por eso existe el botón de descarga.
