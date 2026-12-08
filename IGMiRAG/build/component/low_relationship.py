import copy
import json
from typing import List
from .unit import Unit_base
from ...storage import genid
from ...utils.readable_index import relation_index
from .entity import Entity

low_relation_index_counter = relation_index()

class Low_Relationship(Unit_base):
    
    def __init__(self, raw_context:str, human_readable_id:int = None, entities:List[str] = None, text_hash_id:List[str] = None,
                 frozen_set: frozenset = None, description:int = None, attribute:int = None):
        if entities:
            self.entities_set = [] # Record the included entity objects
            for entity in entities:
                entity = Entity(entity, text_hash_id=text_hash_id)
                self.entities_set.append(entity)
            self.unique_relationship = frozenset(entity.hash_id for entity in self.entities_set)  # Immutable set based on the source node and target node
        elif frozen_set is not None:
            self.unique_relationship = frozenset(frozen_set)
        self.raw_context = raw_context
        self.text_hash_id = copy.copy(text_hash_id) if isinstance(text_hash_id, list) else [text_hash_id]
        self.description = description # The corresponding description ID
        self.attribute = attribute  # The corresponding attribute ID
        self._human_readable_id = human_readable_id
        self._hash_id = None
        
    @property
    def hash_id(self):
        if not self._hash_id:
            self._hash_id = genid(sorted(list(self.unique_relationship)),"sha256")
        return self._hash_id

    def __hash__(self):
        return hash(self.unique_relationship)
    
    @property
    def human_readable_id(self):
        if not self._human_readable_id:
            self._human_readable_id = low_relation_index_counter.increment()
        return self._human_readable_id

    def __str__(self):
        return self.raw_context

    def set_Info(self, description, attribute):
        self.description = description
        self.attribute = attribute

    def add_text_hash_id(self,text_hash_id):
        if text_hash_id not in self.text_hash_id:
            self.text_hash_id.append(text_hash_id)

    @classmethod
    def from_df_row(cls, row):
        return cls(raw_context=row['context'],
                   human_readable_id=row['human_readable_id'],
                   text_hash_id=json.loads(row['text_hash_id']),
                   frozen_set=json.loads(row['unique_relationship']),
                   description=row['description'],
                   attribute=row['attribute'],
                   )
