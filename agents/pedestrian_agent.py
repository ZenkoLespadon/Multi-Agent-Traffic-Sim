import math
import random
from mesa import Agent
from networkx import NetworkXNoPath, shortest_path

class PedestrianAgent(Agent):
    """Agent piéton sur le graphe de trottoirs, avec projection pour x, y,
    suivant un trajet aléatoire renouvelé à chaque arrivée sans téléportation,"""

    DETECT_RADIUS = 1.5  # meters

    def __init__(self, model, speed_kmh: float = 5.0):
        super().__init__(model)
        self.osm_map      = model.osm_map
        self.speed_m_s    = speed_kmh * 1000 / 3600
        self.on_crosswalk = False

        # Génère un trajet aléatoire initial depuis un noeud random
        self._generate_random_path()
        self.dist_on_edge = 0.0
        self.alive        = True
        self._update_position()

    def _generate_random_path(self, start_node=None):
        """
        Sélectionne un nœud de départ (start_node ou aléatoire) et un nœud d'arrivée aléatoire,
        puis calcule le plus court chemin sans se téléporter.
        """
        G = self.osm_map.sidewalk_graph
        nodes = list(G.nodes)
        # Choisir le point de départ
        if start_node is None or start_node not in nodes:
            src = random.choice(nodes)
        else:
            src = start_node

        # Choisir destination différente
        dst = src
        while dst == src:
            dst = random.choice(nodes)

        # Calcul du chemin
        try:
            path = shortest_path(G, src, dst)
        except NetworkXNoPath:
            return self._generate_random_path(start_node)

        if len(path) < 2:
            return self._generate_random_path(start_node)

        self.path_nodes   = path
        self.path_index   = 0
        self.current_edge = (path[0], path[1])

    def _update_position(self):
        """Interpole lat/lon et x/y projeté selon dist_on_edge."""
        u, v = self.current_edge
        G = self.osm_map.sidewalk_graph
        L = G[u][v]['weight']
        frac = self.dist_on_edge / L if L > 0 else 0.0

        # Geographic
        lat1, lon1 = self.osm_map.nodes[u][:2]
        lat2, lon2 = self.osm_map.nodes[v][:2]
        self.lat = lat1 + (lat2 - lat1) * frac
        self.lon = lon1 + (lon2 - lon1) * frac

        # Projected meters
        x1, y1 = self.osm_map.xy_nodes[u]
        x2, y2 = self.osm_map.xy_nodes[v]
        self.x = x1 + (x2 - x1) * frac
        self.y = y1 + (y2 - y1) * frac

    def _advance(self, distance: float):
        """Avance le piéton le long du trottoir de `distance` mètres."""
        G = self.osm_map.sidewalk_graph
        d = distance
        while d > 0 and self.alive:
            u, v = self.current_edge
            L = G[u][v]['weight']
            rem = L - self.dist_on_edge
            if d < rem:
                self.dist_on_edge += d
                d = 0
            else:
                d -= rem
                self.path_index += 1
                if self.path_index >= len(self.path_nodes) - 1:
                    last = self.path_nodes[-1]
                    self._generate_random_path(start_node=last)
                    self.dist_on_edge = 0.0
                    self._update_position()
                    return
                u_next = self.path_nodes[self.path_index]
                v_next = self.path_nodes[self.path_index + 1]
                self.current_edge = (u_next, v_next)
                self.dist_on_edge = 0.0
        self._update_position()

    @staticmethod
    def _point_to_segment_dist_sq(px, py, x1, y1, x2, y2):
        """Renvoie le carré de la distance du point (px,py) au segment [(x1,y1),(x2,y2)]."""
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0:
            return (px - x1)**2 + (py - y1)**2
        t = ((px - x1)*dx + (py - y1)*dy) / (dx*dx + dy*dy)
        t = max(0.0, min(1.0, t))
        qx = x1 + t * dx
        qy = y1 + t * dy
        return (px - qx)**2 + (py - qy)**2

    def step(self):
        """Avance et détecte si le piéton est sur un passage piéton."""
        # 1) Avance
        dt = self.model.dt
        self._advance(self.speed_m_s * dt)

        # 2) Détection crossing via segments projetés
        self.on_crosswalk = False
        rad_sq = self.DETECT_RADIUS ** 2
        for x1, y1, x2, y2 in self.osm_map.crosswalk_segments:
            if PedestrianAgent._point_to_segment_dist_sq(self.x, self.y, x1, y1, x2, y2) <= rad_sq:
                self.on_crosswalk = True
                break
