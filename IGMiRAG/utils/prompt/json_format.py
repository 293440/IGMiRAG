from pydantic import BaseModel

class if_loop_decomposition(BaseModel):
    if_loop: str

class entity_group(BaseModel):
    entity_name:str
    entity_description:str
    attribute:str|None

class low_relation_group(BaseModel):
    entities_pair: str
    relationship_description: str
    attribute: str|None  # 作为关系名称

class high_relation_group(BaseModel):
    entities_set: str
    relationship_description: str
    attribute: str|None  # 作为关系名称

class output_group(BaseModel):
    entities: list[entity_group]
    low_relationships: list[low_relation_group]
    high_level_keywords: list[str]  # 高阶关键词
    high_relationships: list[high_relation_group]|None

class text_decomposition(BaseModel):
    Output: output_group

class query_group(BaseModel):
    question:str
    rewrite_question:str
    key_entities:str
    keywords:str
    target_layer:int
    matching_score:int
    semantic_depth:int

class decompose4query_json(BaseModel):
    query:query_group