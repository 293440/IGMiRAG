from typing import List, Tuple, Any

import numpy as np

from IGMiRAG.query.component.query import Query
from IGMiRAG.query.component.retrieval import Retrieval
from IGMiRAG.query.config.query_config import QueryConfig
from IGMiRAG.query.utils.search_factory import SearchFactory

# 先统一 round 精度，再按（分数升，id 升）排序
def stable_result(results):
    lst = [(round(d, 5), i) for d, i in results]
    return sorted(lst, key=lambda x: (x[0], x[1]))


class SearchBase:

    def __init__(self, config:QueryConfig):
        # --------------------------------------------------------------------------------------------------------------
        self.config = config
        # --------------------------------------------------------------------------------------------------------------
        self.search_factory = SearchFactory(config)



# ----------------------------------------------------------------------------------------------------------------------
    async def search_async(self, query: Query):
        if query.retrieval_list is not None:
            return
        retrieval = Retrieval()
        # embedding for question
        query_question = query.rewrite_question if query.rewrite_question is not None else query.question
        query_embedding = np.array(self.config.embedding_client.request(query_question), dtype=np.float32)
        """
            global semantic retrieval
        """
        G_TopK = min(int(self.config.base_config.base_top_k * (6 - query.matching_score) / 6) + self.config.base_config.min_top_k, 10)
        HNSW_results = self.config.hnsw_layer[0].search(query_embedding,
                                        HNSW_results=G_TopK)
        retrieval.global_HNSW_results_with_distance = list(HNSW_results)
        """
            local semantic retrieval
        """
        L_TopK = int(self.config.base_config.base_top_k * query.matching_score / 6)
        HNSW_results = self.config.hnsw_layer[query.layer].search(query_embedding,
                                               HNSW_results=L_TopK)
        retrieval.local_HNSW_results_with_distance = list(HNSW_results)
        """
            BM25 based on KE and QI
        """
        key_points = list(set(query.key_entities) | set(query.keywords))
        accurate_results = self.accurate_search(key_points)
        retrieval.accurate_results_with_proportion = accurate_results
        """
            RRF_score calculation
        """
        anchors_RRF = self.search_factory.get_anchors_RRF(retrieval)

        """
            Adaptive Mining
            1. Obtain the scores of anchors after multi-level propagation
            2. Map the anchors scores back to semantic text chunks in reverse
            3. Sort the semantic vertices, and select the top-k
        """
        new_RRF = self.search_factory.PABD(anchors_RRF, query.layer, query.depth)
        sorted_new_RRF = dict(
            sorted(new_RRF.items(), key=lambda x: (-x[1], x[0]))
        )

        filter_RRF = self.search_factory.post_process_anchor_top_k(sorted_new_RRF, retrieval, query.unit_top_k)

        text_RRF_1 = self.search_factory.anchor2text_mapping(anchors_RRF)
        text_RRF_2 = self.search_factory.anchor2text_mapping(filter_RRF)
        text_keys = text_RRF_1.keys() | text_RRF_2.keys()
        text_RRF = {k: text_RRF_1.get(k, 0) * 0.8 + text_RRF_2.get(k, 0) * 0.2 for k in text_keys} # The diffused text_RRF_2 is used as the correction term.
        text_RRF = dict(
            sorted(text_RRF.items(), key=lambda x: (-x[1],x[0]))
        )
        self.search_factory.post_process_text_top_k(text_RRF, retrieval, query.text_top_k)  # Obtain the retrieval results

        query.set_retrieval_list(retrieval.search_list)
        self.config.tracker.update()

# ----------------------------------------------------------------------------------------------------------------------
    def accurate_search(self, key_entities: List[str]) -> list[tuple[str, float]]:
        accurate_results = []
        ids = self.config.accurate_id_to_text.keys()
        key_entities = [entity.strip().lower() for entity in key_entities]
        for i,id in enumerate(ids):
            score = self.config.bm25.score(i, key_entities)
            if score > 0:
                accurate_results.append((id, score))
        accurate_results.sort(key=lambda x: x[1], reverse=True)
        return accurate_results

# ----------------------------------------------------------------------------------------------------------------------
    async def answer_async(self, query: Query):
        if query.retrieval_list is None:
            await self.search_async(query)

        query_prompt = self.config.base_config.prompt_manager.answer.format(info=query.retrieval_info,
                                                                     query=query.question)
        answer = await self.config.API_client({'query': query_prompt})
        query.set_answer(answer)
        self.config.tracker.update()



    