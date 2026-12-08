from ..component.query import Query
from ..config.query_config import QueryConfig


class RecordPipeline:

    def __init__(self, config:QueryConfig):
        # --------------------------------------------------------------------------------------------------------------
        self.config = config
        self.queries = self.config.queries
        self.queries_lookup = self.config.queries_lookup

    def reset(self):
        self.queries = self.config.queries
        self.queries_lookup = self.config.queries_lookup

# ----------------------------------------------------------------------------------------------------------------------
    async def record(self, new_queries:list[Query]):
        self.new_queries = new_queries
        await self.update_queries()
        self.new_queries = None

# ----------------------------------------------------------------------------------------------------------------------
    async def update_queries(self):
        new_queries = [query for query in self.new_queries if query.hash_id not in self.queries_lookup]
        for query in new_queries:
            if query.hash_id not in self.queries_lookup:
                self.queries_lookup[query.hash_id] = query
                self.queries.append(query)