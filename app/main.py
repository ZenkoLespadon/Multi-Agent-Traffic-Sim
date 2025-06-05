# app/main.py

import streamlit as st
import time
import base64

from agents.car_agent import CarAgent
from agents.pedestrian_agent import PedestrianAgent
from model.traffic_model import TrafficModel
from mapping.map_loader import MapLoader
from mapping.map_renderer import MapRenderer
from rendering.renderer import Renderer

OSM_FILE = "data/craiova_electroputere.osm"
DT = 0.1  # seconds per frame

@st.cache_resource
def load_map_loader(path: str) -> MapLoader:
    return MapLoader(path)

def init_sim(map_renderer):
    st.session_state.model = TrafficModel(
        osm_file=OSM_FILE,
        num_peds=20,
        num_cars=50,
        min_car_gap=20,
        dt=DT,
        scenario="icy_road",
    )
    st.session_state.renderer = Renderer(map_renderer)

def draw_image(frame_bytes: bytes, placeholder):
    b64 = base64.b64encode(frame_bytes).decode()
    img_html = (
        f'<img src="data:image/png;base64,{b64}" '
        'style="max-height:80vh; width:auto; display:block; margin:0 auto;" />'
    )
    placeholder.markdown(img_html, unsafe_allow_html=True)

def main():
    st.set_page_config(layout="wide")
    st.title("Traffic Simulation")

    # Load map once
    map_loader = load_map_loader(OSM_FILE)
    map_renderer = MapRenderer(map_loader)
    background = map_renderer.get_background()

    # Initialize model & renderer on first load
    if "model" not in st.session_state:
        init_sim(map_renderer)
        st.session_state.running = True

    # Control buttons
    stop_col, restart_col = st.columns(2)
    if stop_col.button("Stop"):
        st.session_state.running = False
    if restart_col.button("Restart"):
        init_sim(map_renderer)
        st.session_state.running = True

    # Placeholders for image and timing
    img_placeholder  = st.empty()
    time_placeholder = st.empty()

    # Sidebar metrics placeholders
    st.sidebar.header("Trip Statistics")
    trips_metric    = st.sidebar.empty()
    avg_time_metric = st.sidebar.empty()

    def draw_frame():
        start = time.perf_counter()
        st.session_state.model.step()

        agents = st.session_state.model.agents
        pedestrians = [
            a for a in agents
            if isinstance(a, PedestrianAgent)
               and getattr(a, "alive", False)
               and hasattr(a, "lat")
        ]
        cars = [
            a for a in agents
            if isinstance(a, CarAgent)
               and getattr(a, "alive", False)
               and hasattr(a, "lat")
        ]

        frame = st.session_state.renderer.draw(background, pedestrians, cars)
        draw_image(frame, img_placeholder)

        elapsed_ms = (time.perf_counter() - start) * 1000
        time_placeholder.markdown(f"**{elapsed_ms:.1f} ms/frame**")

        # real‐time trip stats
        trips_metric.metric("Completed Trips", st.session_state.model.completed_trips)
        avg_time_metric.metric(
            "Avg Trip Time (s)",
            f"{st.session_state.model.average_trip_time:.1f}"
        )

    # First frame on load
    draw_frame()

    # Continue until stopped
    while st.session_state.running:
        draw_frame()

    # Final display when stopped
    st.sidebar.subheader("Final Statistics")
    st.sidebar.metric("Completed Trips", st.session_state.model.completed_trips)
    st.sidebar.metric(
        "Avg Trip Time (s)",
        f"{st.session_state.model.average_trip_time:.1f}"
    )

if __name__ == "__main__":
    main()
