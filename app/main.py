# main.py

import streamlit as st
import time

from agents.car_agent import CarAgent
from agents.pedestrian_agent import PedestrianAgent
from agents.traffic_model import TrafficModel
from mapping.map_loader import MapLoader
from mapping.map_renderer import MapRenderer
from rendering.renderer import Renderer

OSM_FILE = "data/craiova_electroputere.osm"
DT = 0.1

@st.cache_resource
def load_map_loader(path: str) -> MapLoader:
    return MapLoader(path)

def main():
    map_loader   = load_map_loader(OSM_FILE)
    map_renderer = MapRenderer(map_loader)
    background   = map_renderer.get_background()

    if "model" not in st.session_state:
        st.session_state.model = TrafficModel(
            osm_file=OSM_FILE,
            num_peds=200,
            num_cars=200,
            min_car_gap=10,
            dt=DT,
            seed=42
        )

    if "renderer" not in st.session_state:
        st.session_state.renderer = Renderer(map_renderer)

    img_placeholder  = st.empty()
    time_placeholder = st.empty()

    while True:
        start = time.perf_counter()

        # Simulation step
        st.session_state.model.step()

        # Récupère tous les agents
        agents = st.session_state.model.agents

        # Ne conserve que ceux ayant une position valide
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

        # Dessin et affichage
        frame = st.session_state.renderer.draw(background, pedestrians, cars)
        img_placeholder.image(frame)

        elapsed_ms = (time.perf_counter() - start) * 1000
        time_placeholder.markdown(f"**{elapsed_ms:.1f} ms/iteration**")

if __name__ == "__main__":
    main()
