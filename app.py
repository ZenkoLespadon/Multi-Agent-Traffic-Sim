# app.py

import streamlit as st
import time
import io
import random
from PIL import Image, ImageDraw

from Car import Car
from OSMMap import OSMMap

# 1) Charger et mettre en cache la carte (PNG du fond)
@st.cache_resource
def load_map(osm_file: str) -> OSMMap:
    return OSMMap(osm_file)

osm_map = load_map("craiova_electroputere.osm")
bg_bytes = osm_map.get_background()

# 2) Filtrer les routes valides (>=2 nœuds)
valid_routes = [
    route for route in osm_map.routes
    if sum(1 for n in route if n in osm_map.nodes) >= 2
]
n_routes = len(valid_routes)

# 3) Créer 500 voitures (une seule fois)
NUM_CARS = 10000
if "cars" not in st.session_state:
    cars = []
    for i in range(NUM_CARS):
        route = valid_routes[i % n_routes]
        # vitesse légèrement aléatoire
        speed = 0.00002 * random.uniform(0.5, 1.5)
        car = Car(route, osm_map.nodes, speed=speed)
        # position de départ aléatoire sur la route
        car.position = random.random() * car.total
        cars.append(car)
    st.session_state.cars = cars

# 4) Placeholders pour l’image et le chrono
img_ph  = st.empty()
time_ph = st.empty()

# 5) Boucle d’animation
while True:
    t0 = time.perf_counter()

    # 5a) Avancer chaque voiture
    for car in st.session_state.cars:
        car.step()
    positions = [car.get_pos() for car in st.session_state.cars]

    # 5b) Dessiner les voitures sur le fond
    frame = Image.open(io.BytesIO(bg_bytes))
    draw  = ImageDraw.Draw(frame)
    r = 3  # rayon en pixels
    for lat, lon in positions:
        x, y = osm_map.geo_to_pixel(lat, lon)
        draw.ellipse((x-r, y-r, x+r, y+r), fill="blue")

    # 5c) Afficher l’image
    img_ph.image(frame)

    # 5d) Mesurer et afficher le temps
    t1 = time.perf_counter()
    elapsed_ms = (t1 - t0) * 1000
    time_ph.markdown(f"**Temps par itération : {elapsed_ms:.1f} ms**")

    # 5e) Pause pour ~10 FPS
    time.sleep(0.1)
