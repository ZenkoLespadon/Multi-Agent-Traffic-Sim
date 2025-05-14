# car_view.py
import math
from PIL import ImageDraw

class CarView:
    """Responsible for drawing a single Car on a PIL ImageDraw context."""
    def __init__(self, osm_map, half_width: int = 4, half_length: int = 6, color: str = "blue"):
        self.osm_map     = osm_map
        self.half_width  = half_width
        self.half_length = half_length
        self.color       = color

    def draw(self, draw: ImageDraw.Draw, car) -> None:
        """Draw the car as an oriented rectangle."""
        lat, lon = car.get_pos()
        x, y     = self.osm_map.geo_to_pixel(lat, lon)
        dx, dy   = car.get_heading_vector()
        x2, y2   = self.osm_map.geo_to_pixel(lat + dx, lon + dy)
        vx, vy   = x2 - x, y2 - y
        norm     = math.hypot(vx, vy) or 1.0
        ux, uy   = vx / norm, vy / norm
        px, py   = -uy, ux
        w, h     = self.half_width, self.half_length
        corners = [
            (x + ux*h + px*w, y + uy*h + py*w),
            (x + ux*h - px*w, y + uy*h - py*w),
            (x - ux*h - px*w, y - uy*h - py*w),
            (x - ux*h + px*w, y - uy*h + py*w),
        ]
        draw.polygon(corners, fill=self.color)
