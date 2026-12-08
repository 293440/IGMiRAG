import traceback

from .pipeline.init_pipeline import InitPipeline
from .utils.query_param import QueryParam
from .. import IGMiConfig

class IGMiRAG_query:

    def __init__(self, config: IGMiConfig):
        # --------------------------------------------------------------------------------------------------------------
        self.config = config
        self.init_pipeline = InitPipeline(config)

    # query
    async def query(self, questions: str | list[str], query_param: QueryParam = None):
        # No.1
        if isinstance(questions, str):
            questions = [questions]
        # No.2
        try:
            results = await self.init_pipeline.query(questions, query_param)
            # No.3
            self.init_pipeline.query_config.save_query_record()
            return results
        except Exception as e:
            traceback.print_exc()
            self.config.console.print(f'[red]There is a exception happened while query: {e}.[/red]')