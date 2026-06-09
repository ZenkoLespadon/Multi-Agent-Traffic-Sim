import math
import random
from mesa import Agent


class CarAgent(Agent):
    """
    Base car class: handles placement, kinematics, braking/acceleration,
    slipping on ice, etc.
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

        # Desired and current speed
        self.desired_speed = speed_kmh * 1000.0 / 3600.0
        self.speed_m_s = self.desired_speed

        # Personality parameters (defaults for “ResponsibleCar”)
        self.reaction_time = reaction_time
        self.max_deceleration = max_deceleration
        self.max_acceleration = max_acceleration
        self.extra_safety_distance = extra_safety_distance

        # Ice awareness (set later by model using ice_awareness_chance)
        self.aware_of_ice = False

        # Internal state
        self.slip_ticks_remaining = 0
        self.accel_ticks = 0

        self.impatient_prob = 0.0

        # Place on a random edge
        start = random.choice(list(self.osm_map.road_graph.nodes))
        succ = list(self.osm_map.road_graph.successors(start))
        if not succ:
            self.alive = False
            return
        end = random.choice(succ)
        self.current_edge = (start, end)
        length = self.osm_map.road_graph[start][end]["weight"]
        self.dist_on_edge = random.random() * length
        self.alive = True
        self._update_position()

    def _respawn(self):
        """
        Send car to a new source node when it reaches a dead end.
        If none found, the agent is removed.
        """
        G = self.osm_map.road_graph
        # Collect all source nodes (no incoming, at least one outgoing)
        sources = [n for n in G.nodes if G.in_degree(n) == 0 and G.out_degree(n) > 0]
        if not sources:
            self.alive = False
            return

        # Shuffle sources for randomness
        random.shuffle(sources)

        for start in sources:
            successors = list(G.successors(start))
            random.shuffle(successors)
            # Try each outgoing edge
            for end in successors:
                # Compute spawn position at start node
                self.current_edge = (start, end)
                self.dist_on_edge = 0.0
                self._update_position()

                # Found a free edge: mark alive and exit
                self.alive = True
                self.model.collision_analysis.register_respawn(self)
                # Record respawn step for any future logic
                self.respawn_step = self.model.steps
                return

        # If no eligible edge found, remove agent permanently
        self.alive = False

    def _update_position(self):
        u, v = self.current_edge
        L = self.osm_map.road_graph[u][v]["weight"]
        frac = self.dist_on_edge / L

        lat1, lon1 = self.osm_map.nodes[u][:2]
        lat2, lon2 = self.osm_map.nodes[v][:2]
        self.lat = lat1 + (lat2 - lat1) * frac
        self.lon = lon1 + (lon2 - lon1) * frac

        x1, y1 = self.osm_map.xy_nodes[u]
        x2, y2 = self.osm_map.xy_nodes[v]
        self.x = x1 + (x2 - x1) * frac
        self.y = y1 + (y2 - y1) * frac

    def _advance(self, move: float):
        if move <= 0 or not getattr(self, "alive", False):
            return

        G = self.osm_map.road_graph
        u, v = self.current_edge
        L = G[u][v]["weight"]
        remaining = L - self.dist_on_edge

        if move < remaining:
            self.dist_on_edge += move
        else:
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
        dt = self.model.dt
        v_old = self.speed_m_s
        if dt <= 0:
            return

        a_needed = 2.0 * (allowed_distance - v_old * dt) / (dt * dt)

        decel_cap = self.max_deceleration
        if self.model.traffic_scenario == "icy_road":
            if self.slip_ticks_remaining > 0:
                decel_cap = self.max_deceleration * 0.3
                self.slip_ticks_remaining -= 1
            else:
                if random.random() < 1:
                    slip_duration = random.randint(1, 5)
                    self.slip_ticks_remaining = slip_duration - 1
                    decel_cap = self.max_deceleration * 0.3

        a = max(a_needed, -decel_cap)
        v_new = max(0.0, v_old + a * dt)
        move = v_old * dt + 0.5 * a * dt * dt

        self.speed_m_s = v_new
        self.accel_ticks = 0
        self._advance(move)

    def accelerate(self):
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
        """Default step: brake or accelerate according to rules."""
        if not getattr(self, "alive", False):
            return
        max_desired_move = self.desired_speed * self.model.dt
        allowed_move = self.model.rule_engine.compute_move(self, max_desired_move)
        desired_move = self.speed_m_s * self.model.dt

        if desired_move > allowed_move:
            self.brake(allowed_move)
        else:
            self.accelerate()

        # Impatient overshoot
        if random.random() < self.impatient_prob:
            overshoot = 0.1 * self.desired_speed * self.model.dt
            self._advance(overshoot)

class ResponsibleCar(CarAgent):
    """
    “Normal” driving: hérite sans changement.
    """
    # Ice awareness: 50% chance to notice ice
    ice_awareness_chance = 0
    pass

class HurriedCar(CarAgent):
    """
    Drives faster, brakes less, more slipping, occasional overspeed.
    """
    ice_awareness_chance = 0
    slip_probability = 1

    overspeed_chance = 0.05
    safety_buffer_multiplier = 1.5

    def __init__(self, model):
        # initialize with 60 km/h, keep default max_acceleration for l’instant
        super().__init__(model, speed_kmh=60)
        # now self.max_acceleration existe, on l’augmente de 50%
        self.max_acceleration *= 1.5

    def brake(self, allowed_distance: float):
        """Copy of CarAgent.brake but with higher slip_probability."""
        dt = self.model.dt
        v_old = self.speed_m_s
        if dt <= 0:
            return

        a_needed = 2.0 * (allowed_distance - v_old * dt) / (dt * dt)
        decel_cap = self.max_deceleration

        if self.model.traffic_scenario == "icy_road":
            if self.slip_ticks_remaining > 0:
                decel_cap *= 0.3
                self.slip_ticks_remaining -= 1
            else:
                if random.random() < self.slip_probability:
                    slip_duration = random.randint(1, 5)
                    self.slip_ticks_remaining = slip_duration - 1
                    decel_cap *= 0.3

        a = max(a_needed, -decel_cap)
        v_new = max(0.0, v_old + a * dt)
        move = v_old * dt + 0.5 * a * dt * dt

        self.speed_m_s = v_new
        self.accel_ticks = 0
        self._advance(move)

    def accelerate(self):
        """Use base ramp-up, then occasionally overspeed."""
        super().accelerate()
        if random.random() < self.overspeed_chance:
            self.speed_m_s *= 1.1

class DistractedCar(CarAgent):
    """
    Delays actual braking by 3 ticks, then brakes normally.
    """
    ice_awareness_chance = 0.3
    brake_delay_ticks = 0

    def __init__(self, model):
        super().__init__(model)
        self._brake_delay_counter = 3

    def brake(self, allowed_distance: float):
        # If we haven't waited brake_delay_ticks yet, skip braking
        if self._brake_delay_counter < self.brake_delay_ticks:
            self._brake_delay_counter += 1
            self.accelerate()
        else:
            # now actually brake, then reset counter
            super().brake(allowed_distance)
            self._brake_delay_counter = 0

