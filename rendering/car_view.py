# rendering/car_view.py

import math
from agents.car_agent import ResponsibleCar, HurriedCar, DistractedCar

class CarView:
    """
    Draws vehicles with real-world dimensions on the map,
    oriented along the road direction.
    Colors by personality:
      - ResponsibleCar: dark blue
      - HurriedCar: red
      - DistractedCar: #18d9ff
    Slipping override: #7a92c1
    """
    def __init__(self, map_renderer, width_m: float = 4.2, length_m: float = 1.8):
        self.map_renderer = map_renderer
        self.width_m = width_m
        self.length_m = length_m

        # Personality colors
        self.color_responsible = "#064aff"   # dark blue
        self.color_hurried = "#ff0000"       # red
        self.color_distracted = "#18d9ff"    # light cyan

        # Slipping override
        self.color_slipping = "#7a92c1"

    def draw(self, draw, vehicle):
        # 1) Slipping override
        if getattr(vehicle, "slip_ticks_remaining", 0) > 0:
            color = self.color_slipping

        # 2) Personality-based color
        elif isinstance(vehicle, HurriedCar):
            color = self.color_hurried
        elif isinstance(vehicle, DistractedCar):
            color = self.color_distracted
        else:
            # ResponsibleCar and any other CarAgent subclass
            color = self.color_responsible

        # 3) Compute center in pixels
        x, y = self.map_renderer.geo_to_pixel(vehicle.lat, vehicle.lon)

        # 4) Vehicle dimensions in pixels
        w_px = self.width_m / self.map_renderer.m_per_px
        h_px = self.length_m / self.map_renderer.m_per_px

        # 5) Compute orientation angle
        u, v = vehicle.current_edge
        lat_u, lon_u = self.map_renderer.data.nodes[u][:2]
        lat_v, lon_v = self.map_renderer.data.nodes[v][:2]
        x_u, y_u = self.map_renderer.geo_to_pixel(lat_u, lon_u)
        x_v, y_v = self.map_renderer.geo_to_pixel(lat_v, lon_v)
        angle = math.atan2(y_v - y_u, x_v - x_u)

        # 6) Build rotated rectangle
        half_w, half_h = w_px / 2, h_px / 2
        corners = [(-half_w, -half_h), (half_w, -half_h),
                   (half_w, half_h), (-half_w, half_h)]
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        rotated = [
            (x + dx * cos_a - dy * sin_a,
             y + dx * sin_a + dy * cos_a)
            for dx, dy in corners
        ]

        # 7) Draw polygon
        draw.polygon(rotated, fill=color)
