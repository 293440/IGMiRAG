import asyncio
from functools import wraps
from .logger import setup_logger
import json
import os

error_logger = setup_logger(__name__,os.path.join(os.getcwd(),'error.log'))

def error_handler(func): 
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            response = func(*args, **kwargs)
            if isinstance(response, str) and 'error' in response.lower():
                return 'error in LLM api'
            return response
        except Exception as e:
            return str(e)
    return wrapper
        
def error_handler_async(func): 
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            response = await func(*args, **kwargs)
            # 检查返回值是否为错误信息
            if isinstance(response, str) and 'error' in response.lower():
                return 'error in LLM api'
            return response
        except Exception as e:
            return str(e)
    return wrapper

def cache_error(func): 
    @wraps(func)
    def wrapper(*args, **kwargs):
        response = func(*args, **kwargs)
        if isinstance(response, list):
            return response
        if isinstance(response, str):
            if kwargs.get('cache_path'):
                if 'error' in response.lower() or 'BaseException' in response.lower():
                    error_logger.error(response)
                    meta_data = kwargs.get('meta_data',None)
                    if meta_data is not None:
                        if kwargs.get('cache_path', None) is not None:
                            cache_path = kwargs.get('cache_path')
                            input_data = args[1]
                            if input_data is None:
                                input_data = kwargs.get('input',None)
                            if isinstance(input_data,dict):
                                if input_data.get('response_format',None) is not None:
                                    input_data.pop('response_format')
                            LLM_store = {'input':input_data,'meta_data':meta_data}
                            with open(cache_path,'a') as f:
                                f.write(json.dumps(LLM_store)+'\n')
                                response = 'Error cached'
                if response == 'Error cached':
                    return response
                else:
                    raise Exception(f'Error happened, please check the error log.')
        return response
            
    return wrapper

def cache_error_async(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        response = await func(*args, **kwargs)
        if isinstance(response, str):
            if kwargs.get('cache_path'):
                if 'error' in response.lower() or 'BaseException' in response:
                    error_logger.error(response)
                    meta_data = kwargs.get('meta_data',None)
                    if meta_data is not None:
                        if kwargs.get('cache_path',None) is not None:
                            cache_path = kwargs.get('cache_path')
                            input_data = args[1]
                            if input_data is None:
                                input_data = kwargs.get('input',None)
                            if isinstance(input_data, dict):
                                if input_data.get('response_format', None) is not None:
                                    input_data.pop('response_format')
                            LLM_store = {'input':input_data,'meta_data':meta_data}
                            with open(cache_path,'a') as f:
                                f.write(json.dumps(LLM_store)+'\n')
                                response = 'Error cached'
                    if response == 'Error cached':
                        return response
                    else:
                        raise Exception(f'Error happened, please check the error log.')
        return response
            
    return wrapper

def clear_cache(path:str) -> None:
    with open(path,'w') as f:
        f.write('')
    return 'cache cleared'

def retry_if_not_successful(result):
    return result is None