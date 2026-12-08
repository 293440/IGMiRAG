import json
import os
from ..component.query import Query
from ..utils.query_param import QueryParam
from ..utils.utils_search import transform_vertices
from ...config.IGMi_config import IGMiConfig
from ...storage import Mapper, storage
from ...storage.HGDB_storage import HypergraphStorage
from ...utils import HNSW
from ...utils.BM25 import BM25

type_components = {
    'query': Query,
}

class QueryConfig:
    _instance = None

    def __new__(cls, config: IGMiConfig, query_param:QueryParam = None):
        if cls._instance is None:
            cls._instance = super(QueryConfig, cls).__new__(cls)
            cls._instance.base_config = config
            cls._instance.query_param = query_param
        return cls._instance

    def __init__(self, config:IGMiConfig, query_param: QueryParam = None):

        self.base_config = config
        self.query_param = query_param
        # --------------------------------------------------------------------------------------------------------------
        self.API_client = self.base_config.API_client
        self.embedding_client = self.base_config.embedding_client
        # --------------------------------------------------------------------------------------------------------------
        self.indices = self.base_config.indices
        self.console = self.base_config.console
        self.tracker = self.base_config.tracker
        # --------------------------------------------------------------------------------------------------------------
        self.hnsw_layer = {
            0: self.load_hnsw(),
            1: self.load_hnsw(1),
            2: self.load_hnsw(2),
            3: self.load_hnsw(3)
        }
        # --------------------------------------------------------------------------------------------------------------
        self.mapper = self.load_mapper()
        # --------------------------------------------------------------------------------------------------------------
        knowledge_types = ['entity', 'low_relationship', 'high_relationship']
        self.id_to_type = self.mapper.generate_id_to_type()
        self.id_to_text, self.accurate_id_to_text = self.mapper.generate_id_to_text(knowledge_types)
        self.id_to_attribute = self.mapper.generate_id_to_attribute(knowledge_types)
        self.id_to_description, self.description_to_id = self.mapper.generate_id_to_description(knowledge_types)
        self.id_to_layer = {
            id: 1 if self.id_to_type[id] == 'entity'
            else 2 if self.id_to_type[id] == 'low_relationship'
            else 3
            for id in self.accurate_id_to_text
        }
        self.LR_description = self.mapper.get_hash_id_by_property(5)
        for id in self.LR_description:
            if id not in self.description_to_id:
                print(f'{id} 漏了，没在self.description_to_id里面')
        # --------------------------------------------------------------------------------------------------------------
        # Download HHHG
        self.HHHG = HypergraphStorage(config=self.base_config)
        # --------------------------------------------------------------------------------------------------------------
        # initialize query records directory
        if not os.path.exists(self.base_config.records):
            os.makedirs(self.base_config.records)
        # --------------------------------------------------------------------------------------------------------------
        # Download existing queries
        self.queries, self.queries_lookup \
            = self.load_components('query')
        self.init_queries()  # initialize the existing queries
        # --------------------------------------------------------------------------------------------------------------
        self.bm25 = self.bm25_init()
        # --------------------------------------------------------------------------------------------------------------
        self.console.print(
            f"Loading HHHG, hnsw_G, hnsw(1~3), and {len(self.queries)} queries.",
            style="bold yellow")
    # ------------------------------------------------------------------------------------------------------------------

    # ------------------------------------------------------------------------------------------------------------------
    def load_mapper(self) -> Mapper:
        mapping_list = [
            self.base_config.text_path,  # TE
            self.base_config.entities_path,  # N
            self.base_config.E_descriptions_path,  # ND
            self.base_config.E_attributes_path,  # NA
            self.base_config.low_relationships_path,  # L
            self.base_config.LR_descriptions_path,  # LD
            self.base_config.LR_attributes_path,  # LA
            self.base_config.high_relationships_path,  # H
            self.base_config.HR_descriptions_path,  # HD
            self.base_config.HR_attributes_path,  # HA
        ]

        for path in mapping_list:
            if not os.path.exists(path):
                raise Exception(
                    f'{path} not found, Please check cache integrity. You may need to rebuild the database due to the loss of cache files.')

        mapper = Mapper(mapping_list)

        return mapper

    def load_hnsw(self, layer:int=0) -> HNSW:
        if os.path.exists(self.base_config.HNSW_layer_path[layer]):
            hnsw = HNSW(self.base_config, layer)
            return hnsw
        else:
            raise Exception('No HNSW data found.')

    def load_components(self, type, path:str=None):
        if path is None:
            match type:
                case 'query':
                    load_path = self.base_config.queries_path
                case _:
                    print("Unknown type to load, please make sure the type is right!")
                    return [], {}
        else:
            load_path = path
        if os.path.exists(load_path):
            df = storage.load(load_path)
            components = [type_components[type].from_df_row(row) for _, row in df.iterrows()]
            components_lookup = {component.hash_id: component for component in components}
            return components, components_lookup
        return [], {}

    # ------------------------------------------------------------------------------------------------------------------
    def bm25_init(self):
        docs = []
        for id, text in self.accurate_id_to_text.items():
            words = [word.strip().lower() for word in text.split(',')]
            docs.append(words)
        return BM25(docs)

    # ------------------------------------------------------------------------------------------------------------------
    def set_query_param(self, query_param: QueryParam):
        self.query_param = query_param

        load_path = self.query_param.path_param.load_path
        if load_path is None:

            self.console.print(
               '[red]Query using the initial knowledge database![/red]'
            )
        else:

            load_path = os.path.join(self.base_config.records, load_path) # records/load_path
            if os.path.exists(load_path):
                queries_path = os.path.join(load_path, 'queries.parquet')

                if os.path.exists(queries_path):
                    self.queries, self.queries_lookup \
                        = self.load_components('query', queries_path)
                    self.init_queries()
                self.console.print(
                    f"ReLoading {len(self.queries)} queries.",
                    style="bold yellow")

    # ----------------------------------------------------------------------------------------------------------------------

    def init_queries(self):
        for query in self.queries:
            query.init_query(self.base_config, self.id_to_type, self.id_to_text, self.id_to_attribute, self.id_to_description)

    # ----------------------------------------------------------------------------------------------------------------------
    def save_query_record(self):
        save_path = self.query_param.path_param.save_path
        save_path = save_path if save_path is not None else self.query_param.query_name # If no save path is set, the default save path will be the query name.
        if self.query_param.opt_mode != 'no_optimize':
            self.save_rag_record(save_path)
            self.save_query_results(save_path)

    # Save the relevant records of the RAG database (such as query records, etc.)
    def save_rag_record(self, save_path: str = None):
        """
        target = ./mainfolder/records/save_path/
        """
        if save_path is not None:
            base_dir = self.base_config.records

            base_dir = os.path.join(base_dir, save_path)
            if not os.path.exists(base_dir):
                os.makedirs(base_dir, exist_ok=True)
            # save query
            save_queries_path = os.path.join(base_dir, 'queries.parquet')
            queries = transform_vertices(self.queries, "query")
            storage(queries).save_parquet(save_queries_path)
            self.indices.store_all_indices(self.base_config.indices_path)

            self.console.print(f"All instances of {len(self.queries)} queries \nhave saved in {base_dir}", style="bold green")
        else:
            self.console.print(
                f"[red]Can not save the instances because the save_path is None[/red]")

    # Save the query results (in JSON format)
    def save_query_results(self, save_path: str = None):
        """
        target = ./mainfolder/results/save_path/query_results.json
        """
        if save_path is not None:

            save_queries = [
                {
                    "question": query.question,
                    "retrieval_info": query.retrieval_info,
                    "answer": query.answer4qa if self.query_param.is_eval else query.answer
                } for query in self.queries if query.retrieval_list is not None
            ]

            base_dir = self.base_config.results
            base_dir = os.path.join(base_dir, save_path)
            if not os.path.exists(base_dir):
                os.makedirs(base_dir, exist_ok=True)

            with open(f"{base_dir}/query_results.json", "w", encoding="utf-8") as f:
                json.dump(save_queries, f, ensure_ascii=False, indent=4)



        
        
        

        
        
        

