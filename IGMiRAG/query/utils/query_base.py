import asyncio

from IGMiRAG.query.component.query import Query
from IGMiRAG.query.config.query_config import QueryConfig
from IGMiRAG.query.utils.query_factory import QueryFactory
from IGMiRAG.query.utils.search_base import SearchBase

# ----------------------------------------------------------------------------------------------------------------------
class QueryBase:

    def __init__(self, config:QueryConfig):
        # --------------------------------------------------------------------------------------------------------------
        self.config = config
        # --------------------------------------------------------------------------------------------------------------
        self.query_factory = QueryFactory(self.config)
        self.search_base = SearchBase(self.config)

    async def get_query_list(self, queries:list[str]):
        self.config.tracker.set(len(queries), 'Get Optimized Queries List')
        query_list = await asyncio.gather(
            *[self.query_factory.get_query('Q.'+query, self.config.queries_lookup) for query in queries]
        )
        self.config.tracker.close()
        return query_list

    # ------------------------------------------------------------------------------------------------------------------
    async def queries_answer_tasks(self, query_list:list[Query]):
        tasks = []
        for query in query_list:
            if query.answer is None:
                tasks.append(self.search_base.answer_async(query))
        self.config.tracker.set(len(tasks), 'Answer for Queries List')
        await asyncio.gather(*tasks)
        self.config.tracker.close()

    async def queries_search_tasks(self,query_list:list[Query]):
        tasks = []
        for query in query_list:
            if query.retrieval_list is None:
                tasks.append(self.search_base.search_async(query))
        self.config.tracker.set(len(tasks), 'Retrieve & PABD for Queries List')
        await asyncio.gather(*tasks)
        self.config.tracker.close()

    # ------------------------------------------------------------------------------------------------------------------
    async def LLM_answer_tasks(self, query_prompt_list):
        self.config.tracker.set(len(query_prompt_list), 'LLM answer for Queries List')
        tasks = []
        for query_prompt in query_prompt_list:
            tasks.append(self.LLM_answer(query_prompt))
        answer_list = await asyncio.gather(*tasks)
        self.config.tracker.close()
        return answer_list

    async def LLM_answer(self, query_prompt):
        answer = await self.config.API_client({'query': query_prompt})
        self.config.tracker.update()
        return answer
