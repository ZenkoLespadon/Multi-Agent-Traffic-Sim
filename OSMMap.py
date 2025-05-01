import xml.etree.ElementTree as ET
import matplotlib.pyplot as plt

class OSMMap:
    def __init__(self, osm_file):
        self.osm_file = osm_file
        self.route_types = {
            'motorway', 'trunk', 'primary', 'secondary', 'tertiary',
            'unclassified', 'residential', 'service', 'living_street',
            'primary_link', 'secondary_link', 'tertiary_link'
        }
        self.nodes = {}
        self.routes = []
        self.sidewalks = []
        self.crosswalks = []
        self.signalized_crosswalks = []
        self.traffic_signals = []
        self.parse_osm()

    def parse_osm(self):
        tree = ET.parse(self.osm_file)
        root = tree.getroot()

        for node in root.findall('node'):
            self.extract_node(node)

        for way in root.findall('way'):
            self.extract_way(way)

    def extract_node(self, node):
        node_id = node.attrib['id']
        lat = float(node.attrib['lat'])
        lon = float(node.attrib['lon'])
        tags = {tag.attrib['k']: tag.attrib['v'] for tag in node.findall('tag')}
        self.nodes[node_id] = (lat, lon, tags)

        if tags.get('highway') == 'crossing':
            if tags.get('crossing') == 'traffic_signals':
                self.signalized_crosswalks.append((lat, lon))
            else:
                self.crosswalks.append((lat, lon))

        if tags.get('highway') == 'traffic_signals':
            self.traffic_signals.append((lat, lon))

    def extract_way(self, way):
        tags = {tag.attrib['k']: tag.attrib['v'] for tag in way.findall('tag')}
        nds = [nd.attrib['ref'] for nd in way.findall('nd')]
        highway_type = tags.get('highway')

        if highway_type:
            if tags.get('footway') == 'sidewalk':
                self.sidewalks.append(nds)
            elif highway_type in self.route_types:
                self.routes.append(nds)

        if highway_type == 'crossing' or tags.get('footway') == 'crossing':
            coords = [self.nodes[n][0:2] for n in nds if n in self.nodes]
            if tags.get('crossing') == 'traffic_signals':
                self.signalized_crosswalks.append(coords)
            else:
                self.crosswalks.append(coords)

    def plot_map(self):
        plt.figure(figsize=(12, 10))

        self.plot_routes()
        self.plot_sidewalks()
        self.plot_crosswalks()
        self.plot_signalized_crosswalks()
        self.plot_traffic_signals()

        plt.title("OSM Map: roads, sidewalks, crosswalks, traffic signals")
        plt.axis('off')
        plt.tight_layout()
        plt.show()

    def plot_routes(self):
        for nds in self.routes:
            coords = [(self.nodes[n][1], self.nodes[n][0]) for n in nds if n in self.nodes]
            if len(coords) >= 2:
                xs, ys = zip(*coords)
                plt.plot(xs, ys, color='black', linewidth=1.5)

    def plot_sidewalks(self):
        for nds in self.sidewalks:
            coords = [(self.nodes[n][1], self.nodes[n][0]) for n in nds if n in self.nodes]
            if len(coords) >= 2:
                xs, ys = zip(*coords)
                plt.plot(xs, ys, color='purple', linestyle='dashed', linewidth=1.5)

    def plot_crosswalks(self):
        for item in self.crosswalks:
            if isinstance(item, list):
                coords = [(lon, lat) for lat, lon in item]
                if len(coords) >= 2:
                    xs, ys = zip(*coords)
                    plt.plot(xs, ys, color='deepskyblue', linewidth=2)
            else:
                lon, lat = item[1], item[0]
                plt.scatter(lon, lat, color='deepskyblue', s=20)

    def plot_signalized_crosswalks(self):
        for item in self.signalized_crosswalks:
            if isinstance(item, list):
                coords = [(lon, lat) for lat, lon in item]
                if len(coords) >= 2:
                    xs, ys = zip(*coords)
                    plt.plot(xs, ys, color='limegreen', linewidth=2)
            else:
                lat, lon = item
                if (lat, lon) != (44.3119873, 23.8349932):  # Condition pour exclure le point
                    plt.scatter(lon, lat, color='limegreen', s=20)

    def plot_traffic_signals(self):
        xs = [lon for lat, lon in self.traffic_signals]
        ys = [lat for lat, lon in self.traffic_signals]
        plt.scatter(xs, ys, color='red', s=40, zorder=5)