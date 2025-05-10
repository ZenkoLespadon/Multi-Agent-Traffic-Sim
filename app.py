import streamlit as st
import time
import io
import random
import math
from PIL import Image, ImageDraw

from Car import Car
from OSMMap import OSMMap

osm_file = "craiova_electroputere.osm"

# 1) Chargement et cache de la carte OSM
@st.cache_resource
def load_map(osm_file: str) -> OSMMap:
    return OSMMap(osm_file)

osm_map = load_map(osm_file)

# 2) Génération et cache du fond PIL (routes, trottoirs, passages, feux)
@st.cache_resource
def build_background(_osm_map: OSMMap) -> bytes:
    osm_map = _osm_map  # éviter hashing
    W, H = osm_map._width, osm_map._height
    img = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Routes
    for nds in osm_map.routes:
        pts = [
            osm_map.geo_to_pixel(*osm_map.nodes[n][:2])
            for n in nds if n in osm_map.nodes
        ]
        if len(pts) >= 2:
            draw.line(pts, fill="black", width=2)

    # Trottoirs
    for nds in osm_map.sidewalks:
        pts = [
            osm_map.geo_to_pixel(*osm_map.nodes[n][:2])
            for n in nds if n in osm_map.nodes
        ]
        if len(pts) >= 2:
            draw.line(pts, fill="purple", width=2)

    # Passages piétons (lignes)
    for coords in osm_map.crosswalks:
        if isinstance(coords, list) and len(coords) >= 2:
            pts = [osm_map.geo_to_pixel(lat, lon) for lat, lon in coords]
            draw.line(pts, fill="deepskyblue", width=3)
    for coords in osm_map.signalized_crosswalks:
        if isinstance(coords, list) and len(coords) >= 2:
            pts = [osm_map.geo_to_pixel(lat, lon) for lat, lon in coords]
            draw.line(pts, fill="limegreen", width=3)

    # Passages piétons (points) 50% plus gros
    base_r = 3
    r_cross = int(round(base_r * 1.5))
    for item in osm_map.crosswalks:
        if not isinstance(item, list):
            x, y = osm_map.geo_to_pixel(*item)
            draw.ellipse((x-r_cross, y-r_cross, x+r_cross, y+r_cross),
                         fill="deepskyblue")
    for item in osm_map.signalized_crosswalks:
        if not isinstance(item, list):
            x, y = osm_map.geo_to_pixel(*item)
            draw.ellipse((x-r_cross, y-r_cross, x+r_cross, y+r_cross),
                         fill="limegreen")

    # Feux de circulation (points rouges +100%)
    r_signal = int(round(base_r * 2.0))
    for lat, lon in osm_map.traffic_signals:
        x, y = osm_map.geo_to_pixel(lat, lon)
        draw.ellipse((x-r_signal, y-r_signal, x+r_signal, y+r_signal),
                     fill="red")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

bg_bytes = build_background(osm_map)

# 3) Filtrer les routes valides
valid_routes = [
    route for route in osm_map.routes
    if sum(1 for n in route if n in osm_map.nodes) >= 2
]
n_routes = len(valid_routes)

# 4) Initialisation des voitures
NUM_CARS = 1

if "cars" not in st.session_state:
    cars = []
    for i in range(NUM_CARS):
        route = valid_routes[i % n_routes]
        speed = 0.00002 * random.uniform(0.5, 1.5)
        car = Car(route, osm_map.nodes, speed=speed)
        car.position = random.random() * car.total
        cars.append(car)
    st.session_state.cars = cars

# 5) Placeholders
img_ph  = st.empty()
time_ph = st.empty()

# 6) Boucle d'animation
while True:
    t0 = time.perf_counter()

    # (a) Avancer
    for car in st.session_state.cars:
        car.step()
    cars = st.session_state.cars

    # (b) Dessin
    frame = Image.open(io.BytesIO(bg_bytes))
    draw  = ImageDraw.Draw(frame)
    # demi-largeur et demi-hauteur en px
    w, h = 4, 6
    for car in cars:
        lat, lon = car.get_pos()
        x, y = osm_map.geo_to_pixel(lat, lon)
        # vecteur direction
        dlat, dlon = car.get_heading_vector()
        x2, y2 = osm_map.geo_to_pixel(lat + dlat, lon + dlon)
        vx, vy = x2 - x, y2 - y
        norm = math.hypot(vx, vy) or 1.0
        ux, uy = vx / norm, vy / norm
        # perpendiculaire
        px, py = -uy, ux
        # coins du rectangle
        corners = [
            (x + ux*h + px*w, y + uy*h + py*w),
            (x + ux*h - px*w, y + uy*h - py*w),
            (x - ux*h - px*w, y - uy*h - py*w),
            (x - ux*h + px*w, y - uy*h + py*w),
        ]
        draw.polygon(corners, fill="blue")

    # (c) Afficher
    img_ph.image(frame)

    # (d) Chrono
    t1 = time.perf_counter()
    time_ph.markdown(f"**Temps par itération : {(t1 - t0)*1000:.1f} ms**")

    # (e) ~10 FPS
    time.sleep(0.05)
