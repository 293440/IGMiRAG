import asyncio
import os
from functools import wraps

import backoff
from ..utils.lazy_import import LazyImport
from json import JSONDecodeError
import json


from ..logging.error import (
    error_handler,
    error_handler_async, retry_if_not_successful
)

from ..LLM.LLM_base import (
    LLM_message,
    ModelConfig,
    LLMOutput,
    Embedding_message,
    Embedding_output,
    LLMBase,
    OpenAI_message,
    Gemini_content
)

# requests
from requests.exceptions import (
    ConnectionError,
    ConnectTimeout,
    ReadTimeout,
    ProxyError,
    HTTPError,
    TooManyRedirects,
    ChunkedEncodingError,
    ContentDecodingError,
)

# openai
from openai import (
    RateLimitError,
    APIConnectionError,
    AuthenticationError,
    Timeout
)

OpenAI = LazyImport('openai','OpenAI')
AzureOpenAI = LazyImport('openai','AzureOpenAI')
AsyncOpenAI = LazyImport('openai','AsyncOpenAI')
AsyncAzureOpenAI = LazyImport('openai','AsyncAzureOpenAI')
genai = LazyImport("google.genai")

class LLM(LLMBase):
    
    def __init__(self,
                 model_name: str,
                 api_keys: str | None,
                 config: ModelConfig | None = None) -> None:

        super().__init__(model_name, api_keys, config)
        
    def extract_config(self, config: ModelConfig) -> ModelConfig:
        return config
        
    def predict(self, input: LLM_message) -> LLMOutput:
        response = self.API_client(input)
        return response

    

    async def predict_async(self, input: LLM_message) -> LLMOutput:
        response = await self.API_client_async(input)
        return response
    
    def API_client(self, input: LLM_message) -> LLMOutput:
        pass
    
    async def API_client_async(self, input: LLM_message) -> LLMOutput:
        pass
    
    
class OPENAI(LLM):
    
    def __init__(self, 
                 model_name: str, 
                 api_keys: str | None,
                 Config: ModelConfig|None=None) -> None:
        
        super().__init__(model_name, api_keys, Config)
        
        if self.api_keys is None:
            self.api_keys = os.getenv("OPENAI_API_KEY")

        self.client = OpenAI(
            api_key=self.api_keys, base_url=Config.get('service_url')
        )
        self.client_async = AsyncOpenAI(
            api_key=self.api_keys, base_url=Config.get('service_url')
        )
        self.config = self.extract_config(Config)
    
        
    def extract_config(self, config: ModelConfig) -> ModelConfig:
        options = {
            "max_tokens": config.get("max_tokens", 15000),
            "temperature": config.get("temperature", 0.0),
        }
        return options
    
    
    @backoff.on_exception(backoff.expo,
                          [
                              RateLimitError,
                              Timeout,
                              APIConnectionError,
                              JSONDecodeError,
                              ConnectionError,
                              ConnectTimeout,
                              ReadTimeout,
                              ProxyError,
                              HTTPError,
                              TooManyRedirects,
                              ChunkedEncodingError,
                              ContentDecodingError,
                              AuthenticationError
                          ],
                          factor=1.5,
                          max_tries=3)
    def _create_completion(self, messages, response_format=None):
        params = {
            "model": self.model_name,
            "messages": messages,
            **self.config
        }
        
        if response_format:
            
            params["response_format"] = response_format
            response = self.client.beta.chat.completions.parse(**params)
            json_response = response.choices[0].message.parsed.model_dump_json()
            json_response = json.loads(json_response)

            return json_response

        else:
            response = self.client.chat.completions.create(**params)
            return response.choices[0].message.content.strip()


    @backoff.on_predicate(
        backoff.expo,
        predicate=retry_if_not_successful,
        max_tries=3,
        factor=1.5,
        jitter=backoff.full_jitter
    )
    async def _create_completion_async(self, messages, response_format=None):
        params = {
            "model": self.model_name,
            "messages": messages,
            **self.config
        }
        if response_format:
            params["response_format"] = response_format
            try:
                response = await self.client_async.beta.chat.completions.parse(**params)
                json_response = response.choices[0].message.parsed.model_dump_json()
                json_response = json.loads(json_response)
                return json_response
            except:
                return None
        else:
            try:
                response = await self.client_async.chat.completions.create(**params)
                return response.choices[0].message.content.strip()
            except:
                return None

    @error_handler
    def API_client(self, input: LLM_message) -> LLMOutput:
        messages = self.messages(input)
        response = self._create_completion(
            messages, 
            input.get('response_format')
        )
        return response

    @error_handler_async
    async def API_client_async(self, input: LLM_message) -> LLMOutput:
        messages = self.messages(input)
        response = await self._create_completion_async(
            messages, 
            input.get('response_format')
        )
        
        return response
    
    def stream_chat(self,input:LLM_message):
        messages = self.messages(input)
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            stream=True
        )
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content is not None:
                yield chunk.choices[0].delta.content
            else:
                yield ""
    
    def messages(self, input: LLM_message) -> OpenAI_message:
        
        messages = []
        if input.get("system_prompt"):
            messages.append({
                "role": "system",
                "content": input["system_prompt"]
            })
        if input.get("history_messages"):
            messages.extend(input["history_messages"])
        content =[{"type": "text","text": input["query"]}]
        
        messages.append({"role": "user","content": content})
        
        return messages
    

class OpenAI_Embedding(LLM):
    
    def __init__(self, 
                 model_name: str, 
                 api_keys: str | None,
                 Config: ModelConfig|None) -> None:
        
        super().__init__(model_name, api_keys,Config)
        
        if api_keys is None:
            api_keys = os.getenv("OPENAI_API_KEY")
        self.client = OpenAI(
            api_key=api_keys, base_url=Config.get("service_url")
        )
        self.client_async = AsyncOpenAI(
            api_key=api_keys, base_url=Config.get("service_url")
        )
    
    @backoff.on_exception(backoff.expo, 
                          [RateLimitError, Timeout, APIConnectionError], 
                          max_time=30, 
                          max_tries=4)
    def _create_embedding(self, input: Embedding_message) -> Embedding_output:
        response = self.client.embeddings.create(
            model=self.model_name,
            input=input
        )
        return [res.embedding for res in response.data]
    
    @error_handler
    def API_client(self, input: Embedding_message) -> Embedding_output:
        response = self._create_embedding(input)
        
        return response
    
    @backoff.on_exception(backoff.expo, 
                          [RateLimitError, Timeout, APIConnectionError], 
                          max_time=30, 
                          max_tries=4)
    async def _create_embedding_async(self, input: Embedding_message) -> Embedding_output:
        response = await self.client_async.embeddings.create(
            model=self.model_name,
            input=input
        )
        return [res.embedding for res in response.data]
    
    @error_handler_async
    async def API_client_async(self, input: Embedding_message) -> Embedding_output:
        response = await self._create_embedding_async(input)
        return response