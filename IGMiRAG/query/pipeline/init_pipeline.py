import traceback

from .query4qa_pipeline import Query4qaPipeline
from .record_pipeline import RecordPipeline
from ..component import Query
from ..config.query_config import QueryConfig
from ..utils.query_param import QueryParam
from .query_pipeline import QueryPipeline

from ... import IGMiConfig


class InitPipeline:

    def __init__(self, config:IGMiConfig):
        # --------------------------------------------------------------------------------------------------------------
        self.base_config = config
        self.query_param = None
        self.query_config = QueryConfig(self.base_config)
        # --------------------------------------------------------------------------------------------------------------
        # pipelines
        self.query_pipeline = QueryPipeline(self.query_config)
        self.query4qa_pipeline = Query4qaPipeline(self.query_config)
        self.record_pipeline = RecordPipeline(self.query_config)
        # --------------------------------------------------------------------------------------------------------------
        # query group
        self.queries = self.query_config.queries
        self.queries_lookup = self.query_config.queries_lookup
        # --------------------------------------------------------------------------------------------------------------
        # normal mode
        self._search = None
        self._answer = None
        # --------------------------------------------------------------------------------------------------------------
        # eval mode
        self._search4qa = None
        self._answer4qa = None
        # --------------------------------------------------------------------------------------------------------------
        self.opt_mode = None

    # ------------------------------------------------------------------------------------------------------------------
    def set(self, query_param:QueryParam):
        self.query_param = query_param
        self.query_config.set_query_param(query_param)
        self.record_pipeline.reset()

    # ------------------------------------------------------------------------------------------------------------------
    def reset(self):
        # Define all the attribute names that need to be reset
        attributes_to_reset = [
            '_search', '_answer',
            '_search4qa', '_answer4qa',
            '_new_questions', '_new_queries', 'opt_mode'
        ]
        for attr in attributes_to_reset:
            setattr(self, attr, None)

    # ------------------------------------------------------------------------------------------------------------------
    @property
    def new_questions(self):
        return self._new_questions

    @property
    def new_queries(self):
        return self._new_queries
    # ------------------------------------------------------------------------------------------------------------------


    # ------------------------------------------------------------------------------------------------------------------
    async def search(self):
        if self._search is None:
            queries = await self.query_pipeline.search_directly(self.new_questions)
            self._search = [query.retrieval_info for query in queries]
            self._new_queries = queries
        return self._search

    async def answer(self):
        if self._answer is None:
            queries = await self.query_pipeline.answer_directly(self.new_questions)
            self._answer = [query.answer for query in queries]
            self._new_queries = queries
        return self._answer


    # ----------------------------------------------------------------------------------------------------------------------
    async def search4qa(self):
        if self._search4qa is None:
            queries = await self.query4qa_pipeline.search_directly(self.new_questions)
            self._search4qa = [query.retrieval_info for query in queries]
            self._new_queries = queries
        return self._search4qa

    async def answer4qa(self):
        if self._answer4qa is None:
            queries = await self.query4qa_pipeline.answer_directly(self.new_questions, self.query_param.eval_param.type)
            self._answer4qa = [query.answer4qa for query in queries]
            self._new_queries = queries
        return self._answer4qa

    # ------------------------------------------------------------------------------------------------------------------
    # Obtain the corresponding query_handler for the mode
    async def get_handler(self):
        mode = self.query_param.mode
        is_eval = self.query_param.is_eval

        # 构建多层映射
        mapping = {
            True: {
                'search': self.search4qa,
                'answer': self.answer4qa
            },
            False: {
                'search': self.search,
                'answer': self.answer
            }
        }

        try:
            func = mapping[is_eval][mode]
            try:
                return await func()
            except Exception as e:
                traceback.print_exc()
                self.base_config.console.print(
                    f'[red]An error occurred during the query process: {e}[/red]'
                )
                return None
        except KeyError:
            self.base_config.console.print(
                '[red]The query params are incorrect, and the pipeline cannot be initiated[/red]'
            )
            return None
    # ------------------------------------------------------------------------------------------------------------------
    async def query_end_func(self):
        match self.opt_mode:
            case 'no_optimize':
                return
            case 'record':
                # record: Include the new_queries, but do not make any modifications to the original knowledge base.
                await self.record_pipeline.record(self.new_queries)

# ----------------------------------------------------------------------------------------------------------------------
    # Perform the corresponding query operation based on the user's mode
    async def query_by_mode(self, questions:list[str]):
        self._new_questions = questions
        query_handler = await self.get_handler()
        # ===========================================================
        total_token = 0
        for i, query in enumerate(self._new_queries):
            token = query.retrieval_tokens
            total_token += token
        avg_token = total_token / len(self._new_queries)
        print(f"---total tokens of retrieval content：{total_token}，avg. token：{avg_token}---")
        # ===========================================================
        await self.query_end_func()
        self.reset()
        if query_handler:
            return query_handler
        else:
            raise ValueError("Unsupported combination of parameters")

    # ------------------------------------------------------------------------------------------------------------------
    async def query(self, questions:str|list[str], query_param:QueryParam = None):
        if isinstance(questions, str):
            questions = [questions]
        self.opt_mode = query_param.opt_mode
        if query_param is not None:
            self.set(query_param)
        else:
            if self.query_param is None:
                raise 'The query_param for query_config is not set!'
        return await self.query_by_mode(questions)