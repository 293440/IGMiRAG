import json
from collections import defaultdict

from .unit import Unit_base
from ...storage import genid
from ...utils.readable_index import text_unit_index

text_unit_index_counter = text_unit_index()

def pack_history_messages(*args: str):
    roles = ["user", "assistant"]
    return [
        {"role": roles[i % 2], "content": content} for i, content in enumerate(args) #if content is not None
    ]

class Text_unit(Unit_base):
    def __init__(self, raw_context:str = None,hash_id:str = None,human_readable_id:int = None):
        self.raw_context = raw_context
        self._hash_id = hash_id
        self._human_readable_id = human_readable_id
        
    @property
    def hash_id(self):
        if not self._hash_id:
            self._hash_id = genid([self.raw_context],"sha256")
        return self._hash_id
    
    @property
    def human_readable_id(self):
        if not self._human_readable_id:
            self._human_readable_id = text_unit_index_counter.increment()
        return self._human_readable_id
    
    async def text_decomposition(self, config, max_loop_iter: int = 0) -> None:

        cache_path = config.text_decomposition_path # The saved path after decomposition

        prompt = config.prompt_manager.text_decomposition.format(input_text=self.raw_context)
        json_format = config.prompt_manager.text_decomposition_json

        input_data = {'query':prompt,'response_format':json_format}
        meta_data = {'text_hash_id':self.hash_id,'text_id':self.human_readable_id}

        # Initial extraction results
        response = await config.API_client(input_data, cache_path=config.LLM_error_cache, meta_data=meta_data)
        while response is None:
            response = await config.API_client(input_data, cache_path=config.LLM_error_cache, meta_data=meta_data)

        if response == 'Error cached':
            config.tracker.update()
            return None
        config.tracker.half_update()
        # --------------------------------------------------------------------------------------------------------------
        # If you wants to use historical conversation messages for extraction and supplementation
        if max_loop_iter != 0:
            if response is None:
                response = {'Output': 'Failed to extract. Please try again.'}
            continue_prompt = config.prompt_manager.text_continue_decomposition
            if_loop_decomposition_prompt = config.prompt_manager.text_if_loop_decomposition_prompt # Determine whether to continue the loop
            if_loop_json_format = config.prompt_manager.if_loop_decomposition_json
            # ----------------------------------------------------------------------------------------------------------
            for i in range(max_loop_iter):
                response_str = json.dumps(response, ensure_ascii=False)
                history_messages = pack_history_messages(prompt, response_str)
                input_data = {'query': continue_prompt, 'history_messages': history_messages, 'response_format': json_format}
                response_addition = await config.API_client(input_data, cache_path=config.LLM_error_cache,
                                                   meta_data=meta_data)
                while response_addition is None:
                    response_addition = await config.API_client(input_data, cache_path=config.LLM_error_cache,
                                                   meta_data=meta_data)

                if response_addition == 'Error cached' or response_addition is None:
                    break

                # ------------------------------------------------------------------------------------------------------
                # Merge the newly extracted results with the existing merged results
                merged = defaultdict(list)
                for d in (response.get('Output'), response_addition.get('Output')):
                    for k, v in d.items():
                        if not isinstance(v, list):
                            continue
                        merged[k].extend(v)
                response = {"Output": dict(merged)}
                # ------------------------------------------------------------------------------------------------------
                if i == max_loop_iter - 1:
                    break
                # ------------------------------------------------------------------------------------------------------
                # Determine whether to continue the process of extracting data
                response_str = json.dumps(response, ensure_ascii=False)
                history_messages = pack_history_messages(prompt, response_str)
                input_data = {'query': if_loop_decomposition_prompt, 'history_messages': history_messages,
                              'response_format': if_loop_json_format}
                if_loop_result = config.API_client.request(input_data)
                if_loop_result = if_loop_result.get('if_loop').strip().strip('"').strip("'").lower()
                if if_loop_result != "yes":
                    break
        # --------------------------------------------------------------------------------------------------------------
        with open(cache_path, 'a',encoding='utf-8') as f:
            data = {**meta_data,'response':response}
            f.write(json.dumps(data,ensure_ascii=False)+'\n')
        config.tracker.half_update()