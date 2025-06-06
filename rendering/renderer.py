import io
import streamlit as st
from PIL import Image, ImageDraw
from rendering.pedestrian_view import PedestrianView
from rendering.car_view import CarView

class Renderer:
    """
    Renders simulation frames by overlaying pedestrian, vehicle, and traffic-signal views on the map background.
    Now shows, pour chaque feu, la couleur du feu piéton (red/green) à côté du feu voiture.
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
        # Taille du losange pour le feu voiture
        self.signal_size = signal_size
        # Rayon du cercle du feu piéton (1/3 de la taille du losange)
        self.ped_signal_radius = signal_size / 3

    def draw(self, background_bytes: bytes, pedestrians: list, cars: list, signals: dict = None) -> bytes:
        """
        Draw all agents, vehicle signals (diamonds) et pedestrian signals (cercles) on the background.
        If `signals` is None, on récupère dans st.session_state.model.signals.
        """
        if signals is None:
            model = getattr(st.session_state, "model", None)
            signals = model.signals if model is not None else {}

        img = Image.open(io.BytesIO(background_bytes))
        draw = ImageDraw.Draw(img)

        # 1) Draw pedestrians
        for p in pedestrians:
            self.pedestrian_view.draw(draw, p)

        # 2) Draw vehicles
        for c in cars:
            self.vehicle_view.draw(draw, c)

        # 3) Draw traffic signals (voiture) as diamonds, puis pedestrian signals comme petits cercles
        if signals:
            half = self.signal_size / 2
            for node_id, sig in signals.items():
                # Récupérer les coordonnées géographiques
                lat, lon = self.map_renderer.data.nodes[node_id][:2]
                px, py = self.map_renderer.geo_to_pixel(lat, lon)

                # --- Dessin du feu voiture (diamond plein) ---
                color_car = 'green' if sig["state"] == "green" else 'red'
                diamond_corners = [
                    (px,         py - half),
                    (px + half,  py      ),
                    (px,         py + half),
                    (px - half,  py      )
                ]
                draw.polygon(diamond_corners, fill=color_car)

                # --- Dessin du feu piéton (small circle) ---
                color_ped = 'green' if sig.get("pedestrian_state", "green") == "green" else 'red'
                r = self.ped_signal_radius
                # On centre le petit cercle exactement au même px, py
                draw.ellipse(
                    (px - r, py - r, px + r, py + r),
                    fill=color_ped
                )

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
