import time
import os
from ..logging import setup_logger
import shutil
import yaml
from typing import Dict,Any
from .load_config import load_config_dict

from ..utils import (
    index_manager,
    prompt_manager,
    YamlHandler
)


from ..utils import (
    Tracker,
    rich_console,
    SemanticTextSplitter
)
from ..LLM import (
    set_api_client,
    set_embedding_client,
    API_client
)

from ..build.component import document_index_counter
from ..build.component import text_unit_index_counter
from ..build.component import entity_index_counter
from ..build.component import entity_description_index_counter
from ..build.component import attribute_index_counter
from ..build.component import low_relation_index_counter
from ..build.component import high_relation_index_counter
from ..build.component import relation_description_index_counter

from ..utils.readable_index import query_index
query_index_counter = query_index()


class IGMiConfig():
    _instance = None
    
    def __new__(cls,config:dict):
        if cls._instance is None:
            cls._instance = super(IGMiConfig, cls).__new__(cls)
            cls._instance.config = config
        return cls._instance
    

    
    def __init__(self,config:Dict[str,Any]):
        

        self.config = config['config']
        # --------------------------------------------------------------------------------------------------------------
        self.main_folder = self.config.get('main_folder')
        if self.main_folder is None:
            raise ValueError('main_folder is not set')
        if not os.path.exists(self.main_folder):
            raise ValueError(f'main_folder {self.main_folder} does not exist')
        # --------------------------------------------------------------------------------------------------------------
        # Basic Directory
        self.input_folder = self.main_folder + '/input'
        self.cache = self.main_folder + '/cache'
        self.info = self.main_folder + '/info'
        # --------------------------------------------------------------------------------------------------------------
        # query_records\eval_results\QA_results
        self.records = self.main_folder + '/records' # Store the queries with relevant attributes
        self.eval = self.main_folder + '/eval' # Store the evaluation results
        self.results = self.main_folder + '/results' # Store the records of each query-answer
        # --------------------------------------------------------------------------------------------------------------
        self.eval4qa = self.eval + '/eval4qa' # Store the eval_results of SimpleQA and Multi-Hop QA
        self.eval4AIGC = self.eval + '/eval4AIGC' # Store the eval_results of Explanatory QA
        # --------------------------------------------------------------------------------------------------------------
        self.queries_path = self.cache + '/queries.parquet'
        # --------------------------------------------------------------------------------------------------------------
        # The basic configuration for building an index
        self.max_loop_iter = self.config.get('max_loop_iter',1) # The maximum number of extraction rounds during index construction
        self.embedding_path = self.cache + '/embedding.parquet'
        self.text_path = self.cache + '/text.parquet'
        self.documents_path = self.cache + '/documents.parquet'
        self.text_decomposition_path = self.cache + '/text_decomposition.jsonl'
        # ------------------------------------
        self.entities_path = self.cache + '/entities.parquet'
        self.E_descriptions_path = self.cache + '/N_descriptions.parquet'
        self.E_attributes_path = self.cache + '/N_attributes.parquet'
        # ------------------------------------
        self.low_relationships_path = self.cache + '/low_relationships.parquet'
        self.LR_descriptions_path = self.cache + '/LR_descriptions.parquet'
        self.LR_attributes_path = self.cache + '/LR_attributes.parquet'
        # ------------------------------------
        self.high_relationships_path = self.cache + '/high_relationships.parquet'
        self.HR_descriptions_path = self.cache + '/HR_descriptions.parquet'
        self.HR_attributes_path = self.cache + '/HR_attributes.parquet'
        # ------------------------------------
        self.hypergraph_path = self.cache + '/HHHG.hgdb'
        # ------------------------------------
        self.embedding_cache = self.cache + '/embedding_cache.jsonl'
        self.embedding = self.cache + '/embedding.parquet'
        # ------------------------------------
        self.HNSW_path = self.cache + '/HNSW.bin'
        self.hnsw_graph_path = self.cache + '/hnsw_graph.pkl'
        self.id_map_path = self.cache + '/id_map.parquet'
        # ------------------------------------
        self.HNSW_layer_path = {
            0: self.cache + '/HNSW.bin', # the global index
            1: self.cache + '/HNSW_1.bin',
            2: self.cache + '/HNSW_2.bin',
            3: self.cache + '/HNSW_3.bin',
        }
        self.hnsw_graph_layer_path = {
            0: self.cache + '/hnsw_graph.pkl', # the global index
            1: self.cache + '/hnsw_graph_1.pkl',
            2: self.cache + '/hnsw_graph_2.pkl',
            3: self.cache + '/hnsw_graph_3.pkl',
        }
        self.id_map_layer_path = {
            0: self.cache + '/id_map.parquet', # the global index
            1: self.cache + '/id_map_1.parquet',
            2: self.cache + '/id_map_2.parquet',
            3: self.cache + '/id_map_3.parquet',
        }

        # --------------------------------------------------------------------------------------------------------------
        self.LLM_error_cache = self.cache + '/LLM_error.jsonl'
        # --------------------------------------------------------------------------------------------------------------
        
        self.embedding_batch_size = self.config.get('embedding_batch_size',50)
        self._m = self.config.get('m',5)
        self._ef = self.config.get('ef',200)
        self._m0 = self.config.get('m0',None)
        self.space = self.config.get('space','l2')
        self.dim = self.config.get('dim',1536)
        self.docu_type = self.config.get('docu_type','mixed')
        # --------------------------------------------------------------------------------------------------------------
        # query pipeline
        self.min_top_k = self.config.get('min_top_k', 5)
        self.base_top_k = self.config.get('base_top_k', 12)
        self.unit_top_k = self.config.get('unit_top_k', 5)
        self.text_top_k = self.config.get('text_top_k',2)
        self.cross_node = self.config.get('cross_node',10)
        # --------------------------------------------------------------------------------------------------------------
        self.indices_path = self.info + '/indices.json'
        self.state_path = self.info + '/state.json'
        self.document_hash_path = self.info + '/document_hash.json'
        self.info_path = self.info + '/info.log'
        if not os.path.exists(self.info):
            os.makedirs(self.info)
        if not os.path.exists(self.info_path):
            with open(self.info_path,'w') as f:
                f.write('')
        self.info_logger = setup_logger('info_logger',self.info_path)
        self.timer = []
        self.tracker = Tracker(self.cache,use_rich=True)
        self.rich_console = rich_console()
        self.console = self.rich_console.console
        self.indices = self.load_indices()
        # --------------------------------------------------------------------------------------------------------------
        self.answer_path4eval = self.results + '/answer4eval.json'
        self.error_path4eval = self.results + '/error4eval.json'
        # --------------------------------------------------------------------------------------------------------------
        self._model_config = config['model_config'] # Configuration items related to LLM
        self._embedding_config = config['embedding_config']
        self._language = self.config['language']
        self.API_KEY = self._model_config.get("api_keys",None)
        
        try:
            self.API_client = set_api_client(API_client(self.model_config))
        except:
            self.API_client = None
        
        try:
            self.embedding_client = set_embedding_client(API_client(self.embedding_config))
        except:
            self.embedding_client = None
        # --------------------------------------------------------------------------------------------------------------
        self.semantic_text_splitter = SemanticTextSplitter(self.config['chunk_size'],self.config['overlap_size'],self.model_config['model_name'])
        self.token_counter = self.semantic_text_splitter.token_counter
        # --------------------------------------------------------------------------------------------------------------
        self.prompt_manager = prompt_manager(self._language)




    @property
    def model_config(self):
        return self._model_config
    
    @property
    def embedding_config(self):
        return self._embedding_config
    
    @embedding_config.setter
    def embedding_config(self,embedding_config:dict):
        self._embedding_config = embedding_config
        try:
            self.embedding_client = set_embedding_client(API_client(self.embedding_config))
        except:
            self.embedding_client = None
            self.console.print(f'warning: embedding_config is not valid')
    

    @model_config.setter
    def model_config(self,model_config:dict):
        self._model_config = model_config
        try:
            self.API_client = set_api_client(API_client(self.model_config))
            self.semantic_text_splitter = SemanticTextSplitter(self.config['chunk_size'],self.config['overlap_size'],self.model_config['model_name'])
            self.token_counter = self.semantic_text_splitter.token_counter
        except:
            self.API_client = None
            self.semantic_text_splitter = None
            self.token_counter = None
            self.console.print(f'warning: model_config is not valid')

    @property
    def language(self):
        return self._language
    
    @language.setter
    def language(self,language:str):
        self._language = language
        self.prompt_manager = prompt_manager(self._language)
        self.console.print(f'language set to {self._language}')


    def load_indices(self) -> index_manager:
        if os.path.exists(self.indices_path):
            return index_manager.load_indices(self.indices_path,self.console)
        else:
            return index_manager([document_index_counter,
                                  text_unit_index_counter,
                                  entity_index_counter,
                                  entity_description_index_counter,
                                  attribute_index_counter,
                                  low_relation_index_counter,
                                  high_relation_index_counter,
                                  relation_description_index_counter,
                                  query_index_counter],self.console)
        
        
    def store_readable_index(self) -> None:
        
        self.indices.store_all_indices(self.indices_path)
        
        
    def update_model_config(self,model_config:dict):
        self.model_config.update(model_config)
        
    def update_embedding_config(self,embedding_config:dict):
        self.embedding_config.update(embedding_config)
    
    def update_settings(self,settings:dict):
        self.config.update(settings)
        
    def config_integrity(self):
        if self.API_client is None:
            raise ValueError('API_client is not set properly')
        if self.embedding_client is None:
            raise ValueError('embedding_client is not set properly')
        if self.semantic_text_splitter is None:
            raise ValueError('semantic_text_splitter is not set properly')
        if not os.path.exists(self.main_folder):
            raise ValueError('main_folder does not exist')

    def record_info(self,message:str) -> None:
        
        self.info_logger.info(message)
        
    def start_timer(self,message:str):
        
        self.timer.append(time.time())
        self.info_logger.info(message)
        
    def time_record(self):
        
        now = time.time()
        time_spent = now - self.timer[-1]
        self.timer.append(now)
        
        return time_spent
        
    def whole_time(self):
        
        if len(self.timer) > 1:
            self.record_info(f'Total time spent: {self.timer[-1] - self.timer[0]} seconds')
        
        else:
            self.record_info('No time record')
        
    def record_message_with_time(self,message:str):
        
        time_spent = self.time_record()
        self.record_info(f'{message}, Time spent: {time_spent} seconds')
    
    @staticmethod  
    def create_config_file(main_folder:str):
        

        main_folder = os.path.abspath(os.path.expanduser(main_folder))
        config_path = os.path.join(main_folder,'IGMi_config.yaml')
        if not os.path.exists(config_path):
            shutil.copyfile(os.path.join(os.path.dirname(__file__),'IGMi_config.yaml'),config_path)
            yaml_handler = YamlHandler(config_path)
            yaml_handler.update_config(['config','main_folder'],'.')
            yaml_handler.save()
            print(f'Config file created at {config_path}')
        else:
            print(f'Config file already exists at {config_path}')

        return config_path
        
        

    @classmethod
    def from_file(cls, config_path):
        """Resolve main_folder relative to the YAML file, then initialize clients."""
        instance = cls(load_config_dict(config_path))
        instance.config_integrity()
        return instance

    @classmethod
    def from_main_folder(cls, main_folder: str):
        
        config_path = cls.create_config_file(main_folder)


        return cls.from_file(config_path)
        
        
        
        


        
        
        

        
        
        

