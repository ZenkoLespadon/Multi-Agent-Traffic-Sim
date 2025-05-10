import xml.etree.ElementTree as ET
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from PIL import Image
import io

class OSMMap:
    def __init__(self, osm_file: str):
        self.osm_file = osm_file
        self.route_types = {
            'motorway', 'trunk', 'primary', 'secondary', 'tertiary',
            'unclassified', 'residential', 'service', 'living_street',
            'primary_link', 'secondary_link', 'tertiary_link'
        }
        self.nodes = {}                        # id → (lat, lon, tags)
        self.routes = []                       # listes de node_ids
        self.sidewalks = []
        self.crosswalks = []
        self.signalized_crosswalks = []
        self.traffic_signals = []

        self._parse_osm()
        self._build_background()

    def _parse_osm(self):
        tree = ET.parse(self.osm_file)
        root = tree.getroot()
        for node in root.findall('node'):
            self._extract_node(node)
        for way in root.findall('way'):
            self._extract_way(way)

    def _extract_node(self, node):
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
        Trace une fois le fond (routes, trottoirs, passages, feux)
        en Matplotlib, mémorise limites & taille, et stocke un PNG en mémoire.
        """
        # Création de la figure et de l'axe
        fig, ax = plt.subplots(figsize=(12, 10), dpi=100)

        # Étendre l'axe sur toute la figure pour supprimer marges
        ax.set_position([0, 0, 1, 1])

        # 1) Routes
        segments = [
            [(self.nodes[n][1], self.nodes[n][0]) for n in nds if n in self.nodes]
            for nds in self.routes if len(nds) >= 2
        ]
        ax.add_collection(LineCollection(segments, linewidths=1.5, colors='black'))

        # 2) Trottoirs
        segments = [
            [(self.nodes[n][1], self.nodes[n][0]) for n in nds if n in self.nodes]
            for nds in self.sidewalks if len(nds) >= 2
        ]
        ax.add_collection(LineCollection(segments, linewidths=1.5,
                                         linestyles='dashed', colors='purple'))

        # 3) Passages piétons (lignes)
        for coords, color in (
            (self.crosswalks, 'deepskyblue'),
            (self.signalized_crosswalks, 'limegreen')
        ):
            segs = [
                [(lon, lat) for lat, lon in item]
                for item in coords
                if isinstance(item, list) and len(item) >= 2
            ]
            ax.add_collection(LineCollection(segs, linewidths=2, colors=color))

        # 4) Passages piétons (points)
        pts1 = [(item[1], item[0]) for item in self.crosswalks
                if not isinstance(item, list)]
        if pts1:
            ax.scatter(*zip(*pts1), s=20, color='deepskyblue', zorder=5)
        pts2 = [(item[1], item[0]) for item in self.signalized_crosswalks
                if not isinstance(item, list)]
        if pts2:
            ax.scatter(*zip(*pts2), s=20, color='limegreen', zorder=5)

        # 5) Feux de circulation
        if self.traffic_signals:
            xs = [lon for lat, lon in self.traffic_signals]
            ys = [lat for lat, lon in self.traffic_signals]
            ax.scatter(xs, ys, s=40, marker='X', color='red', zorder=10)

        # Retirer les axes
        ax.axis('off')

        # Forcer le rendu pour obtenir la taille exacte du canvas
        fig.canvas.draw()
        self._width, self._height = fig.canvas.get_width_height()
        self._xlim, self._ylim = ax.get_xlim(), ax.get_ylim()

        # Sauvegarder le PNG en mémoire
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=100)
        plt.close(fig)
        buf.seek(0)
        self._background_png = buf.getvalue()

    def get_background(self) -> bytes:
        """Retourne le PNG du fond OSM."""
        return self._background_png

    def geo_to_pixel(self, lat: float, lon: float) -> tuple[int, int]:
        """
        Convertit (lat, lon) en (x, y) pixels dans le PNG de fond.
        """
        x0, x1 = self._xlim
        y0, y1 = self._ylim
        px = (lon - x0) / (x1 - x0) * self._width
        # inversion Y car PIL a l'origine en haut à gauche
        py = self._height - (lat - y0) / (y1 - y0) * self._height
        return int(px), int(py)
