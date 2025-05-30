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

        front = getattr(agent, 'front_agent', None)
        if front and front.alive:
            # conversion lat/lon → pixel une seule fois
            px1, py1 = self.model.renderer.geo_to_pixel(agent.lat, agent.lon)
            px2, py2 = self.model.renderer.geo_to_pixel(front.lat, front.lon)

            # distance en pixels
            dx_px = px1 - px2
            dy_px = py1 - py2

            # convertit en mètres
            gap = math.hypot(dx_px, dy_px) * self.model.m_per_px

            # puis le reste de ta logique inchangé
            dt = self.model.dt
            v = agent.speed_m_s
            reaction = v * agent.reaction_time
            braking = (v * v) / (2 * agent.max_deceleration) if agent.max_deceleration > 0 else 0.0
            safe_buffer = reaction + braking + v * dt + agent.extra_safety_distance

            if gap <= safe_buffer:
                agent.speed_m_s = max(0.0, v - agent.max_deceleration * dt)
            elif v < agent.desired_speed:
                agent.speed_m_s = min(agent.desired_speed, v + agent.max_acceleration * dt)

            required = max(agent.stop_gap, safe_buffer)
            if gap <= required:
                return 0.0
            return min(desired_move, gap - required)

        # sinon accélère si possible
        if agent.speed_m_s < agent.desired_speed:
            agent.speed_m_s = min(agent.desired_speed, agent.speed_m_s + agent.max_acceleration * self.model.dt)

        return desired_move

