from .qa4eval_prompt import answer4qa_prompt, answer4AIGC_prompt
from .text_decomposition import text_decomposition_prompt, text_continue_decomposition_prompt, text_if_loop_decomposition_prompt
from .json_format import text_decomposition, if_loop_decomposition, decompose4query_json
from .translation import translate_prompt
from .decompose import decompose4query
from .answer import answer_prompt
from ...LLM.LLM_state import get_api_client


API_request = get_api_client()

class prompt_manager():
    
    def __init__(self, language:str):
        self.language = language
        
    @property
    def text_decomposition(self):
        match self.language:
            case 'English':
                return text_decomposition_prompt
            case _:
                return self.translate(text_decomposition_prompt)


    @property
    def text_continue_decomposition(self):
        match self.language:
            case 'English':
                return text_continue_decomposition_prompt
            case _:
                return self.translate(text_continue_decomposition_prompt)

    @property
    def text_if_loop_decomposition_prompt(self):
        match self.language:
            case 'English':
                return text_if_loop_decomposition_prompt
            case _:
                return self.translate(text_if_loop_decomposition_prompt)

    @property
    def decompose4query(self):
        match self.language:
            case 'English':
                return decompose4query
            case _:
                return self.translate(decompose4query)

    @property
    def answer(self):
        match self.language:
            case 'English':
                return answer_prompt
            case _:
                return self.translate(answer_prompt)

    @property
    def answer4qa(self):
        match self.language:
            case 'English':
                return answer4qa_prompt
            case _:
                return self.translate(answer4qa_prompt)

    @property
    def answer4AIGC(self):
        match self.language:
            case 'English':
                return answer4AIGC_prompt
            case _:
                return self.translate(answer4AIGC_prompt)

    def translate(self,prompt:str):
        prompt = translate_prompt.format(language = self.language, prompt = prompt)
        input_dict = {'prompt':prompt}
        response = API_request.request(input_dict)
        return response
    
    @property
    def text_decomposition_json(self):
        return text_decomposition

    @property
    def if_loop_decomposition_json(self):
        return if_loop_decomposition

    @property
    def decompose4query_json(self):
        return decompose4query_json