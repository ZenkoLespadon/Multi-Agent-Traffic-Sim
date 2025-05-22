# rendering/renderer.py

import io
from PIL import Image, ImageDraw
from rendering.pedestrian_view import PedestrianView
from rendering.car_view import CarView

class Renderer:
    """
    Renders simulation frames by overlaying pedestrian and vehicle views on the map background.
    """

    def __init__(self, map_renderer,
                 pedestrian_color: str = "#FFA500", pedestrian_radius: int = 4,
                 vehicle_color: str = "blue", vehicle_width_m: float = 4.2,
                 vehicle_length_m: float = 1.8):
        self.map_renderer = map_renderer
        self.pedestrian_view = PedestrianView(
            map_renderer, color=pedestrian_color, radius=pedestrian_radius
        )
        self.vehicle_view = CarView(
            map_renderer, color=vehicle_color,
            width_m=vehicle_width_m, length_m=vehicle_length_m
        )

    def draw(self, background_bytes: bytes, pedestrians: list, cars: list) -> bytes:
        """
        Draw all agents on the background and return new PNG bytes.
        """
        img = Image.open(io.BytesIO(background_bytes))
        draw = ImageDraw.Draw(img)

        for p in pedestrians:
            self.pedestrian_view.draw(draw, p)

        for c in cars:
            self.vehicle_view.draw(draw, c)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
