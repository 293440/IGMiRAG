from typing import List, Dict, Any,Tuple
import pandas as pd
import numpy as np
from .storage import storage

class Mapper():
    
    def __init__(self,path:List[str]|str) -> None:
        
        self.path = path
        self.mapping = dict() # mapping---hash_id: Data source ID and data index
        self.datasources = self.load_datasource()
        self.embeddings = {}

    # Download data source
    def load_datasource(self) -> list:
        
        datasources = []
        
        if isinstance(self.path,str):
            self.path = [self.path]

        for path in self.path:
            datasources.append(storage.load(path))
                
        for i,datasource in enumerate(datasources):
            self.generate_mapping(datasource,i)

        return datasources

    # Build the mapping
    def generate_mapping(self,datasource:pd.DataFrame,datasource_id:int) -> None:

        for index,row in datasource.iterrows():
            self.mapping[row['hash_id']] = [datasource_id,index] # Index is the position of an element within the datasource.

    # Add a single data source
    def add_datasource(self,path:str) -> None:

        if path in self.path:
            print(f'Datasource {path} already loaded')
            return

        self.path.append(path)
        self.datasources.append(storage.load(path))
        self.generate_mapping(self.datasources[-1],len(self.datasources)-1)

    # Add multiple data sources
    def add_datasources(self,paths:List[str]) -> None:
        for path in paths:
            if path in self.path:
                print(f'Datasource {path} already loaded')
                continue
            self.add_datasource(path)

    # Delete a certain type of data source
    def delete(self,id):
        
        datasource_id,index = self.mapping[id]
        self.datasources[datasource_id] = self.datasources[datasource_id].drop(index)
        self.mapping.pop(id)

    # Obtain a certain attribute of a certain entry based on the hash_id and column.
    def get(self,hash_id:str,column:str|None=None) -> Dict[str,Any]|Any:
        
        datasource_id,index = self.mapping[hash_id]
        
        if column:
            return self.datasources[datasource_id].loc[index,column]
        
        else:
            return self.datasources[datasource_id].iloc[index].to_dict()

    # Obtain a list of dictionaries representing a certain type of data source
    def get_all_by_property(self,datasource_id:int) -> list:
        property_values = self.datasources[datasource_id]
        values = [row.to_dict() for index, row in property_values.iterrows()]
        return values

    # Obtain the complete list of hash_ids for a certain type of data source
    def get_hash_id_by_property(self,datasource_id:int) -> list:
        property_values = self.datasources[datasource_id]
        properties_hash_id = [row['hash_id'] for index, row in property_values.iterrows()]
        return properties_hash_id

    # Modify a certain attribute for a specific entry
    def add_attribute(self,hash_id:str,column:str,value:Any) -> None:
        
        datasource_id,index = self.mapping[hash_id]
        self.datasources[datasource_id].loc[index,column] = value

    def update_save(self,numpy:bool=None) -> None:
        
        for i,datasource in enumerate(self.datasources):
        
            if numpy:
                datasource['embedding'] = datasource['embedding'].apply(lambda x: np.array(x.tolist(),dtype=np.float32))
            storage(datasource).save_parquet(self.path[i]) # 更新

    # download embedding
    def add_embedding(self,path) -> None:
        
        embeddings = storage.load(path)
        
        for index,row in embeddings.iterrows():
        
            if row['hash_id'] in self.mapping:
                self.embeddings[row['hash_id']] = np.array(row['embedding'],dtype=np.float32)

    # add embedding
    def add_embeddings_from_tuple(self,embeddings:Tuple[str,np.array]) -> None:
        
        for hash_id,embedding in embeddings:
            self.embeddings[hash_id] = embedding
        
    # Obtained entries that are not built as HNSW
    def find_non_HNSW(self) -> list[tuple[Any, Any]]:
        
        embeddings = []
        
        for datasource in self.datasources:
            if 'embedding' in datasource.columns:
                for index,row in datasource.iterrows():
                    if row['embedding'] == 'done':
                        embeddings.append((row['hash_id'],self.embeddings[row['hash_id']]))
        
        return embeddings

    # Obtain unembedded entries
    def find_none_embeddings(self) -> List[str]:
        
        none_embedding_ids = []
        
        for i,datasource in enumerate(self.datasources):
            if 'embedding' in datasource.columns:
                for index,row in datasource.iterrows():
                    if row['embedding'] is None:
                        none_embedding_ids.append(row['hash_id'])
        
        return none_embedding_ids

    # id: text
    def generate_id_to_text(self,accurate_types:List[str]) -> tuple[
        dict[Any, dict[str, Any] | Any], dict[Any, dict[str, Any] | Any]]:
        
        self.id_to_text = {}
        self.accurate_id_to_text= {}

        for id in self.mapping:
            self.id_to_text[id] = self.get(id,'context')
            if self.get(id,'type') in accurate_types: # N LR HR TH
                self.accurate_id_to_text[id] = self.get(id,'context')

        return self.id_to_text, self.accurate_id_to_text

    def generate_id_to_type(self):
        self.id_to_type = {}

        for id in self.mapping:
            self.id_to_type[id] = self.get(id,'type')
        return self.id_to_type

    def generate_id_to_attribute(self, anchor_types:List[str]):
        self.id_to_attribute = {}

        for id in self.mapping:
            if self.get(id,'type') in anchor_types:
                self.id_to_attribute[id] = self.get(id,'attribute')
        return self.id_to_attribute

    def generate_id_to_description(self, anchor_types:List[str]):
        self.id_to_description = {}
        self.description_to_id = {}

        for id in self.mapping:
            if self.get(id,'type') in anchor_types:
                description = self.get(id,'description')
                self.id_to_description[id] = description
                if description is not None:
                    self.description_to_id[description] = id
        return self.id_to_description, self.description_to_id
            
        