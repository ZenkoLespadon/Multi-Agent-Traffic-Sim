# traffic/rules/red_light.py


from agents.car_agent import CarAgent
from model.traffic_rule import TrafficRule


class RedLightRule(TrafficRule):
    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        # if we're on the same edge and about to cross a red-light node
        u, v = agent.current_edge
        G = self.model.osm_map.road_graph
        length = G[u][v]['weight']
        dist_to_node = length - agent.dist_on_edge

        sig = self.model.signals.get(v)
        if sig and sig['state'] == 'red' and desired_move >= dist_to_node:
            # stop `stop_gap` meters before the node
            stop_pos = max(0.0, length - agent.stop_gap)
            return max(0.0, stop_pos - agent.dist_on_edge)
        return desired_move
