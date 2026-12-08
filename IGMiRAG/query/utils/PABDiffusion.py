from collections import defaultdict

from typing import Dict


class PABDiffusion:
    def __init__(self, config):
        self.config = config
        self.HHHG = self.config.HHHG
        self.id_to_layer = self.config.id_to_layer
        self.layer_threshold_value = {
            1: 0.5,
            2: 0.5,
            3: 0.4,
        }
        self.neighbor_cache = defaultdict(lambda: defaultdict(list))
        self.preference_factor = defaultdict(lambda: defaultdict(int))
        self.gamma = 0.2

    # ------------------------------------------------------------------------------------------------------------------
    def get_layer_filtered_neighbors(self, node_id: str):
        """Dynamic neighbor cache with layer filtering (single-pass traversal)"""
        if node_id not in self.neighbor_cache:
            # 单次遍历完成层分类
            higher, lower = [], []
            if self.HHHG.has_vertex(node_id):
                raw_neighbors = self.HHHG.get_nbr_v_of_vertex(node_id)
                node_layer = self.id_to_layer[node_id]
                for neighbor in raw_neighbors:
                    neighbor_layer = self.id_to_layer[neighbor]
                    if neighbor_layer > node_layer:
                        higher.append(neighbor)
                    elif neighbor_layer < node_layer:
                        lower.append(neighbor)
            self.neighbor_cache[node_id] = {'higher': higher, 'lower': lower}
        return self.neighbor_cache[node_id]

    # ------------------------------------------------------------------------------------------------------------------
    def steep_then_flat(self, x, xo=0.0, gamma=1.0, k=1.0):
        """
        Input: x ∈ [0, ∞)  Output: ∈ [0, 1]
        k > 0 controls the steepness: the higher k↑, the steeper; the lower k↓, the gentler.
        When x ≈ 1/k, 90% of the jump is completed, and then it gradually increases slowly and approaches 1 over a long period.
        """
        return 1 - 1 / (1 + k * (x - xo) ** gamma)

    def get_preference_factor(self, hot_count: int, type: str):
        """Dynamic neighbor cache with layer filtering (single-pass traversal)"""
        if hot_count not in self.preference_factor:
            self.preference_factor[hot_count]['forward'] = self.steep_then_flat(hot_count, xo=0.5, gamma=2.0, k=2.0) # 前向
            self.preference_factor[hot_count]['backward'] = self.steep_then_flat(hot_count, xo=0.5, gamma=2.0, k=1.0) # 逆流
        return self.preference_factor[hot_count][type]

    # ------------------------------------------------------------------------------------------------------------------

    def __call__(self, anchors_RRF: Dict[str, float], layer: int = 1, max_iter: int = 0) -> dict[
        str, float]:
        """
            Preference-Aware Bidirectional Diffusion
        """
        # ==================== initialization phase ====================
        current_RRF = defaultdict(float, anchors_RRF)
        active_nodes = set(anchors_RRF.keys())

        # Record the list of node IDs for each layer | Initialize the upper and lower adjacent nodes of the existing nodes
        layer2id = defaultdict(list)
        for v in active_nodes:
            layer2id[self.id_to_layer[v]].append(v)
            self.get_layer_filtered_neighbors(v)

        # Threshold bias
        threshold_bias = 0.0
        # ==================== major cycle ====================
        i = 0
        while i < max_iter:
            new_RRF = current_RRF.copy()
            forward_new = defaultdict(set)
            backward_new = defaultdict(set)

            hot_count_dict = defaultdict(lambda: defaultdict(int))
            def get_hot_count(center_vertex:str, RRF_current:float, active_nodes:set, type:str):
                if center_vertex not in hot_count_dict or type not in hot_count_dict[center_vertex]:
                    hot_count_dict[center_vertex][type] = 0
                    nbr_vertices = self.get_layer_filtered_neighbors(center_vertex)[type]
                    for vertex in nbr_vertices:
                        if vertex in active_nodes and current_RRF[vertex] > RRF_current:
                            hot_count_dict[center_vertex][type] += 1
                return hot_count_dict[center_vertex][type]

            # Forward：H -> N | L -> N
            for layer_c in [3, 2]:
                for c in layer2id[layer_c]:
                    c_RRF = current_RRF[c]
                    nbr_v = self.get_layer_filtered_neighbors(c)['lower']
                    for v in nbr_v:
                        v_current = current_RRF[v]
                        if c_RRF <= v_current:
                            continue
                        hot_count = get_hot_count(v, v_current, active_nodes, 'higher')
                        if hot_count > 0:
                            preference_factor = self.get_preference_factor(hot_count, 'forward')
                            transfer = (c_RRF - v_current) * (preference_factor * self.gamma)
                            new_RRF[v] += transfer

                            if v not in active_nodes:
                                forward_new[self.id_to_layer[v]].add(v)

            if forward_new:
                for lyr, nodes in forward_new.items():
                    layer2id[lyr].extend(nodes)
                    active_nodes.update(nodes)
            else:
                threshold_bias = min(threshold_bias + 0.1, 0.5)

            current_RRF = new_RRF.copy()

            # Backward：E -> L | E -> H
            for layer_v in [1, 3]:
                for v in layer2id[layer_v]:
                    if not self.HHHG.has_vertex(v):
                        continue
                    v_RRF = current_RRF[v]
                    nbr_c = self.get_layer_filtered_neighbors(v)['higher']
                    for c in nbr_c:
                        c_current = current_RRF.get(c, 0)
                        if v_RRF <= c_current:
                            continue

                        nbr_v = self.get_layer_filtered_neighbors(c)['lower']
                        hot_count = get_hot_count(c, c_current, active_nodes, 'lower')

                        c_layer = self.id_to_layer[c]
                        threshold = self.layer_threshold_value[c_layer] - threshold_bias
                        if c_layer == layer:
                            threshold -= 0.05

                        proportion = hot_count / len(nbr_v)
                        if proportion > threshold:
                            preference_factor = self.get_preference_factor(hot_count, 'backward')
                            transfer = (v_RRF - c_current) * (preference_factor * 0.5 + proportion ** 2 * 0.5)*self.gamma
                            new_RRF[c] += transfer
                            if c not in active_nodes:
                                backward_new[c_layer].add(c)

            # Update reverse vertices
            if backward_new:
                threshold_bias = max(threshold_bias - 0.10, 0) # Noise suppression, and it returns to the original threshold at 0.
                for lyr, nodes in backward_new.items():
                    layer2id[lyr].extend(nodes)
                    active_nodes.update(nodes)
            else:
                threshold_bias = min(threshold_bias + 0.15, 0.5) # Power enhancement
                i -= 1

            current_RRF = new_RRF
            if not forward_new and not backward_new and threshold_bias == 0.5:

                break

            i += 1

        return dict(current_RRF)