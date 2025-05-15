class PedestrianView:
    def __init__(self, osm_map, color="#cf8704", radius=4):
        self.osm_map = osm_map
        self.color = color
        self.radius = radius

    def draw(self, draw, pedestrian):
        x, y = self.osm_map.geo_to_pixel(pedestrian.lat, pedestrian.lon)
        r = self.radius
        draw.ellipse([x-r, y-r, x+r, y+r], fill=self.color, outline=None)
