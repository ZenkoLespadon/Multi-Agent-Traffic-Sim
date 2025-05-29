# model/safety_distance_rule.py

from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent

class SafetyDistanceRule(TrafficRule):
    """
    Enforces minimum safety distances between cars,
    and adjusts their speed (deceleration/acceleration).
    """
    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        dt = self.model.dt
        v = agent.speed_m_s

        # Pré-calcul des distances de sécurité
        reaction = v * agent.reaction_time
        braking = (v ** 2) / (2 * agent.max_deceleration) if agent.max_deceleration > 0 else 0.0
        travel = v * dt
        safe_distance = reaction + braking + travel + agent.extra_safety_distance

        front = getattr(agent, "front_agent", None)
        # Cas où un agent devant existe et est sur la même voie
        if front and getattr(front, "alive", False) and agent.current_edge == front.current_edge:
            gap = front.dist_on_edge - agent.dist_on_edge

            # 1) Ajustement de la vitesse
            if gap <= safe_distance:
                dv = agent.max_deceleration * dt
                agent.speed_m_s = max(0.0, v - dv)
            elif v < agent.desired_speed:
                dv = agent.max_acceleration * dt
                agent.speed_m_s = min(agent.desired_speed, v + dv)

            # 2) Calcul du pas maximal pour respecter la distance stop_gap
            required_gap = max(agent.stop_gap, safe_distance)
            if gap <= required_gap:
                return 0.0
            return min(desired_move, gap - required_gap)

        # Aucun agent devant ou sur une autre voie → on peut accélérer si sous la vitesse désirée
        if v < agent.desired_speed:
            dv = agent.max_acceleration * dt
            agent.speed_m_s = min(agent.desired_speed, v + dv)

        # Pas de contrainte particulière
        return desired_move
