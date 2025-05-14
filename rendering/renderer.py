import io
from PIL import Image, ImageDraw

from rendering.car_view import draw_car


def draw_vehicles(bg_bytes: bytes, cars: list, osm_map) -> bytes:
    """
    Draw oriented car rectangles on top of the background PNG.
    """
    img = Image.open(io.BytesIO(bg_bytes))
    draw = ImageDraw.Draw(img)

    # draw each car via the dedicated view function
    for car in cars:
        draw_car(
            draw,
            car,
            osm_map,
            half_width=5,    # half‐width of the rectangle
            half_length=8,   # half‐length of the rectangle
            color="blue"
        )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
