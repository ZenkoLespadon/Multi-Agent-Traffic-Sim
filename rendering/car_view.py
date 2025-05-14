import math
from PIL import ImageDraw

def draw_car(draw: ImageDraw.Draw,
             car,
             osm_map,
             half_width: int = 4,
             half_length: int = 6,
             color: str = "blue"):
    """
    Dessine la voiture ‘car’ orientée selon son vecteur de heading,
    sur le contexte PIL+ImageDraw ‘draw’, en utilisant osm_map.geo_to_pixel.
    """
    lat, lon = car.get_pos()
    x, y = osm_map.geo_to_pixel(lat, lon)

    # direction
    dx, dy = car.get_heading_vector()
    x2, y2 = osm_map.geo_to_pixel(lat + dx, lon + dy)
    vx, vy = x2 - x, y2 - y
    norm = math.hypot(vx, vy) or 1.0
    ux, uy = vx / norm, vy / norm

    # perpendiculaire
    px, py = -uy, ux

    # coins du rectangle
    w, h = half_width, half_length
    corners = [
        (x + ux*h + px*w, y + uy*h + py*w),
        (x + ux*h - px*w, y + uy*h - py*w),
        (x - ux*h - px*w, y - uy*h - py*w),
        (x - ux*h + px*w, y - uy*h + py*w),
    ]
    draw.polygon(corners, fill=color)
