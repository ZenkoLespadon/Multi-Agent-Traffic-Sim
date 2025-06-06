# rendering/car_view.py

import math

class CarView:
    """
    Draws vehicles with real-world dimensions on the map,
    oriented along the road direction. Vehicles slipping on ice are colored #7a92c1,
    vehicles aware of ice are light blue, unaware vehicles are dark blue.
    """
    def __init__(self, map_renderer, width_m: float = 4.2, length_m: float = 1.8):
        """
        :param map_renderer: instance of MapRenderer (provides geo_to_pixel, m_per_px, and data)
        :param width_m: vehicle width in meters
        :param length_m: vehicle length in meters
        """
        self.map_renderer = map_renderer
        self.width_m = width_m
        self.length_m = length_m

        # Define colors
        self.color_slipping = "#7a92c1"   # color when slipping
        self.color_aware = "#068bff"      # light blue for ice-aware
        self.color_unaware = "#064aff"    # dark blue for ice-unaware

    def draw(self, draw, vehicle):
        # If the vehicle is currently slipping, override color
        if getattr(vehicle, "slip_ticks_remaining", 0) > 0:
            color = self.color_slipping
        else:
            # Choose color based on ice awareness
            color = self.color_aware if getattr(vehicle, "aware_of_ice", False) else self.color_unaware

        # Center position of the vehicle in pixels
        x, y = self.map_renderer.geo_to_pixel(vehicle.lat, vehicle.lon)

        # Compute vehicle dimensions in pixels
        w_px = self.width_m / self.map_renderer.m_per_px
        h_px = self.length_m / self.map_renderer.m_per_px

        # Determine road orientation from the vehicle's current edge
        u, v = vehicle.current_edge
        lat_u, lon_u = self.map_renderer.data.nodes[u][:2]
        lat_v, lon_v = self.map_renderer.data.nodes[v][:2]
        x_u, y_u = self.map_renderer.geo_to_pixel(lat_u, lon_u)
        x_v, y_v = self.map_renderer.geo_to_pixel(lat_v, lon_v)
        angle = math.atan2(y_v - y_u, x_v - x_u)

        # Define rectangle corners relative to center
        half_w, half_h = w_px / 2, h_px / 2
        corners = [(-half_w, -half_h), (half_w, -half_h),
                   (half_w, half_h), (-half_w, half_h)]

        # Rotate and translate corners
        rotated = []
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        for dx, dy in corners:
            rx = dx * cos_a - dy * sin_a
            ry = dx * sin_a + dy * cos_a
            rotated.append((x + rx, y + ry))

        # Draw the oriented vehicle with selected color
        draw.polygon(rotated, fill=color)
