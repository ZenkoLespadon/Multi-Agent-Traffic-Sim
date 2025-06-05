# rendering/renderer.py

import io
import streamlit as st
from PIL import Image, ImageDraw
from rendering.pedestrian_view import PedestrianView
from rendering.car_view import CarView

class Renderer:
    """
    Renders simulation frames by overlaying pedestrian, vehicle, and traffic-signal views on the map background.
    """

    def __init__(self, map_renderer,
                 pedestrian_color: str = "#FFA500", pedestrian_radius: int = 4,
                 vehicle_width_m: float = 4.2, vehicle_length_m: float = 1.8,
                 signal_size: int = 15):
        self.map_renderer = map_renderer
        self.pedestrian_view = PedestrianView(
            map_renderer, color=pedestrian_color, radius=pedestrian_radius
        )
        self.vehicle_view = CarView(
            map_renderer,
            width_m=vehicle_width_m, length_m=vehicle_length_m
        )
        # Increase default size for diamonds
        self.signal_size = signal_size

    def draw(self, background_bytes: bytes, pedestrians: list, cars: list, signals: dict = None) -> bytes:
        """
        Draw all agents and traffic signals on the background and return new PNG bytes.
        If `signals` is not provided, attempt to retrieve from Streamlit session_state model.
        """
        # If no signals passed, try to get from st.session_state.model.signals
        if signals is None:
            model = getattr(st.session_state, "model", None)
            if model is not None:
                signals = model.signals
            else:
                signals = {}

        img = Image.open(io.BytesIO(background_bytes))
        draw = ImageDraw.Draw(img)

        # Draw pedestrians
        for p in pedestrians:
            self.pedestrian_view.draw(draw, p)

        # Draw vehicles
        for c in cars:
            self.vehicle_view.draw(draw, c)

        # Draw traffic signals as larger solid-color diamonds
        if signals:
            half = self.signal_size / 2
            for node_id, sig in signals.items():
                lat, lon = self.map_renderer.data.nodes[node_id][:2]
                px, py = self.map_renderer.geo_to_pixel(lat, lon)
                color = 'green' if sig["state"] == "green" else 'red'

                # Diamond corners: top, right, bottom, left
                corners = [
                    (px,         py - half),
                    (px + half,  py      ),
                    (px,         py + half),
                    (px - half,  py      )
                ]
                # Fill only, no outline for uniform solid color
                draw.polygon(corners, fill=color)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
