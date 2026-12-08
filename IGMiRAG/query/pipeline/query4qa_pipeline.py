from ..config.query_config import QueryConfig
from ..utils.query_base import QueryBase


class Query4qaPipeline:

    def __init__(self, config: QueryConfig):
        # --------------------------------------------------------------------------------------------------------------
        self.config = config
        # --------------------------------------------------------------------------------------------------------------
        self.query_base = QueryBase(self.config)

    # ----------------------------------------------------------------------------------------------------------------------
    async def search_directly(self, queries: list):
        query_list = await self.query_base.get_query_list(queries)
        await self.query_base.queries_search_tasks(query_list)
        return query_list

    # ----------------------------------------------------------------------------------------------------------------------
    async def answer_directly(self, queries: list, type:str = 'qa'):
        query_list = await self.query_base.get_query_list(queries)
        await self.query_base.queries_search_tasks(query_list)
        if type == 'qa':
            query_prompt_list = [self.config.base_config.prompt_manager.answer4qa.format(info=query.retrieval_info,
                                                                     query=query.question) for query in query_list]
        elif type == 'AIGC':
            query_prompt_list = [self.config.base_config.prompt_manager.answer4AIGC.format(info=query.retrieval_info,
                                                                     query=query.question) for query in query_list]
        else:
            raise 'The type of evaluation is wrong!'
        answer_list = await self.query_base.LLM_answer_tasks(query_prompt_list)
        for query, answer in zip(query_list, answer_list):
            query.set_answer4qa(answer)
        return query_list