import os
from collections import defaultdict

from ...utils.HNSW import HNSW
from ...storage import Mapper
from ...config import IGMiConfig
from ...logging import info_timer



class HNSW_for_descriptions_pipeline():
    
    def __init__(self, config:IGMiConfig):
        
        self.config = config
        self.mapper = self.load_mapper()
        self.id_to_type = self.mapper.generate_id_to_type()
        self.hnsw = self.load_hnsw() # global_index
        self.hnsw_1 = self.load_hnsw(1) # N_index
        self.hnsw_2 = self.load_hnsw(2) # L_index
        self.hnsw_3 = self.load_hnsw(3) # H_index
        self.hnsw_type = defaultdict(list)
        
    def load_mapper(self) -> Mapper:
        
        mapping_list = [
            self.config.E_descriptions_path,
            self.config.LR_descriptions_path,
            self.config.HR_descriptions_path
        ]
        
        for i in range(len(mapping_list)):
            if not os.path.exists(mapping_list[i]):
                mapping_list.pop(i)
        
        mapper = Mapper(mapping_list)
        if os.path.exists(self.config.embedding):
            mapper.add_embedding(self.config.embedding)
            
        return mapper
    
    def load_hnsw(self, layer:int=0) -> HNSW:
        if not os.path.exists(self.config.HNSW_layer_path[layer]) and (
                self.mapper.embeddings is {} or self.mapper.embeddings is None):
            raise Exception('No embeddings found')
        hnsw = HNSW(self.config, layer)
        return hnsw

    
    def generate_HNSW(self):
        unHNSW = self.mapper.find_non_HNSW()
        
        self.config.console.print(f'[yellow]Generating HNSW graph for {len(unHNSW)} description vertices[/yellow]')
        self.hnsw.add_nodes(unHNSW)
        for id,embedding in unHNSW:
            self.hnsw_type[self.id_to_type[id]].append((id, embedding))
        self.hnsw_1.add_nodes(self.hnsw_type['entity_description'])
        self.hnsw_2.add_nodes(self.hnsw_type['low_relationship_description'])
        self.hnsw_3.add_nodes(self.hnsw_type['high_relationship_description'])
        self.config.console.print(f'[green]The embeddings of description vertices has been added to the HNSW & HNSW(1~3) graph[/green]')
        self.config.tracker.set(len(unHNSW),desc="storing description-HNSW graph")
        for id,embedding in unHNSW:
            self.mapper.add_attribute(id,'embedding','HNSW')
            self.config.tracker.update()
        self.config.tracker.close()
        self.config.console.print(f'[green]HNSW graph generated for {len(unHNSW)} [description] nodes[/green]')
    
    def delete_embedding(self):
        
        if os.path.exists(self.config.embedding):
            os.remove(self.config.embedding)
    
    @info_timer(message='HNSW graph for descriptions')
    async def main(self):
        if os.path.exists(self.config.embedding):
            self.generate_HNSW()
            self.hnsw.save_HNSW()
            self.hnsw_1.save_HNSW()
            self.hnsw_2.save_HNSW()
            self.hnsw_3.save_HNSW()
            self.mapper.update_save()
            self.delete_embedding()
            self.config.console.print('[green]Description-HNSW graph saved[/green]')
        
        
            
        
    
        
