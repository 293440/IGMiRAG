import asyncio
import traceback

from .. import IGMiConfig

class LLM_query:

    def __init__(self, config: IGMiConfig):
        # --------------------------------------------------------------------------------------------------------------
        self.config = config

    # query
    async def query(self, questions: str | list[str]):
        if isinstance(questions, str):
            questions = [questions]
        try:
            results = await self.query_llm(questions)
            return results
        except Exception as e:
            traceback.print_exc()
            self.config.console.print(f'[red]There is a exception happened while query: {e}.[/red]')

    # ------------------------------------------------------------------------------------------------------------------
    async def query_llm(self, questions:str|list[str]):
        if isinstance(questions, str):
            questions = [questions]
        llm_prompt = """
---Goal---
You are an intelligent assistant. Please think about the provided question and then answer it.

---Example---
 -input-
 Question: When was Neville A. Stanton's employer founded?
 -output-
 Thought: The employer of Neville A. Stanton is University of Southampton. The University of Southampton was founded in 1862.
 Answer: 1862.

---Query---
 -input-
 Question: {query}
 Your response start after "Thought: ", where you will methodically break down the reasoning process, illustrating how you arrive at conclusions.
 Conclude with "Answer: " to present a concise, definitive response, devoid of additional elaborations.
 -output-
"""
        query_prompt_list = [llm_prompt.format(query=question) for question in
                             questions]
        answer_list = await self.LLM_answer_tasks(query_prompt_list)
        return answer_list

    # ------------------------------------------------------------------------------------------------------------------
    async def LLM_answer_tasks(self, query_prompt_list):
        tasks = []
        for query_prompt in query_prompt_list:
            tasks.append(self.LLM_answer(query_prompt))
        answer_list = await asyncio.gather(*tasks)
        return answer_list

    async def LLM_answer(self, query_prompt):
        answer = await self.config.API_client({'query': query_prompt})
        return answer