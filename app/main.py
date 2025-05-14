import streamlit as st
import time

from agents.simulation import init_cars, step_all
from mapping.osm_map   import OSMMap
from rendering.renderer import draw_vehicles

osm_file = "data/craiova_electroputere.osm"

@st.cache_resource
def load_map(path: str) -> OSMMap:
    return OSMMap(path)

osm_map  = load_map(osm_file)
bg_bytes = osm_map.get_background()

if "cars" not in st.session_state:
    st.session_state.cars = init_cars(osm_map, nb_car=1000, speed_kmh=50)

img_ph  = st.empty()
time_ph = st.empty()
dt = 0.1

while True:
    t0 = time.perf_counter()
    st.session_state.cars = step_all(st.session_state.cars, dt)

    frame = draw_vehicles(bg_bytes, st.session_state.cars, osm_map)
    img_ph.image(frame)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    time_ph.markdown(f"**{elapsed_ms:.1f} ms/itération**")
    time.sleep(max(0, dt - (time.perf_counter() - t0)))
