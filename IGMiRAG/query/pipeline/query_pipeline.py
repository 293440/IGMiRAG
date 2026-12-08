from ..config.query_config import QueryConfig
from ..utils.query_base import QueryBase


class QueryPipeline:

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
    async def answer_directly(self, queries: list):
        query_list = await self.query_base.get_query_list(queries)
        await self.query_base.queries_answer_tasks(query_list)
        return query_list