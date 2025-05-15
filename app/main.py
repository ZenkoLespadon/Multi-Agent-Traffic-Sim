# main.py
import streamlit as st
import time

from mapping.map_loader   import MapLoader
from mapping.map_renderer import MapRenderer
from agents.simulation    import Simulation
from rendering.renderer   import Renderer

osm_file = "data/craiova_electroputere.osm"

@st.cache_resource
def load_loader(path: str) -> MapLoader:
    return MapLoader(path)

# Load and render the map
map_data     = load_loader(osm_file)
map_renderer = MapRenderer(map_data)
bg_bytes     = map_renderer.get_background()

# Initialize simulation and renderer in Streamlit session state
if "simulation" not in st.session_state:
    st.session_state.simulation = Simulation(
        map_data,
        nb_car=500,
        nb_pedestrian=100,  # Add pedestrians
        speed_kmh=50
    )
    st.session_state.cars = st.session_state.simulation.init_cars()
    st.session_state.pedestrians = st.session_state.simulation.init_pedestrians()

if "renderer" not in st.session_state:
    st.session_state.renderer = Renderer(
        map_renderer,
        vehicle_half_width=5,
        vehicle_half_length=8,
        vehicle_color="blue",
        pedestrian_color="green"
    )

img_ph  = st.empty()
time_ph = st.empty()
dt      = 0.1

while True:
    t0 = time.perf_counter()

    # Advance the simulation
    st.session_state.cars, st.session_state.pedestrians = st.session_state.simulation.step_all(dt)

    # Draw and display
    frame = st.session_state.renderer.draw_vehicles_and_pedestrians(
        bg_bytes,
        st.session_state.cars,
        st.session_state.pedestrians
    )
    img_ph.image(frame)

    elapsed_ms = (time.perf_counter() - t0) * 1000
    time_ph.markdown(f"**{elapsed_ms:.1f} ms/iteration**")