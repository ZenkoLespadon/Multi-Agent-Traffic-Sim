# model/safety_distance_rule.py

import math
from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent
from model.yield_rule import YieldRule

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


class SafetyDistanceRule(TrafficRule):
    """
    Enforces minimum safety distances between cars,
    using projected coordinates for efficient computations,
    with exceptions for priority edges.
    Takes into account icy_road scenario: aware drivers increase extra safety distance.
    """

    def __init__(self, model):
        super().__init__(model)
        # Cache yield sign information
        self.yield_infos = YieldRule(model).sign_infos
        self.post_threshold = YieldRule.POST_THRESHOLD

    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        # 1) Exception if agent is on a priority edge or just exited a yield sign
        for info in self.yield_infos:
            if agent.current_edge == info["pri_edge"]:
                return desired_move
            if agent.current_edge == info["out_edge"] and agent.dist_on_edge <= self.post_threshold:
                return desired_move

        # 2) Find the car immediately in front on the same direction
        front = getattr(agent, "front_agent", None)
        if front and front.alive:
            # Convert geographic coords to pixel coords (once per tick)
            px1, py1 = self.model.renderer.geo_to_pixel(agent.lat, agent.lon)
            px2, py2 = self.model.renderer.geo_to_pixel(front.lat, front.lon)

            # Distance in pixels
            dx_px = px1 - px2
            dy_px = py1 - py2
            # Convert pixel distance to meters
            gap = math.hypot(dx_px, dy_px) * self.model.m_per_px

            # Compute kinematic thresholds
            dt = self.model.dt
            v = agent.speed_m_s
            reaction = v * agent.reaction_time
            braking = (v * v) / (2.0 * agent.max_deceleration) if agent.max_deceleration > 0 else 0.0

            # Determine extra safety distance:
            extra = agent.extra_safety_distance
            if self.model.traffic_scenario == "icy_road" and getattr(agent, "aware_of_ice", False):
                # Aware drivers double their extra safety distance on ice
                extra = extra * 2.0

            safe_buffer = reaction + braking + v * dt + extra

            # Required distance before we must be fully stopped
            required = safe_buffer

            # If actual gap is too small, cannot move forward
            if gap <= required:
                return 0.0

            # Otherwise, allow up to gap - required
            return min(desired_move, gap - required)

        # 3) No car in front => free to go at desired_move
        return desired_move
