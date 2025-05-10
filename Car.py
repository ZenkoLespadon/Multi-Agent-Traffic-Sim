import numpy as np

class Car:
    def __init__(self, route_node_ids, nodes_dict, speed=0.001):
        """
        route_node_ids : liste d'IDs de nœuds OSM
        nodes_dict     : self.nodes issu de OSMMap
        speed          : fraction de route parcourue par étape
        """
        coords = [nodes_dict[n][0:2] for n in route_node_ids if n in nodes_dict]
        self.path = np.array(coords)  # [[lat,lon],…]
        deltas = np.diff(self.path, axis=0)
        dists = np.hypot(deltas[:,0], deltas[:,1])
        self.cumdist = np.concatenate(([0], np.cumsum(dists)))
        self.total = self.cumdist[-1]
        self.speed = speed
        self.position = 0.0

    def step(self):
        """Avance d'une unité de speed (boucle à la fin)."""
        self.position = (self.position + self.speed) % self.total

    def get_pos(self):
        """Position courante (lat, lon)."""
        return self.get_pos_at(self.position)

    def get_pos_at(self, position):
        """Position au long du trajet, pour n’importe quelle 'position'."""
        # boucler
        pos = position % self.total
        idx = np.searchsorted(self.cumdist, pos) - 1
        idx = max(0, min(idx, len(self.path)-2))
        t = (pos - self.cumdist[idx]) / (self.cumdist[idx+1] - self.cumdist[idx])
        lat = (1-t)*self.path[idx][0] + t*self.path[idx+1][0]
        lon = (1-t)*self.path[idx][1] + t*self.path[idx+1][1]
        return lat, lon

    def get_heading_vector(self, delta=None):
        """
        Renvoie le vecteur direction (dlat, dlon) en prenant un petit
        offset sur la position. delta en distance le long de la route.
        """
        if delta is None:
            delta = self.speed * 2  # un petit pas en avant
        lat1, lon1 = self.get_pos()
        lat2, lon2 = self.get_pos_at(self.position + delta)
        return lat2 - lat1, lon2 - lon1
