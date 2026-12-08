from .unit import Unit_base
from ...storage import genid
from ...utils.readable_index import entity_description_index

entity_description_index_counter = entity_description_index()

class Entity_Description(Unit_base):
    
    def __init__(self, raw_context:str,human_readable_id:str = None):
        self.raw_context = raw_context[:15000]
        self._hash_id = None
        self._human_readable_id = human_readable_id

    @property
    def hash_id(self):
        if not self._hash_id:
            self._hash_id = genid([self.raw_context],"sha256")
        return self._hash_id
    @property
    def human_readable_id(self):
        if not self._human_readable_id:
            self._human_readable_id = entity_description_index_counter.increment()
        return self._human_readable_id

    def add(self,raw_context:str):
        self.raw_context = (self.raw_context + "\n" + raw_context)[:25000]
        self._hash_id = None # Reset the hash_id to None to update it.
        return self

    def __str__(self):
        return self.raw_context

    @classmethod
    def from_df_row(cls, row):
        return cls(raw_context=row['context'],
                   human_readable_id=row['human_readable_id'])
