import math
import xml.etree.ElementTree as ET
import networkx as nx

class MapLoader:
    """
    Parse an OSM file: nodes, ways, merge routes, build directed adjacency,
    and extract pedestrian crossings, traffic signals, and give-way signs.
    Also builds sidewalk and road graphs and projects coordinates to local meters.
    """
    def __init__(self, osm_file: str):
        self.osm_file = osm_file
        self.route_types = {
            'motorway','trunk','primary','secondary','tertiary',
            'unclassified','residential','service','living_street',
            'primary_link','secondary_link','tertiary_link'
        }
        # Raw data
        self.nodes                 = {}    # node_id -> (lat, lon, tags)
        self.routes                = []    # lists of node IDs
        self.sidewalks             = []    # lists of node IDs
        self.crosswalks            = []    # lists of (lat, lon) or lists thereof
        self.signalized_crosswalks = []    # lists of coords
        self.traffic_signals       = []    # list of (lat, lon)
        self.yield_signs           = []    # list of (lat, lon)

        # Parse OSM and build intermediate structures
        self._parse_osm(osm_file)
        self._merge_routes()
        self._build_directed_adjacency()
        self._build_sidewalk_graph()
        self._build_road_graph()
        # Compute projection before any use of base_lat/base_lon
        self._compute_projection()
        # Build crosswalk nodes (for snapping) and crosswalk points (for detection)
        self._build_crosswalk_nodes()
        self._build_crosswalk_points()

        # Build crosswalk node index and compute projection
        self._build_crosswalk_nodes()
        self._build_crosswalk_segments()
        self._compute_projection()

    @staticmethod
    def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate the great-circle distance between two points in meters.
        """
        R = 6_371_000  # Earth radius in meters
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    def _parse_osm(self, osm_file: str):
        tree = ET.parse(osm_file)
        root = tree.getroot()
        # Nodes
        for node in root.findall('node'):
            nid = node.attrib['id']
            lat = float(node.attrib['lat'])
            lon = float(node.attrib['lon'])
            tags = {t.attrib['k']: t.attrib['v'] for t in node.findall('tag')}
            self.nodes[nid] = (lat, lon, tags)

            # pedestrian crossings
            if tags.get('highway') == 'crossing':
                if tags.get('crossing') == 'traffic_signals':
                    self.signalized_crosswalks.append((lat, lon))
                else:
                    self.crosswalks.append((lat, lon))
            # traffic signals
            if tags.get('highway') == 'traffic_signals':
                self.traffic_signals.append((lat, lon))
            # give-way signs
            if tags.get('traffic_sign') == 'give_way' or tags.get('highway') == 'give_way':
                self.yield_signs.append((lat, lon))
        # Ways
        for way in root.findall('way'):
            tags = {t.attrib['k']: t.attrib['v'] for t in way.findall('tag')}
            nds = [nd.attrib['ref'] for nd in way.findall('nd')]
            h = tags.get('highway')
            if h in self.route_types:
                self.routes.append(nds)
            if tags.get('footway') == 'sidewalk':
                self.sidewalks.append(nds)
            if h == 'crossing' or tags.get('footway') == 'crossing':
                coords = [self.nodes[n][:2] for n in nds if n in self.nodes]
                if tags.get('crossing') == 'traffic_signals':
                    self.signalized_crosswalks.append(coords)
                else:
                    self.crosswalks.append(coords)

    def _merge_routes(self):
        paths = [list(r) for r in self.routes if len(r) >= 2]
        merged = True
        while merged:
            merged = False
            for i in range(len(paths)):
                for j in range(i+1, len(paths)):
                    a, b = paths[i], paths[j]
                    if not a or not b:
                        continue
                    if a[-1] == b[0]: paths[i] = a + b[1:]
                    elif a[0] == b[-1]: paths[i] = b + a[1:]
                    elif a[0] == b[0]: paths[i] = list(reversed(a)) + b[1:]
                    elif a[-1] == b[-1]: paths[i] = a + list(reversed(b))[1:]
                    else: continue
                    del paths[j]
                    merged = True
                    break
                if merged: break
        self.routes = paths

    def _build_directed_adjacency(self):
        self.dir_adj = {nid: set() for nid in self.nodes}
        for path in self.routes:
            for u, v in zip(path, path[1:]):
                if u in self.nodes and v in self.nodes:
                    self.dir_adj[u].add(v)
        # inverse adjacency
        self.in_adj = {nid: set() for nid in self.nodes}
        for u, vs in self.dir_adj.items():
            for v in vs:
                self.in_adj[v].add(u)
        # start nodes
        self.route_starts = {nid for nid, preds in self.in_adj.items() if not preds}

    def _build_sidewalk_graph(self):
        G = nx.Graph()
        for seq in self.sidewalks:
            for u, v in zip(seq, seq[1:]):
                if u in self.nodes and v in self.nodes:
                    lat1, lon1, _ = self.nodes[u]
                    lat2, lon2, _ = self.nodes[v]
                    length = MapLoader.haversine(lat1, lon1, lat2, lon2)
                    G.add_edge(u, v, weight=length)
        for segs in (self.crosswalks, self.signalized_crosswalks):
            for seg in segs:
                if isinstance(seg, list) and len(seg) >= 2:
                    first_pt, last_pt = seg[0], seg[-1]
                    u = self._find_nearest_node(*first_pt)
                    v = self._find_nearest_node(*last_pt)
                    lat1, lon1 = first_pt
                    lat2, lon2 = last_pt
                    length = MapLoader.haversine(lat1, lon1, lat2, lon2)
                    G.add_edge(u, v, weight=length)
        self.sidewalk_graph = G

    def _find_nearest_node(self, lat: float, lon: float):
        closest_id, min_dist = None, float('inf')
        for nid, (nlat, nlon, _) in self.nodes.items():
            d = MapLoader.haversine(lat, lon, nlat, nlon)
            if d < min_dist:
                closest_id, min_dist = nid, d
        return closest_id

    def _build_road_graph(self):
        G = nx.DiGraph()
        for u, vs in self.dir_adj.items():
            for v in vs:
                lat1, lon1, _ = self.nodes[u]
                lat2, lon2, _ = self.nodes[v]
                length = MapLoader.haversine(lat1, lon1, lat2, lon2)
                G.add_edge(u, v, weight=length)
        self.road_graph = G

    def _build_crosswalk_nodes(self):
        """
        Index all pedestrian crossing points on the road graph.
        Ensure only numeric (lat, lon) pairs are considered.
        """
        self.crosswalk_nodes = set()
        raw_coords = []
        # Combine crosswalks and signalized crossings
        for entry in self.crosswalks + self.signalized_crosswalks:
            # Single (lat, lon)
            if isinstance(entry, tuple) and len(entry) == 2 \
               and isinstance(entry[0], (int, float)) \
               and isinstance(entry[1], (int, float)):
                raw_coords.append(entry)
            # List of coords
            elif isinstance(entry, list):
                for coord in entry:
                    if isinstance(coord, (list, tuple)) and len(coord) == 2 \
                       and isinstance(coord[0], (int, float)) \
                       and isinstance(coord[1], (int, float)):
                        raw_coords.append(tuple(coord))
        # Snap each coordinate to nearest road-graph node
        for lat, lon in raw_coords:
            node = self._find_nearest_node(lat, lon)
            if node in self.road_graph:
                self.crosswalk_nodes.add(node)

    def _compute_projection(self):
        """
        Compute map center and project all nodes to x,y in meters.
        """
        lats = [lat for (lat, lon, _) in self.nodes.values()]
        lons = [lon for (lat, lon, _) in self.nodes.values()]
        self.base_lat = sum(lats) / len(lats)
        self.base_lon = sum(lons) / len(lons)
        self.m_per_deg_lat = 111_320
        self.m_per_deg_lon = 111_320 * math.cos(math.radians(self.base_lat))
        self.xy_nodes = {}
        for nid, (lat, lon, _) in self.nodes.items():
            x = (lon - self.base_lon) * self.m_per_deg_lon
            y = (lat - self.base_lat) * self.m_per_deg_lat
            self.xy_nodes[nid] = (x, y)

    @staticmethod
    def _angle_between(a: tuple[float,float],
                       b: tuple[float,float],
                       c: tuple[float,float]) -> float:
        (ax, ay), (bx, by), (cx, cy) = a, b, c
        v1 = (bx - ax, by - ay)
        v2 = (cx - bx, cy - by)
        dot = v1[0]*v2[0] + v1[1]*v2[1]
        norm1 = math.hypot(*v1)
        norm2 = math.hypot(*v2)
        if norm1 == 0 or norm2 == 0:
            return float('inf')
        cosang = max(-1.0, min(1.0, dot/(norm1*norm2)))
        return math.degrees(math.acos(cosang))

    def print_yield_sign_priorities(self):
        """
        Debug helper: print priority vs non-priority incoming nodes for each give-way sign.
        """
        for idx, (sign_lat, sign_lon) in enumerate(self.yield_signs, start=1):
            sign_node = self._find_nearest_node(sign_lat, sign_lon)
            incoming = list(self.in_adj.get(sign_node, []))
            outgoing = list(self.dir_adj.get(sign_node, []))
            if not incoming or not outgoing:
                continue
            out_node = outgoing[0]
            sign_coord = self.nodes[sign_node][:2]
            out_coord = self.nodes[out_node][:2]
            angle_list = []
            for in_node in incoming:
                in_coord = self.nodes[in_node][:2]
                ang = MapLoader._angle_between(in_coord, sign_coord, out_coord)
                angle_list.append((ang, in_node, in_coord))
            angle_list.sort(key=lambda x: x[0])
            pri_ang, pri_node, pri_coord = angle_list[0]
            non_ang, non_node, non_coord = angle_list[-1]
            print(f"\nYield sign #{idx}:")
            print(f"  sign_node = {sign_node} (lat={sign_lat:.6f}, lon={sign_lon:.6f})")
            print(f"  priority incoming   = {pri_node} (angle={pri_ang:.1f}°, lat={pri_coord[0]:.6f}, lon={pri_coord[1]:.6f})")
            print(f"  non-priority incoming = {non_node} (angle={non_ang:.1f}°, lat={non_coord[0]:.6f}, lon={non_coord[1]:.6f})")

    def _build_crosswalk_points(self):
        self.crosswalk_points = []
        for entry in self.crosswalks + self.signalized_crosswalks:
            if isinstance(entry, tuple) and len(entry) == 2:
                lat, lon = entry
                x = (lon - self.base_lon) * self.m_per_deg_lon
                y = (lat - self.base_lat) * self.m_per_deg_lat
                self.crosswalk_points.append((x, y))
            elif isinstance(entry, list):
                for lat, lon in entry:
                    x = (lon - self.base_lon) * self.m_per_deg_lon
                    y = (lat - self.base_lat) * self.m_per_deg_lat
                    self.crosswalk_points.append((x, y))

    def _build_crosswalk_segments(self):
        """
        Pour chaque traversée (nœud ou manière), construire des segments projetés
        en (x,y) afin de permettre les tests de distance au segment.
        """
        self.crosswalk_segments = []
        # combine raw entries
        for entry in self.crosswalks + self.signalized_crosswalks:
            # Cas tuple (lat, lon) → créer un segment dégénéré
            if isinstance(entry, tuple) and len(entry) == 2:
                lat, lon = entry
                x = (lon - self.base_lon) * self.m_per_deg_lon
                y = (lat - self.base_lat) * self.m_per_deg_lat
                # segment de longueur zéro
                self.crosswalk_segments.append((x, y, x, y))
                continue

            # Cas liste de coords → construire des segments consécutifs
            if isinstance(entry, list) and len(entry) >= 2:
                projected = []
                for (lat, lon) in entry:
                    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
                        x = (lon - self.base_lon) * self.m_per_deg_lon
                        y = (lat - self.base_lat) * self.m_per_deg_lat
                        projected.append((x, y))
                # faire des segments pour chaque paire consécutive
                for (x1, y1), (x2, y2) in zip(projected, projected[1:]):
                    self.crosswalk_segments.append((x1, y1, x2, y2))

