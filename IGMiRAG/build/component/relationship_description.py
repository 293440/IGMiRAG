from .unit import Unit_base
from ...storage import genid
from ...utils.readable_index import relation_description_index



relation_description_index_counter = relation_description_index()

class Relationship_Description(Unit_base):
    
    def __init__(self, raw_context:str, human_readable_id:int = None):
        self.raw_context = raw_context[:15000]
        self._human_readable_id = human_readable_id
        self._hash_id = None

        
    @property
    def hash_id(self):
        if not self._hash_id:
            self._hash_id = genid(list(self.raw_context),"sha256")
        return self._hash_id
    
    @property
    def human_readable_id(self):
        if not self._human_readable_id:
            self._human_readable_id = relation_description_index_counter.increment()
        return self._human_readable_id
    
    def __hash__(self):
        return hash(self.raw_context)
    
    def add(self,raw_context:str):
        self.raw_context = (self.raw_context + "\n" + raw_context)[:25000]
        self._hash_id = None
        return self

    def __str__(self):
        return self.raw_context

    @classmethod
    def from_df_row(cls, row):
        return cls(raw_context=row['context'],
                   human_readable_id=row['human_readable_id'])
