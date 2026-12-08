from ..component.query import Query
from ..config.query_config import QueryConfig
from ...utils.hypergraph_operator import split_string_by_multi_markers


class QueryFactory:

    def __init__(self, config:QueryConfig):
        # --------------------------------------------------------------------------------------------------------------
        self.config = config

# ----------------------------------------------------------------------------------------------------------------------
    async def get_query(self, question: str, queries_lookup: list[Query]):
        query = Query(question)
        if query.hash_id in queries_lookup:
            query = queries_lookup[query.hash_id]
            self.config.tracker.update()
            return query
        query = await self.decompose4query(query.question)
        query = self.Query_Engine(query)
        query.question = question
        self.config.tracker.update()
        return query

# ----------------------------------------------------------------------------------------------------------------------
    async def decompose4query(self, query: str):
        prompt = self.config.base_config.prompt_manager.decompose4query
        query = prompt.format(query=query)
        json_format = self.config.base_config.prompt_manager.decompose4query_json
        response = await self.config.base_config.API_client(
            {'query': query, 'response_format': json_format})
        if response is None:
            print(query, response)
        return response['query']

# ----------------------------------------------------------------------------------------------------------------------
    def Query_Engine(self, query_response: dict):
        question = query_response['question']
        question = question if question.startswith('Q.') else 'Q.'+question
        rewrite_question = query_response['rewrite_question']
        key_entities = query_response['key_entities']
        key_entities = split_string_by_multi_markers(key_entities,[',','|','[',']'])
        keywords = query_response['keywords']
        keywords = split_string_by_multi_markers(keywords,[',','|','[',']'])
        layer = query_response['target_layer']
        matching_score = query_response['matching_score']
        depth = query_response['semantic_depth']
        query = Query(question, rewrite_question, key_entities, keywords, int(layer), int(matching_score), int(depth),
                      self.config.base_config, self.config.id_to_text, self.config.id_to_type, self.config.id_to_attribute, self.config.id_to_description)
        return query
