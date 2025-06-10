import math
from agents.car_agent import CarAgent

CAR_LENGTH_M = 4.2

class CollisionAnalysis:
    """
    Encapsulates collision detection, immunity windows, and recording.
    """
    def __init__(self, model):
        self.model = model
        # immunity durations in ticks
        self.respawn_ticks = int(2.0 / model.dt)
        self.collision_ticks = int(1.0 / model.dt)

    def register_respawn(self, agent: CarAgent):
        """Mark agent as just respawned."""
        agent.respawn_step = self.model.steps

    def check_and_record(self, agent: CarAgent, front: CarAgent, gap: float) -> bool:
        """
        Return True if a collision is detected and recorded, otherwise False.
        Collision if on same edge, gap < CAR_LENGTH_M, not immune, and moving.
        """
        # same edge
        if agent.current_edge != front.current_edge:
            return False

        # compute immunity
        t_now = self.model.steps
        t1 = getattr(agent, 'respawn_step', -self.respawn_ticks)
        t2 = getattr(front, 'respawn_step', -self.respawn_ticks)
        immune_respawn = (t_now - t1) < self.respawn_ticks or (t_now - t2) < self.respawn_ticks

        tcol1 = getattr(agent, 'collision_step', -self.collision_ticks)
        tcol2 = getattr(front, 'collision_step', -self.collision_ticks)
        immune_collision = (t_now - tcol1) < self.collision_ticks or (t_now - tcol2) < self.collision_ticks

        # only count if moving
        moving = agent.speed_m_s > 0 or front.speed_m_s > 0

        if gap < CAR_LENGTH_M and not immune_respawn and not immune_collision and moving:
            # record collision
            self.model._collision_count += 1
            agent.collision_step = t_now
            front.collision_step = t_now
            return True
        return False
