import tiktoken
from typing import Protocol, List
# from transformers import AutoTokenizer

class token_counter(Protocol):
    def __call__(self, text: str) -> int:
        ...

    def encode(self, text: str) -> List[int]:
        ...

    def decode(self, tokens: List[int]) -> str:
        ...



class tiktoken_counter:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.tokenizer = tiktoken.encoding_for_model(model_name)
        self.token_limit_bound = 128000

    def encode(self, text: str) -> List[int]:
        return self.tokenizer.encode(text)

    def decode(self, tokens: List[int]) -> str:
        return self.tokenizer.decode(tokens)

    def token_limit(self, text: str) -> bool:
        return len(self.encode(text)) > self.token_limit_bound

    def __call__(self, text: str) -> int:
        return len(self.encode(text))

def get_token_counter(model_name:str) -> token_counter:

    model_name = model_name.lower()
    
    if 'gpt' in model_name:
        return tiktoken_counter(model_name)
    elif 'gemini' in model_name:
        token = tiktoken_counter('gpt-4o')
        token.token_limit_bound = 1280000
        return token
    else:
        raise ValueError(f"Unsupported model {model_name}")

ENCODER = None
def encode_string_by_tiktoken(content: str, model_name: str = "gpt-4o"):
    global ENCODER
    if ENCODER is None:
        ENCODER = tiktoken.encoding_for_model(model_name)
    tokens = ENCODER.encode(content)
    return tokens


def decode_tokens_by_tiktoken(tokens: list[int], model_name: str = "gpt-4o"):
    global ENCODER
    if ENCODER is None:
        ENCODER = tiktoken.encoding_for_model(model_name)
    content = ENCODER.decode(tokens)
    return content


    
        
    