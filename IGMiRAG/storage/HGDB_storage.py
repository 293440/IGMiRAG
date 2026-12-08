import os
from dataclasses import dataclass
from typing import Any, Union, cast, List, Set, Tuple, Optional, Dict
from hyperdb import HypergraphDB # hypergraph-db


from .base import (
    BaseHypergraphStorage
)

@dataclass
class HypergraphStorage(BaseHypergraphStorage):

    @staticmethod
    def load_hypergraph(file_name) -> HypergraphDB:
        if os.path.exists(file_name):
            pre_hypergraph = HypergraphDB(storage_file=file_name)
            return pre_hypergraph
        return None

    @staticmethod
    def write_hypergraph(hypergraph: HypergraphDB, file_name):
        hypergraph.save(file_name)

    def __post_init__(self):

        self._hgdb_file = self.config.hypergraph_path
        preloaded_hypergraph = HypergraphStorage.load_hypergraph(self._hgdb_file)
        self._hypergraph = preloaded_hypergraph or HypergraphDB()
        self.config.console.print(
            f"Loading hypergraph with {self._hypergraph.num_v} vertices, {self._hypergraph.num_e} hyperedges.",
            style="bold yellow")

    # ------------------------------------------------------------------------------------------------------------------
    def save_hypergraph(self):
        self.config.console.print(
            f"Writing hypergraph with {self._hypergraph.num_v} vertices, {self._hypergraph.num_e} hyperedges.",
            style="bold blue")
        HypergraphStorage.write_hypergraph(self._hypergraph, self._hgdb_file)

    async def async_save_hypergraph(self):
        self.config.console.print(
            f"Writing hypergraph with {self._hypergraph.num_v} vertices, {self._hypergraph.num_e} hyperedges.",
            style="bold blue")
        HypergraphStorage.write_hypergraph(self._hypergraph, self._hgdb_file)

    def save_hypergraph2path(self, path:str = None):
        if path is not None:
            self.config.console.print(
                f"Rewriting hypergraph with {self._hypergraph.num_v} vertices, {self._hypergraph.num_e} hyperedges.",
                style="bold blue")
            HypergraphStorage.write_hypergraph(self._hypergraph, path)

    def load_hypergraph4path(self, path:str = None):
        if path is not None:
            preloaded_hypergraph = HypergraphStorage.load_hypergraph(path)
            self._hypergraph = preloaded_hypergraph or HypergraphDB()
            self.config.console.print(
                f"Reloading hypergraph with {self._hypergraph.num_v} vertices, {self._hypergraph.num_e} hyperedges.",
                style="bold yellow")
        else:
            self.config.console.print(
                f'[red]The Load_path for hypergraph is None[/red]'
            )
    # ------------------------------------------------------------------------------------------------------------------
    async def async_has_vertex(self, v_id: Any) -> bool:
        return self._hypergraph.has_v(v_id)

    def has_vertex(self, v_id: Any) -> bool:
        return self._hypergraph.has_v(v_id)

    async def async_has_hyperedge(self, e_tuple: Union[List, Set, Tuple]) -> bool:
        return self._hypergraph.has_e(e_tuple)

    def has_hyperedge(self, e_tuple: Union[List, Set, Tuple]) -> bool:
        return self._hypergraph.has_e(e_tuple)

    async def async_get_vertex(self, v_id: str, default: Any = None) :
        return self._hypergraph.v(v_id)

    def get_vertex(self, v_id: str, default: Any = None) :
        return self._hypergraph.v(v_id)

    async def async_get_hyperedge(self, e_tuple: Union[List, Set, Tuple], default: Any = None) :
        return self._hypergraph.e(e_tuple)

    def get_hyperedge(self, e_tuple: Union[List, Set, Tuple], default: Any = None) :
        return self._hypergraph.e(e_tuple)

    async def async_get_all_vertices(self):
        return self._hypergraph.all_v

    def get_all_vertices(self):
        return self._hypergraph.all_v

    async def async_get_all_hyperedges(self):
        return self._hypergraph.all_e

    def get_all_hyperedges(self):
        return self._hypergraph.all_e

    async def async_get_num_of_vertices(self):
        return self._hypergraph.num_v

    def get_num_of_vertices(self):
        return self._hypergraph.num_v

    async def async_get_num_of_hyperedges(self):
        return self._hypergraph.num_e

    def get_num_of_hyperedges(self):
        return self._hypergraph.num_e

    async def async_upsert_vertex(self, v_id: Any, v_data: Optional[Dict] = None) :
        return self._hypergraph.add_v(v_id, v_data)

    def upsert_vertex(self, v_id: Any, v_data: Optional[Dict] = None) :
        return self._hypergraph.add_v(v_id, v_data)

    async def async_upsert_hyperedge(self, e_tuple: Union[List, Set, Tuple], e_data: Optional[Dict] = None) :
        return self._hypergraph.add_e(e_tuple, e_data)

    def upsert_hyperedge(self, e_tuple: Union[List, Set, Tuple], e_data: Optional[Dict] = None) :
        return self._hypergraph.add_e(e_tuple, e_data)

    async def async_remove_vertex(self, v_id: Any) :
        return self._hypergraph.remove_v(v_id)

    def remove_vertex(self, v_id: Any) :
        return self._hypergraph.remove_v(v_id)

    async def async_remove_hyperedge(self, e_tuple: Union[List, Set, Tuple]) :
        return self._hypergraph.remove_e(e_tuple)

    def remove_hyperedge(self, e_tuple: Union[List, Set, Tuple]) :
        return self._hypergraph.remove_e(e_tuple)

    async def async_vertex_degree(self, v_id: Any) -> int:
        return self._hypergraph.degree_v(v_id)

    def vertex_degree(self, v_id: Any) -> int:
        return self._hypergraph.degree_v(v_id)

    async def async_hyperedge_degree(self, e_tuple: Union[List, Set, Tuple]) -> int:
        return self._hypergraph.degree_e(e_tuple)

    def hyperedge_degree(self, e_tuple: Union[List, Set, Tuple]) -> int:
        return self._hypergraph.degree_e(e_tuple)

    async def async_get_nbr_e_of_vertex(self, v_id: Any) -> list:
        """
            Return the incident hyperedges of the vertex.
        """
        return self._hypergraph.nbr_e_of_v(v_id)

    def get_nbr_e_of_vertex(self, v_id: Any) -> list:
        """
            Return the incident hyperedges of the vertex.
        """
        return self._hypergraph.nbr_e_of_v(v_id)

    async def async_get_nbr_v_of_hyperedge(self, e_tuple: Union[List, Set, Tuple]) -> list:
        """
            Return the incident vertices of the hyperedge.
        """
        return self._hypergraph.nbr_v_of_e(e_tuple)

    def get_nbr_v_of_hyperedge(self, e_tuple: Union[List, Set, Tuple]) -> list:
        """
            Return the incident vertices of the hyperedge.
        """
        return self._hypergraph.nbr_v_of_e(e_tuple)

    async def async_get_nbr_v_of_vertex(self, v_id: Any, exclude_self=True) -> list:
        """
            Return the neighbors of the vertex.
        """
        return self._hypergraph.nbr_v(v_id)

    def get_nbr_v_of_vertex(self, v_id: Any, exclude_self=True) -> list:
        """
            Return the neighbors of the vertex.
            If exclude_self is True, the v_id will be excluded.

        """
        return self._hypergraph.nbr_v(v_id)
