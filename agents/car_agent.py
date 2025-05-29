import random
from mesa import Agent

class CarAgent(Agent):
    """Agent representing a car on the directed road graph,
    with projected coordinates for efficient distance calculation."""

    def __init__(
        self,
        model,
        speed_kmh: float = 50,
        reaction_time: float = 0.0,
        max_deceleration: float = 10.0,
        max_acceleration: float = 5.0,
        extra_safety_distance: float = 2.0,
        stop_gap: float = 5.5,
    ):
        super().__init__(model)
        self.osm_map = model.osm_map
        # speed settings
        self.desired_speed = speed_kmh * 1000 / 3600  # m/s
        self.speed_m_s = self.desired_speed
        self.reaction_time = reaction_time
        self.max_deceleration = max_deceleration
        self.max_acceleration = max_acceleration
        self.extra_safety_distance = extra_safety_distance
        self.stop_gap = stop_gap

        # place on a random edge
        start = random.choice(list(self.osm_map.road_graph.nodes))
        succ = list(self.osm_map.road_graph.successors(start))
        if not succ:
            self.alive = False
            return
        end = random.choice(succ)
        self.current_edge = (start, end)

        # position along the edge
        length = self.osm_map.road_graph[start][end]["weight"]
        self.dist_on_edge = random.random() * length
        self.alive = True
        # compute both geographic and projected positions
        self._update_position()

    def _respawn(self):
        """Send car to a new source node when it reaches a dead end."""
        G = self.osm_map.road_graph
        sources = [n for n in G.nodes if G.in_degree(n) == 0 and G.out_degree(n) > 0]
        if not sources:
            self.alive = False
            return
        start = random.choice(sources)
        succ = list(G.successors(start))
        end = random.choice(succ)
        self.current_edge = (start, end)
        self.dist_on_edge = 0.0
        self.alive = True
        self._update_position()

    def _update_position(self):
        """Interpolate geographic and projected coordinates from dist_on_edge fraction."""
        u, v = self.current_edge
        L = self.osm_map.road_graph[u][v]["weight"]
        frac = self.dist_on_edge / L
        # geographic coords
        lat1, lon1 = self.osm_map.nodes[u][:2]
        lat2, lon2 = self.osm_map.nodes[v][:2]
        self.lat = lat1 + (lat2 - lat1) * frac
        self.lon = lon1 + (lon2 - lon1) * frac
        # projected coords (meters)
        x1, y1 = self.osm_map.xy_nodes[u]
        x2, y2 = self.osm_map.xy_nodes[v]
        self.x = x1 + (x2 - x1) * frac
        self.y = y1 + (y2 - y1) * frac

    def _advance(self, move: float):
        """
        Advance along the current edge by up to `move` meters,
        handle edge transitions and respawn.
        """
        if move <= 0 or not getattr(self, 'alive', False):
            return
        G = self.osm_map.road_graph
        u, v = self.current_edge
        L = G[u][v]["weight"]
        remaining = L - self.dist_on_edge

        if move < remaining:
            self.dist_on_edge += move
        else:
            # travel to the end node
            self.dist_on_edge = L
            succ = list(G.successors(v))
            if not succ:
                self._respawn()
                return
            w = random.choice(succ)
            self.current_edge = (v, w)
            leftover = move - remaining
            self.dist_on_edge = 0.0
            # recursively advance leftover distance
            self._advance(leftover)

        # update both geographic and projected positions
        self._update_position()

    def step(self):
        """Called each tick: compute allowed move via RuleEngine and advance."""
        if not getattr(self, "alive", False):
            return
        # desired distance this tick
        desired = self.speed_m_s * self.model.dt
        # compute allowed move considering rules
        allowed = self.model.rule_engine.compute_move(self, desired)
        # perform the move
        self._advance(allowed)
