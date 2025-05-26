# agents/car_agent.py

import random
import time
from mesa import Agent

class CarAgent(Agent):
    """Agent representing a car on the directed road graph,
    tracking real elapsed time per trip between respawns (skipping the initial spawn)."""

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
        self.desired_speed = speed_kmh * 1000 / 3600
        self.speed_m_s = self.desired_speed
        self.reaction_time = reaction_time
        self.max_deceleration = max_deceleration
        self.max_acceleration = max_acceleration
        self.extra_safety_distance = extra_safety_distance
        self.stop_gap = stop_gap

        # initial placement on a random directed edge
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

        # note: we do NOT start timing here to avoid startup overhead

    def _respawn(self):
        # compute and record actual elapsed trip time, but skip initial spawn
        now = time.perf_counter()
        if hasattr(self, "trip_start_real"):
            trip_time = now - self.trip_start_real
            self.model.completed_trips += 1
            self.model.total_trip_time += trip_time
        # start timing for the next trip
        self.trip_start_real = now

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
            left = L - self.dist_on_edge

            front = getattr(self, "front_agent", None)
            if front and getattr(front, "alive", False) and front.current_edge == self.current_edge:
                max_pos = front.dist_on_edge - self.stop_gap
                if self.dist_on_edge >= max_pos:
                    self._update_position()
                    self.speed_m_s = 0.0
                    break

            if left <= remain:
                sig = self.model.signals.get(v)
                if sig and sig["state"] == "red":
                    stop_pos = max(0.0, L - self.stop_gap)
                    if self.dist_on_edge < stop_pos:
                        self.dist_on_edge = stop_pos
                    self._update_position()
                    self.speed_m_s = 0.0
                    break

            move = min(remain, left)
            if front and getattr(front, "alive", False) and front.current_edge == self.current_edge:
                max_move = (front.dist_on_edge - self.stop_gap) - self.dist_on_edge
                move = min(move, max(0.0, max_move))
                if move <= 0:
                    self._update_position()
                    self.speed_m_s = 0.0
                    break

            self.dist_on_edge += move
            remain -= move

            if abs(self.dist_on_edge - L) < 1e-8:
                succ = list(G.successors(v))
                if not succ:
                    self._respawn()
                    continue
                w = random.choice(succ)
                self.current_edge = (v, w)
                self.dist_on_edge = 0.0

            self._update_position()

    def adjust_speed(self):
        front = getattr(self, "front_agent", None)
        v = self.speed_m_s
        dt = self.model.dt

        if front and getattr(front, "alive", False):
            dist = front.dist_on_edge - self.dist_on_edge
            reaction_dist = v * self.reaction_time
            braking_dist = v * v / (2 * self.max_deceleration)
            travel_dist = v * dt
            safe_distance = (
                reaction_dist
                + braking_dist
                + travel_dist
                + self.extra_safety_distance
            )
            if dist <= safe_distance:
                dv = self.max_deceleration * dt
                self.speed_m_s = max(0.0, v - dv)
                return

        if v < self.desired_speed:
            dv = self.max_acceleration * dt
            self.speed_m_s = min(self.desired_speed, v + dv)
