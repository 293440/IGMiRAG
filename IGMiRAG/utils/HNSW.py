import hnswlib_noderag
import networkx as nx
import numpy as np
from typing import Tuple,List
from heapq import nsmallest

import os
from ..storage import storage


class HNSW:
    
    def __init__(self,config,layer=0):
        
        self.config = config
        self.layer = layer
        self.HNSW_path = self.config.HNSW_layer_path[self.layer]
        self.id_map_path = self.config.id_map_layer_path[self.layer]
        self.hnsw_graph_path = self.config.hnsw_graph_layer_path[self.layer]
        self.id_map = self.load_id_map()
        self.load_HNSW()
        self._nxgraphs = None
        

    
    @property
    def nxgraphs(self):
        # Construct the 0th layer in hnsw as an nx.graph object and store the adjacency relationships within it.
        graph_layer_0 = self.hnsw.get_layer_graph(0)
        if graph_layer_0 is not None:
            if self._nxgraphs is None:
                self._nxgraphs = nx.Graph()
                for id,neighbors in graph_layer_0.items():
                    for neighbor in neighbors:
                        self._nxgraphs.add_edge(self.id_map[id],self.id_map[neighbor])
            return self._nxgraphs
        else:
            return None
    
    def add_nodes(self, nodes: List[Tuple[str, np.ndarray]]):
        current_length = len(self.id_map)
        id_list = []
        embedding_list = []
        for idx, (node_id, embedding) in enumerate(nodes):
            new_id = current_length + idx
            self.id_map[new_id] = node_id
            id_list.append(new_id)
            embedding_list.append(embedding)
        self.hnsw.resize_index(len(id_list)+current_length)
        self.hnsw.add_items(np.array(embedding_list).astype(np.float32),id_list)
        
    def search(self,query:np.ndarray,HNSW_results:int=None):
        
        if HNSW_results is None:
            # -* debug *-
            HNSW_results = self.config.base_top_k # If the quantity is not specified, then "base_top_k" will be used as the default.
        HNSW_results = HNSW_results if HNSW_results < len(self.id_map) else len(self.id_map)
        
        idx,dist = self.hnsw.knn_query(query,HNSW_results)
        idx = idx.flatten()
        dist = dist.flatten() # "dist" refers to a list of vector distances.
        node_list = [self.id_map[idx[i]] for i in range(len(idx))] # Obtain the corresponding list of node_hash_id
        dist_list = list(dist) # The list of distances corresponding to each node. The smaller the distance, the more semantically similar the meanings are.
        results = zip(dist_list,node_list)
        return results
    
    def search_list(self,query_list:List[np.ndarray],HNSW_results:int=None):
        
        if HNSW_results is None:
            HNSW_results = self.config.base_top_k
        
        idx,dist = self.hnsw.knn_query(np.array(query_list).astype(np.float32),HNSW_results)
        idx = idx.flatten()
        dist = dist.flatten()
        node_list = []
        dist_list = []
        for i in range(len(idx)):
            if self.id_map[idx[i]] not in node_list:
                node_list.append(self.id_map[idx[i]])
                dist_list.append(dist[i])
            else:
                dist_list[node_list.index(self.id_map[idx[i]])] = 0.9*min(dist_list[node_list.index(self.id_map[idx[i]])],dist[i])
        results = zip(dist_list,node_list)
        
        return nsmallest(HNSW_results,results)

    # ------------------------------------------------------------------------------------------------------------------
    def load_id_map(self):
        
        if os.path.exists(self.id_map_path):
            id_map = storage.load(self.id_map_path)
            return dict(zip(id_map['id'],id_map['node'])) # The value of 'id' in id_map serves as the key, and the value of 'node' in id_map serves as the value.

        else:
            return {}

    def load_id_map4path(self, path):

        if os.path.exists(path):
            id_map = storage.load(path)
            return dict(zip(id_map['id'], id_map['node']))  # The value of 'id' in id_map serves as the key, and the value of 'node' in id_map serves as the value.

        else:
            return {}

    # ------------------------------------------------------------------------------------------------------------------
    def load_HNSW(self):
        self.hnsw = hnswlib_noderag.Index(space=self.config.space, dim=self.config.dim)
        if os.path.exists(self.HNSW_path):
            self.hnsw.load_index(self.HNSW_path)
            match self.layer:
                case 0:
                    self.config.console.print(
                        f"Loading HNSW for all vertices with {len(self.id_map)} id_map.",
                        style="bold yellow")
                case 1:
                    self.config.console.print(
                        f"Loading HNSW for ENTITY vertices with {len(self.id_map)} id_map.",
                        style="bold yellow")
                case 2:
                    self.config.console.print(
                        f"Loading HNSW for LOW-RELATIONSHIP vertices with {len(self.id_map)} id_map.",
                        style="bold yellow")
                case 3:
                    self.config.console.print(
                        f"Loading HNSW for HIGH-RELATIONSHIP vertices with {len(self.id_map)} id_map.",
                        style="bold yellow")
        else:
            self.hnsw.init_index(max_elements=len(self.id_map), ef_construction=self.config._ef, M=self.config._m)

    def load_HNSW4path(self, HNSW_path:str=None, id_to_map:str=None):
        if HNSW_path is not None and id_to_map is not None:
            self.hnsw = hnswlib_noderag.Index(space=self.config.space, dim=self.config.dim)
            self.id_map = self.load_id_map4path(id_to_map)
            if os.path.exists(HNSW_path):
                self.hnsw.load_index(HNSW_path)
                self.config.console.print(
                    f"ReLoading HNSW for hyperedges with {len(self.id_map)} id_map.",
                    style="bold yellow")
            else:
                self.hnsw.init_index(max_elements=len(self.id_map), ef_construction=self.config._ef, M=self.config._m)

    # ------------------------------------------------------------------------------------------------------------------
    def save_HNSW(self):
        self.hnsw.save_index(self.HNSW_path) # Store index relationship
        storage({'id':list(self.id_map.keys()),'node':list(self.id_map.values())}).save_parquet(self.id_map_path) # Store the mapping relationship between idx and hash_id
        storage(self.nxgraphs).save_pickle(self.hnsw_graph_path) # The graph structure storing hnsw
        match self.layer:
            case 0:
                self.config.console.print(
                    f"Writing HNSW for all vertices with {len(self.id_map)} id_map.",
                    style="bold blue")
            case 1:
                self.config.console.print(
                    f"Writing HNSW for ENTITY vertices with {len(self.id_map)} id_map.",
                    style="bold blue")
            case 2:
                self.config.console.print(
                    f"Writing HNSW for LOW-RELATIONSHIP vertices with {len(self.id_map)} id_map.",
                    style="bold blue")
            case 3:
                self.config.console.print(
                    f"Writing HNSW for HIGH-RELATIONSHIP vertices with {len(self.id_map)} id_map.",
                    style="bold blue")

    def save_HNSW2path(self, evol_HNSW_path:str=None, evol_id_to_map:str=None, evol_hnsw_graph_Q_path:str=None):
        if evol_HNSW_path is not None and evol_id_to_map is not None and evol_hnsw_graph_Q_path is not None:
            self.hnsw.save_index(evol_HNSW_path)  # Store index relationship
            storage({'id': list(self.id_map.keys()), 'node': list(self.id_map.values())}).save_parquet(
                evol_id_to_map)  # Store the mapping relationship between idx and hash_id
            storage(self.nxgraphs).save_pickle(evol_hnsw_graph_Q_path)  # The graph structure storing hnsw
            self.config.console.print(
                f"Rewriting HNSW for hyperedges with {len(self.id_map)} id_map.",
                style="bold blue")
    # ------------------------------------------------------------------------------------------------------------------
    def get_layer_graph(self,layer:int):
        return self.hnsw.get_layer_graph(layer)
    
    def get_embeddings(self):
        ids = self.hnsw.get_ids_list()
        embeddings = self.hnsw.get_items(ids,return_type='numpy')
        return zip([self.id_map[id] for id in ids],embeddings)
        
        