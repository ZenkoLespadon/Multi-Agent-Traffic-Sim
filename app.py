import streamlit as st
import time
from PIL import Image, ImageDraw
import io

from Car import Car
from OSMMap import OSMMap

# 1) Charger et mettre en cache la carte (pré-rendu du fond)
@st.cache_resource
def load_map(osm_file: str) -> OSMMap:
    return OSMMap(osm_file)

osm_map = load_map("craiova_electroputere.osm")
bg_bytes = osm_map.get_background()

# 2) Initialiser les voitures (une seule fois)
if "cars" not in st.session_state:
    st.session_state.cars = [
        Car(route, osm_map.nodes, speed=0.00002)
        for route in osm_map.routes[:5]
    ]

# 3) Placeholders pour l’image et le chrono
img_ph = st.empty()
time_ph = st.empty()

# 4) Boucle d’animation
while True:
    t0 = time.perf_counter()

    # 4a) Avancer chaque voiture
    for car in st.session_state.cars:
        car.step()
    positions = [car.get_pos() for car in st.session_state.cars]

    # 4b) Dessiner les voitures sur le fond
    frame = Image.open(io.BytesIO(bg_bytes))
    draw = ImageDraw.Draw(frame)
    for lat, lon in positions:
        x, y = osm_map.geo_to_pixel(lat, lon)
        r = 4
        draw.ellipse((x - r, y - r, x + r, y + r), fill="blue")

    # 4c) Afficher l’image
    img_ph.image(frame)

    # 4d) Mesurer et afficher le temps
    t1 = time.perf_counter()
    elapsed_ms = (t1 - t0) * 1000
    time_ph.markdown(f"**Temps par itération : {elapsed_ms:.1f} ms**")

    # 4e) Attendre pour ~10 FPS
    time.sleep(0.1)
