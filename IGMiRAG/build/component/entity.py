import copy
import json
from typing import List

from .unit import Unit_base
from ...storage import genid
from ...utils.readable_index import entity_index

entity_index_counter = entity_index()

class Entity(Unit_base):
    
    def __init__(self, raw_context:str, human_readable_id:int = None,text_hash_id:List[str] = None,
                 description:int = None, attribute:int = None):
        self.raw_context = raw_context
        self.description = description # The corresponding description ID
        self.attribute = attribute # The corresponding attribute ID
        self.text_hash_id = copy.copy(text_hash_id) if isinstance(text_hash_id, list) else [text_hash_id]
        self._human_readable_id = human_readable_id
        self._hash_id = None
    @property
    def hash_id(self):
        if not self._hash_id:
            self._hash_id = genid([self.raw_context],"sha256")
        return self._hash_id
    @property
    def human_readable_id(self):
        if not self._human_readable_id:
            self._human_readable_id = entity_index_counter.increment()
        return self._human_readable_id

    def __str__(self):
        return self.raw_context

    def set_Info(self,description,attribute):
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
                   description=row['description'],
                   attribute=row['attribute'])