import random

from mesa import Agent


class CarAgent(Agent):
    """Agent voiture sur le graphe routier"""
    def __init__(self, model, speed_kmh=50):
        super().__init__(model)
        self.osm_map = model.osm_map
        self.speed_m_s = speed_kmh * 1000/3600
        start = random.choice(list(self.osm_map.road_graph.nodes))
        succ = list(self.osm_map.road_graph.successors(start))
        if not succ:
            self.alive = False
            return
        end = random.choice(succ)
        self.current_edge = (start, end)
        length = self.osm_map.road_graph[start][end]['weight']
        self.dist_on_edge = random.random() * length
        self.alive = True
        self._update_position()

    def _respawn(self):
        """
        Respawn the car only at a source node (in_degree==0) of the directed road graph.
        """
        G = self.osm_map.road_graph

        # 1. Find all source nodes (no incoming edges) that actually have outgoing edges
        sources = [
            node for node in G.nodes
            if G.in_degree(node) == 0 and G.out_degree(node) > 0
        ]
        if not sources:
            # nowhere valid to spawn
            self.alive = False
            return

        # 2. Pick a random source and one of its successors
        start = random.choice(sources)
        succ = list(G.successors(start))
        end = random.choice(succ)

        # 3. Place car exactly at the very start of that edge
        self.current_edge = (start, end)
        self.dist_on_edge = 0.0
        self.alive = True
        self._update_position()

    def _update_position(self):
        u, v = self.current_edge
        length = self.osm_map.road_graph[u][v]['weight']
        frac = self.dist_on_edge / length
        lat1, lon1 = self.osm_map.nodes[u][:2]
        lat2, lon2 = self.osm_map.nodes[v][:2]
        self.lat = lat1 + (lat2 - lat1) * frac
        self.lon = lon1 + (lon2 - lon1) * frac

    def step(self):
        if not getattr(self, 'alive', False):
            return
        remain = self.speed_m_s * self.model.dt
        G = self.osm_map.road_graph
        while remain > 0:
            u, v = self.current_edge
            edge_len = G[u][v]['weight']
            left = edge_len - self.dist_on_edge
            if remain < left:
                self.dist_on_edge += remain
                remain = 0
            else:
                remain -= left
                succ = list(G.successors(v))
                if not succ:
                    self._respawn()
                    continue
                w = random.choice(succ)
                self.current_edge = (v, w)
                self.dist_on_edge = 0.0
            self._update_position()
