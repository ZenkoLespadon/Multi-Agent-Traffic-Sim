# agents/car_agent.py

import random
from mesa import Agent


class CarAgent(Agent):
    """Agent representing a car on the directed road graph.
    Handles braking and acceleration logic inside the agent.
    """

    def __init__(
        self,
        model,
        speed_kmh: float = 50,
        reaction_time: float = 1.0,
        max_deceleration: float = 10.0,
        max_acceleration: float = 5.0,
        extra_safety_distance: float = 5.5,
    ):
        super().__init__(model)
        self.osm_map = model.osm_map

        # Convert desired speed from km/h to m/s
        self.desired_speed = speed_kmh * 1000.0 / 3600.0
        # Current speed (m/s)
        self.speed_m_s = self.desired_speed
        self.reaction_time = reaction_time
        self.max_deceleration = max_deceleration
        self.max_acceleration = max_acceleration
        self.extra_safety_distance = extra_safety_distance

        # Awareness of ice (set by model if scenario icy_road)
        self.aware_of_ice = False
        # Number of ticks remaining during which braking power is reduced
        self.slip_ticks_remaining = 0

        # Counter for consecutive acceleration ticks to ramp up smoothly
        self.accel_ticks = 0

        # Place the car on a random edge of the road graph
        start = random.choice(list(self.osm_map.road_graph.nodes))
        succ = list(self.osm_map.road_graph.successors(start))
        if not succ:
            self.alive = False
            return
        end = random.choice(succ)
        self.current_edge = (start, end)

        # Random initial position along that edge
        length = self.osm_map.road_graph[start][end]["weight"]
        self.dist_on_edge = random.random() * length
        self.alive = True

        # Compute initial geographic and projected coordinates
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

        # Geographic coordinates (latitude, longitude)
        lat1, lon1 = self.osm_map.nodes[u][:2]
        lat2, lon2 = self.osm_map.nodes[v][:2]
        self.lat = lat1 + (lat2 - lat1) * frac
        self.lon = lon1 + (lon2 - lon1) * frac

        # Projected coordinates (meters)
        x1, y1 = self.osm_map.xy_nodes[u]
        x2, y2 = self.osm_map.xy_nodes[v]
        self.x = x1 + (x2 - x1) * frac
        self.y = y1 + (y2 - y1) * frac

    def _advance(self, move: float):
        """
        Advance along the current edge by up to `move` meters,
        handle edge transitions and respawn at dead ends.
        """
        if move <= 0 or not getattr(self, "alive", False):
            return

        G = self.osm_map.road_graph
        u, v = self.current_edge
        L = G[u][v]["weight"]
        remaining = L - self.dist_on_edge

        if move < remaining:
            self.dist_on_edge += move
        else:
            # Travel to the end node
            self.dist_on_edge = L
            succ = list(G.successors(v))
            if not succ:
                self._respawn()
                return
            w = random.choice(succ)
            self.current_edge = (v, w)
            leftover = move - remaining
            self.dist_on_edge = 0.0
            self._advance(leftover)

        self._update_position()

    def brake(self, allowed_distance: float):
        """
        Brake so that the car moves exactly `allowed_distance` this tick,
        applying up to max_deceleration. Updates speed and advances position.
        In icy_road scenario, slipping lasts between 1 and 5 ticks with reduced braking.
        """
        dt = self.model.dt
        v_old = self.speed_m_s

        if dt <= 0:
            return

        # Solve for required deceleration:
        #   v_old * dt + 0.5 * a * dt^2 = allowed_distance
        a_needed = 2.0 * (allowed_distance - v_old * dt) / (dt * dt)

        # Determine deceleration cap
        decel_cap = self.max_deceleration
        if self.model.scenario == "icy_road":
            if self.slip_ticks_remaining > 0:
                # Currently slipping: reduced deceleration
                decel_cap = self.max_deceleration * 0.3
                self.slip_ticks_remaining -= 1
            else:
                # Chance to start slipping for a random duration between 1 and 5 ticks
                if random.random() < 0.1:
                    # Choose slip duration (in ticks) and include current tick
                    slip_duration = random.randint(1, 5)
                    # Subtract 1 because current tick uses reduced decel
                    self.slip_ticks_remaining = slip_duration - 1
                    decel_cap = self.max_deceleration * 0.3

        # Cap actual deceleration
        a = max(a_needed, -decel_cap)

        # Compute new speed
        v_new = max(0.0, v_old + a * dt)
        # Compute distance traveled under deceleration
        move = v_old * dt + 0.5 * a * dt * dt

        self.speed_m_s = v_new
        self.accel_ticks = 0  # reset ramp if braking
        self._advance(move)

    def accelerate(self):
        """
        Accelerate with a ramp: first tick gentle, then ramp up to max_acceleration.
        Updates speed and advances position based on kinematic equations.
        """
        dt = self.model.dt
        v_old = self.speed_m_s

        self.accel_ticks += 1
        ramp_duration = 5
        ramp_factor = min(self.accel_ticks / ramp_duration, 1.0)
        a = self.max_acceleration * ramp_factor

        v_new = min(self.desired_speed, v_old + a * dt)
        move = v_old * dt + 0.5 * a * dt * dt

        self.speed_m_s = v_new
        self._advance(move)

    def step(self):
        """
        Called each tick: determine how far we could move if we accelerated,
        then compare current speed to that limit. This ensures that even
        a fully stopped car will check its rules against desired_speed.
        """
        if not getattr(self, "alive", False):
            return

        # Compute how far we could move this tick at DESIRED_SPEED
        max_desired_move = self.desired_speed * self.model.dt
        allowed_move = self.model.rule_engine.compute_move(self, max_desired_move)

        # Compute actual desired move based on current speed
        desired_move = self.speed_m_s * self.model.dt

        if desired_move > allowed_move:
            # Need to brake
            self.brake(allowed_move)
        else:
            # Safe to accelerate
            self.accelerate()
