import math

# Bearing alignment threshold (degrees)
ANGLE_THRESHOLD = 45.0

def calculate_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Compute forward azimuth (bearing) from point 1 to point 2 in degrees [0,360).
    """
    φ1 = math.radians(lat1)
    φ2 = math.radians(lat2)
    Δλ = math.radians(lon2 - lon1)
    x = math.sin(Δλ) * math.cos(φ2)
    y = math.cos(φ1) * math.sin(φ2) - math.sin(φ1) * math.cos(φ2) * math.cos(Δλ)
    θ = math.degrees(math.atan2(x, y))
    return (θ + 360) % 360


def angle_difference(b1: float, b2: float) -> float:
    """
    Smallest difference between two bearings in degrees [0,180].
    """
    d = abs(b1 - b2) % 360
    return d if d <= 180 else 360 - d

from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent
from model.yield_rule import YieldRule
from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent
from model.yield_rule import YieldRule

# Bearing alignment threshold (degrees)
ANGLE_THRESHOLD = 45.0

class SafetyDistanceRule(TrafficRule):
    """
    Enforces minimum safety distances between cars,
    and adjusts their speed (deceleration/acceleration),
    using projected coordinates for efficient computations,
    with exceptions for priority edges.
    """
    def __init__(self, model):
        super().__init__(model)
        # cache yield info
        self.yield_infos = YieldRule(model).sign_infos
        self.post_threshold = YieldRule.POST_THRESHOLD

    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        # 0) Exceptions from yield signs
        for info in self.yield_infos:
            if agent.current_edge == info['pri_edge']:
                return desired_move
            if agent.current_edge == info['out_edge'] and agent.dist_on_edge <= self.post_threshold:
                return desired_move

        # 1) Compute safety buffer distances
        dt = self.model.dt
        v = agent.speed_m_s
        reaction = v * agent.reaction_time
        braking = (v * v) / (2 * agent.max_deceleration) if agent.max_deceleration > 0 else 0.0
        travel = v * dt
        safe_buffer = reaction + braking + travel + agent.extra_safety_distance

        # 2) Check front agent
        front = getattr(agent, 'front_agent', None)
        if front and getattr(front, 'alive', False):
            # Euclidean gap using projected coords
            dx = agent.x - front.x
            dy = agent.y - front.y
            gap = math.hypot(dx, dy)

            # Adjust speed
            if gap <= safe_buffer:
                dv = agent.max_deceleration * dt
                agent.speed_m_s = max(0.0, v - dv)
            elif v < agent.desired_speed:
                dv = agent.max_acceleration * dt
                agent.speed_m_s = min(agent.desired_speed, v + dv)

            # Enforce minimum stop_gap
            required = max(agent.stop_gap, safe_buffer)
            if gap <= required:
                return 0.0
            return min(desired_move, gap - required)

        # 3) No front agent: accelerate if below desired
        if v < agent.desired_speed:
            dv = agent.max_acceleration * dt
            agent.speed_m_s = min(agent.desired_speed, v + dv)

        return desired_move
