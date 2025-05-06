import numpy as np

class Car:
    def __init__(self, route_node_ids, nodes_dict, speed=0.001):
        """
        route_node_ids : liste d'IDs de nœuds OSM
        nodes_dict     : self.nodes issu de OSMMap
        speed          : fraction de route parcourue par étape
        """
        # convertir les node_ids en coords réelles [(lat, lon), …]
        coords = [nodes_dict[n][0:2] for n in route_node_ids if n in nodes_dict]
        # transformer en array [[lat,lon],…]
        self.path = np.array(coords)
        # distances cumulées
        deltas = np.diff(self.path, axis=0)
        dists = np.hypot(deltas[:,0], deltas[:,1])
        self.cumdist = np.concatenate(([0], np.cumsum(dists)))
        self.total = self.cumdist[-1]
        self.speed = speed
        self.position = 0.0  # distance parcourue

    def step(self):
        """Avance d'une unité de speed (boucle à la fin)."""
        self.position = (self.position + self.speed) % self.total

    def get_pos(self):
        """Retourne (lat, lon) à la position courante par interpolation linéaire."""
        # trouver segment
        idx = np.searchsorted(self.cumdist, self.position) - 1
        idx = max(0, min(idx, len(self.path)-2))
        t = (self.position - self.cumdist[idx]) / (self.cumdist[idx+1] - self.cumdist[idx])
        lat = (1-t)*self.path[idx][0] + t*self.path[idx+1][0]
        lon = (1-t)*self.path[idx][1] + t*self.path[idx+1][1]
        return lat, lon
