import streamlit as st
import time

from osm_map import OSMMap
from simulation   import init_cars, step_all
from renderer     import draw_vehicles

osm_file = "craiova_electroputere.osm"

@st.cache_resource
def load_map(f):
    return OSMMap(f)

osm_map  = load_map(osm_file)
bg_bytes = osm_map.get_background()

if "cars" not in st.session_state:
    st.session_state.cars = init_cars(osm_map, num=50)

img_ph  = st.empty()
time_ph = st.empty()

while True:
    t0 = time.perf_counter()

    step_all(st.session_state.cars)
    frame = draw_vehicles(bg_bytes, st.session_state.cars, osm_map)
    img_ph.image(frame)

    dt = (time.perf_counter() - t0) * 1000
    time_ph.markdown(f"**{dt:.1f} ms/itération**")

    time.sleep(0.05)
