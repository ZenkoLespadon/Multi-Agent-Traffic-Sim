# agents/car_agent.py

import random
from mesa import Agent

class CarAgent(Agent):
    """Agent representing a car on the directed road graph,
    always keeping a per-agent minimal gap to any stopped car or red light."""

    def __init__(
        self,
        model,
        speed_kmh: float = 50,
        reaction_time: float = 0.0,
        max_deceleration: float = 10.0,
        max_acceleration: float = 5.0,
        extra_safety_distance: float = 2.0,
        stop_gap: float = 5.5,  # minimal distance (m) to keep when stopped
    ):
        super().__init__(model)
        self.osm_map = model.osm_map
        self.desired_speed = speed_kmh * 1000 / 3600
        self.speed_m_s = self.desired_speed
        self.reaction_time = reaction_time
        self.max_deceleration = max_deceleration
        self.max_acceleration = max_acceleration
        self.extra_safety_distance = extra_safety_distance
        self.stop_gap = stop_gap

        # place on a random directed edge
        start = random.choice(list(self.osm_map.road_graph.nodes))
        succ = list(self.osm_map.road_graph.successors(start))
        if not succ:
            self.alive = False
            return
        end = random.choice(succ)
        self.current_edge = (start, end)
        L = self.osm_map.road_graph[start][end]["weight"]
        self.dist_on_edge = random.random() * L
        self.alive = True
        self._update_position()

    def _respawn(self):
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
        u, v = self.current_edge
        L = self.osm_map.road_graph[u][v]["weight"]
        frac = self.dist_on_edge / L
        lat1, lon1 = self.osm_map.nodes[u][:2]
        lat2, lon2 = self.osm_map.nodes[v][:2]
        self.lat = lat1 + (lat2 - lat1) * frac
        self.lon = lon1 + (lon2 - lon1) * frac

    def step(self):
        if not getattr(self, "alive", False):
            return

        remain = self.speed_m_s * self.model.dt
        G = self.osm_map.road_graph

        while remain > 0:
            u, v = self.current_edge
            L = G[u][v]["weight"]
            dist_to_end = L - self.dist_on_edge

            # compute available space before front car
            front = getattr(self, "front_agent", None)
            if front and getattr(front, "alive", False) and front.current_edge == self.current_edge:
                space_to_front = front.dist_on_edge - self.stop_gap - self.dist_on_edge
                available = max(0.0, space_to_front)
            else:
                available = dist_to_end

            # if red light at node v, also respect stop_gap before it
            sig = self.model.signals.get(v)
            if sig and sig["state"] == "red":
                stop_before_light = (L - self.stop_gap) - self.dist_on_edge
                available = min(available, max(0.0, stop_before_light))

            # how far we can move now
            move = min(remain, available)
            if move <= 0:
                # no space to move: stop
                self.speed_m_s = 0.0
                break

            # advance
            self.dist_on_edge += move
            remain -= move
            self._update_position()

            # if we reached the end exactly and still have remain, advance to new edge
            if abs(self.dist_on_edge - L) < 1e-8 and remain > 0:
                succ = list(G.successors(v))
                if not succ:
                    self._respawn()
                    break
                w = random.choice(succ)
                self.current_edge = (v, w)
                self.dist_on_edge = 0.0

    def adjust_speed(self):
        front = getattr(self, "front_agent", None)
        v = self.speed_m_s
        dt = self.model.dt

        if front and getattr(front, "alive", False):
            dist = front.dist_on_edge - self.dist_on_edge
            reaction_dist = v * self.reaction_time
            braking_dist = v * v / (2 * self.max_deceleration)
            travel_dist = v * dt
            safe_distance = reaction_dist + braking_dist + travel_dist + self.extra_safety_distance
            if dist <= safe_distance:
                dv = self.max_deceleration * dt
                self.speed_m_s = max(0.0, v - dv)
                return

        if v < self.desired_speed:
            dv = self.max_acceleration * dt
            self.speed_m_s = min(self.desired_speed, v + dv)
