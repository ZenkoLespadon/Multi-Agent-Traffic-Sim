import xml.etree.ElementTree as ET
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import io
import math

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the distance in meters between two GPS points
    using the haversine formula.
    """
    R = 6371000  # Earth radius in meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

class OSMMap:
    """
    Load an OSM file, build a static background (PNG) with Matplotlib,
    and compute a meter↔pixel scale.
    """
    def __init__(self, osm_file: str):
        self.osm_file = osm_file
        self.route_types = {
            'motorway','trunk','primary','secondary','tertiary',
            'unclassified','residential','service','living_street',
            'primary_link','secondary_link','tertiary_link'
        }
        self.nodes = {}                        # id → (lat, lon, tags)
        self.routes = []                       # lists of node_ids
        self.sidewalks = []
        self.crosswalks = []                   # can contain both [(lat,lon),…] and single (lat,lon)
        self.signalized_crosswalks = []        # same
        self.traffic_signals = []

        self._parse_osm(osm_file)
        self._build_background()
        self._compute_scale()

    def _parse_osm(self, osm_file: str):
        # Parse XML, extract nodes and ways
        tree = ET.parse(osm_file)
        root = tree.getroot()
        for node in root.findall('node'):
            self._extract_node(node)
        for way in root.findall('way'):
            self._extract_way(way)

    def _extract_node(self, node):
        # Store node coordinates and tags; detect crossings/signals
        nid = node.attrib['id']
        lat = float(node.attrib['lat'])
        lon = float(node.attrib['lon'])
        tags = {t.attrib['k']: t.attrib['v'] for t in node.findall('tag')}
        self.nodes[nid] = (lat, lon, tags)

        if tags.get('highway') == 'crossing':
            if tags.get('crossing') == 'traffic_signals':
                self.signalized_crosswalks.append((lat, lon))
            else:
                self.crosswalks.append((lat, lon))
        if tags.get('highway') == 'traffic_signals':
            self.traffic_signals.append((lat, lon))

    def _extract_way(self, way):
        # Store sidewalks, routes, and crossing ways
        tags = {t.attrib['k']: t.attrib['v'] for t in way.findall('tag')}
        nds = [nd.attrib['ref'] for nd in way.findall('nd')]
        htype = tags.get('highway')

        if htype:
            if tags.get('footway') == 'sidewalk':
                self.sidewalks.append(nds)
            elif htype in self.route_types:
                self.routes.append(nds)

        if htype == 'crossing' or tags.get('footway') == 'crossing':
            coords = [self.nodes[n][0:2] for n in nds if n in self.nodes]
            if tags.get('crossing') == 'traffic_signals':
                self.signalized_crosswalks.append(coords)
            else:
                self.crosswalks.append(coords)

    def _build_background(self):
        """
        Draw static mapping layers (roads, sidewalks, crossings, signals)
        with Matplotlib, then store PNG, extents, and pixel dims.
        """
        fig, ax = plt.subplots(figsize=(12, 10), dpi=100)
        ax.set_position([0, 0, 1, 1])  # remove margins

        # 1) Roads in black
        segs = [
            [(self.nodes[n][1], self.nodes[n][0]) for n in nds if n in self.nodes]
            for nds in self.routes if len(nds) >= 2
        ]
        ax.add_collection(LineCollection(segs, colors='black', linewidths=1.5))

        # 2) Sidewalks in dashed purple
        segs = [
            [(self.nodes[n][1], self.nodes[n][0]) for n in nds if n in self.nodes]
            for nds in self.sidewalks if len(nds) >= 2
        ]
        ax.add_collection(LineCollection(
            segs, colors='purple', linewidths=1.5, linestyles='dashed'))

        # 3) Crossings (lines)
        for coords, color in (
            (self.crosswalks, 'deepskyblue'),
            (self.signalized_crosswalks, 'limegreen')
        ):
            segs = [
                [(lon, lat) for lat, lon in item]
                for item in coords
                if isinstance(item, list) and len(item) >= 2
            ]
            ax.add_collection(LineCollection(segs, colors=color, linewidths=2))

        # 4) Crossings (points) — fix unpacking
        pts1 = [
            (lon, lat)
            for item in self.crosswalks
            if not isinstance(item, list)
            for lat, lon in [item]
        ]
        if pts1:
            ax.scatter(*zip(*pts1), s=20, color='deepskyblue', zorder=5)

        pts2 = [
            (lon, lat)
            for item in self.signalized_crosswalks
            if not isinstance(item, list)
            for lat, lon in [item]
        ]
        if pts2:
            ax.scatter(*zip(*pts2), s=20, color='limegreen', zorder=5)

        # 5) Traffic signals as red X
        if self.traffic_signals:
            xs = [lon for lat, lon in self.traffic_signals]
            ys = [lat for lat, lon in self.traffic_signals]
            ax.scatter(xs, ys, s=40, marker='X', color='red', zorder=10)

        ax.axis('off')
        fig.canvas.draw()
        self._width, self._height = fig.canvas.get_width_height()
        self._xlim, self._ylim = ax.get_xlim(), ax.get_ylim()

        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=100)
        plt.close(fig)
        buf.seek(0)
        self._background_png = buf.getvalue()

    def _compute_scale(self):
        """
        Compute meters-per-pixel scale from the mapping's bounding box.
        """
        lon_min, lon_max = self._xlim
        lat_min, lat_max = self._ylim
        w_m = haversine(lat_min, lon_min, lat_min, lon_max)
        h_m = haversine(lat_min, lon_min, lat_max, lon_min)
        self.m_per_px_x = w_m / self._width
        self.m_per_px_y = h_m / self._height
        self.m_per_px = (self.m_per_px_x + self.m_per_px_y) / 2

    def get_background(self) -> bytes:
        """Return the PNG background."""
        return self._background_png

    def geo_to_pixel(self, lat: float, lon: float) -> tuple[int,int]:
        """
        Convert geographic coordinates to pixel coordinates.
        """
        x0, x1 = self._xlim
        y0, y1 = self._ylim
        px = (lon - x0) / (x1 - x0) * self._width
        py = self._height - (lat - y0) / (y1 - y0) * self._height
        return int(px), int(py)

    def pixel_to_m(self, dx: float, dy: float) -> tuple[float,float]:
        """Convert a pixel displacement to meters."""
        return dx * self.m_per_px_x, dy * self.m_per_px_y

    def m_to_pixel(self, mx: float, my: float) -> tuple[float,float]:
        """Convert a meter displacement to pixels."""
        return mx / self.m_per_px_x, my / self.m_per_px_y
