import random

class Pedestrian:
    def __init__(self, osm_map, speed_kmh=5):
        self.osm_map = osm_map
        self.speed_m_s = speed_kmh * 1000 / 3600
        # pick a random sidewalk segment
        edge = random.choice(list(osm_map.sidewalk_graph.edges))
        u, v = edge
        # randomly choose direction
        if random.random() < 0.5:
            self.current_edge = (u, v)
        else:
            self.current_edge = (v, u)

        self.path = [u, v]
        self.dist_on_edge = 0.0  # in meters
        self.alive = True

    def step(self, dt):
        d = self.speed_m_s * dt
        G = self.osm_map.sidewalk_graph

        while d > 0 and self.alive:
            u, v = self.current_edge
            edge_len = G[u][v]['weight']
            remaining = edge_len - self.dist_on_edge

            if d < remaining:
                self.dist_on_edge += d
                d = 0
            else:
                # arrived at node v
                d -= remaining
                self.dist_on_edge = 0
                # choose any incident edge at v (including backtracking)
                neighbors = list(G.neighbors(v))
                if not neighbors:
                    self.alive = False
                    break
                w = random.choice(neighbors)
                self.current_edge = (v, w)

        # compute current geographic position
        frac = self.dist_on_edge / G[self.current_edge[0]][self.current_edge[1]]['weight']
        lat1, lon1 = self.osm_map.nodes[self.current_edge[0]][:2]
        lat2, lon2 = self.osm_map.nodes[self.current_edge[1]][:2]

        self.lat = lat1 + (lat2 - lat1) * frac
        self.lon = lon1 + (lon2 - lon1) * frac
