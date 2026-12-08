import json
from collections import defaultdict
from typing import Dict, List, Tuple, Any
import numpy as np

from IGMiRAG.query.component.retrieval import Retrieval
from IGMiRAG.query.config.query_config import QueryConfig
from IGMiRAG.query.utils.PABDiffusion import PABDiffusion


class SearchFactory:

    def __init__(self, config:QueryConfig):
        # --------------------------------------------------------------------------------------------------------------
        self.config = config
        self.PABD = PABDiffusion(config)
        # --------------------------------------------------------------------------------------------------------------

    # ------------------------------------------------------------------------------------------------------------------
    def get_anchors_RRF(self, retrieval: Retrieval):

        global_hnsw_RRF = retrieval.global_id_to_hnsw_RRF
        local_hnsw_RRF = retrieval.local_id_to_hnsw_RRF
        acc_RRF = retrieval.id_to_acc_RRF
        anchor_RRF = {}

        for src, label in (('global', global_hnsw_RRF), ('local', local_hnsw_RRF), ('acc', acc_RRF)):
            for id, score in label.items():
                if src != 'acc':
                    if id not in self.config.description_to_id:
                        continue
                key = id if src == 'acc' else self.config.description_to_id[id]
                anchor_RRF[key] = score + anchor_RRF.get(key, 0)
                if key not in retrieval.unique_search_list:
                    retrieval.search_list.append(key)
                    retrieval.unique_search_list.add(key)
        return anchor_RRF

    # ------------------------------------------------------------------------------------------------------------------
    def anchor2text_mapping(self, new_anchor_RRF: Dict[str, float]) -> dict[
        str, float]:
        text_RRF = {}
        for id, score in new_anchor_RRF.items():
            text_ids = self.config.mapper.get(id, 'text_hash_id')
            text_ids = json.loads(text_ids)
            if not text_ids:
                continue
            text_num = len(text_ids)
            for text_id in text_ids:
                text_RRF[text_id] = text_RRF.get(text_id, 0) + score / text_num
        return text_RRF

    # ------------------------------------------------------------------------------------------------------------------
    def post_process_anchor_top_k(self, anchor_RRF: dict[str, float], retrieval: Retrieval, anchor_top_k: int = 0) -> dict[str, float]:
        filter_anchor_RRF = {}
        anchor_num = anchor_top_k if anchor_top_k != 0 else self.config.base_config.cross_node
        addition_node = 0
        for vertex in anchor_RRF:
            if self.config.id_to_description[vertex] is None:
                continue
            filter_anchor_RRF[vertex] = anchor_RRF[vertex]
            if vertex not in retrieval.unique_search_list:
                retrieval.search_list.append(vertex)
                retrieval.unique_search_list.add(vertex)
                addition_node += 1
            if addition_node >= anchor_num:
                break
        return filter_anchor_RRF

    # ------------------------------------------------------------------------------------------------------------------
    def post_process_text_top_k(self, text_RRF: dict[str, float], retrieval: Retrieval, text_top_k: int = 0):
        text_num = text_top_k if text_top_k != 0 else self.config.base_config.cross_node
        vertices = []
        addition_node = 0
        for vertex in text_RRF:
            addition_node += 1
            retrieval.search_list.append(vertex)
            vertices.append((vertex, text_RRF[vertex]))
            retrieval.unique_search_list.add(vertex)
            if addition_node >= text_num:
                break