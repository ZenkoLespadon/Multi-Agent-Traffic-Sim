# renderer.py
import io
from PIL import Image, ImageDraw
from rendering.car_view import CarView

class Renderer:
    """Draws the full simulation frame: background + all vehicles."""
    def __init__(
        self,
        osm_map,
        vehicle_half_width:  int = 5,
        vehicle_half_length: int = 8,
        vehicle_color:       str = "blue"
    ):
        self.osm_map = osm_map
        self.car_view = CarView(
            osm_map,
            half_width  = vehicle_half_width,
            half_length = vehicle_half_length,
            color       = vehicle_color
        )

    def draw_vehicles(self, bg_bytes: bytes, cars: list) -> bytes:
        """Overlay all cars onto the background PNG and return new PNG bytes."""
        img  = Image.open(io.BytesIO(bg_bytes))
        draw = ImageDraw.Draw(img)

        for car in cars:
            self.car_view.draw(draw, car)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
