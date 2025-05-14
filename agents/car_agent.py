import random
from agents.agent import Agent
from mapping.osm_map import haversine

class Car(Agent):
    """
    Vehicle logic: choisit sa trajectoire sur le graphe d'adjacence,
    calcule son avancement le long d'un segment (u→v).
    """

    def __init__(self, osm_map, speed_kmh: float = 50):
        self.map       = osm_map
        self.speed_m_s = speed_kmh * 1000 / 3600
        self.pos_m     = 0.0

        # Choix aléatoire d'un segment initial (u→v)
        self.u, self.v = self._random_edge()
        self._update_segment_length()

    def _random_edge(self):
        u = random.choice(list(self.map.adj.keys()))
        v = random.choice(list(self.map.adj[u]))
        return u, v

    def _update_segment_length(self):
        lat_u, lon_u, _ = self.map.nodes[self.u]
        lat_v, lon_v, _ = self.map.nodes[self.v]
        self.seg_length = haversine(lat_u, lon_u, lat_v, lon_v)

    def step(self, dt: float):
        """
        Avance de speed*dt sur le segment.
        Si on dépasse, on passe au segment suivant, et on reporte le reste.
        """
        rem = self.pos_m + self.speed_m_s * dt
        while rem >= self.seg_length:
            rem -= self.seg_length
            self._move_to_next_node()
        self.pos_m = rem

    def _move_to_next_node(self):
        # au nœud v, on choisit un voisin w ≠ u si possible
        neigh = list(self.map.adj.get(self.v, []))
        if self.u in neigh and len(neigh) > 1:
            neigh.remove(self.u)
        w = random.choice(neigh) if neigh else self.u

        # on décale (u→v) → (v→w)
        self.u, self.v = self.v, w
        self._update_segment_length()

    def get_pos(self) -> tuple[float, float]:
        """
        Interpolation linéaire entre u et v selon self.pos_m / self.seg_length.
        """
        t = self.pos_m / self.seg_length if self.seg_length > 0 else 0
        lat1, lon1, _ = self.map.nodes[self.u]
        lat2, lon2, _ = self.map.nodes[self.v]
        return ((1-t)*lat1 + t*lat2,
                (1-t)*lon1 + t*lon2)

    def get_heading_vector(self, delta_m: float = None) -> tuple[float, float]:
        """
        Renvoie grosso modo la direction du segment u→v.
        """
        lat1, lon1, _ = self.map.nodes[self.u]
        lat2, lon2, _ = self.map.nodes[self.v]
        return (lat2 - lat1, lon2 - lon1)
