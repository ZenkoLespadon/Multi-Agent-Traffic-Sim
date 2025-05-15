import xml.etree.ElementTree as ET
import math

import networkx as nx


class MapLoader:
    """
    Parse an OSM file: nodes, ways, merge routes, build directed adjacency,
    and extract pedestrian crossings, traffic signals, and give-way signs.
    """
    def __init__(self, osm_file: str):
        self.osm_file = osm_file
        self.route_types = {
            'motorway','trunk','primary','secondary','tertiary',
            'unclassified','residential','service','living_street',
            'primary_link','secondary_link','tertiary_link'
        }
        self.nodes = {}              # node_id -> (lat, lon, tags)
        self.routes = []             # lists of node IDs
        self.sidewalks = []          # lists of node IDs
        self.crosswalks = []         # lists of (lat, lon) or lists thereof
        self.signalized_crosswalks = []
        self.traffic_signals = []    # list of (lat, lon)
        self.yield_signs = []        # list of (lat, lon) for give-way

        self._parse_osm(osm_file)
        self._merge_routes()
        self._build_directed_adjacency()
        self._build_sidewalk_graph()

    @staticmethod
    def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        R = 6_371_000
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    def _parse_osm(self, osm_file: str):
        tree = ET.parse(osm_file)
        root = tree.getroot()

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

            # give-way signs (cédez-le-passage)
            if tags.get('traffic_sign') == 'give_way' or tags.get('highway') == 'give_way':
                self.yield_signs.append((lat, lon))

        for way in root.findall('way'):
            tags = {t.attrib['k']: t.attrib['v'] for t in way.findall('tag')}
            nds = [nd.attrib['ref'] for nd in way.findall('nd')]
            h = tags.get('highway')

            if h in self.route_types:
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
        self.dir_adj = {}
        for path in self.routes:
            for u, v in zip(path, path[1:]):
                if u in self.nodes and v in self.nodes:
                    self.dir_adj.setdefault(u, set()).add(v)
        for nid in self.nodes:
            self.dir_adj.setdefault(nid, set())


    def _build_sidewalk_graph(self):
        G = nx.Graph()
        for seq in self.sidewalks:
            for u, v in zip(seq, seq[1:]):
                if u in self.nodes and v in self.nodes:
                    lat1, lon1 = self.nodes[u][:2]
                    lat2, lon2 = self.nodes[v][:2]
                    length = self.haversine(lat1, lon1, lat2, lon2)
                    G.add_edge(u, v, weight=length)
        self.sidewalk_graph = G