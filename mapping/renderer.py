import io
import math
from PIL import Image, ImageDraw

def draw_vehicles(bg_bytes: bytes, cars: list, osm_map) -> bytes:
    """
    Dessine les voitures (rectangles orientés) sur le fond PNG.
    """
    img = Image.open(io.BytesIO(bg_bytes))
    draw = ImageDraw.Draw(img)

    w, h = 5, 8  # demi‐largeur et demi‐hauteur en pixels

    for car in cars:
        lat, lon = car.get_pos()
        x, y = osm_map.geo_to_pixel(lat, lon)

        # vecteur de direction
        dlat, dlon = car.get_heading_vector()
        x2, y2 = osm_map.geo_to_pixel(lat + dlat, lon + dlon)
        vx, vy = x2 - x, y2 - y
        norm = math.hypot(vx, vy) or 1.0
        ux, uy = vx/norm, vy/norm

        # vecteur perpendiculaire
        px, py = -uy, ux

        # coins du rectangle
        corners = [
            ( x + ux*h + px*w,  y + uy*h + py*w),
            ( x + ux*h - px*w,  y + uy*h - py*w),
            ( x - ux*h - px*w,  y - uy*h - py*w),
            ( x - ux*h + px*w,  y - uy*h + py*w),
        ]
        draw.polygon(corners, fill="blue")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
