import random
import math
from typing import Tuple

from agents.agent import Agent


class Car(Agent):
    """Vehicle moving along directed edges with respawn at start of routes."""
    def __init__(self, osm_map, speed_kmh: float = 50):
        super().__init__()
        self.osm_map = osm_map
        self.speed_m_s = speed_kmh * 1000 / 3600.0
        self.pos_m = 0.0
        self.alive = True

        # initial random segment
        valid_us = [u for u, succ in self.osm_map.dir_adj.items() if succ]
        if not valid_us:
            raise ValueError("No directed edges available in osm_map.dir_adj")
        self.u = random.choice(valid_us)
        self.v = random.choice([w for w in self.osm_map.dir_adj[self.u] if w != self.u])
        self.seg_length = self._edge_length(self.u, self.v)

        # routes for respawn logic
        self.available_routes = getattr(self.osm_map, 'routes', [])
        if not self.available_routes:
            raise ValueError("osm_map must define .routes for respawn logic")
        self._choose_new_route()

    def _edge_length(self, u, v) -> float:
        """Calcule la distance en mètres entre deux nœuds via la formule de Haversine."""
        lat1, lon1 = self.osm_map.nodes[u][:2]
        lat2, lon2 = self.osm_map.nodes[v][:2]
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        d_phi = math.radians(lat2 - lat1)
        d_lambda = math.radians(lon2 - lon1)
        a = math.sin(d_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda/2)**2
        return 6371000 * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

    def _choose_new_route(self) -> None:
        """Pick a random route starting at a true route-start node."""
        # ne garder que les routes dont le premier nœud a in-degree == 0
        valid = [r for r in self.available_routes
                 if r and r[0] in getattr(self.osm_map, 'route_starts', ())]
        # si aucune, revenir à l’ensemble complet
        choices = valid or self.available_routes

        route = random.choice(choices)
        if len(route) < 2:
            raise ValueError("Chaque route doit contenir au moins deux nœuds")
        self.route      = route
        self.u, self.v  = route[0], route[1]
        self.seg_length = self._edge_length(self.u, self.v)
        self.pos_m      = 0.0
        self.alive      = True


    def respawn(self) -> None:
        """Réinitialise la voiture au début d'une nouvelle route."""
        self._choose_new_route()

    def step(self, dt: float) -> None:
        """Avance la voiture de dt secondes, respawn si aucun successeur valide."""
        rem = self.pos_m + self.speed_m_s * dt
        while rem >= self.seg_length:
            rem -= self.seg_length
            successors = [w for w in self.osm_map.dir_adj[self.v] if w != self.u]
            vec_old = (
                self.osm_map.nodes[self.v][0] - self.osm_map.nodes[self.u][0],
                self.osm_map.nodes[self.v][1] - self.osm_map.nodes[self.u][1]
            )
            filtered = []
            for w in successors:
                vec_new = (
                    self.osm_map.nodes[w][0] - self.osm_map.nodes[self.v][0],
                    self.osm_map.nodes[w][1] - self.osm_map.nodes[self.v][1]
                )
                if vec_old[0]*vec_new[0] + vec_old[1]*vec_new[1] > 0:
                    filtered.append(w)
            if not filtered:
                self.respawn()
                return
            self.u, self.v = self.v, random.choice(filtered)
            self.seg_length = self._edge_length(self.u, self.v)
        self.pos_m = rem

    def get_pos(self) -> Tuple[float, float]:
        """Interpole lat/lon pour la position courante."""
        if self.seg_length <= 0:
            return tuple(self.osm_map.nodes[self.u][:2])
        frac = self.pos_m / self.seg_length
        lat_u, lon_u = self.osm_map.nodes[self.u][:2]
        lat_v, lon_v = self.osm_map.nodes[self.v][:2]
        return (lat_u + frac*(lat_v - lat_u), lon_u + frac*(lon_v - lon_u))

    def get_heading_vector(self) -> Tuple[float, float]:
        """Renvoie le vecteur directeur du segment actuel."""
        lat_u, lon_u = self.osm_map.nodes[self.u][:2]
        lat_v, lon_v = self.osm_map.nodes[self.v][:2]
        return (lat_v - lat_u, lon_v - lon_u)
