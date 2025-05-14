import streamlit as st
import time

import mapping.osm_map   as osm_map_module
from agents.simulation  import Simulation
from rendering.renderer import Renderer

osm_file = "data/craiova_electroputere.osm"

@st.cache_resource
def load_map(path: str) -> osm_map_module.OSMMap:
    return osm_map_module.OSMMap(path)

osm_map  = load_map(osm_file)
bg_bytes = osm_map.get_background()

# Initialize Simulation and Renderer instances once
if "simulation" not in st.session_state:
    st.session_state.simulation = Simulation(
        osm_map,
        nb_car=500,
        speed_kmh=50
    )
    st.session_state.cars = st.session_state.simulation.init_cars()

if "renderer" not in st.session_state:
    st.session_state.renderer = Renderer(
        osm_map,
        vehicle_half_width=5,
        vehicle_half_length=8,
        vehicle_color="blue"
    )

img_ph  = st.empty()
time_ph = st.empty()
dt      = 0.1

while True:
    t0 = time.perf_counter()

    # advance & filter cars
    st.session_state.cars = st.session_state.simulation.step_all(
        dt
    )

    frame = st.session_state.renderer.draw_vehicles(
        bg_bytes,
        st.session_state.cars
    )
    img_ph.image(frame)

    elapsed_ms = (time.perf_counter() - t0) * 1000
    time_ph.markdown(f"**{elapsed_ms:.1f} ms/itération**")
