import re
from collections import defaultdict
from ...storage import genid
from ...utils.readable_index import attribute_index
from .unit import Unit_base


attribute_index_counter = attribute_index()
pattern = re.compile(r'(\w[\w\s]*\w)\s*:\s*([^,;]+)')

class Attribute(Unit_base):
    def __init__(self, raw_context:str = None,human_readable_id:str = None):
        self.raw_context = raw_context
        self._hash_id = None
        self._prefix = None
        self._merged_attributes = None
        self._human_readable_id = human_readable_id
    
    
    @property
    def hash_id(self):
        if not self._hash_id:
            self._hash_id = genid([self.raw_context],"sha256")
        return self._hash_id

    @property
    def human_readable_id(self):
        if not self._human_readable_id:
            self._human_readable_id = attribute_index_counter.increment()
        return self._human_readable_id

    def merged_attributes_init(self):

        match = re.match(r'<[^>]+>', self.raw_context)
        self._prefix = match.group(0) if match else ""
        self._merged_attributes = defaultdict(list)

        attribute_string = self.raw_context[len(self._prefix):].strip()
        matches = pattern.findall(attribute_string)

        for key, value in matches:
            self._merged_attributes[key.strip()].append(value.strip())

    def add(self,raw_context:str):
        if self._merged_attributes is None:
            self.merged_attributes_init()
        matches = pattern.findall(raw_context)
        for key, value in matches:
            if key in self._merged_attributes and value not in self._merged_attributes[key]:
                self._merged_attributes[key.strip()].append(value.strip())

        result = []
        for key, values in self._merged_attributes.items():
            result.append(f"{key}: {', '.join(values)}")

        self.raw_context = f"{self._prefix} {'; '.join(result)}"
        self._hash_id = None
        return self

    def __str__(self):
        return self.raw_context

    @classmethod
    def from_df_row(cls, row):
        return cls(raw_context=row['context'],
                   human_readable_id=row['human_readable_id'])