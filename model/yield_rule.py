# model/yield_rule.py

import math
from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent

class YieldRule(TrafficRule):
    """
    Enforces give-way (yield) behavior:
      - Non-priority car within PRE_THRESHOLD before the sign must stop
        if any priority car is within PRE_THRESHOLD before OR POST_THRESHOLD
        after the sign.
    """
    PRE_THRESHOLD = 30.0    # meters before sign
    POST_THRESHOLD = 1.0    # meters after sign

    def __init__(self, model):
        super().__init__(model)
        self.osm_map = model.osm_map

        # Build sign info list
        self.sign_infos = []
        for lat, lon in self.osm_map.yield_signs:
            sign_node = self.osm_map._find_nearest_node(lat, lon)
            incoming = list(self.osm_map.in_adj.get(sign_node, []))
            outgoing = list(self.osm_map.dir_adj.get(sign_node, []))
            if not incoming or not outgoing:
                continue

            # pick main outgoing branch
            out_node = outgoing[0]
            sign_coord = self.osm_map.nodes[sign_node][:2]
            out_coord  = self.osm_map.nodes[out_node][:2]

            # classify incoming into priority vs non-priority by turn angle
            angle_list = []
            for in_node in incoming:
                in_coord = self.osm_map.nodes[in_node][:2]
                # compute angle between (in→sign) and (sign→out)
                v1 = (in_coord[0] - sign_coord[0], in_coord[1] - sign_coord[1])
                v2 = (out_coord[0] - sign_coord[0], out_coord[1] - sign_coord[1])
                dot = v1[0]*v2[0] + v1[1]*v2[1]
                n1 = math.hypot(*v1); n2 = math.hypot(*v2)
                cosang = max(-1.0, min(1.0, dot/(n1*n2))) if n1 and n2 else 1.0
                ang = math.degrees(math.acos(cosang))
                angle_list.append((ang, in_node))
            angle_list.sort(key=lambda x: x[0])

            # largest angle = straight = priority; smallest = sharp turn = non-priority
            priority_in     = angle_list[-1][1]
            non_priority_in = angle_list[0][1]

            pri_edge = (priority_in, sign_node)
            non_edge = (non_priority_in, sign_node)
            out_edge = (sign_node, out_node)

            self.sign_infos.append({
                'pri_edge': pri_edge,
                'non_edge': non_edge,
                'out_edge': out_edge,
            })

    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        # only apply to non-priority branch
        for info in self.sign_infos:
            if agent.current_edge != info['non_edge']:
                continue

            # remaining meters before sign
            u, v = info['non_edge']
            L   = self.osm_map.road_graph[u][v]['weight']
            rem = L - agent.dist_on_edge

            # if within PRE_THRESHOLD, check priority cars
            if rem <= self.PRE_THRESHOLD:
                for other in self.model.agents_by_type[CarAgent]:
                    if not getattr(other, 'alive', False):
                        continue

                    # priority incoming within PRE_THRESHOLD before sign
                    if other.current_edge == info['pri_edge']:
                        up, vp = info['pri_edge']
                        Lp   = self.osm_map.road_graph[up][vp]['weight']
                        remp = Lp - other.dist_on_edge
                        if remp <= self.PRE_THRESHOLD:
                            return 0.0

                    # outgoing within POST_THRESHOLD after sign
                    if other.current_edge == info['out_edge']:
                        dout = other.dist_on_edge
                        if dout <= self.POST_THRESHOLD:
                            return 0.0
            break

        return desired_move
