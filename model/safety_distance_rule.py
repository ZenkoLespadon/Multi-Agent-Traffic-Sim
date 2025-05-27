from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent

class SafetyDistanceRule(TrafficRule):
    """
    Enforces minimum safety distances between cars:
    - `stop_gap` always enforced
    - reaction + braking + travel + `extra_safety_distance` when moving
    """
    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        front = getattr(agent, 'front_agent', None)
        if not front or not getattr(front, 'alive', False):
            return desired_move

        if agent.current_edge != front.current_edge:
            return desired_move

        # Compute gap along edge
        gap = front.dist_on_edge - agent.dist_on_edge

        # Base required gap: always at least stop_gap
        required_gap = agent.stop_gap

        # If moving, include reaction, braking, travel, extra
        if agent.speed_m_s > 0:
            reaction = agent.speed_m_s * agent.reaction_time
            braking = (agent.speed_m_s ** 2) / (2 * agent.max_deceleration)
            travel = agent.speed_m_s * self.model.dt
            moving_required = reaction + braking + travel + agent.extra_safety_distance
            required_gap = max(required_gap, moving_required)

        # If current gap is less than required, no advance allowed
        if gap <= required_gap:
            return 0.0

        # Allow up to desired_move but never closer than required_gap
        max_allowed = gap - required_gap
        return min(desired_move, max_allowed)
