import math
from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent

class YieldRule(TrafficRule):
    """
    Enforces give-way (yield) behavior:
      - Classify each sign into: priority incoming edge, non-priority incoming edge, outgoing edge
      - If a non-priority car is within 30m before the sign, it must stop when any priority car is within 30m before or after the sign.
    """
    def __init__(self, model):
        super().__init__(model)
        self.osm_map = model.osm_map
        self.threshold = 30.0  # meters before/after sign

        # Build sign info list
        self.sign_infos = []
        for lat, lon in self.osm_map.yield_signs:
            sign_node = self.osm_map._find_nearest_node(lat, lon)
            incoming = list(self.osm_map.in_adj.get(sign_node, []))
            outgoing = list(self.osm_map.dir_adj.get(sign_node, []))
            if not incoming or not outgoing:
                continue
            # choose main outgoing branch
            out_node = outgoing[0]

            # classify incoming into priority vs non-priority by angle
            sign_coord = self.osm_map.nodes[sign_node][:2]
            out_coord = self.osm_map.nodes[out_node][:2]
            angle_list = []
            for in_node in incoming:
                in_coord = self.osm_map.nodes[in_node][:2]
                # vectors
                v1 = (in_coord[0] - sign_coord[0], in_coord[1] - sign_coord[1])
                v2 = (out_coord[0] - sign_coord[0], out_coord[1] - sign_coord[1])
                dot = v1[0]*v2[0] + v1[1]*v2[1]
                n1 = math.hypot(*v1); n2 = math.hypot(*v2)
                cosang = max(-1.0, min(1.0, dot/(n1*n2))) if n1 and n2 else 1.0
                ang = math.degrees(math.acos(cosang))
                angle_list.append((ang, in_node))
            angle_list.sort(key=lambda x: x[0])
            # straight = largest angle -> priority, sharpest turn = smallest -> non-priority
            priority_in = angle_list[-1][1]
            non_priority_in = angle_list[0][1]

            # define edges
            pri_edge = (priority_in, sign_node)
            non_edge = (non_priority_in, sign_node)
            out_edge = (sign_node, out_node)

            self.sign_infos.append({
                'pri_edge': pri_edge,
                'non_edge': non_edge,
                'out_edge': out_edge,
            })

    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        """
        If agent is on a non-priority edge within threshold before sign, and any
        priority car is within threshold before OR after sign, then stop.
        Otherwise, no limit.
        """
        # only apply for cars on non-priority branches
        for info in self.sign_infos:
            if agent.current_edge == info['non_edge']:
                # distance remaining before sign
                u, v = info['non_edge']
                L = self.osm_map.road_graph[u][v]['weight']
                rem = L - agent.dist_on_edge
                if rem <= self.threshold:
                    # check any priority car
                    for other in self.model.agents_by_type[CarAgent]:
                        if not getattr(other, 'alive', False):
                            continue
                        # check prior incoming branch
                        if other.current_edge == info['pri_edge']:
                            up, vp = info['pri_edge']
                            Lp = self.osm_map.road_graph[up][vp]['weight']
                            remp = Lp - other.dist_on_edge
                            if remp <= self.threshold:
                                return 0.0
                        # check outgoing branch within threshold after sign
                        if other.current_edge == info['out_edge']:
                            # dist on outgoing measured from sign
                            dout = other.dist_on_edge
                            if dout <= self.threshold:
                                return 0.0
                break
        return desired_move
