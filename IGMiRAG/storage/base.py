from dataclasses import dataclass
from typing import Union, Any, Tuple, List, Set, Optional, Dict

from IGMiRAG.config import IGMiConfig


@dataclass
class StorageNameSpace:
    config:IGMiConfig

    async def index_done_callback(self):
        """commit the storage operations after indexing"""
        pass

    async def query_done_callback(self):
        """commit the storage operations after querying"""
        pass

"""
    The BaseHypergraphStorage based on hypergraph-DB
"""
@dataclass
class BaseHypergraphStorage(StorageNameSpace):
    async def has_vertex(self, v_id: Any) -> bool:
        raise NotImplementedError

    async def has_hyperedge(self, e_tuple: Union[List, Set, Tuple]) -> bool:
        raise NotImplementedError

    async def get_vertex(self, v_id: str, default: Any = None) :
        raise NotImplementedError

    async def get_hyperedge(self, e_tuple: Union[List, Set, Tuple], default: Any = None) :
        raise NotImplementedError

    async def get_all_vertices(self):
        raise NotImplementedError

    async def get_all_hyperedges(self):
        raise NotImplementedError

    async def get_num_of_vertices(self):
        raise NotImplementedError

    async def get_num_of_hyperedges(self):
        raise NotImplementedError

    async def upsert_vertex(self, v_id: Any, v_data: Optional[Dict] = None) :
        raise NotImplementedError

    async def upsert_hyperedge(self, e_tuple: Union[List, Set, Tuple], e_data: Optional[Dict] = None) :
        raise NotImplementedError

    async def remove_vertex(self, v_id: Any) :
        raise NotImplementedError

    async def remove_hyperedge(self, e_tuple: Union[List, Set, Tuple]) :
        raise NotImplementedError

    async def vertex_degree(self, v_id: Any) -> int:
        raise NotImplementedError

    async def hyperedge_degree(self, e_tuple: Union[List, Set, Tuple]) -> int:
        raise NotImplementedError

    async def get_nbr_e_of_vertex(self, v_id: Any) -> list:
        raise NotImplementedError

    async def get_nbr_v_of_hyperedge(self, e_tuple: Union[List, Set, Tuple]) -> list:
        raise NotImplementedError

    async def get_nbr_v_of_vertex(self, v_id: Any, exclude_self=True) -> list:
        raise NotImplementedError