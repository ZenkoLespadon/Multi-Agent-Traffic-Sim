import xml.etree.ElementTree as ET
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import io
import math

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate distance in meters between two GPS points
    using the haversine formula.
    """
    R = 6371000  # Earth radius in meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

class OSMMap:
    """
    Load an OSM file, merge contiguous ways into continuous routes,
    build a directed adjacency graph (forward-only),
    draw a static map background with Matplotlib, and compute a meter↔pixel scale.
    """
    def __init__(self, osm_file: str):
        self.osm_file = osm_file
        self.route_types = {
            'motorway','trunk','primary','secondary','tertiary',
            'unclassified','residential','service','living_street',
            'primary_link','secondary_link','tertiary_link'
        }
        self.nodes = {}                       # node_id -> (lat, lon, tags)
        self.routes = []                      # lists of node IDs to be merged
        self.sidewalks = []                   # lists of node IDs
        self.crosswalks = []                  # lists of (lat, lon)
        self.signalized_crosswalks = []       # lists of (lat, lon)
        self.traffic_signals = []             # list of (lat, lon)
        self.yield_signs = []                 # list of (lat, lon) for give_way
        self._ways = []                       # temporary storage of (nds, tags) for adjacency

        self._parse_osm(osm_file)
        self._merge_routes()
        self._build_directed_adjacency()
        self._build_background()
        self._compute_scale()

    def _parse_osm(self, osm_file: str):
        tree = ET.parse(osm_file)
        root = tree.getroot()

        # Extract nodes
        for node in root.findall('node'):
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

            if tags.get('highway') == 'give_way':
                self.yield_signs.append((lat, lon))

        # Extract ways
        for way in root.findall('way'):
            tags = {t.attrib['k']: t.attrib['v'] for t in way.findall('tag')}
            nds = [nd.attrib['ref'] for nd in way.findall('nd')]
            h = tags.get('highway')

            if h in self.route_types:
                self._ways.append((nds, tags))
                self.routes.append(nds)

            if tags.get('footway') == 'sidewalk':
                self.sidewalks.append(nds)

            if h == 'crossing' or tags.get('footway') == 'crossing':
                coords = [self.nodes[n][0:2] for n in nds if n in self.nodes]
                if tags.get('crossing') == 'traffic_signals':
                    self.signalized_crosswalks.append(coords)
                else:
                    self.crosswalks.append(coords)

    def _merge_routes(self):
        """
        Merge any two ways (lists of node IDs) that share an endpoint
        so that each entry in self.routes is a maximal continuous path.
        """
        paths = [list(r) for r in self.routes if len(r) >= 2]
        merged = True
        while merged:
            merged = False
            for i in range(len(paths)):
                for j in range(i+1, len(paths)):
                    a, b = paths[i], paths[j]
                    if not a or not b:
                        continue
                    if a[-1] == b[0]:
                        paths[i] = a + b[1:]
                    elif a[0] == b[-1]:
                        paths[i] = b + a[1:]
                    elif a[0] == b[0]:
                        paths[i] = list(reversed(a)) + b[1:]
                    elif a[-1] == b[-1]:
                        paths[i] = a + list(reversed(b))[1:]
                    else:
                        continue
                    del paths[j]
                    merged = True
                    break
                if merged:
                    break
        self.routes = paths

    def _build_directed_adjacency(self):
        """
        Build a forward-only adjacency map: node_id -> set of successor node_ids.
        Cars can only follow the order of nodes in each merged route.
        """
        self.dir_adj = {}
        for nds, tags in self._ways:
            oneway = tags.get('oneway') in ('yes','true','1')
            for u, v in zip(nds, nds[1:]):
                if u in self.nodes and v in self.nodes:
                    self.dir_adj.setdefault(u, set()).add(v)
                    if not oneway:
                        self.dir_adj.setdefault(v, set()).add(u)
        for nid in self.nodes:
            self.dir_adj.setdefault(nid, set())

    def _build_background(self):
        """
        Draw static layers (routes, sidewalks, crossings, signals, yields)
        with Matplotlib, then store PNG bytes, extents, and pixel dims.
        """
        fig, ax = plt.subplots(figsize=(12, 10), dpi=100)
        ax.set_position([0, 0, 1, 1])

        # 1) Routes in black
        route_segs = [
            [(self.nodes[n][1], self.nodes[n][0]) for n in path if n in self.nodes]
            for path in self.routes
        ]
        ax.add_collection(LineCollection(route_segs, colors='black', linewidths=1.5))

        # 2) Sidewalks in dashed purple
        sw_segs = [
            [(self.nodes[n][1], self.nodes[n][0]) for n in nds if n in self.nodes]
            for nds in self.sidewalks if len(nds) >= 2
        ]
        ax.add_collection(LineCollection(sw_segs,
                                         colors='purple',
                                         linewidths=1.5,
                                         linestyles='dashed'))

        # 3) Crosswalk lines
        for coords, color in ((self.crosswalks, 'deepskyblue'),
                              (self.signalized_crosswalks, 'limegreen')):
            segs = [
                [(lon, lat) for lat, lon in seg]
                for seg in coords if isinstance(seg, list) and len(seg) >= 2
            ]
            ax.add_collection(LineCollection(segs, colors=color, linewidths=2))

        # 4) Crosswalk points (50% larger)
        pts1 = [(lon, lat) for item in self.crosswalks
                if isinstance(item, tuple) for lat, lon in [item]]
        if pts1:
            xs, ys = zip(*pts1)
            ax.scatter(xs, ys, s=30, color='deepskyblue', zorder=5)

        pts2 = [(lon, lat) for item in self.signalized_crosswalks
                if isinstance(item, tuple) for lat, lon in [item]]
        if pts2:
            xs, ys = zip(*pts2)
            ax.scatter(xs, ys, s=30, color='limegreen', zorder=5)

        # 5) Traffic signals as red circles (+100% size)
        ts = [(lon, lat) for lat, lon in self.traffic_signals]
        if ts:
            xs, ys = zip(*ts)
            ax.scatter(xs, ys, s=80, color='red', marker='o', zorder=10)

        # 6) Yield signs as red triangles
        ys_x = [(lon, lat) for lat, lon in self.yield_signs]
        if ys_x:
            xs, ys2 = zip(*ys_x)
            ax.scatter(xs, ys2,
                       s=60,
                       marker='^',
                       color='red',
                       zorder=12)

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
        Compute meters-per-pixel scale from the map's bounding box.
        """
        lon_min, lon_max = self._xlim
        lat_min, lat_max = self._ylim
        w_m = haversine(lat_min, lon_min, lat_min, lon_max)
        h_m = haversine(lat_min, lon_min, lat_max, lon_min)
        self.m_per_px_x = w_m / self._width
        self.m_per_px_y = h_m / self._height
        self.m_per_px   = (self.m_per_px_x + self.m_per_px_y) / 2

    def get_background(self) -> bytes:
        """
        Return the cached PNG background.
        """
        return self._background_png

    def geo_to_pixel(self, lat: float, lon: float) -> tuple[int, int]:
        """
        Convert geographic coordinates (lat, lon) to pixel (x, y).
        """
        x0, x1 = self._xlim
        y0, y1 = self._ylim
        px = (lon - x0) / (x1 - x0) * self._width
        py = self._height - (lat - y0) / (y1 - y0) * self._height
        return int(px), int(py)
