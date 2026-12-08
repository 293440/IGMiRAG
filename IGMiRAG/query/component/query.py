import copy
import json

from .unit import Unit_base
from ...config import IGMiConfig
from ...config.IGMi_config import query_index_counter
from ...storage import genid

def extract_after_tag(s: str) -> str | None:
    s = s.strip()
    if s.startswith('<') and s.endswith('>') and s.count('<') == 1 and s.count('>') == 1:
        return None
    _, _, content = s.partition('>')
    return content if content and content != 'None' else None

class Query(Unit_base):

    def __init__(self, question: str, rewrite_question:str = "", key_entities:list = None, keywords:list = None, layer:int = 1, matching_score:int = 1, depth:int = 1,
                 config:IGMiConfig = None, id_to_text = None, id_to_type = None, id_to_attribute = None, id_to_description = None,
                 retrieval_list:list = None, answer:str = None,
                 human_readable_id:int = None):
        # --------------------------------------------------------------------------------------------------------------
        # config
        self.config = config
        self.id_to_text = id_to_text
        self.id_to_type = id_to_type
        self.id_to_attribute = id_to_attribute
        self.id_to_description = id_to_description
        # --------------------------------------------------------------------------------------------------------------
        # basic attributes of query
        self.question = question
        self.rewrite_question = rewrite_question
        self.key_entities = key_entities
        self.keywords = keywords
        self.layer = layer # 默认为1层，用于分层判断
        self.matching_score = matching_score
        self.depth = depth # 默认为1跳
        # --------------------------------------------------------------------------------------------------------------
        # basic attributes of retrieval
        self._unit_top_k = None
        self._text_top_k = None
        # --------------------------------------------------------------------------------------------------------------
        self.retrieval_list = copy.copy(retrieval_list)  # Store the "search_list" of Retrieval
        self._content_list = None # [(text, hash_id)]
        self._retrieval_info = None # Structured prompt
        self.answer = answer
        # --------------------------------------------------------------------------------------------------------------
        # The final answers for the QA assessment will not be saved.
        self.answer4qa = None
        # --------------------------------------------------------------------------------------------------------------
        # Basic Object Properties
        self._hash_id = None
        self._human_readable_id = human_readable_id

    # ------------------------------------------------------------------------------------------------------------------
    # After downloading the query, there are still some initial operations that need to be performed.
    def init_query(self, config, id_to_type, id_to_text, id_to_attribute, id_to_description):
        self.config = config
        self.id_to_type = id_to_type
        self.id_to_text = id_to_text
        self.id_to_attribute = id_to_attribute
        self.id_to_description = id_to_description

    # ------------------------------------------------------------------------------------------------------------------
    @property
    def unit_top_k(self):
        if self._unit_top_k is None:
            self._unit_top_k = self.config.unit_top_k * self.depth
        return self._unit_top_k

    @property
    def text_top_k(self):
        if self._text_top_k is None:
            self._text_top_k = self.config.text_top_k * self.depth
        return self._text_top_k

    # ------------------------------------------------------------------------------------------------------------------
    @property
    def hash_id(self):
        if not self._hash_id:
            self._hash_id = genid([self.question], "sha256")
        return self._hash_id

    @property
    def human_readable_id(self):
        if not self._human_readable_id:
            self._human_readable_id = query_index_counter.increment()
        return self._human_readable_id

    # ------------------------------------------------------------------------------------------------------------------
    def set_retrieval_list(self, retrieval_list):
        self.retrieval_list = retrieval_list

    def set_answer(self, answer):
        self.answer = answer

    def set_answer4qa(self, answer4qa):
        self.answer4qa = answer4qa
    # ------------------------------------------------------------------------------------------------------------------
    # Obtain structured retrieval content
    @property
    def retrieval_info(self):
        if self._retrieval_info is None:
            self._retrieval_info = self.types_info(self.retrieval_content_list())
        return self._retrieval_info

    # Return the list of query contents  [(text, type)]
    def retrieval_content_list(self):
        if self._content_list is None:
            self._content_list = [(id, self.id_to_type[id]) for id in self.retrieval_list]
        return self._content_list

    # Regularize the search content
    def types_info(self, content_list) -> str:
        prompt_order = ['entity', 'low_relationship', 'high_relationship', 'text']
        types = set(
            [type for _, type in
             content_list])
        prompt = ''
        for type in prompt_order:
            if type in types:
                prompt += f'--{type}--\n'
                n = 1
                if type == 'text':
                    for id, typed in content_list:
                        if typed == type:
                            prompt += f'{n}. {self.id_to_text[id]}\n'
                            n += 1
                else:
                    for id, typed in content_list:
                        if typed == type:
                            if self.id_to_description[id] is None:
                                print(self.id_to_text[id])
                                continue
                            attribute = self.id_to_attribute[id]
                            if attribute is None:
                                prompt += f'{n}. {self.id_to_text[self.id_to_description[id]]}\n'
                            else:
                                attribute_text =  self.id_to_text[attribute]
                                attribute_val = extract_after_tag(attribute_text)
                                if attribute_val is None:
                                    prompt += f'{n}. {self.id_to_text[self.id_to_description[id]]}\n'
                                else:
                                    prompt += f'{n}. <ATTRIBUTE>{attribute_val}\n  {self.id_to_text[self.id_to_description[id]]}\n'
                            n += 1
                prompt += '\n\n'
        return prompt

    # ------------------------------------------------------------------------------------------------------------------
    """
        Regarding direct search and response
    """
    @property
    def model_name(self):
        return self.config.API_client.llm.model_name

    # Obtain the token length of the retrieved content
    @property
    def retrieval_tokens(self):
        return self.config.token_counter(self.retrieval_info)

    # Get the length of the token for the answer
    @property
    def response_tokens(self):
        return self.config.token_counter(self.answer)


    # ------------------------------------------------------------------------------------------------------------------
    """
        Token length calculation
    """
    def tokens_counter(self, info:str):
        return self.config.token_counter(info)

    # ------------------------------------------------------------------------------------------------------------------
    def __str__(self):
        return self.question

    # ------------------------------------------------------------------------------------------------------------------
    @classmethod
    def from_df_row(cls, row):
        return cls(question=row['question'],
                   rewrite_question=row['rewrite_question'],
                   key_entities=json.loads(row['key_entities']),
                   keywords=json.loads(row['keywords']),
                   layer=row['layer'],
                   matching_score=row['matching_score'],
                   depth=row['depth'],
                   retrieval_list=json.loads(row['retrieval_list']),
                   answer=row['answer'],
                   human_readable_id=row['human_readable_id'])
    

