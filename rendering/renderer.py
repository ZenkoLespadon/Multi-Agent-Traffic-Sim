# rendering/renderer.py
import io
from PIL import Image, ImageDraw  # Import Image and ImageDraw
from rendering.car_view import CarView
from rendering.pedestrian_view import PedestrianView

class Renderer:
    """Draws the full simulation frame: background + all vehicles and pedestrians."""
    def __init__(
        self,
        osm_map,
        vehicle_half_width: int = 5,
        vehicle_half_length: int = 8,
        vehicle_color: str = "blue",
        pedestrian_color: str = "#FFA500"
    ):
        self.osm_map = osm_map
        self.car_view = CarView(
            osm_map,
            half_width=vehicle_half_width,
            half_length=vehicle_half_length,
            color=vehicle_color
        )
        self.pedestrian_view = PedestrianView(
            osm_map,
        )

    def draw_vehicles_and_pedestrians(self, bg_bytes: bytes, cars: list, pedestrians: list) -> bytes:
        """Overlay all cars and pedestrians onto the background PNG and return new PNG bytes."""
        img = Image.open(io.BytesIO(bg_bytes))  # Use Image from PIL
        draw = ImageDraw.Draw(img)

        for car in cars:
            self.car_view.draw(draw, car)

        for pedestrian in pedestrians:
            self.pedestrian_view.draw(draw, pedestrian)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()