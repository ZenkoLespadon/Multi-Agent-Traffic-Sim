import random
from mesa import Agent

class PedestrianAgent(Agent):
    """Agent piéton sur le graphe de trottoirs"""
    def __init__(self, model, speed_kmh=5):
        super().__init__(model)
        self.osm_map = model.osm_map
        self.speed_m_s = speed_kmh * 1000/3600
        edge = random.choice(list(self.osm_map.sidewalk_graph.edges))
        u, v = edge
        if random.random() < 0.5:
            self.current_edge = (u, v)
        else:
            self.current_edge = (v, u)
        self.dist_on_edge = 0.0
        self.alive = True
        # position calculée lors du step

    def step(self):
        dt = self.model.dt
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
                d -= remaining
                self.dist_on_edge = 0
                neigh = list(G.neighbors(v))
                if not neigh:
                    self.alive = False
                    break
                w = random.choice(neigh)
                self.current_edge = (v, w)
        frac = self.dist_on_edge / G[self.current_edge[0]][self.current_edge[1]]['weight']
        lat1, lon1 = self.osm_map.nodes[self.current_edge[0]][:2]
        lat2, lon2 = self.osm_map.nodes[self.current_edge[1]][:2]
        self.lat = lat1 + (lat2 - lat1) * frac
        self.lon = lon1 + (lon2 - lon1) * frac