import streamlit as st
import time

from osm_map      import OSMMap
from simulation   import init_cars, step_all
from renderer     import draw_vehicles  # if you use a renderer module

osm_file = "craiova_electroputere.osm"

@st.cache_resource
def load_map(f: str) -> OSMMap:
    """Load and cache the OSMMap instance."""
    return OSMMap(f)

osm_map  = load_map(osm_file)
bg_bytes = osm_map.get_background()

if "cars" not in st.session_state:
    # initialize 50 cars at 40 km/h
    st.session_state.cars = init_cars(osm_map, num=50, speed_kmh=100)

img_ph  = st.empty()
time_ph = st.empty()

dt = 0.1  # seconds per frame (~10 FPS)

while True:
    t0 = time.perf_counter()

    # advance all cars by dt seconds
    step_all(st.session_state.cars, dt)

    # render vehicles on background
    frame = draw_vehicles(bg_bytes, st.session_state.cars, osm_map)
    img_ph.image(frame)

    elapsed = (time.perf_counter() - t0) * 1000
    time_ph.markdown(f"**{elapsed:.1f} ms per iteration**")
